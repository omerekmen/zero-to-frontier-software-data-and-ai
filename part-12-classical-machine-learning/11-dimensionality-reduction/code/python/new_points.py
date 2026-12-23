"""Maps of 60,000 pictures of clothes, and 10,000 new pictures placed on them: what the maps
keep, and how well a new picture lands among its own kind."""

import warnings
from collections.abc import Callable

import numpy as np
from openTSNE import TSNE
from sklearn.decomposition import PCA
from sklearn.neighbors import KNeighborsClassifier, NearestNeighbors
from umap import UMAP

from data import Array, clothes

type Fitted = tuple[Array, Callable[[Array], Array]]


def sklearn_like(model: UMAP | PCA, x: Array) -> Fitted:
    return model.fit_transform(x), model.transform


def tsne(x: Array) -> Fitted:
    model = TSNE(n_jobs=2, random_state=0).fit(x)
    return np.asarray(model), lambda new: np.asarray(model.transform(new))


def near(x: Array, some: Array) -> Array:
    """The ten nearest other points of some of the points."""
    model = NearestNeighbors(n_neighbors=11, algorithm="brute", n_jobs=2).fit(x)
    return model.kneighbors(x[some], return_distance=False)[:, 1:]


METHODS: dict[str, Callable[[Array], Fitted]] = {
    "50 components": lambda x: (x, lambda new: new),
    "PCA, 2 of them": lambda x: sklearn_like(PCA(2), x),
    "t-SNE, openTSNE": tsne,
    "UMAP, pipeline of 0.5": lambda x: sklearn_like(
        UMAP(random_state=0, n_jobs=1, compatibility_layout=True), x
    ),
    "UMAP, pipeline of 0.6": lambda x: sklearn_like(
        UMAP(random_state=0, n_jobs=2, compatibility_layout=False), x
    ),
}

if __name__ == "__main__":
    warnings.simplefilter("ignore")
    x, y = clothes("train")
    new, truth = clothes("t10k")
    pca = PCA(50, random_state=0).fit(x)
    x, new = pca.transform(x), pca.transform(new)
    some = np.random.default_rng(0).choice(len(x), 3_000, replace=False)
    reference = near(x, some)
    print(
        "                          neighbours kept   new pictures: 10 nearest name the kind"
    )
    for name, method in METHODS.items():
        z, place = method(x)
        kept = [len(set(a) & set(b)) for a, b in zip(reference, near(z, some))]
        vote = KNeighborsClassifier(10, algorithm="brute", n_jobs=2).fit(z, y)
        share = vote.score(place(new), truth)
        print(f"   {name:22s} {np.mean(kept) / 10:15.3f}   {share:15.3f}", flush=True)
