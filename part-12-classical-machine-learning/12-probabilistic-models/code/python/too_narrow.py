"""What variational inference gets wrong: with independent factors, every spread is too
small as soon as the unknowns are correlated. Writes too_narrow.csv."""

import csv

import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm

from mcmc import NUTS
from radon_model import NAMES, SIZE, readable, target
from vi import fit

type Array = np.ndarray


def equal(d: int, r: float) -> Array:
    """The covariance of d variables with variance 1 and correlation r."""
    return (1 - r) * np.eye(d) + r


def hills(x: Array) -> Array:
    """0.3 N(-2, 0.7) + 0.7 N(2, 0.7)."""
    return 0.3 * norm.pdf(x, -2, 0.7) + 0.7 * norm.pdf(x, 2, 0.7)


if __name__ == "__main__":
    print("Spread found by independent normal factors; the true one is 1")
    print("correlation   2 variables   10 variables   1,000 variables   limit")
    for r in (0.1, 0.5, 0.9, 0.99):
        spread = [1 / np.sqrt(np.linalg.inv(equal(d, r))[0, 0]) for d in (2, 10, 1_000)]
        print(f"{r:11g} {spread[0]:13.3f} {spread[1]:14.3f} {spread[2]:17.3f}", end="")
        print(f" {np.sqrt(1 - r):7.3f}")

    def slanted(x: Array) -> tuple[float, Array]:
        pull = np.linalg.solve(equal(10, 0.9), x)
        return -0.5 * float(x @ pull), -pull

    q = fit(slanted, 10, full=False)
    print(f"vi.py for 10 variables with correlation 0.9: {np.diag(q.root).mean():.3f}")

    grid = np.linspace(-8, 8, 16_001)
    density = hills(grid)

    def reverse(v: Array) -> float:
        log_q = norm.logpdf(grid, v[0], np.exp(v[1]))
        return float(np.trapezoid(np.exp(log_q) * (log_q - np.log(density)), grid))

    print("\nOne normal distribution for two hills, 0.3 N(-2, 0.7) + 0.7 N(2, 0.7)")
    curves = {"posterior": density}
    for start in (2.0, -2.0):
        found = minimize(reverse, np.array([start, -0.3]), method="Nelder-Mead")
        mean, sd = found.x[0], np.exp(found.x[1])
        print(
            f"  KL(q || p) from {start:+g}: mean {mean:.2f}, spread {sd:.2f}, ", end=""
        )
        print(f"divergence {found.fun:.3f}")
        if start > 0:
            curves["KL(q || p)"] = norm.pdf(grid, mean, sd)
    mean = np.trapezoid(grid * density, grid)
    sd = np.sqrt(np.trapezoid((grid - mean) ** 2 * density, grid))
    print(f"  KL(p || q): mean {mean:.2f}, spread {sd:.2f}")
    curves["KL(p || q)"] = norm.pdf(grid, mean, sd)
    with open("too_narrow.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["x", "posterior", "one_hill", "both_hills"])
        for i in range(3_000, 13_001, 100):
            writer.writerow(
                [f"{grid[i]:.2f}", *(f"{c[i]:.5f}" for c in curves.values())]
            )

    print("\nThe radon model, 90 unknowns: posterior spreads")
    chains = []
    for c in range(4):
        rng = np.random.default_rng([7, c])
        chains.append(NUTS(target, SIZE, rng).sample(0.1 * rng.normal(size=SIZE))[0])
    exact = readable(np.concatenate(chains))
    rng = np.random.default_rng(0)
    q = fit(target, SIZE, full=False)
    simple = readable(q.draw(4_000, rng)[0])

    def depth(v: Array) -> tuple[float, Array]:
        height, slope = target(v)
        return -height, -slope

    top = minimize(depth, q.mean, jac=True).x
    print(
        "                mean, sampled and variational   spread, sampled and variational"
    )
    for j, name in enumerate(NAMES):
        a, b = exact[:, j], simple[:, j]
        print(
            f"  {name:12s} {a.mean():12.3f} {b.mean():11.3f} {a.std():19.3f} {b.std():11.3f}"
        )
    ratio = simple[:, 5:].std(0) / exact[:, 5:].std(0)
    print(
        f"  85 county levels: spread {np.median(ratio):.2f} times the sampled one (median)"
    )
    print(
        f"  the spread at the highest point of the density {np.exp(top[3]):.2f}, ",
        end="",
    )
    print(f"its posterior mean {exact[:, 3].mean():.2f}")
    distance = np.sqrt((np.concatenate(chains)[:, 5:] ** 2).sum(1))
    print(
        f"  length of the 85 county numbers: {np.linalg.norm(top[5:]):.2f} there, ",
        end="",
    )
    print(f"{distance.min():.1f} to {distance.max():.1f} in {len(distance):,} draws")
