"""Two random walks that have nothing to do with each other, and what a regression says."""

import numpy as np
from scipy.stats import t as student

type Array = np.ndarray


def regress(x: Array, y: Array) -> tuple[Array, Array]:
    """p-value of the slope, and R2, for every row."""
    x, y = x - x.mean(1, keepdims=True), y - y.mean(1, keepdims=True)
    n = x.shape[1]
    r2 = (x * y).sum(1) ** 2 / ((x**2).sum(1) * (y**2).sum(1))
    value = np.sqrt(r2 * (n - 2) / (1 - r2))
    return 2 * student.sf(value, n - 2), r2


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    print(
        "20,000 pairs of independent random walks: share with p < 0.05, median R2, R2 > 0.5"
    )
    for n in (25, 50, 100, 200, 500, 1_000):
        steps = rng.normal(size=(2, 20_000, n))
        p, r2 = regress(*np.cumsum(steps, axis=2))
        q, _ = regress(*steps)
        print(
            f"  n = {n:5,d}: {np.mean(p < 0.05):.1%}   {np.median(r2):.2f}   "
            f"{np.mean(r2 > 0.5):.1%}   after differencing {np.mean(q < 0.05):.1%}"
        )
    print("The same for two stationary series with autocorrelation 0.9")
    for n in (100, 1_000):
        steps = rng.normal(size=(2, 20_000, n))
        x = np.empty_like(steps)
        x[:, :, 0] = steps[:, :, 0] / np.sqrt(1 - 0.81)
        for i in range(1, n):
            x[:, :, i] = 0.9 * x[:, :, i - 1] + steps[:, :, i]
        p, r2 = regress(*x)
        print(f"  n = {n:5,d}: {np.mean(p < 0.05):.1%}   {np.median(r2):.2f}")
