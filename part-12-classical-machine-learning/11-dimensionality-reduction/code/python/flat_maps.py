"""What no flat map can keep: equal distances between many points, and points that are the
nearest neighbour of many others."""

import numpy as np
from scipy.spatial.distance import pdist
from sklearn.decomposition import PCA
from sklearn.manifold import MDS
from sklearn.neighbors import NearestNeighbors

from data import Array, clothes, digits


def spread(z: Array) -> float:
    """The largest distance of a map divided by the smallest."""
    d = pdist(z)
    return float(d.max() / d.min())


def honeycomb(n: int) -> Array:
    """n points of a triangular grid, those nearest to its centre: a very even flat map."""
    a, b = np.meshgrid(np.arange(-60, 61), np.arange(-60, 61))
    grid = np.column_stack([(a + b / 2).ravel(), (b * np.sqrt(3) / 2).ravel()])
    return grid[np.argsort((grid**2).sum(axis=1), kind="stable")[:n]]


def popularity(x: Array) -> Array:
    """For every point, the number of others whose nearest neighbour it is."""
    nearest = NearestNeighbors(n_neighbors=2, n_jobs=2).fit(x).kneighbors()[1][:, 0]
    return np.bincount(nearest, minlength=len(x))


if __name__ == "__main__":
    print("1. n points at equal distances: largest / smallest distance on a flat map")
    print("      n   no map below   triangular grid   MDS")
    for n in (10, 100, 1000):
        mds = MDS(2, metric="precomputed", n_init=1, init="random", random_state=0)
        print(
            f"   {n:4d}   {np.sqrt(n) - 1:12.1f}   {spread(honeycomb(n)):15.1f}"
            f"   {spread(mds.fit_transform(1 - np.eye(n))):.1f}"
        )

    print("\n2. Points that are the nearest neighbour of many others")
    print("                                largest number   lost on every flat map")
    rng = np.random.default_rng(0)
    pictures = clothes("t10k")[0]
    data = {
        "1,797 digits": digits()[0],
        "10,000 pictures of clothes": pictures,
        "5,000 points, 2 features": rng.normal(size=(5000, 2)),
        "5,000 points, 50 features": rng.normal(size=(5000, 50)),
        "5,000 points, 500 features": rng.normal(size=(5000, 500)),
    }
    for name, x in data.items():
        count = popularity(x)
        lost = np.maximum(count - 6, 0).sum() / len(x)
        print(f"   {name:28s} {count.max():14d}   {lost:22.1%}")
    flat = PCA(2, random_state=0).fit_transform(data["5,000 points, 500 features"])
    print(f"   the last ones on a map by PCA {popularity(flat).max():10d}")
