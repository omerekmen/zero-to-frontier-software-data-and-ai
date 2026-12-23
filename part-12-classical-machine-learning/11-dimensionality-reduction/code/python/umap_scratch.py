"""UMAP from scratch (McInnes, Healy and Melville, 2018): the weighted neighbour graph, a
spectral start, and a layout by sampling edges; checked against umap-learn 0.6."""

import numba
import numpy as np
from scipy.optimize import curve_fit
from scipy.sparse import csr_array
from sklearn.manifold import trustworthiness
from umap import UMAP
from umap.umap_ import fuzzy_simplicial_set

from data import Array, digits
from pca import squared_distances


def neighbour_graph(x: Array, k: int) -> csr_array:
    """Every point is tied to its k nearest points, itself included. The nearest other point
    gets the weight 1, and a bandwidth is chosen so that the weights add up to log2(k)."""
    n = len(x)
    d = np.sqrt(squared_distances(x, x))
    np.fill_diagonal(d, 0)
    order = np.argsort(d, axis=1, kind="stable")[:, 1:k]
    d = np.take_along_axis(d, order, axis=1)
    beyond = d - d[:, :1]
    low, high, sigma = np.zeros((n, 1)), np.full((n, 1), np.inf), np.ones((n, 1))
    for _ in range(64):
        weight = np.exp(-beyond / sigma)
        much = weight.sum(axis=1, keepdims=True) > np.log2(k)
        low, high = np.where(much, low, sigma), np.where(much, sigma, high)
        sigma = np.where(np.isinf(high), 2 * sigma, (low + high) / 2)
    a = csr_array((weight.ravel(), (np.arange(n).repeat(k - 1), order.ravel())), (n, n))
    return a + a.T - a * a.T  # the chance that at least one of the two holds the other


def curve(min_dist: float) -> tuple[float, float]:
    """a and b for the weight 1 / (1 + a d^(2b)) of two points of the map: close to 1 up to
    min_dist, and falling like exp(min_dist - d) beyond."""
    d = np.linspace(0, 3, 300)
    target = np.exp(-np.maximum(d - min_dist, 0))
    (a, b), _ = curve_fit(lambda d, a, b: 1 / (1 + a * d ** (2 * b)), d, target)
    return float(a), float(b)


def spectral(graph: csr_array) -> Array:
    """The second and third eigenvector of the graph's normalized Laplacian, on 0 to 10."""
    root = 1 / np.sqrt(graph.sum(axis=0))
    _, vectors = np.linalg.eigh(np.eye(len(root)) - root[:, None] * graph * root)
    z = vectors[:, 1:3]
    return 10 * (z - z.min(axis=0)) / (z.max(axis=0) - z.min(axis=0))


@numba.njit
def layout(
    y: Array, edges: Array, weights: Array, a: float, b: float, epochs: int, seed: int
) -> Array:
    """In every epoch, each edge is used with a probability equal to its weight: it pulls its
    ends together, and pushes the first end away from five points drawn at random."""
    np.random.seed(seed)
    for epoch in range(epochs):
        rate = 1 - epoch / epochs
        for (i, j), weight in zip(edges, weights):
            if np.random.random() > weight:
                continue
            d = y[i] - y[j]
            d2 = (d**2).sum() + 1e-12
            pull = 2 * a * b * d2 ** (b - 1) / (1 + a * d2**b)
            step = rate * np.clip(pull * d, -4, 4)
            y[i] -= step
            y[j] += step
            for _ in range(5):
                d = y[i] - y[np.random.randint(len(y))]
                d2 = (d**2).sum()
                push = 2 * b / ((0.001 + d2) * (1 + a * d2**b))
                y[i] += rate * np.clip(push * d, -4, 4)
    return y


def umap(x: Array, k: int = 15, min_dist: float = 0.1, seed: int = 0) -> Array:
    graph = neighbour_graph(x, k).tocoo()
    edges = np.column_stack([graph.row, graph.col])
    a, b = curve(min_dist)
    return layout(spectral(graph.tocsr()), edges, graph.data, a, b, 500, seed)


if __name__ == "__main__":
    x, labels = digits()
    distances = np.sqrt(squared_distances(x, x))
    np.fill_diagonal(distances, 0)
    ours = neighbour_graph(x, 15)
    theirs = fuzzy_simplicial_set(distances, 15, None, "precomputed")[0]
    print("1. The graph of the digits, 15 neighbours, against umap-learn")
    print(f"   {ours.nnz:,} and {theirs.nnz:,} weights")
    print(f"   largest gap {abs(ours - theirs).max():.1e}")
    a, b = curve(0.1)
    print(f"   the curve for min_dist 0.1: a = {a:.3f}, b = {b:.3f}")

    print("\n2. The map: trustworthiness")
    old = UMAP(random_state=0, n_jobs=1, compatibility_layout=True)
    new = UMAP(random_state=0, n_jobs=1, compatibility_layout=False)
    for name, f in (
        ("this code", umap),
        ("umap-learn, pipeline of 0.5", old.fit_transform),
        ("umap-learn, pipeline of 0.6", new.fit_transform),
    ):
        print(f"   {name:28s} {trustworthiness(x, f(x), n_neighbors=10):.4f}")
