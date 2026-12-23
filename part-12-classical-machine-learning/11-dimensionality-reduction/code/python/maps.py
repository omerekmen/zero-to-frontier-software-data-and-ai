"""The digits on flat maps, and four ways to measure what a map keeps. Writes digits_maps.csv
for the chart at the start of the chapter."""

import logging
from collections.abc import Callable

import numpy as np
import pandas as pd
from pacmap import PaCMAP
from scipy.spatial.distance import pdist
from scipy.stats import rankdata, spearmanr
from sklearn.base import TransformerMixin
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE, Isomap, trustworthiness
from sklearn.metrics import silhouette_score
from umap import UMAP

from data import Array, digits
from pca import squared_distances

METHODS: dict[str, Callable[[], TransformerMixin]] = {
    "PCA": lambda: PCA(2, random_state=0),
    "Isomap": lambda: Isomap(n_neighbors=10),
    "t-SNE": lambda: TSNE(random_state=0),
    "UMAP": lambda: UMAP(random_state=0, n_jobs=1, compatibility_layout=False),
    "UMAP, as in 0.5": lambda: UMAP(
        random_state=0, n_jobs=1, compatibility_layout=True
    ),
    "PaCMAP": lambda: PaCMAP(random_state=0),
}


def ranks(x: Array) -> Array:
    """ranks[i, j] = r when j is the r-th nearest point of i, which itself has rank 0."""
    d2 = squared_distances(x, x)
    np.fill_diagonal(d2, -1)
    return rankdata(d2, method="ordinal", axis=1) - 1


def recall(x: Array, z: Array, k: int = 10) -> float:
    """The share of the k nearest neighbours that are still among the k nearest on the map."""
    near, close = ranks(x), ranks(z)
    return float(
        ((near > 0) & (near <= k) & (close > 0) & (close <= k)).sum() / len(x) / k
    )


def trust(x: Array, z: Array, k: int = 10) -> float:
    """1 minus a penalty for neighbours on the map that are far apart in the data."""
    n, near, close = len(x), ranks(x), ranks(z)
    excess = np.where((close > 0) & (close <= k), np.maximum(near - k, 0), 0).sum()
    return float(1 - 2 * excess / (n * k * (2 * n - 3 * k - 1)))


def distances_kept(x: Array, z: Array) -> float:
    """Spearman's rank correlation between all distances in the data and on the map."""
    return float(spearmanr(pdist(x), pdist(z)).statistic)


if __name__ == "__main__":
    logging.disable(logging.WARNING)
    x, y = digits()
    x = x.astype(np.float32)
    table = pd.DataFrame({"digit": y})
    print("The digits in the plane, 1,797 points: neighbours kept, trustworthiness,")
    print("rank correlation of the distances, silhouette of the ten digits")
    print(f"   64 features      1.000  1.000  1.000  {silhouette_score(x, y):.3f}")
    for name, make in METHODS.items():
        z = make().fit_transform(x)
        good = trust(x, z)
        assert np.isclose(good, trustworthiness(x, z, n_neighbors=10), atol=1e-3)
        print(
            f"   {name:15s}  {recall(x, z):.3f}  {good:.3f}  {distances_kept(x, z):.3f}"
            f"  {silhouette_score(z, y):.3f}"
        )
        if name in ("PCA", "t-SNE", "UMAP"):
            low, high = z.min(axis=0), z.max(axis=0)
            table[[f"{name} x", f"{name} y"]] = ((z - low) / (high - low).max()).round(
                4
            )
    chosen = np.sort(np.random.default_rng(0).permutation(len(x))[:900])
    table.iloc[chosen].to_csv("digits_maps.csv", index=False)
