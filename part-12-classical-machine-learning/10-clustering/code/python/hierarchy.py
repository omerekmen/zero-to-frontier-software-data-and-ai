"""Hierarchical clustering from scratch: the nearest-neighbour chain with the Lance-Williams
update, for four linkages, checked against SciPy."""

from typing import Literal

import numpy as np
from scipy.cluster.hierarchy import cophenet, fcluster, linkage
from scipy.spatial.distance import pdist, squareform
from sklearn.metrics import adjusted_rand_score

from data import Array, penguins, standardize

type Linkage = Literal["single", "complete", "average", "ward"]
LINKAGES: tuple[Linkage, ...] = ("single", "complete", "average", "ward")


def merged_distance(
    method: Linkage, da: Array, db: Array, dab: float, na: float, nb: float, nc: Array
) -> Array:
    """The distances from the union of clusters a and b to every other cluster c, from the
    distances of a and b to c (Lance and Williams, 1967). For Ward these are squared."""
    if method == "single":
        return np.minimum(da, db)
    if method == "complete":
        return np.maximum(da, db)
    if method == "average":
        return (na * da + nb * db) / (na + nb)
    return ((na + nc) * da + (nb + nc) * db - nc * dab) / (na + nb + nc)


def cluster(distances: Array, method: Linkage) -> Array:
    """Merge until one cluster is left. Follow nearest neighbours, a to its nearest b to the
    nearest of b and so on, until two clusters are each other's nearest; merge those. For
    these four linkages no later merge can come between such a pair, so sorting the merges
    by height gives the dendrogram. Returns SciPy's format: two cluster numbers, the height
    and the size of every merge."""
    n = len(distances)
    d = distances.astype(float) ** (2 if method == "ward" else 1)
    np.fill_diagonal(d, np.inf)
    size, alive = np.ones(n), np.ones(n, dtype=bool)
    merges: list[tuple[int, int, float]] = []
    chain: list[int] = []
    while len(merges) < n - 1:
        if not chain:
            chain = [int(alive.argmax())]
        a = chain[-1]
        b = int(d[a].argmin())
        if len(chain) > 1 and d[a, chain[-2]] <= d[a, b]:  # mutual nearest neighbours
            b = chain[-2]
            del chain[-2:]
            merges.append((a, b, d[a, b]))
            row = merged_distance(method, d[a], d[b], d[a, b], size[a], size[b], size)
            row[[a, b]] = np.inf
            row[~alive] = np.inf
            d[b] = d[:, b] = row  # b now stands for the union
            d[a] = d[:, a] = np.inf
            size[b] += size[a]
            alive[a] = False
        else:
            chain.append(b)
    return dendrogram(merges, n, square_root=method == "ward")


def dendrogram(
    merges: list[tuple[int, int, float]], n: int, square_root: bool = False
) -> Array:
    """Sort the merges by height and number the clusters: 0 to n - 1 are the points, and
    merge t makes cluster n + t."""
    parent, size = np.arange(2 * n - 1), np.ones(2 * n - 1)
    out = np.empty((n - 1, 4))
    for t, (a, b, height) in enumerate(sorted(merges, key=lambda merge: merge[2])):
        roots = []
        for i in (a, b):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            roots.append(i)
        parent[roots] = n + t
        size[n + t] = size[roots].sum()
        out[t] = *sorted(roots), np.sqrt(height) if square_root else height, size[n + t]
    return out


if __name__ == "__main__":
    table, x = penguins()
    x, species = standardize(x), table["species"]
    d = squareform(pdist(x))

    print(
        "1. The nearest-neighbour chain against SciPy, 333 penguins: largest gaps in the"
    )
    print("   heights of the merges and in the 55,278 cophenetic distances")
    print("   linkage         heights   cophenetic   correlation with the distances")
    trees = {}
    for method in LINKAGES:
        ours, theirs = cluster(d, method), linkage(x, method)
        trees[method] = ours
        r, height = cophenet(ours, pdist(x))
        gaps = (
            np.abs(ours[:, 2] - theirs[:, 2]).max(),
            np.abs(height - cophenet(theirs)).max(),
        )
        print(f"   {method:10s}   {gaps[0]:10.1e}   {gaps[1]:10.1e}   {r:30.3f}")

    print(
        "\n2. Cutting the trees: cluster sizes, and the adjusted Rand index with the species"
    )
    for method in LINKAGES:
        for k in (3, 6):
            labels = fcluster(trees[method], k, "maxclust") - 1
            sizes = sorted(np.bincount(labels).tolist(), reverse=True)
            print(
                f"   {method:10s}   {k} clusters   {sizes!s:28s}"
                f"   {adjusted_rand_score(species, labels):6.3f}"
            )

    print("\n3. The last six merges: heights")
    for method in LINKAGES:
        heights = "".join(f"{h:8.2f}" for h in trees[method][-6:, 2])
        print(f"   {method:10s}{heights}")
