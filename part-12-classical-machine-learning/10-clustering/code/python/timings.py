"""How long clustering takes, and how much memory: k-means on 200,000 points, five methods as
the data grow, neighbour search with more features, and DBSCAN with too large a radius."""

import time
from collections.abc import Callable

import numpy as np
from scipy.spatial import KDTree
from sklearn.cluster import (
    DBSCAN,
    HDBSCAN,
    AgglomerativeClustering,
    KMeans,
    MiniBatchKMeans,
    kmeans_plusplus,
)
from sklearn.mixture import GaussianMixture
from sklearn.neighbors import NearestNeighbors

from data import Array


def blobs(n: int, features: int = 16, groups: int = 64) -> Array:
    """Overlapping round groups, for k-means."""
    rng = np.random.default_rng(0)
    centres = rng.normal(size=(groups, features))
    return centres[rng.integers(groups, size=n)] + rng.normal(
        scale=0.7, size=(n, features)
    )


def plane(n: int) -> Array:
    """20 dense round groups in a square with a tenth of the points spread evenly, for the
    density methods. The density of the groups does not change with n: the square grows."""
    rng = np.random.default_rng(1)
    side = np.sqrt(n / 1000)
    centres = rng.uniform(0, 10, size=(20, 2))
    x = centres[rng.integers(20, size=n)] + rng.normal(scale=0.4, size=(n, 2))
    noise = rng.random(n) < 0.1
    x[noise] = rng.uniform(0, 10, size=(noise.sum(), 2))
    return x * side


def clock(work: Callable[..., object], *args: object, **options: object) -> float:
    start = time.perf_counter()
    work(*args, **options)
    return time.perf_counter() - start


def growth(name: str) -> object:
    match name:
        case "k-means":
            return KMeans(20, n_init=1, random_state=0)
        case "Gaussian mixture":
            return GaussianMixture(20, random_state=0)
        case "DBSCAN":
            return DBSCAN(eps=0.4, min_samples=10)
        case "HDBSCAN":
            return HDBSCAN(min_cluster_size=50, copy=True)
    return AgglomerativeClustering(20, linkage="ward")


if __name__ == "__main__":
    x = blobs(200_000)
    start, _ = kmeans_plusplus(x, 64, random_state=0)
    print(
        "k-means, 200,000 points, 16 features, k = 64, all from the same k-means++ start"
    )
    models = {
        "Lloyd": KMeans(64, init=start, n_init=1, algorithm="lloyd", tol=0),
        "Elkan": KMeans(64, init=start, n_init=1, algorithm="elkan", tol=0),
        "Lloyd, tol 1e-4": KMeans(64, init=start, n_init=1),
        "mini-batches": MiniBatchKMeans(64, init=start, n_init=1, random_state=0),
    }
    costs = {}
    for name, model in models.items():
        seconds = clock(model.fit, x)
        costs[name] = -model.score(x)
        print(
            f"time kmeans {name:16s} {seconds:8.2f} s"
            f"   rounds {model.n_iter_:4d}   cost {costs[name] / costs['Lloyd']:.4f}"
        )
    print(f"time start  k-means++        {clock(kmeans_plusplus, x, 64):8.2f} s")
    print(
        f"time assign 200,000 points   {clock(models['Lloyd'].predict, x):8.3f} s",
        flush=True,
    )

    print("\nGrowth with the number of points in the plane")
    largest = {
        "k-means": 1_000_000,
        "Gaussian mixture": 300_000,
        "DBSCAN": 1_000_000,
        "HDBSCAN": 100_000,
        "Ward": 20_000,
    }
    for n in (1000, 3000, 10_000, 20_000, 30_000, 100_000, 300_000, 1_000_000):
        x = plane(n)
        for name, limit in largest.items():
            if n <= limit:
                seconds = clock(growth(name).fit, x)  # type: ignore[attr-defined]
                print(f"time grow {name:16s} {n:9d} {seconds:9.3f} s", flush=True)

    print("\nThe 10 nearest of 100,000 points, for 1,000 of them")
    for features in (2, 4, 8, 16, 32):
        x = np.random.default_rng(0).normal(size=(100_000, features))
        for name in ("kd_tree", "brute"):
            index = NearestNeighbors(n_neighbors=10, algorithm=name).fit(x)
            seconds = clock(index.kneighbors, x[:1000])
            print(
                f"time near {name:8s} {features:3d} {seconds * 1000:9.1f} ms",
                flush=True,
            )

    x = plane(100_000)
    tree = KDTree(x)
    print("\nDBSCAN's neighbours for 100,000 points in the plane, 8 bytes each")
    for eps in (0.4, 1.6, 6.4, 25.6):
        pairs = int(tree.query_ball_point(x, eps, return_length=True, workers=-1).sum())
        print(
            f"memory eps {eps:4.2f}   {pairs / len(x):8.0f} per point   {pairs * 8 / 1e9:7.3f} GB"
        )
