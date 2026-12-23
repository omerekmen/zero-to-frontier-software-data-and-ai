"""What a map shows when the truth is known: distances between groups, sizes of groups, and
pure noise; and what clustering on a map finds. Writes reading_maps.csv for a chart."""

import warnings
from collections.abc import Callable

import numpy as np
import pandas as pd
from sklearn.cluster import HDBSCAN
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.metrics import adjusted_rand_score
from umap import UMAP

from data import Array, digits

METHODS: dict[str, Callable[[Array], Array]] = {
    "PCA": lambda x: PCA(2, random_state=0).fit_transform(x),
    "t-SNE": lambda x: TSNE(random_state=0).fit_transform(x),
    "UMAP": lambda x: UMAP(
        random_state=0, n_jobs=1, compatibility_layout=False
    ).fit_transform(x),
    "UMAP, as in 0.5": lambda x: UMAP(
        random_state=0, n_jobs=1, compatibility_layout=True
    ).fit_transform(x),
}
GROUP = np.repeat([0, 1, 2], 200)


def groups(places: Array, widths: Array, rng: np.random.Generator) -> Array:
    """Three round groups of 200 points in 50 dimensions, their centres on a line."""
    x = rng.normal(size=(600, 50)) * widths[GROUP, None]
    x[:, 0] += places[GROUP]
    return x


def shape(z: Array) -> tuple[float, float]:
    """How much farther the third group is from the second than the second from the first, and
    how much wider the third group is than the first."""
    centres = np.array([z[GROUP == g].mean(axis=0) for g in range(3)])
    width = [
        np.sqrt(((z[GROUP == g] - centres[g]) ** 2).sum(1).mean()) for g in range(3)
    ]
    step = np.linalg.norm(np.diff(centres, axis=0), axis=1)
    return step[1] / step[0], width[2] / width[0]


def found(z: Array, size: int) -> int:
    """The number of clusters of at least `size` points that HDBSCAN sees."""
    return int(HDBSCAN(min_cluster_size=size, copy=True).fit(z).labels_.max()) + 1


def span(values: list[float]) -> str:
    return f"{np.median(values):5.2f} ({min(values):.2f} to {max(values):.2f})"


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    rng = np.random.default_rng(0)
    far = [groups(np.array([0, 10, 60]), np.ones(3), rng) for _ in range(10)]
    wide = [groups(np.array([0, 60, 120]), np.array([1, 1, 5]), rng) for _ in range(10)]
    noise = [rng.normal(size=(1000, 50)) for _ in range(10)]

    print("1. Three groups at 0, 10 and 60: second distance / first distance, truth 5")
    for name, f in METHODS.items():
        print(f"   {name:16s} {span([shape(f(x))[0] for x in far])}")
    print("2. The third group is 5 times as wide: width of the third / first")
    for name, f in METHODS.items():
        print(f"   {name:16s} {span([shape(f(x))[1] for x in wide])}")

    print(
        "3. Pure noise, 1,000 points in 50 dimensions: clusters that HDBSCAN finds in ten"
    )
    print("   data sets, of at least 10 and of at least 50 points")
    for name, f in ({"50 features": lambda x: x} | METHODS).items():
        maps = [f(x) for x in noise]
        small, large = ([found(z, size) for z in maps] for size in (10, 50))
        print(f"   {name:16s} {small!s:41s} {large}")

    print(
        "4. The digits and a copy with every column shuffled: HDBSCAN, at least 50 points"
    )
    print(
        "                      clusters   noise   adjusted Rand index with the digits"
    )
    x, y = digits()
    shuffled = np.column_stack([rng.permutation(column) for column in x.T])
    ten = UMAP(
        n_components=10,
        min_dist=0,
        random_state=0,
        n_jobs=1,
        compatibility_layout=False,
    )
    for name, z in (
        ("64 pixels", x),
        ("10 of PCA", PCA(10, random_state=0).fit_transform(x)),
        ("10 of UMAP", ten.fit_transform(x)),
        ("shuffled, 64 pixels", shuffled),
        ("shuffled, 10 of UMAP", ten.fit_transform(shuffled)),
    ):
        label = HDBSCAN(min_cluster_size=50, copy=True).fit(z).labels_
        score = "" if name.startswith("s") else f"{adjusted_rand_score(y, label):.3f}"
        print(
            f"   {name:21s} {label.max() + 1:5d}   {(label < 0).mean():6.0%}   {score}"
        )

    rows = []
    for title, x, label in (("distances", far[0], GROUP), ("widths", wide[0], GROUP)):
        for name in ("PCA", "t-SNE", "UMAP"):
            z = METHODS[name](x)
            z = (z - z.min(axis=0)) / (z.max(axis=0) - z.min(axis=0)).max()
            for (a, b), g in zip(z[::3], label[::3]):
                rows.append((title, name, g, round(a, 3), round(b, 3)))
    columns = ["truth", "method", "group", "x", "y"]
    pd.DataFrame(rows, columns=columns).to_csv("reading_maps.csv", index=False)
