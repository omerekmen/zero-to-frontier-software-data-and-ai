"""Two groups and more and more features that say nothing about them. The distance between the
groups never changes, but the error of clustering grows until, at a sharp point that random
matrix theory predicts, nothing of the groups can be found. Writes high_dimension.csv."""

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.stats import norm
from sklearn.cluster import KMeans

from data import Array


def predicted(s: float, ratio: float) -> float:
    """The error of splitting by the sign of the first principal component when n and p grow
    at a fixed ratio p / n; s is the squared distance of a group from the overall mean, in
    units of the noise variance."""
    return (
        float(norm.cdf(-np.sqrt((s * s - ratio) / (s + ratio))))
        if s * s > ratio
        else 0.5
    )


def error(labels: Array, y: Array) -> float:
    """The share of points in the wrong group, with the better of the two ways to match."""
    wrong = float(np.mean(labels != y))
    return min(wrong, 1 - wrong)


if __name__ == "__main__":
    n, s, repeats = 400, 2.0, 20
    y = np.repeat([0, 1], n // 2)
    print(
        f"{n} points in two groups; group means at distance {2 * np.sqrt(s):.2f}, noise variance 1"
    )
    print(f"Error if the two means are known: {norm.cdf(-np.sqrt(s)):.1%}")
    print(
        f"Groups vanish at p / n = s^2 = {s * s:g}: from {int(s * s * n)} features on"
    )
    print(
        "                               sign of the    k-means,   k-means from   Ward"
    )
    print(
        "features   p / n   predicted   1st component  20 starts   that split     linkage"
    )
    rows = []
    for p in (2, 20, 100, 200, 400, 800, 1200, 1600, 2400, 4000):
        rng = np.random.default_rng(p)
        errors = np.empty((repeats, 4))
        for i in range(repeats):
            x = rng.normal(size=(n, p))
            x[:, 0] += np.where(y == 1, 1, -1) * np.sqrt(s)
            x -= x.mean(axis=0)
            u, d, _ = np.linalg.svd(x, full_matrices=False)
            scores = u * d  # the same distances in at most n dimensions
            side = (u[:, 0] > 0).astype(int)
            means = np.array([scores[side == g].mean(axis=0) for g in (0, 1)])
            found = (
                side,
                KMeans(2, n_init=20, random_state=i).fit_predict(scores),
                KMeans(2, init=means, n_init=1).fit_predict(scores),
                fcluster(linkage(scores, "ward"), 2, "maxclust") - 1,
            )
            errors[i] = [error(labels, y) for labels in found]
        mean = errors.mean(axis=0)
        rows.append((p, p / n, predicted(s, p / n), *mean))
        print(
            f"{p:8d}   {p / n:5.2f}   {rows[-1][2]:9.1%}   {mean[0]:13.1%}"
            f"   {mean[1]:9.1%}   {mean[2]:12.1%}   {mean[3]:9.1%}"
        )
    columns = [
        "features",
        "ratio",
        "predicted",
        "component",
        "kmeans",
        "guided",
        "ward",
    ]
    pd.DataFrame(rows, columns=columns).round(4).to_csv(
        "high_dimension.csv", index=False
    )
    curve = [(r, predicted(s, r)) for r in np.linspace(0, 10, 201)]
    pd.DataFrame(curve, columns=["ratio", "predicted"]).round(4).to_csv(
        "high_dimension_curve.csv", index=False
    )
