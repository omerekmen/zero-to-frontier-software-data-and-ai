"""Where groups land on a map is decided by the start. Ten separate groups stand in a row;
the rank correlation between the distances of their centres and those on the map."""

import warnings
from collections.abc import Callable

import numpy as np
from scipy.spatial.distance import pdist
from scipy.stats import spearmanr
from sklearn.base import TransformerMixin
from sklearn.manifold import TSNE
from umap import UMAP

from data import Array

GROUP = np.repeat(np.arange(10), 100)


def new(start: str, seed: int) -> UMAP:
    return UMAP(init=start, random_state=seed, n_jobs=1, compatibility_layout=False)


def old(start: str, seed: int) -> UMAP:
    return UMAP(init=start, random_state=seed, n_jobs=1, compatibility_layout=True)


METHODS: dict[str, Callable[[int], TransformerMixin]] = {
    "t-SNE, random": lambda s: TSNE(init="random", random_state=s),
    "t-SNE, PCA (default)": lambda s: TSNE(random_state=s),
    "UMAP, random": lambda s: new("random", s),
    "UMAP, recursive (default)": lambda s: new("recursive", s),
    "UMAP, PCA": lambda s: new("pca", s),
    "UMAP 0.5, random": lambda s: old("random", s),
    "UMAP 0.5, spectral (default)": lambda s: old("spectral", s),
    "UMAP 0.5, PCA": lambda s: old("pca", s),
}


def centres(z: Array) -> Array:
    return np.array([z[GROUP == g].mean(axis=0) for g in range(10)])


def row_of_groups(seed: int) -> Array:
    """1,000 points in 50 dimensions, group g around the place 10 g on the first axis."""
    x = np.random.default_rng(seed).normal(size=(1000, 50))
    x[:, 0] += 10 * GROUP
    return x


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    print("Ten groups in a row, 10 data sets: is their order in the plane right?")
    print("   method and start               median   lowest   highest")
    for name, make in METHODS.items():
        r = []
        for seed in range(10):
            x = row_of_groups(seed)
            z = make(seed).fit_transform(x)
            r.append(spearmanr(pdist(centres(x)), pdist(centres(z))).statistic)
        print(f"   {name:30s} {np.median(r):6.2f}   {min(r):6.2f}   {max(r):7.2f}")
