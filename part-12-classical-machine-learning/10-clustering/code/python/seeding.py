"""Where Lloyd's algorithm ends depends on where it starts: 25 separate groups on a 5 x 5 grid.
Random points, k-means++ and greedy k-means++, against the bound of Arthur and Vassilvitskii."""

import numpy as np

from data import Array
from kmeans import lloyd, plus_plus, random_start, squared_distances


def grid(
    spread: float, per_group: int, rng: np.random.Generator
) -> tuple[Array, Array]:
    """25 round groups with the given standard deviation around the points of a 5 x 5 grid."""
    centres = np.array([[i, j] for i in range(5) for j in range(5)], dtype=float)
    noise = rng.normal(scale=spread, size=(25 * per_group, 2))
    return np.repeat(centres, per_group, axis=0) + noise, centres


if __name__ == "__main__":
    k, runs = 25, 500
    starts = {
        "random points": random_start,
        "k-means++": lambda x, k, rng: plus_plus(x, k, rng, tries=1),
        "greedy, 5 tries": lambda x, k, rng: plus_plus(x, k, rng, tries=5),
    }
    print(
        f"{runs} starts for each row; costs relative to the cost of the 25 true groups"
    )
    print(
        "spread   start             cost at the start   after Lloyd   finds all 25 groups"
    )
    for spread in (0.05, 0.1, 0.2):
        rng = np.random.default_rng(0)
        x, truth = grid(spread, 40, rng)
        best = lloyd(x, truth).costs[-1]
        for name, start in starts.items():
            before, after = np.empty(runs), np.empty(runs)
            for i in range(runs):
                centres = start(x, k, rng)
                before[i] = squared_distances(x, centres).min(axis=1).sum()
                after[i] = lloyd(x, centres).costs[-1]
            found = np.mean(after < best * 1.001)
            print(
                f"{spread:6.2f}   {name:16s}   {before.mean() / best:16.2f}"
                f"   {after.mean() / best:11.2f}   {found:19.1%}"
            )
    print(f"\nBounds for the cost of k-means++ at the start, k = {k}")
    print(f"   Arthur and Vassilvitskii: 8 (ln k + 2) = {8 * (np.log(k) + 2):.1f}")
    worst = 2 * (1 / np.arange(1, k)).sum() + 2
    print(f"   Reddy, exact: 2 (1 + 1/2 + ... + 1/(k - 1)) + 2 = {worst:.2f}")
    chance = np.prod(np.arange(1, k + 1) / k)
    print(
        f"Chance that 25 random points hit 25 different groups: 25! / 25^25 = {chance:.1e}"
    )
