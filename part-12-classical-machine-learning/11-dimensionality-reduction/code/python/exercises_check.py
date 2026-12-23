"""The numbers in the answer sketches of the exercises."""

import warnings

import numpy as np
from scipy.spatial import procrustes
from scipy.stats import kurtosis
from sklearn.datasets import load_sample_images
from sklearn.decomposition import PCA, FastICA
from sklearn.manifold import TSNE
from sklearn.neighbors import KNeighborsClassifier, NearestNeighbors
from sklearn.random_projection import GaussianRandomProjection

from data import Array, clothes, digits
from maps import recall
from pca import fit, squared_distances
from spiked import experiment
from tsne import affinities, gradient, start
from umap_scratch import neighbour_graph


def filled(x: Array, missing: Array, k: int, rounds: int) -> Array:
    """Missing entries: start with the mean of the column, then PCA and its reconstruction."""
    x = np.where(missing, np.nan, x)
    x = np.where(missing, np.nanmean(x, axis=0), x)
    for _ in range(rounds):
        model = fit(x, k)
        x = np.where(missing, model.inverse(model.transform(x)), x)
    return x


def patches(size: int, count: int, rng: np.random.Generator) -> Array:
    """Small squares cut out of two photographs, each without its mean brightness."""
    rows = []
    for photo in load_sample_images().images:
        grey = photo.mean(axis=2) / 255
        for i, j in rng.integers(np.array(grey.shape) - size, size=(count, 2)):
            rows.append(grey[i : i + size, j : j + size].ravel())
    x = np.array(rows)
    return x - x.mean(axis=1, keepdims=True)


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    rng = np.random.default_rng(0)
    x, y = digits()

    copies = np.linalg.eigvalsh(
        np.block([[np.ones((10, 10)), np.zeros((10, 1))], [np.zeros((1, 10)), 1]])
    )
    print(f"3.  variances {copies[::-1][:3].round(6) + 0.0}, first share {10 / 11:.1%}")

    points = np.array([[2, 0], [0, 1], [-2, 0], [0, -1]], dtype=float)
    print(f"4.  variances {(points**2).mean(axis=0)}, kept by one {2 / 2.5:.0%}")

    shares = np.array([0.5, 0.25, 0.25])
    print(f"5.  perplexity {np.exp(-(shares * np.log(shares)).sum()):.3f}")
    print(
        f"6.  neighbours kept {5 / 6:.3f}, trustworthiness {1 - 2 * 3 / (6 * (12 - 3 - 1)):.3f}"
    )

    missing = rng.random(x.shape) < 0.2
    means = filled(x, missing, 1, 0)
    text = [f"by the mean {np.sqrt(((means - x)[missing] ** 2).mean()):.2f}"]
    for k in (5, 10, 20, 40):
        guess = filled(x, missing, k, 50)
        text.append(f"{k} components {np.sqrt(((guess - x)[missing] ** 2).mean()):.2f}")
    print("7.  error for missing pixels:", ", ".join(text))

    g = gradient(rng.normal(size=(1797, 2)), affinities(squared_distances(x, x), 30))
    print(
        f"8.  sum of the gradient {np.abs(g.sum(axis=0)).max():.0e}, largest part {np.abs(g).max():.0e}"
    )

    old = rng.permutation(len(x)) < 1437
    z = TSNE(random_state=0).fit_transform(x[old])
    near = (
        NearestNeighbors(n_neighbors=5)
        .fit(x[old])
        .kneighbors(x[~old], return_distance=False)
    )
    vote = KNeighborsClassifier(5).fit(z, y[old]).score(z[near].mean(axis=1), y[~old])
    full = KNeighborsClassifier(5).fit(x[old], y[old]).score(x[~old], y[~old])
    print(f"9.  new digits named on the map {vote:.3f}, in 64 dimensions {full:.3f}")

    print(
        f"10. smallest visible variance {np.sqrt(5000 / 200):.1f} and {np.sqrt(5000 / 2000):.2f};",
        end=" ",
    )
    seen = [
        f"{s}: {experiment(200, 5000, s, rng, 10)[1]:.2f}" for s in (2.5, 5, 10, 20)
    ]
    print("squared cosines", ", ".join(seen))

    s = rng.laplace(size=(400_000, 16)) / np.sqrt(2)
    text = [f"{m}: {kurtosis(s[:, :m].sum(axis=1)):.2f}" for m in (1, 2, 4, 16)]
    print("11. excess kurtosis of a sum of Laplace variables", ", ".join(text))

    print(
        f"13. {1e8 * 768 * 4 / 1e9:.0f} GB, {1e8 * 128 * 4 / 1e9:.0f} GB, {1e8 * 768 * 128 * 2:.1e} operations"
    )

    one, two = (TSNE(init="random", random_state=k).fit_transform(x) for k in (0, 1))
    again = TSNE(init=one / one[:, 0].std() * 1e-4, random_state=2).fit_transform(x)
    print(
        f"14. two random starts {procrustes(one, two)[2]:.3f}, started from the old map {procrustes(one, again)[2]:.3f}"
    )

    first = neighbour_graph(x, 15)
    text = []
    for c in (1e3, 1e4, 1e5):
        moved = np.hstack([x, np.sqrt(c / 2) * np.eye(len(x))])
        text.append(f"{c:g}: {abs(neighbour_graph(moved, 15) - first).max():.3f}")
    print("16. largest change of a weight of UMAP for a constant of", ", ".join(text))

    pictures = clothes("t10k")[0][:5000]
    text = []
    for name, a in (
        ("PCA", PCA(64, random_state=0).fit_transform(pictures)),
        (
            "random projection",
            GaussianRandomProjection(64, random_state=0).fit_transform(pictures),
        ),
        ("random pixels", pictures[:, rng.choice(784, 64, replace=False)]),
    ):
        text.append(f"{name} {recall(pictures, a):.3f}")
    print("17. neighbours kept with 64 numbers:", ", ".join(text))

    small = patches(12, 25_000, rng)
    white = PCA(64, whiten=True, random_state=0).fit_transform(small)
    ica = FastICA(64, whiten="unit-variance", random_state=0, max_iter=500, tol=1e-3)
    print(
        f"18. mean excess kurtosis: principal components {kurtosis(white).mean():.1f},"
        f" independent components {kurtosis(ica.fit_transform(small)).mean():.1f}"
    )
    assert start(x).shape == (1797, 2)
