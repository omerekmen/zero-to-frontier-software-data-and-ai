"""The worked example: seven points on a line, clustered by hand in four ways."""

from itertools import pairwise

import numpy as np
from scipy.stats import norm

from data import Array
from density import dbscan
from hierarchy import LINKAGES, cluster
from kmeans import lloyd, squared_distances

x = np.array([2, 4, 6, 11, 18, 20, 22], dtype=float)
points = x[:, None]


def groups(labels: Array) -> str:
    """The clusters as sets of points, noise last."""
    parts = [x[labels == j] for j in range(labels.max() + 1)]
    text = "  ".join("{" + ", ".join(f"{v:g}" for v in part) + "}" for part in parts)
    noise = ", ".join(f"{v:g}" for v in x[labels < 0])
    return text + (f"  noise: {noise}" if noise else "")


if __name__ == "__main__":
    print("Points:", ", ".join(f"{v:g}" for v in x))
    total = ((x - x.mean()) ** 2).sum()
    print(f"mean {x.mean():.4f}, total sum of squares {total:.3f}")

    print("\n1. k-means, two centres")
    for start in ((2.0, 4.0), (2.0, 22.0)):
        centres = np.array(start)[:, None]
        print(f"   from {start[0]:g} and {start[1]:g}")
        while True:
            labels = squared_distances(points, centres).argmin(axis=1)
            new = np.array([[x[labels == j].mean()] for j in range(2)])
            cost = ((x - new[labels, 0]) ** 2).sum()
            print(
                f"      {groups(labels)}   means {new[0, 0]:g} and {new[1, 0]:g}, cost {cost:g}"
            )
            if np.allclose(new, centres):
                break
            centres = new
        assert np.isclose(lloyd(points, np.array(start)[:, None]).costs[-1], cost)
    d2 = (x - 2) ** 2
    print(
        "   k-means++ after 2: squared distances",
        ", ".join(f"{v:g}" for v in d2),
        f"sum {d2.sum():g}",
    )
    print(
        f"   chance that the second centre is 18, 20 or 22: {d2[4:].sum() / d2.sum():.3f}"
    )

    print("\n2. One round of EM: equal weights, variance 16, means 5.75 and 20")
    density = np.column_stack([norm.pdf(x, m, 4) for m in (5.75, 20)])
    r = density / density.sum(axis=1, keepdims=True)
    print("   share of the left group:", ", ".join(f"{v:.3f}" for v in r[:, 0]))
    n = r.sum(axis=0)
    means = (r * points).sum(axis=0) / n
    variances = (r * (points - means) ** 2).sum(axis=0) / n
    print(
        f"   new weights {n[0] / 7:.3f} and {n[1] / 7:.3f}, means {means[0]:.2f} and {means[1]:.2f},",
        end="",
    )
    print(f" variances {variances[0]:.1f} and {variances[1]:.1f}")

    print("\n3. Agglomerative clustering: the heights of the six merges")
    distances = np.abs(points - x)
    for method in LINKAGES:
        tree = cluster(distances, method)
        shown = ", ".join(f"{h:.4g}" for h in tree[:, 2])
        costs = tree[:, 2] ** 2 / 2
        print(f"   {method:8s} {shown}", end="")
        print(
            f"; costs {', '.join(f'{c:.4g}' for c in costs)}, sum {costs.sum():.3f}"
            if method == "ward"
            else ""
        )

    print("\n4. DBSCAN, at least 3 points within eps")
    for eps in (2, 3, 5, 7):
        labels, core = dbscan(points, eps, 3)
        print(
            f"   eps {eps}: {groups(labels)}   core: {', '.join(f'{v:g}' for v in x[core])}"
        )

    print("\n5. The adjusted Rand index of the two answers of k-means")
    a = np.array([0, 0, 0, 1, 1, 1, 1])
    b = np.array([0, 0, 0, 0, 1, 1, 1])
    table = np.array(
        [[np.sum((a == i) & (b == j)) for j in range(2)] for i in range(2)]
    )

    def pairs(counts: Array) -> int:
        return int((counts * (counts - 1) // 2).sum())

    both, in_a, in_b = pairs(table), pairs(table.sum(axis=1)), pairs(table.sum(axis=0))
    every = pairs(np.array([len(x)]))
    chance = in_a * in_b / every
    print(
        f"   table {table.tolist()}: pairs together in both {both}, in a {in_a}, in b {in_b}, of {every}"
    )
    print(
        f"   Rand index {(every + 2 * both - in_a - in_b) / every:.3f}, by chance {chance:.3f} together in both,",
        end="",
    )
    print(f" adjusted {(both - chance) / ((in_a + in_b) / 2 - chance):.3f}")
    gaps = [b - a for a, b in pairwise(x.tolist())]
    assert gaps == [2, 2, 5, 7, 2, 2]
