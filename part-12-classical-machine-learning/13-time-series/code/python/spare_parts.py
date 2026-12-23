"""Demand that is mostly zero: 2,674 spare parts, 51 months. The score decides which forecast
wins, and only the costs say what to keep in stock."""

import numpy as np

from data import parts

type Array = np.ndarray


def croston(y: Array, weight: float = 0.1, correct: bool = False) -> Array:
    """Smooths the size of a demand and the time between two of them, apart (Croston, 1972).
    One row per part; the correction is that of Syntetos and Boylan (2005)."""
    size = np.array([row[row > 0][:1].sum() or 0.0 for row in y])
    gap = np.array([1.0 + np.argmax(row > 0) if row.any() else np.inf for row in y])
    wait = np.zeros(len(y))
    for value in y.T:
        wait += 1
        hit = value > 0
        size[hit] += weight * (value - size)[hit]
        gap[hit] += weight * (wait - gap)[hit]
        wait[hit] = 0
    return size / gap * (1 - weight / 2 if correct else 1)


def smoothing(y: Array, weight: float = 0.1) -> Array:
    level = y[:, :12].mean(1)
    for value in y[:, 12:].T:
        level = level + weight * (value - level)
    return level


if __name__ == "__main__":
    y = parts()
    y = y[~np.isnan(y).any(1)]
    y = y[(y[:, :39] > 0).sum(1) >= 1]
    past, future = y[:, :39], y[:, 39:]
    print(
        f"{len(y):,} parts with all months; {np.mean(past == 0):.0%} of the past is 0"
    )
    print(
        f"  parts that need something in less than half of the months: {np.mean((past > 0).mean(1) < 0.5):.0%}"
    )
    ways = {
        "always 0": np.zeros(len(y)),
        "the median of the past": np.median(past, axis=1),
        "the mean of the past": past.mean(1),
        "exponential smoothing": smoothing(past),
        "Croston": croston(past),
        "Croston, corrected": croston(past, correct=True),
    }
    print(
        "\nThe next 12 months: mean absolute error, root of the mean squared error, bias"
    )
    for name, f in ways.items():
        gap = future - f[:, None]
        print(
            f"  {name:24s} {abs(gap).mean():.3f}   {np.sqrt((gap**2).mean()):.3f}   "
            f"{-gap.mean():+.3f}"
        )

    print(
        "\nStock for one month at a time; a missing part costs 9, one left over costs 1"
    )

    def cost(stock: Array) -> float:
        gap = future - stock[:, None]
        return float(np.where(gap > 0, 9 * gap, -gap).mean())

    rng = np.random.default_rng(0)
    plans = {name: np.round(f) for name, f in ways.items()}
    plans["the mean, rounded up"] = np.ceil(past.mean(1))
    plans["90% quantile of the past"] = np.quantile(past, 0.9, axis=1, method="higher")
    # a negative binomial distribution for every part, its shape learned from all parts
    mean = past.mean(1)
    variance = past.var(1)
    shape = np.sum(mean**2) / np.sum(np.maximum(variance - mean, 0))
    plans["90% quantile, negative binomial"] = np.quantile(
        rng.negative_binomial(shape, shape / (shape + mean[:, None]), (len(y), 4_000)),
        0.9,
        axis=1,
        method="higher",
    )
    for name, stock in plans.items():
        served = np.minimum(future, stock[:, None]).sum() / future.sum()
        print(f"  {name:32s} cost {cost(stock):.3f}   demand served {served:.0%}")
