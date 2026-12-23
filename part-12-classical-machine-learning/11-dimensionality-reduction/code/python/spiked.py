"""When is a principal component real? Data with noise of variance 1 in p features and one true
direction with extra variance s: the first component against random matrix theory (Baik, Ben
Arous and Péché, 2005; Paul, 2007). Writes spiked.csv and spiked_curve.csv."""

import numpy as np
import pandas as pd
from scipy.linalg import eigh

from data import Array


def first_component(x: Array) -> tuple[float, Array]:
    """The largest variance and its direction, from the inner products of the points."""
    x, last = x - x.mean(axis=0), len(x) - 1
    value, vector = eigh(x @ x.T, subset_by_index=(last, last))
    return float(value[0]) / last, x.T @ vector[:, 0] / np.sqrt(value[0])


def predicted(s: float, ratio: float) -> tuple[float, float]:
    """The limits of the largest variance and of the squared cosine between the first component
    and the true direction, for p / n = ratio."""
    if s <= np.sqrt(ratio):
        return (1 + np.sqrt(ratio)) ** 2, 0.0
    return (1 + s) * (1 + ratio / s), (1 - ratio / s**2) / (1 + ratio / s)


def experiment(
    n: int, p: int, s: float, rng: np.random.Generator, runs: int
) -> tuple[float, float]:
    """The means over several data sets; the true direction is the first feature."""
    results = []
    for _ in range(runs):
        x = rng.normal(size=(n, p))
        x[:, 0] *= np.sqrt(1 + s)
        variance, direction = first_component(x)
        results.append((variance, direction[0] ** 2))
    a, b = np.mean(results, axis=0)
    return float(a), float(b)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    print("400 points, 400 features, noise of variance 1: means of 20 data sets")
    print("   extra      largest variance       squared cosine with the true direction")
    print("   variance   found   predicted      found   predicted")
    for s in (0, 0.5, 1, 1.5, 2, 3, 5, 10):
        found, theory = experiment(400, 400, s, rng, 20), predicted(s, 1)
        print(
            f"   {s:<8g}   {found[0]:5.2f}   {theory[0]:9.2f}      {found[1]:5.3f}   {theory[1]:9.3f}"
        )
    print("\nThe smallest extra variance that can be seen, square root of p / n")
    for n, p in ((10_000, 100), (1000, 100), (400, 400), (100, 10_000)):
        print(f"   {n:6,d} points, {p:6,d} features: {np.sqrt(p / n):.2f}")

    rows = [
        (f"{n} points", s, round(experiment(n, n, s, rng, 1600 // n * 10)[1], 4))
        for n in (100, 400, 1600)
        for s in np.arange(0, 4.01, 0.25)
    ]
    pd.DataFrame(rows, columns=["size", "extra", "cosine"]).to_csv(
        "spiked.csv", index=False
    )
    grid = np.arange(0, 4.001, 0.02)
    curve = [(round(s, 2), round(predicted(s, 1)[1], 4)) for s in grid]
    pd.DataFrame(curve, columns=["extra", "cosine"]).to_csv(
        "spiked_curve.csv", index=False
    )
