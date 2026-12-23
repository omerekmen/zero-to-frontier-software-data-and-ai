"""The numbers in the answer sketches of the exercises."""

import warnings
from itertools import pairwise

import numpy as np
from scipy.special import expit
from scipy.stats import rankdata
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, Matern, WhiteKernel
from sklearn.linear_model import LogisticRegression

from bayesnet import Network, Table, load
from data import ERROR, concrete, geyser, motorcycle
from elimination_cost import largest_table
from gp import fit
from hmm import NormalHMM, best_path, forward, smooth
from hmm import fit as fit_hmm
from mcmc import NUTS
from small_tables import split
from vi import fit as fit_normal

type Array = np.ndarray


def alarm_on_release_days() -> None:
    table = np.array([[[0.95, 0.05], [0.7, 0.3]], [[0.1, 0.9], [0.05, 0.95]]])
    net = Network(
        {
            "bug": Table(("bug",), np.array([0.7, 0.3])),
            "peak": Table(("peak",), np.array([0.8, 0.2])),
            "alarm": Table(("bug", "peak", "alarm"), table),
        }
    )
    a, b = net.ask("bug", {"alarm": 1})[1], net.ask("bug", {"alarm": 1, "peak": 1})[1]
    print(f"4. P(bug | alarm) = {a:.3f}, with a peak {b:.3f}")


def fourth_day() -> None:
    seen = np.log([[0.9, 0.4], [0.1, 0.6], [0.1, 0.6], [0.9, 0.4]])
    start, move = np.array([0.75, 0.25]), np.array([[0.9, 0.1], [0.3, 0.7]])
    now, log_p = forward(start, move, seen)
    all_days = smooth(start, move, seen)[0]
    print(f"5. worn on day 4: {now[3, 1]:.3f}; good on day 4 had probability ", end="")
    print(f"{np.exp(log_p[3]):.3f}; worn on days 1 to 4 now {all_days[:, 1].round(3)}")


def noisy_points() -> None:
    k = np.array([[1, 1 / 16], [1 / 16, 1]]) + 0.25 * np.eye(2)
    near, y = np.array([0.5, 0.5]), np.array([1.0, 2.0])
    w = np.linalg.solve(k, near)
    print(
        f"6. weights {w.round(3)}, mean {w @ y:.3f}, spread {(1 - near @ w) ** 0.5:.3f}"
    )


def rare_evidence() -> None:
    net, yes = load("asia"), 0
    seen = {"asia": yes, "xray": yes, "dysp": yes}
    exact = net.ask("lung", seen)[yes]
    order = ["asia", "smoke", "tub", "lung", "bronc", "either", "xray", "dysp"]

    def run(n: int, rng: np.random.Generator, weighted: bool) -> tuple[float, float]:
        x: dict[str, Array] = {}
        weight: Array = np.ones(n)
        for name in order:
            t = net.tables[name]
            p = t.values[tuple(x[parent] for parent in t.names[:-1])][..., yes]
            p = np.broadcast_to(p, n)
            if weighted and name in seen:
                x[name], weight = np.full(n, yes), weight * p
            else:
                x[name] = (rng.random(n) >= p).astype(int)
        if not weighted:
            weight = np.all([x[name] == state for name, state in seen.items()], 0) * 1.0
        used = weight.sum()
        return (weight @ (x["lung"] == yes) / used if used else np.nan), (
            weight > 0
        ).mean()

    print(f"7. P(lung cancer | visit, x-ray, breath) = {exact:.4f}")
    for name, weighted in (("rejection", False), ("weighting", True)):
        rng = np.random.default_rng(0)
        runs = np.array([run(10_000, rng, weighted) for _ in range(300)])
        error = np.sqrt(np.nanmean((runs[:, 0] - exact) ** 2))
        print(
            f"   {name}: {runs[:, 1].mean():.2%} of the samples count, error {error:.4f}"
        )


