"""The same points, four answers: three toy data sets, each clustered in four ways. Writes
shapes.csv and shapes_scores.csv for the chart at the start of the chapter."""

import numpy as np
import pandas as pd
from sklearn.cluster import HDBSCAN, AgglomerativeClustering, KMeans
from sklearn.datasets import make_blobs, make_moons
from sklearn.metrics import adjusted_rand_score
from sklearn.mixture import GaussianMixture

from data import Array, standardize


def toy_data(n: int, seed: int) -> dict[str, tuple[Array, Array]]:
    """Points and the group that each was drawn from. All data are standardized."""
    large = make_blobs(
        [n * 3 // 4, n // 8, n // 8],
        centers=np.array([[0, 0], [6.5, 3.5], [6.5, -3.5]]),
        cluster_std=[2.0, 0.6, 0.6],
        random_state=seed,
    )
    round_, group = make_blobs(
        n,
        centers=np.array([[-3.2, 0], [0, 0], [3.2, 0]]),
        cluster_std=0.55,
        random_state=seed,
    )
    stretched = round_ @ np.array([[0.6, 0.6], [0.0, 3.2]])
    moons, half = make_moons(n, noise=0.06, random_state=seed)
    return {
        "One large, two small": (standardize(large[0]), large[1]),
        "Stretched": (standardize(stretched), group),
        "Two moons": (standardize(moons), half),
    }


def answers(x: Array, k: int) -> dict[str, Array]:
    """The four methods; the first three are told the number of groups."""
    return {
        "k-means": KMeans(k, n_init=20, random_state=0).fit_predict(x),
        "Gaussian mixture": GaussianMixture(k, n_init=20, random_state=0).fit_predict(
            x
        ),
        "Average linkage": AgglomerativeClustering(k, linkage="average").fit_predict(x),
        "HDBSCAN": HDBSCAN(min_cluster_size=8, copy=True).fit_predict(x),
    }


def aligned(labels: Array, group: Array) -> Array:
    """Renumber clusters by the group that most of their points were drawn from, larger
    clusters first, so that the colours of the chart mean the same in every panel."""
    out, used = np.full(len(labels), -1), set[int]()
    for c in sorted({*labels.tolist()} - {-1}, key=lambda c: -int(np.sum(labels == c))):
        wanted = np.argsort(-np.bincount(group[labels == c], minlength=12), stable=True)
        number = next(int(g) for g in wanted if int(g) not in used)
        used.add(number)
        out[labels == c] = number
    return out


if __name__ == "__main__":
    rows, table = [], []
    print(
        "Adjusted Rand index with the groups that the points were drawn from; 120 points"
    )
    print(
        f"{'':24s}{'k-means':>10s}{'mixture':>10s}{'average':>10s}{'HDBSCAN':>10s}   clusters, noise"
    )
    for i, (shape, (x, group)) in enumerate(toy_data(120, seed=3).items()):
        found = answers(x, int(group.max()) + 1)
        scores = [adjusted_rand_score(group, labels) for labels in found.values()]
        for j, (method, labels) in enumerate(found.items()):
            table.append((shape, method, i, j, round(scores[j], 2)))
            for (a, b), c in zip(x, aligned(labels, group), strict=True):
                rows.append((shape, method, i, j, round(a, 3), round(b, 3), int(c)))
        last = found["HDBSCAN"]
        print(f"{shape:24s}" + "".join(f"{s:10.2f}" for s in scores), end="")
        print(f"   {last.max() + 1}, {np.sum(last < 0)}")
    names = ["shape", "method", "row", "column", "x", "y", "cluster"]
    pd.DataFrame(rows, columns=names).to_csv("shapes.csv", index=False)
    names = ["shape", "method", "row", "column", "agreement"]
    pd.DataFrame(table, columns=names).to_csv("shapes_scores.csv", index=False)

    print("\nThe same with 2,000 points: mean over 20 draws")
    total = {shape: np.zeros(4) for shape in toy_data(8, 0)}
    for seed in range(20):
        for shape, (x, group) in toy_data(2000, seed).items():
            k = int(group.max()) + 1
            total[shape] += [
                adjusted_rand_score(group, c) for c in answers(x, k).values()
            ]
    for shape, sums in total.items():
        print(f"{shape:24s}" + "".join(f"{s:10.2f}" for s in sums / 20))
