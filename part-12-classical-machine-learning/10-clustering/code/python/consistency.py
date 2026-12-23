"""Kleinberg's impossibility theorem (2002) on seven points: pull the points of each cluster
closer together, leave everything else alone, and the best clustering for k-means changes.
Single linkage with a fixed number of clusters keeps its answer."""

from itertools import product

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

from data import Array


def cost(d: Array, labels: Array) -> float:
    """The k-means cost from distances alone: for every cluster, the sum of the squared
    distances of its pairs divided by its size."""
    total = 0.0
    for c in np.unique(labels):
        inside = labels == c
        total += (d[np.ix_(inside, inside)] ** 2).sum() / (2 * inside.sum())
    return total


def text(labels: Array) -> str:
    names = "ABCDEFG"
    parts = [
        "".join(n for n, c in zip(names, labels, strict=True) if c == j)
        for j in np.unique(labels)
    ]
    return " + ".join(sorted(parts, key=lambda part: (-len(part), part)))


if __name__ == "__main__":
    before = np.ones((7, 7)) - np.eye(7)  # A to F: every two at distance 1
    before[6, :6] = before[:6, 6] = 1.1  # G: at distance 1.1 from all of them
    after = before.copy()
    for group in ((0, 1, 2), (3, 4, 5)):  # A, B, C move together; so do D, E, F
        after[np.ix_(group, group)] = 0.01 * (1 - np.eye(3))

    every = [np.array([0, *rest]) for rest in product((0, 1), repeat=6) if any(rest)]
    print("The best split into two clusters for k-means, among all 63")
    for name, d in (("before", before), ("after", after)):
        costs = [cost(d, labels) for labels in every]
        best = every[int(np.argmin(costs))]
        old = cost(d, np.array([0, 0, 0, 0, 0, 0, 1]))
        print(
            f"   {name:7s} {text(best):12s} cost {min(costs):.4f}   (ABCDEF + G: {old:.4f})"
        )
        points = np.linalg.eigvalsh(
            -0.5 * (np.eye(7) - 1 / 7) @ d**2 @ (np.eye(7) - 1 / 7)
        )
        assert points.min() > -1e-12, "the distances belong to points in space"
    print("Single linkage, two clusters")
    for name, d in (("before", before), ("after", after)):
        labels = fcluster(linkage(squareform(d), "single"), 2, "maxclust")
        print(f"   {name:7s} {text(labels)}")