def crash() -> None:
    times, g = motorcycle()
    x, y = (times[:, None] - times.mean()) / times.std(), (g - g.mean()) / g.std()
    early = times < 14
    fold = np.random.default_rng(0).permutation(len(y)) % 10
    inside = np.zeros((2, len(y)))
    width = np.zeros((2, len(y)))
    for k in range(10):
        a, b = fold != k, fold == k
        gp = fit(x[a], y[a])
        mean, sd = gp.predict(x[b])
        inside[0, b], width[0, b] = abs(y[b] - mean) < 1.96 * sd, sd
        # a second Gaussian process for the logarithm of the squared errors
        rest = np.log((y[a] - gp.predict(x[a])[0]) ** 2 + 1e-4)
        level, unit = rest.mean(), rest.std()
        noise = fit(x[a], (rest - level) / unit)

        def variance(at: Array, noise=noise, level=level, unit=unit) -> Array:
            return np.exp(
                level + unit * noise.predict(at)[0] + 1.27
            )  # E[log z^2] = -1.27

        kernel = gp.kernel(x[a]) + np.diag(variance(x[a]))
        near = gp.kernel(x[b])
        mean = near @ np.linalg.solve(kernel, y[a])
        spread = gp.signal - (near * np.linalg.solve(kernel, near.T).T).sum(1)
        sd = np.sqrt(spread + variance(x[b]))
        inside[1, b], width[1, b] = abs(y[b] - mean) < 1.96 * sd, sd
    print(f"8. inside 95%, before 14 ms ({early.sum()} points) and after")
    for name, i, w in zip(
        ("one noise level", "changing noise"), inside, width, strict=True
    ):
        print(
            f"   {name:16s} {i[early].mean():.0%} {i[~early].mean():.0%}, mean half width "
            f"{1.96 * g.std() * w[early].mean():.0f} g and "
            f"{1.96 * g.std() * w[~early].mean():.0f} g"
        )


def missing_eruptions() -> None:
    x = geyser()
    begin = NormalHMM(
        np.array([0.5, 0.5]), np.full((2, 2), 0.5), np.array([2.0, 4.0]), np.ones(2)
    )
    model, _ = fit_hmm(x, begin)
    right, short, total = 0, 0, 0
    for seed in range(20):
        lost = np.random.default_rng(seed).permutation(len(x))[:60]
        log_b = model.log_b(x)
        truth = best_path(model.start, model.move, log_b)
        log_b[lost] = 0  # every state explains a missing value equally well
        p = smooth(model.start, model.move, log_b)[0]
        right += (p[lost].argmax(1) == truth[lost]).sum()
        short += (truth[lost] == 1).sum()
        total += 60
    print(f"9. {right / total:.1%} of the missing eruptions named correctly, ", end="")
    print(f"{short / total:.1%} by always saying long")


def chain_and_ring() -> None:
    names = [str(i) for i in range(20)]
    chain: dict[str, set[str]] = {n: set() for n in names}
    for left, right in pairwise(names):
        chain[left].add(right)
        chain[right].add(left)
    ring = {n: set(near) for n, near in chain.items()}
    ring["0"].add("19")
    ring["19"].add("0")
    size = dict.fromkeys(names, 3)
    a, b = (10 ** largest_table(g, size, "greedy") for g in (chain, ring))
    print(f"10. largest table for 3 states: chain {a:.0f}, ring {b:.0f}")


def lost_evidence() -> None:
    for d, r in ((2, 0.9), (10, 0.9), (100, 0.9)):
        cov = (1 - r) * np.eye(d) + r
        precision = np.linalg.inv(cov)
        lost = 0.5 * (np.linalg.slogdet(cov)[1] + np.log(np.diag(precision)).sum())
        print(f"11. {d} variables, correlation {r}: lost {lost:.3f} nats")
    pull = np.linalg.inv(0.1 * np.eye(10) + 0.9)
    q = fit_normal(lambda x: (-0.5 * float(x @ pull @ x), -pull @ x), 10, full=False)
    constant = 0.5 * np.linalg.slogdet(2 * np.pi * np.linalg.inv(pull))[1]
    print(f"    vi.py for 10 variables: {constant - q.bound:.3f}")


def hours() -> None:
    walk, swing = 3_129.4 * 10, 10.9 * 10**0.25
    print(
        f"12. evaluations per draw {walk:,.0f} and {swing:.0f}; for 1,000 draws ",
        end="",
    )
    print(f"{walk * 1_000 * 1e-3 / 3_600:.1f} hours and {swing * 1_000 * 3e-3:.0f} s")


