"""The worked example: two coins heard by two microphones, un-mixed by hand with PCA and ICA;
then one step of t-SNE and the weights of UMAP for three points on a line."""

import numpy as np
from scipy.stats import kurtosis

from data import Array
from ica import fast_ica
from pca import fit
from tsne import affinities, divergence, gradient, kernel

COINS = np.array([[1, 1], [1, -1], [-1, 1], [-1, -1]], dtype=float)
MIXING = np.array([[2, 1], [1, 2]], dtype=float)
PAIRS = [(0, 1), (1, 2), (0, 2)]


def row(values: Array) -> str:
    return "  ".join(f"{v:7.3f}" for v in np.round(values, 9) + 0.0)


if __name__ == "__main__":
    x = COINS @ MIXING.T
    print("1. PCA of the four points", x.astype(int).tolist())
    model = fit(x, 2)
    signs = np.sign(model.components[:, :1])
    variances = model.variances * 3 / 4  # divided by n = 4, not n - 1
    z = model.transform(x) * signs.T
    print(f"   covariance {(x.T @ x / 4).tolist()}")
    print(f"   variances {row(variances)}, kept by one {variances[0] / 10:.0%}")
    print(f"   first scores   {row(z[:, 0])}")
    print(f"   second scores  {row(z[:, 1])}")

    print("\n2. Whitening: each score divided by its standard deviation")
    white = z / np.sqrt(variances)
    print(f"   first          {row(white[:, 0])}")
    print(f"   second         {row(white[:, 1])}")

    print("\n3. ICA: excess kurtosis of the first coordinate after a turn")
    for angle in (0, 15, 30, 45):
        c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        print(f"   {angle:2d} degrees {kurtosis(white @ [c, s]):7.3f}")
    found = fast_ica(x, np.array([[1.0, 0.3], [0.2, 1.0]]))
    order = np.abs(np.corrcoef(found.sources(x).T, COINS.T)[:2, 2:]).argmax(axis=0)
    s = found.sources(x)[:, order]
    s = s * np.sign((s * COINS).sum(axis=0))
    print(f"   FastICA, first coin  {row(s[:, 0])}")
    print(f"   FastICA, second coin {row(s[:, 1])}")
    print(
        f"   the inverse of the mixing times 3: {(3 * np.linalg.inv(MIXING)).tolist()}"
    )

    print("\n4. One step of t-SNE for the points 0, 1 and 4")
    points = np.array([[0.0], [1.0], [4.0]])
    perplexity = np.exp(-0.8 * np.log(0.8) - 0.2 * np.log(0.2))
    print(f"   shares of 0.8 and 0.2 are the perplexity {perplexity:.3f}")
    p = affinities((points - points.T) ** 2, perplexity)
    y = np.array([[0.0], [1.0], [2.0]])
    for step in range(2):
        q = kernel(y) / kernel(y).sum()
        print(f"   map {row(y[:, 0])}   KL {divergence(y, p):.4f}")
        if step == 0:
            print(f"      p of AB, BC, AC {row(np.array([p[i, j] for i, j in PAIRS]))}")
            print(f"      q of AB, BC, AC {row(np.array([q[i, j] for i, j in PAIRS]))}")
            print(f"      gradient        {row(gradient(y, p)[:, 0])}")
            y = y - gradient(y, p)

    print("\n5. UMAP's weights for the same points, 3 neighbours with the point itself")
    share = np.log2(3) - 1
    print(f"   nearest 1, the other {share:.3f}")
    print(f"   both ends agree: AB 1, BC 1, AC {2 * share - share**2:.3f}")
