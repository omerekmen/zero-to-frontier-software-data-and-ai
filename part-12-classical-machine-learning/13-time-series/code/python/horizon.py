"""How errors grow with the horizon, and what it costs that the parameters are only estimated."""

import numpy as np

from unit_root import paths, slope

type Array = np.ndarray


def ahead(phi: float, horizon: int) -> Array:
    """Variance of the error 1 ... horizon steps ahead of an AR(1) with shocks of variance 1."""
    return np.cumsum(phi ** (2 * np.arange(horizon)))


if __name__ == "__main__":
    h = np.array([1, 2, 5, 10, 20, 50])
    print("Standard deviation of the error, h =", *h)
    for name, variance in (
        ("AR(1), phi 0.5", ahead(0.5, 50)),
        ("AR(1), phi 0.9", ahead(0.9, 50)),
        ("random walk", ahead(1.0, 50)),
        # level and trend wander, both by shocks of variance 1: psi_j = 1 + j
        ("a trend that wanders", np.cumsum((1.0 + np.arange(50)) ** 2)),
    ):
        print(f"  {name:22s}", *(f"{v:7.2f}" for v in np.sqrt(variance[h - 1])))

    rng = np.random.default_rng(0)
    print("\nAR(1) with phi = 0.9, estimated from n values, 40,000 series each")
    print("     n   mean of phi   error, 1 ahead   inside 95%, 1 ahead   10 ahead")
    for n in (15, 25, 50, 100, 400):
        x = paths(0.9, n + 10, 40_000, rng)
        past = x[:, :n]
        level, phi, _ = slope(past)
        rest = past[:, 1:] - level[:, None] - phi[:, None] * past[:, :-1]
        s2 = (rest**2).sum(1) / (n - 3)
        f, variance, line = past[:, -1], np.zeros(len(x)), []
        for step in range(10):
            f = level + phi * f
            variance = 1 + phi**2 * variance
            gap = x[:, n + step] - f
            inside = np.mean(abs(gap) < 1.96 * np.sqrt(s2 * variance))
            line.append((np.mean(gap**2), inside))
        print(
            f"  {n:4d}   {phi.mean():.3f}         {line[0][0]:.3f}            "
            f"{line[0][1]:.1%}                 {line[9][1]:.1%}"
        )
    print(
        "  1 + 2/n for the error one step ahead:",
        *(f"{1 + 2 / n:.3f}" for n in (15, 25, 50, 100, 400)),
    )
    print(
        "  0.9 - (1 + 3 * 0.9)/n:",
        *(f"{0.9 - 3.7 / n:.3f}" for n in (15, 25, 50, 100, 400)),
    )
