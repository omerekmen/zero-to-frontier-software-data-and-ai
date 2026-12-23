"""Density-based clustering from scratch, checked against scikit-learn: DBSCAN, and HDBSCAN by
way of the mutual reachability distance, its spanning tree and the most stable clusters."""

from dataclasses import dataclass, field

import numpy as np
from scipy.cluster.hierarchy import fcluster
from scipy.spatial import KDTree
from scipy.spatial.distance import pdist, squareform
from sklearn.cluster import DBSCAN, HDBSCAN
from sklearn.datasets import make_moons
from sklearn.metrics import adjusted_rand_score

from data import Array, penguins, quakes, standardize
from hierarchy import dendrogram


def dbscan(x: Array, eps: float, min_points: int) -> tuple[Array, Array]:
    """Labels, with -1 for noise, and which points are core points: those with at least
    min_points points within eps, themselves included. A cluster grows from a core point
    through its neighbours; points that are not core join it but do not extend it."""
    neighbours = KDTree(x).query_ball_point(x, eps)
    core = np.array([len(near) >= min_points for near in neighbours])
    labels, cluster = np.full(len(x), -1), 0
    for start in np.flatnonzero(core):
        if labels[start] >= 0:
            continue
        labels[start], stack = cluster, [start]
        while stack:
            for j in neighbours[stack.pop()]:
                if labels[j] < 0:
                    labels[j] = cluster
                    if core[j]:
                        stack.append(j)
        cluster += 1
    return labels, core


def mutual_reachability(x: Array, min_samples: int) -> Array:
    """The distance of two points, but at least the distance from each of them to its
    min_samples-th nearest point, counting itself: sparse regions are pushed apart."""
    d = squareform(pdist(x))
    core = np.sort(d, axis=1)[:, min_samples - 1]
    return np.maximum(d, np.maximum.outer(core, core))


def spanning_tree(d: Array) -> list[tuple[int, int, float]]:
    """Prim's algorithm: grow a tree from point 0, always by the shortest edge out of it."""
    nearest, via, edges = d[0].copy(), np.zeros(len(d), dtype=int), []
    nearest[0] = np.inf
    for _ in range(len(d) - 1):
        new = int(nearest.argmin())
        edges.append((int(via[new]), new, float(nearest[new])))
        closer = (d[new] < nearest) & (nearest < np.inf)
        nearest[closer], via[closer] = d[new][closer], new
        nearest[new] = np.inf
    return edges


@dataclass
class Dense:
    """A cluster of the condensed tree. Density is 1 / distance: the cluster appears at the
    density `birth`, and points leave it one by one as the density rises."""

    parent: int
    birth: float
    stability: float = 0.0
    points: list[int] = field(default_factory=list)


def condense(tree: Array, min_size: int) -> list[Dense]:
    """Walk down a single-linkage tree. A split into two parts of at least min_size points
    makes two new clusters; a smaller part only falls out of a cluster that goes on."""
    n, clusters = len(tree) + 1, [Dense(-1, 0.0)]

    def size(node: int) -> int:
        return 1 if node < n else int(tree[node - n, 3])

    def points(node: int) -> list[int]:
        found, stack = [], [node]
        while stack:
            node = stack.pop()
            if node < n:
                found.append(node)
            else:
                stack += [int(tree[node - n, 0]), int(tree[node - n, 1])]
        return found

    stack = [(2 * n - 2, 0)]
    while stack:
        node, c = stack.pop()
        children = [int(child) for child in tree[node - n, :2]]
        density = 1 / tree[node - n, 2]
        split = all(size(child) >= min_size for child in children)
        for child in children:
            if split:
                clusters.append(Dense(c, density))
                stack.append((child, len(clusters) - 1))
            elif size(child) >= min_size:
                stack.append((child, c))
                continue  # these points stay in cluster c
            else:
                clusters[c].points += points(child)
            clusters[c].stability += size(child) * (density - clusters[c].birth)
    return clusters


def hdbscan(x: Array, min_size: int) -> Array:
    """Keep a cluster if it is at least as stable as the best choice among the clusters that
    it splits into; never the whole data. Labels, with -1 for noise."""
    edges = spanning_tree(mutual_reachability(x, min_size))
    clusters = condense(dendrogram(edges, len(x)), min_size)
    best = [c.stability for c in clusters]
    below = [0.0] * len(clusters)
    keep = [False] * len(clusters)
    for c in range(len(clusters) - 1, 0, -1):  # children come after their parents
        keep[c] = below[c] <= best[c]
        best[c] = max(below[c], best[c])
        below[clusters[c].parent] += best[c]
    labels, chosen = np.full(len(x), -1), [-1] * len(clusters)
    for c in range(1, len(clusters)):
        above = chosen[clusters[c].parent]
        chosen[c] = above if above >= 0 else c if keep[c] else -1
        labels[clusters[c].points] = chosen[c]
    numbers = {c: i for i, c in enumerate(sorted({*chosen} - {-1}))} | {-1: -1}
    return np.array([numbers[c] for c in labels.tolist()])


if __name__ == "__main__":
    places, birds = quakes()[1], penguins()[1]
    moons, _ = make_moons(400, noise=0.08, random_state=0)

    print("1. DBSCAN on the earthquakes, at least 5 within eps kilometres")
    print(
        "   eps   clusters   core   border   noise   sizes              same as scikit-learn"
    )
    for eps in (100, 150, 200, 300, 400):
        labels, core = dbscan(places, eps, 5)
        same = np.array_equal(
            labels, DBSCAN(eps=eps, min_samples=5).fit_predict(places)
        )
        sizes = np.sort(np.bincount(labels[labels >= 0]))[::-1]
        shown = ", ".join(map(str, sizes[:4])) + (", ..." if len(sizes) > 4 else "")
        print(
            f"   {eps:3d}   {len(sizes):8d}   {core.sum():4d}"
            f"   {np.sum(~core & (labels >= 0)):6d}   {np.sum(labels < 0):5d}   {shown:18s} {same}"
        )

    print(
        "\n2. HDBSCAN: clusters and noise points; adjusted Rand index of scikit-learn's answer"
    )
    print(
        "   with ours, and with its own after shuffling the rows (the lowest of 20 shuffles)"
    )
    print("   data          smallest cluster   clusters   noise   with ours   shuffled")
    rng = np.random.default_rng(0)
    for name, x in (
        ("earthquakes", places),
        ("penguins", standardize(birds)),
        ("moons", moons),
    ):
        for min_size in (5, 20, 50):
            labels = hdbscan(x, min_size)
            model = HDBSCAN(min_cluster_size=min_size, copy=True)
            theirs = model.fit_predict(x)
            shuffled = []
            for _ in range(20):
                order = rng.permutation(len(x))
                again = model.fit_predict(x[order])
                shuffled.append(adjusted_rand_score(theirs[order], again))
            print(
                f"   {name:11s}   {min_size:16d}   {labels.max() + 1:8d}   {np.sum(labels < 0):5d}"
                f"   {adjusted_rand_score(theirs, labels):9.3f}   {min(shuffled):8.3f}"
            )

    print(
        "\n3. One tree holds DBSCAN's answer for every eps: core points of the earthquakes"
    )
    tree = dendrogram(spanning_tree(mutual_reachability(places, 5)), len(places))
    for eps in (100, 150, 200, 300, 400):
        labels, core = dbscan(places, eps, 5)
        cut = fcluster(tree, eps, criterion="distance")
        print(
            f"   cut at {eps}: adjusted Rand index {adjusted_rand_score(labels[core], cut[core]):.3f}"
        )
