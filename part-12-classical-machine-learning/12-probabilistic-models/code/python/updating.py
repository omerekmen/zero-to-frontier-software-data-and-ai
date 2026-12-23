"""Yesterday's posterior is today's prior: a year of flights, month by month. Only the
mean and the covariance of 27 weights are kept, never the old flights."""

import numpy as np
from scipy.special import expit

from flights_data import load
from many_rows import laplace, log_loss

type Array = np.ndarray


if __name__ == "__main__":
    x, late, month = load()
    size = x.shape[1]
    start = np.zeros(size), np.eye(size)
    whole, precision = laplace(x, late, *start)
    mean, known = start
    for m in range(1, 13):
        mean, known = laplace(x[month == m], late[month == m], mean, known)
    sd = np.sqrt(np.diag(np.linalg.inv(precision)))
    print(
        f"{len(x):,} flights at once, or 12 updates with {size + size * size} numbers kept"
    )
    gap = abs(mean - whole) / sd
    print(
        f"  weights differ by {np.median(gap):.2f} standard deviations in the median, ",
        end="",
    )
    print(f"{gap.max():.2f} at most")

    print(
        "\nForecasts for the next month: log loss by how much of the past still counts"
    )
    memories = {
        "January only": None,
        "all months": 1.0,
        "7/10 a month": 0.7,
        "1/10 a month": 0.1,
    }
    beliefs = {name: start for name in memories}
    losses: dict[str, list[float]] = {name: [] for name in memories}
    for m in range(1, 13):
        rows = month == m
        for name, memory in memories.items():
            if m > 1:
                p = expit(x[rows] @ beliefs[name][0])
                losses[name].append(log_loss(late[rows], p))
            if memory is None and m > 1:
                continue
            centre, known = beliefs[name]
            keep = (1.0 if memory is None else memory) if m > 1 else 1.0
            beliefs[name] = laplace(x[rows], late[rows], centre, keep * known)
    for name, values in losses.items():
        print(
            f"  {name:16s} mean {np.mean(values):.4f}   worst month {max(values):.4f}"
        )
