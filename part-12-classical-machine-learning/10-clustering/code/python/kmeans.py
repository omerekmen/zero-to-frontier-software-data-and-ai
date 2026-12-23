"""k-means from scratch: Lloyd's algorithm with random, k-means++ and greedy k-means++ starts,
checked against scikit-learn."""

from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from sklearn.cluster import KMeans
from sklearn.datasets import load_digits
from sklearn.metrics import adjusted_rand_score

from data import Array, penguins, standardize


def squared_distances(x: Array, centres: Array) -> Array:
    """|x|^2 - 2 x.c + |c|^2 for every point and every centre: one matrix product."""
    d = (x**2).sum(axis=1)[:, None] - 2 * x @ centres.T + (centres**2).sum(axis=1)
    return np.maximum(d, 0)


def random_start(x: Array, k: int, rng: np.random.Generator) -> Array:
    """k different points."""
    return x[rng.choice(len(x), k, replace=False)]


def plus_plus(x: Array, k: int, rng: np.random.Generator, tries: int = 1) -> Array:
    """k-means++ (Arthur and Vassilvitskii, 2007): each new centre is a point drawn with
    probability proportional to its squared distance from the nearest centre so far. With
    more tries per centre, keep the draw that lowers the cost most (the greedy variant)."""
    centres = [x[rng.integers(len(x))]]
    nearest = squared_distances(x, centres[0][None])[:, 0]
    for _ in range(k - 1):
        picks = rng.choice(len(x), tries, p=nearest / nearest.sum())
        after = np.minimum(nearest, squared_distances(x, x[picks]).T)
        best = after.sum(axis=1).argmin()
        centres.append(x[picks[best]])
        nearest = after[best]
    return np.array(centres)


@dataclass
class Clustering:
    centres: Array
    labels: Array
    costs: list[float]  # the sum of squared distances at every assignment


def lloyd(x: Array, centres: Array, max_iter: int = 300) -> Clustering:
    """Assign every point to its nearest centre, move every centre to the mean of its
    points, and repeat until no point changes its cluster."""
    k, labels, costs = len(centres), np.full(len(x), -1), []
    for _ in range(max_iter):
        d = squared_distances(x, centres)
        new = d.argmin(axis=1)
        nearest = d[np.arange(len(x)), new]
        costs.append(float(nearest.sum()))
        if np.array_equal(new, labels):
            break
        labels = new
        member = np.eye(k)[labels]
        counts = member.sum(axis=0)
        centres = member.T @ x / np.maximum(counts, 1)[:, None]
        for empty in np.flatnonzero(counts == 0):  # restart at the worst-served point
            centres[empty] = x[nearest.argmax()]
            nearest[nearest.argmax()] = 0
    return Clustering(centres, labels, costs)


if __name__ == "__main__":
    digits, digit = load_digits(return_X_y=True)
    table, birds = penguins()
    birds = standardize(birds)

    print("1. Lloyd's algorithm against scikit-learn, from the same random points")
    print("   data        k   rounds         cost   scikit-learn   same labels", end="")
    print("   best of 50 starts")
    for name, x, k in (("digits", digits, 10), ("penguins", birds, 3)):
        start = random_start(x, k, np.random.default_rng(0))
        ours = lloyd(x, start)
        theirs = KMeans(k, init=start, n_init=1, tol=0).fit(x)
        assert all(b <= a for a, b in pairwise(ours.costs)), "the cost never rises"
        print(
            f"   {name:9s} {k:3d}   {len(ours.costs):6d}   {ours.costs[-1]:10.2f}"
            f"   {theirs.inertia_:12.2f}   {np.array_equal(ours.labels, theirs.labels_)!s:>11s}"
            f"   {KMeans(k, n_init=50, random_state=0).fit(x).inertia_:17.2f}"
        )

    print("\n2. 200 starts on the digits, k = 10: cost relative to the best one found")
    starts = {
        "random points": random_start,
        "k-means++": plus_plus,
        "greedy, 4 tries": lambda x, k, rng: plus_plus(x, k, rng, tries=4),
    }
    runs = {
        name: [
            (squared_distances(digits, c).min(axis=1).sum(), lloyd(digits, c))
            for c in (seed(digits, 10, np.random.default_rng(s)) for s in range(200))
        ]
        for name, seed in starts.items()
    }
    best = min(run.costs[-1] for results in runs.values() for _, run in results)
    print(
        "                      at the start   after Lloyd: median    worst   within 0.1%"
    )
    for name, results in runs.items():
        seeding = np.median([cost for cost, _ in results]) / best
        final = np.array([run.costs[-1] for _, run in results]) / best
        print(
            f"   {name:16s}   {seeding:12.3f}   {np.median(final):19.4f}"
            f"   {final.max():6.4f}   {np.mean(final < 1.001):11.0%}"
            f"   ({np.mean([len(run.costs) for _, run in results]):.0f} rounds)"
        )

    print("\n3. The best clustering of the digits, and the digits themselves")
    winner = min((r for rs in runs.values() for _, r in rs), key=lambda r: r.costs[-1])
    counts = np.zeros((10, 10), int)
    np.add.at(counts, (winner.labels, digit), 1)
    print("   cluster   " + "".join(f"{d:5d}" for d in range(10)))
    for row in sorted(counts.tolist(), key=lambda row: row.index(max(row))):
        print("             " + "".join(f"{c:5d}" if c else "    ." for c in row))
    print(
        f"   adjusted Rand index {adjusted_rand_score(digit, winner.labels):.3f};",
        end="",
    )
    print(f" {counts.max(axis=1).sum() / len(digits):.1%} of the images have the")
    print("   most common digit of their cluster")
