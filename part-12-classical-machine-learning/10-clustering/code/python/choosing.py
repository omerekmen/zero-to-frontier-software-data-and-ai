"""How many groups of penguins are there? The effect of scaling, and five ways to choose the
number of clusters on the same four measurements, against species and sex."""

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.cluster import HDBSCAN, KMeans
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    silhouette_samples,
    silhouette_score,
)
from sklearn.mixture import GaussianMixture

from data import MEASUREMENTS, Array, penguins, standardize
from hierarchy import LINKAGES


def kmeans(x: Array, k: int, starts: int = 10) -> KMeans:
    return KMeans(k, n_init=starts, random_state=0).fit(x)


def gap(
    x: Array, largest: int, references: int, rng: np.random.Generator
) -> tuple[Array, Array]:
    """Tibshirani, Walther and Hastie (2001): how much lower log W(k) is on the data than on
    uniform noise in a box along the principal axes; and its standard error."""
    centred = x - x.mean(axis=0)
    axes = np.linalg.svd(centred, full_matrices=False)[2]
    low, high = (centred @ axes.T).min(axis=0), (centred @ axes.T).max(axis=0)
    ks = range(1, largest + 1)
    own = np.array([np.log(kmeans(x, k).inertia_) for k in ks])
    noise = np.empty((references, largest))
    for b in range(references):
        reference = rng.uniform(low, high, x.shape)
        noise[b] = [np.log(kmeans(reference, k, 3).inertia_) for k in ks]
    error = noise.std(axis=0) * np.sqrt(1 + 1 / references)
    return noise.mean(axis=0) - own, error


def stability(x: Array, k: int, pairs: int, rng: np.random.Generator) -> float:
    """Cluster two bootstrap samples, let each result label all the points, compare: the
    mean adjusted Rand index over many pairs of samples."""
    scores = []
    for _ in range(pairs):
        a, b = (
            kmeans(x[rng.integers(len(x), size=len(x))], k, 3).predict(x)
            for _ in range(2)
        )
        scores.append(adjusted_rand_score(a, b))
    return float(np.mean(scores))


if __name__ == "__main__":
    table, raw = penguins()
    x = standardize(raw)
    species = table["species"]
    both = species + " " + table["sex"]

    print("1. Units matter: k-means with k = 3 on the penguins")
    print(
        "   variances:",
        ", ".join(
            f"{n} {v:.0f}" for n, v in zip(MEASUREMENTS, raw.var(axis=0), strict=True)
        ),
    )
    for name, data in (("raw units", raw), ("standardized", x)):
        labels = kmeans(data, 3).labels_
        print(
            f"   {name:13s} adjusted Rand index with the species {adjusted_rand_score(species, labels):.3f}"
        )
    mass = kmeans(raw[:, 3:], 3).labels_
    agree = adjusted_rand_score(mass, kmeans(raw, 3).labels_)
    print(
        f"   in raw units, the answer is that of the body mass alone: adjusted Rand index {agree:.3f}"
    )

    print("\n2. The standardized measurements: criteria for the number of clusters")
    rng = np.random.default_rng(0)
    gaps, errors = gap(x, 9, 100, rng)
    print(
        "                     Calinski-                           BIC, mixture    ARI with   ARI with"
    )
    print(
        "   k     cost  silhouette  Harabasz     gap  stability  full covariance   species  species and sex"
    )
    for k in range(1, 9):
        model = kmeans(x, k, 50)
        mixture = GaussianMixture(k, n_init=20, random_state=0).fit(x)
        line = f"   {k}  {model.inertia_:7.1f}"
        if k == 1:
            line += f"{'':22s}  {gaps[0]:6.3f}  {'':9s}  {mixture.bic(x):15.0f}"
        else:
            line += f"  {silhouette_score(x, model.labels_):10.3f}"
            line += f"  {calinski_harabasz_score(x, model.labels_):8.0f}  {gaps[k - 1]:6.3f}"
            line += f"  {stability(x, k, 50, rng):9.3f}  {mixture.bic(x):15.0f}"
            line += f"  {adjusted_rand_score(species, model.labels_):8.3f}"
            line += f"  {adjusted_rand_score(both, model.labels_):15.3f}"
        print(line)
    enough = [k for k in range(1, 9) if gaps[k - 1] >= gaps[k] - errors[k]]
    print(
        f"   the gap statistic picks the first k with gap(k) >= gap(k + 1) - error(k + 1): {enough[0]}"
    )

    print("\n3. Other methods, told to find 3 clusters or none")
    for method in LINKAGES:
        labels = fcluster(linkage(x, method), 3, "maxclust")
        print(
            f"   {method:18s} adjusted Rand index with the species {adjusted_rand_score(species, labels):.3f}"
        )
    labels = GaussianMixture(3, n_init=20, random_state=0).fit_predict(x)
    print(
        f"   {'Gaussian mixture':18s} adjusted Rand index with the species {adjusted_rand_score(species, labels):.3f}"
    )
    labels = HDBSCAN(min_cluster_size=15, copy=True).fit_predict(x)
    print(f"   {'HDBSCAN':18s} {labels.max() + 1} clusters: ", end="")
    print(
        "; ".join(
            f"{species[labels == c].value_counts().to_dict()}"
            for c in range(labels.max() + 1)
        )
    )

    print("\n4. The silhouette of single birds, k-means with k = 3")
    model = kmeans(x, 3, 50)
    s = silhouette_samples(x, model.labels_)
    for c in range(3):
        inside = s[model.labels_ == c]
        name = species[model.labels_ == c].mode()[0]
        print(
            f"   mostly {name:10s} {len(inside):3d} birds, mean {inside.mean():.2f}, lowest {inside.min():5.2f}"
        )
    wrong = (
        species.to_numpy()
        != np.array([species[model.labels_ == c].mode()[0] for c in range(3)])[
            model.labels_
        ]
    )
    print(
        f"   {wrong.sum()} birds in a cluster of another species: mean silhouette {s[wrong].mean():.2f}; others {s[~wrong].mean():.2f}"
    )

    print("\n5. Species and sex in the clusters of k-means")
    for k in (5, 6):
        print(
            pd.crosstab(
                both, kmeans(x, k, 50).labels_, colnames=[f"k = {k}"]
            ).to_string()
        )
