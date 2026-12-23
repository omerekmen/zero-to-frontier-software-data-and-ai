"""Calm and nervous markets: hidden Markov models of 2,780 daily stock returns. How many
states, how good are the forecasts, does the model behave like the data, and what happens
when a test looks into the future. Writes regimes.csv for the chart."""

import csv
import logging

import numpy as np
from hmmlearn.hmm import GaussianHMM
from scipy.stats import kurtosis, norm
from scipy.stats import t as student
from sklearn.mixture import GaussianMixture

from data import returns
from hmm import NormalHMM, best_path, forward, smooth

type Array = np.ndarray


def fit(x: Array, k: int, starts: int = 20) -> tuple[NormalHMM, float]:
    """The best of several random starts, with the states in the order of their spread."""
    best, top = None, -np.inf
    for seed in range(starts):
        model = GaussianHMM(
            k, n_iter=2_000, tol=1e-5, random_state=seed, covars_prior=1e-4
        )
        rng = np.random.default_rng([k, seed])
        model.init_params = ""
        model.startprob_ = np.full(k, 1 / k)
        model.transmat_ = 0.9 * np.eye(k) + 0.1 * rng.dirichlet(np.ones(k), k)
        model.means_ = np.zeros((k, 1))
        model.covars_ = np.sort(x.var() * rng.uniform(0.1, 4, k))[:, None]
        model.fit(x[:, None])
        if model.score(x[:, None]) > top:
            best, top = model, model.score(x[:, None])
    assert best is not None
    order = np.argsort(best.covars_.ravel())
    return (
        NormalHMM(
            best.startprob_[order],
            best.transmat_[np.ix_(order, order)],
            best.means_[order, 0],
            np.sqrt(best.covars_.ravel()[order]),
        ),
        top,
    )


def simulate(model: NormalHMM, n: int, rng: np.random.Generator) -> Array:
    state, x = rng.choice(len(model.start), p=model.start), np.empty(n)
    for t in range(n):
        x[t] = rng.normal(model.mean[state], model.sd[state])
        state = rng.choice(len(model.start), p=model.move[state])
    return x


def features(x: Array) -> Array:
    """The worst day, the excess kurtosis, and how long nervousness lasts: the correlation
    of the size of a move with the size 20 days before."""
    size = abs(x)
    return np.array([x.min(), kurtosis(x), np.corrcoef(size[20:], size[:-20])[0, 1]])


if __name__ == "__main__":
    logging.disable()
    np.set_printoptions(precision=3, suppress=True)
    x = returns()
    past, future = x[:1_500], x[1_500:]
    print("Forecasts for the last 1,280 days: mean log density of the next return")
    print(
        f"  one normal distribution  {norm.logpdf(future, past.mean(), past.std()).mean():.3f}"
    )
    print(
        f"  Student's t              {student.logpdf(future, *student.fit(past)).mean():.3f}"
    )
    mixture = GaussianMixture(3, n_init=10, random_state=0).fit(past[:, None])
    print(f"  mixture of three normals {mixture.score(future[:, None]):.3f}")
    for days in (20, 60, 250):
        sd = np.array([x[t - days : t].std() for t in range(1_500, len(x))])
        score = np.mean(norm.logpdf(future, past.mean(), sd))
        print(f"  spread of the last {days:3d} days  {score:.3f}")
    kept = {}
    for k in (2, 3, 4, 5):
        kept[k], total = fit(past, k)
        _, log_p = forward(kept[k].start, kept[k].move, kept[k].log_b(x))
        bic = -2 * total + (k * k + 2 * k - 1) * np.log(len(past))
        print(
            f"  {k} hidden states          {log_p[1_500:].mean():.3f}   "
            f"(on the first 1,500 days {total / 1_500:.3f}, BIC {bic:,.0f})"
        )

    model, total = fit(x, 3)
    print("\nThree states, all 2,780 days")
    print(f"  mean per day {model.mean}, spread {model.sd}")
    print(f"  moves\n{model.move}")
    print(f"  days in a row {1 / (1 - np.diag(model.move))}")
    log_b = model.log_b(x)
    now = forward(model.start, model.move, log_b)[0]
    later = smooth(model.start, model.move, log_b)[0]
    path = best_path(model.start, model.move, log_b)
    with open("regimes.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["day", "return", "calm", "usual", "nervous"])
        for t in range(len(x)):
            writer.writerow([t, f"{x[t]:.3f}", *(f"{p:.3f}" for p in later[t])])

    rng = np.random.default_rng(0)
    single = np.array(
        [features(rng.normal(x.mean(), x.std(), len(x))) for _ in range(500)]
    )
    states = np.array([features(simulate(model, len(x), rng)) for _ in range(500)])
    print("\nDo 500 simulated decades look like the real one? Middle 95%")
    for j, name in enumerate(("worst day", "excess kurtosis", "size after 20 days")):
        a, b = (np.quantile(s[:, j], [0.025, 0.975]) for s in (single, states))
        print(f"  {name:19s}data {features(x)[j]:6.2f}   normal {a}   three states {b}")

    model = kept[3]
    log_b = model.log_b(x)
    now = forward(model.start, model.move, log_b)[0]
    later = smooth(model.start, model.move, log_b)[0]
    before = np.vstack([model.start, now[:-1] @ model.move])
    print(
        "\nHold the index only when the nervous state is less likely than 50%; the model"
    )
    print("comes from the first 1,500 days, the result from the 1,280 days after them")
    for name, hold in (
        ("always", np.ones(len(x), bool)),
        ("state known from all days", later[:, 2] < 0.5),
        ("state known at the close of the day", now[:, 2] < 0.5),
        ("state expected the day before", before[:, 2] < 0.5),
    ):
        gain = np.where(hold, x, 0)[1_500:]
        year = gain.mean() * 252, gain.std() * np.sqrt(252)
        print(
            f"  {name:36s}in {hold[1_500:].mean():4.0%} of days, {year[0]:5.1f}% a year, "
            f"spread {year[1]:4.1f}%, ratio {year[0] / year[1]:.2f}"
        )
