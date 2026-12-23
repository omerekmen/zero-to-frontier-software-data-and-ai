"""Independent component analysis from scratch: whitening, then the fixed point of FastICA
(Hyvärinen, 1999) with symmetric orthogonalization, checked against scikit-learn."""

from dataclasses import dataclass

import numpy as np
from scipy.stats import kurtosis
from sklearn.decomposition import FastICA

from data import Array


@dataclass
class Unmixing:
    mean: Array
    matrix: Array  # sources = matrix @ (x - mean)
    rounds: int

    def sources(self, x: Array) -> Array:
        return (x - self.mean) @ self.matrix.T


def whitening(x: Array) -> tuple[Array, Array]:
    """The mean, and a matrix that gives the data unit variance in every direction."""
    mean = x.mean(axis=0)
    _, s, vt = np.linalg.svd(x - mean, full_matrices=False)
    vt = vt * np.sign(vt[:, :1])  # the sign is free; this is scikit-learn's choice
    return mean, vt / s[:, None] * np.sqrt(len(x))


def orthonormal(w: Array) -> Array:
    """The nearest matrix with orthonormal rows: (w w')^(-1/2) w."""
    u, _, vt = np.linalg.svd(w)
    return u @ vt


def fast_ica(x: Array, start: Array, tol: float = 1e-10, rounds: int = 200) -> Unmixing:
    """Rotate the whitened data until its coordinates are as far from normal as possible."""
    mean, white = whitening(x)
    z = (x - mean) @ white.T
    w = orthonormal(start)
    for step in range(1, rounds + 1):
        g = np.tanh(z @ w.T)
        new = orthonormal(g.T @ z / len(z) - (1 - g**2).mean(axis=0)[:, None] * w)
        change = np.abs(np.abs((new * w).sum(axis=1)) - 1).max()
        w = new
        if change < tol:
            break
    return Unmixing(mean, w @ white, step)


def match(found: Array, true: Array) -> Array:
    """For every true source the largest absolute correlation with a found one: order and
    sign are lost in the mixing."""
    k = found.shape[1]
    return np.abs(np.corrcoef(found.T, true.T)[:k, k:]).max(axis=0)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    n = 10_000
    true = np.column_stack(
        [rng.uniform(-1, 1, n), rng.laplace(size=n), rng.exponential(size=n)]
    )
    mixing = np.array([[1.0, 0.8, 0.6], [0.7, -0.9, 0.5], [0.5, 0.4, -1.0]])
    x = true @ mixing.T
    start = rng.normal(size=(3, 3))

    ours = fast_ica(x, start, tol=1e-14)
    theirs = FastICA(whiten="unit-variance", w_init=start, tol=1e-14).fit(x)
    print("1. Three sources, three mixtures, 10,000 points")
    print(f"   {ours.rounds} rounds, scikit-learn {theirs.n_iter_}")
    gap = np.abs(ours.sources(x) - theirs.transform(x)).max()
    print(f"   largest gap between the sources: {gap:.1e}")

    print("\n2. Correlation with the true sources   uniform  Laplace  exponential")
    mean, white = whitening(x)
    for name, a in (
        ("the mixtures", x),
        ("principal components", (x - mean) @ white.T),
        ("independent components", ours.sources(x)),
    ):
        text = "  ".join(f"{c:7.4f}" for c in match(a, true))
        print(f"   {name:35s}{text}")
    print("   excess kurtosis of the sources    ", kurtosis(true).round(2))

    print("\n3. The same with three normal sources")
    true = rng.normal(size=(n, 3))
    x = true @ mixing.T
    for seed in range(3):
        start = np.random.default_rng(seed).normal(size=(3, 3))
        found = fast_ica(x, start, rounds=1000)
        text = "  ".join(f"{c:.2f}" for c in match(found.sources(x), true))
        print(f"   start {seed}: {found.rounds:4d} rounds, correlations {text}")