def simulated_schools() -> None:
    rng = np.random.default_rng(0)
    rank: dict[str, list[float]] = {"sampled": [], "independent normal": []}
    spread: dict[str, list[float]] = {name: [] for name in rank}
    for run in range(300):
        mu, tau = 5 * rng.normal(), abs(5 * rng.standard_cauchy())
        effect = mu + tau * rng.normal(size=8) + ERROR * rng.normal(size=8)

        def target(x: Array, effect=effect) -> tuple[float, Array]:
            z, m, t = x[:8], x[8], np.exp(x[9])
            pull = (effect - m - t * z) / ERROR**2
            height = -0.5 * ((effect - m - t * z) @ pull + z @ z + m**2 / 25)
            ratio = (t / 5) ** 2
            by_t = t * (z @ pull) + 1 - 2 * ratio / (1 + ratio)
            slope = np.concatenate([t * pull - z, [pull.sum() - m / 25, by_t]])
            return height - np.log1p(ratio) + x[9], slope

        sampler = NUTS(target, 10, np.random.default_rng(run))
        kept, _ = sampler.sample(np.zeros(10), 1_000, (75, 25, 50, 100, 200, 50))
        near, _ = fit_normal(target, 10, False, 200).draw(1_000, rng)
        for name, draws in (("sampled", kept), ("independent normal", near)):
            rank[name].append((draws[:, 8] < mu).mean())
            spread[name].append((draws[:, 9] < np.log(tau)).mean())
    print(
        "16. true values outside the central 80% interval, in 300 simulated data sets"
    )
    for name in rank:
        a, b = (
            np.mean([(r < 0.1) | (r > 0.9) for r in ranks[name]])
            for ranks in (rank, spread)
        )
        print(f"    {name:19s} mean {a:.0%}, spread {b:.0%}")


def learned_filter() -> None:
    rng = np.random.default_rng(0)
    start, move = np.array([0.75, 0.25]), np.array([[0.9, 0.1], [0.3, 0.7]])
    bad = np.array([0.1, 0.6])
    n, state, y = 100_000, 0, np.empty(100_000, int)
    for t in range(n):
        y[t] = rng.random() < bad[state]
        state = int(rng.random() < move[state, 1])
    log_b = np.log(np.where(y[:, None] == 1, bad, 1 - bad))
    _, log_p = forward(start, move, log_b)
    test = slice(50_000, n)
    base = y[:50_000].mean()
    print(
        f"17. log loss: share of bad parts {-np.log(np.where(y[test], base, 1 - base)).mean():.4f}"
    )
    for lags in (1, 2, 5, 10):
        x = np.column_stack([y[10 - lag : n - lag] for lag in range(1, lags + 1)])
        late = y[10:]
        model = LogisticRegression(alpha=1e-6).fit(x[:49_990], late[:49_990])
        p = expit(x[49_990:] @ model.coef_[0] + model.intercept_[0])
        loss = -np.log(np.where(late[49_990:] == 1, p, 1 - p)).mean()
        print(f"    logistic regression on the last {lags:2d} parts {loss:.4f}")
    print(f"    filter of the true model {-log_p[test].mean():.4f}")


def kernels_and_evidence() -> None:
    raw, strength, names = concrete()
    raw = raw.copy()
    raw[:, names.index("age")] = np.log(raw[:, names.index("age")])
    kinds = {
        "Matern 1/2": Matern(np.ones(8), nu=0.5),
        "Matern 3/2": Matern(np.ones(8), nu=1.5),
        "Matern 5/2": Matern(np.ones(8), nu=2.5),
        "RBF": RBF(np.ones(8)),
    }
    table = np.empty((10, 4, 2))
    for seed in range(10):
        x, y, new, truth, _ = split(raw, strength, 200, seed)
        for j, kind in enumerate(kinds.values()):
            kernel = ConstantKernel() * kind + WhiteKernel(0.1, (0.01, 1))
            gp = GaussianProcessRegressor(kernel, random_state=0).fit(x, y)
            mean, sd = gp.predict(new, return_std=True)
            density = -0.5 * ((truth - mean) / sd) ** 2 - np.log(sd) - 0.919
            table[seed, j] = gp.log_marginal_likelihood_value_, density.mean()
    print("18. evidence for 200 samples, and mean log density of the 830 others")
    for name, (a, b) in zip(kinds, table.mean(0), strict=True):
        print(f"    {name} {a:8.2f} {b:7.3f}")
    ranks = np.array([[rankdata(t[:, 0]), rankdata(t[:, 1])] for t in table])
    r = np.mean([np.corrcoef(a, b)[0, 1] for a, b in ranks])
    print(f"    mean rank correlation within a data set {r:.2f}")


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    np.set_printoptions(precision=3, suppress=True)
    alarm_on_release_days()
    fourth_day()
    noisy_points()
    rare_evidence()
    crash()
    missing_eruptions()
    chain_and_ring()
    lost_evidence()
    hours()
    simulated_schools()
    learned_filter()
    kernels_and_evidence()
