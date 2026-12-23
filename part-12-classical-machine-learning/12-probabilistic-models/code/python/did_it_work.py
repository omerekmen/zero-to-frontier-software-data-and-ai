"""Did the computation work? Eight schools written in two ways, and a posterior with two
hills. Writes funnel.csv for the chart."""

import csv

import numpy as np

from data import EFFECT, ERROR, schools
from diagnostics import ess, r_hat, tail_ess
from mcmc import NUTS, Target, eight_schools

type Array = np.ndarray


def centred(x: Array) -> tuple[float, Array]:
    """The same model for x = (effect_1, ..., effect_8, mu, log tau): the effects are drawn
    around mu with the spread tau directly."""
    effect, mu, tau = x[:8], x[8], np.exp(x[9])
    data, prior = (EFFECT - effect) / ERROR**2, (effect - mu) / tau**2
    ratio = (tau / 5) ** 2
    height = -0.5 * ((EFFECT - effect) @ data + (effect - mu) @ prior + mu**2 / 25)
    d_tau = (effect - mu) @ prior - 8 + 1 - 2 * ratio / (1 + ratio)
    gradient = np.concatenate([data - prior, [prior.sum() - mu / 25, d_tau]])
    return height - 8 * x[9] - np.log1p(ratio) + x[9], gradient


def two_hills(x: Array) -> tuple[float, Array]:
    """0.3 N(-8, 1) + 0.7 N(8, 1)."""
    left = np.log(0.3) - 0.5 * (x[0] + 8) ** 2
    right = np.log(0.7) - 0.5 * (x[0] - 8) ** 2
    total = np.logaddexp(left, right)
    share = np.exp(left - total)
    return total, np.array([share * (-8 - x[0]) + (1 - share) * (8 - x[0])])


def run(
    target: Target, starts: Array, draws: int, wanted: float = 0.8
) -> tuple[Array, Array, float]:
    """Four chains, the paths that broke off, and the gradients per draw."""
    chains, broken, work = [], [], 0
    for c, start in enumerate(starts):
        nuts = NUTS(target, len(start), np.random.default_rng([5, c]))
        kept, lost = nuts.sample(start, draws, wanted=wanted)
        chains.append(kept)
        broken.append(lost)
        work += nuts.gradients
    return np.array(chains), np.array(broken), work / (draws * len(starts))


if __name__ == "__main__":
    reference = np.log(schools()[:, 9])
    small = np.exp(np.quantile(reference, 0.05))
    print("Eight schools: the spread tau between the schools")
    print(f"  reference: mean of log tau {reference.mean():.2f}, ", end="")
    print(f"5% of the draws below {small:.2f}")
    starts = np.random.default_rng(1).normal(size=(4, 10))
    rows = []
    for name, target, wanted in (
        ("centred", centred, 0.8),
        ("centred, small steps", centred, 0.99),
        ("not centred", eight_schools, 0.8),
    ):
        chains, broken, work = run(target, starts, 2_000, wanted)
        log_tau = chains[..., 9]
        print(
            f"  {name}: {broken.sum()} of 8,000 paths broke off, {work:.0f} gradients"
        )
        print(
            f"    R-hat {r_hat(log_tau):.3f}, effective size {ess(log_tau):,.0f}, ",
            end="",
        )
        print(f"in the tails {tail_ess(log_tau):,.0f}")
        print(f"    mean of log tau {log_tau.mean():.2f}, ", end="")
        print(f"below {small:.2f}: {(log_tau < np.log(small)).mean():.1%}")
        if wanted == 0.8:
            effect = chains[..., 0]
            if target is eight_schools:
                effect = chains[..., 8] + np.exp(log_tau) * chains[..., 0]
            for i in range(0, 8_000, 10):
                c, d = divmod(i, 2_000)
                rows.append((name, effect[c, d], log_tau[c, d], int(broken[c, d])))
            for c, d in zip(*np.nonzero(broken), strict=True):
                if (c * 2_000 + d) % 10:
                    rows.append((name, effect[c, d], log_tau[c, d], 1))
    with open("funnel.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["model", "effect", "log_tau", "broken"])
        writer.writerows((n, f"{a:.3f}", f"{b:.3f}", lost) for n, a, b, lost in rows)

    print("\nTwo hills: 30% of the probability around -8, 70% around 8")
    for name, begin in (
        ("all four chains start at 5", [5.0, 5, 5, 5]),
        ("starts at -10, -3, 3 and 10", [-10.0, -3, 3, 10]),
    ):
        chains = run(two_hills, np.array(begin)[:, None], 2_000)[0]
        x = chains[..., 0]
        print(f"  {name}: R-hat {r_hat(x):.2f}, effective size {ess(x):,.0f}, ", end="")
        print(f"share on the left {(x < 0).mean():.0%}")
        print(f"    share on the left by chain {(x < 0).mean(1).round(2)}")
