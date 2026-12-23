"""Principal component analysis from the singular value decomposition, its probabilistic form,
and the same map from distances and from a kernel; checked against scikit-learn."""

from dataclasses import dataclass

import numpy as np
from sklearn.datasets import make_circles
from sklearn.decomposition import PCA, KernelPCA
from sklearn.linear_model import LogisticRegression
from sklearn.manifold import ClassicalMDS

from data import Array, digits


@dataclass
class Model:
    mean: Array
    components: Array  # one direction per row
    variances: Array  # along every direction, also the ones that were dropped

    def transform(self, x: Array) -> Array:
        return (x - self.mean) @ self.components.T

    def inverse(self, z: Array) -> Array:
        return self.mean + z @ self.components


def fit(x: Array, k: int) -> Model:
    """The k directions with the largest variance."""
    mean = x.mean(axis=0)
    _, s, vt = np.linalg.svd(x - mean, full_matrices=False)
    return Model(mean, vt[:k], s**2 / (len(x) - 1))


def log_likelihood(model: Model, x: Array) -> float:
    """Mean log-density under probabilistic PCA (Tipping and Bishop, 1999): the kept directions
    have their own variances, all the others share the mean of theirs."""
    k, p = len(model.components), len(model.mean)
    kept, noise = model.variances[:k], model.variances[k:].sum() / (p - k)
    z = model.transform(x)
    rest = ((x - model.mean) ** 2).sum(axis=1) - (z**2).sum(axis=1)
    distance = (z**2 / kept).sum(axis=1) + rest / noise
    determinant = np.log(kept).sum() + (p - k) * np.log(noise)
    return float(-(p * np.log(2 * np.pi) + determinant + distance.mean()) / 2)


def centre(gram: Array) -> Array:
    """Inner products of the points after their mean has been subtracted."""
    row = gram.mean(axis=0)
    return gram - row - row[:, None] + row.mean()


def from_gram(gram: Array, k: int) -> Array:
    """The scores from inner products alone: eigenvectors times root of the eigenvalue."""
    values, vectors = np.linalg.eigh(centre(gram))
    return vectors[:, ::-1][:, :k] * np.sqrt(values[::-1][:k])


def squared_distances(a: Array, b: Array) -> Array:
    d2 = (a**2).sum(axis=1)[:, None] + (b**2).sum(axis=1) - 2 * a @ b.T
    return np.maximum(d2, 0)


def gap(a: Array, b: Array) -> float:
    """The largest difference between two maps, once the signs of the columns agree."""
    return float(np.abs(a - b * np.sign((a * b).sum(axis=0))).max())


if __name__ == "__main__":
    x, y = digits()
    k = 10
    model, theirs = fit(x, k), PCA(k, svd_solver="full").fit(x)
    z = model.transform(x)
    print("1. The digits, 10 of 64 components, against scikit-learn: largest gaps")
    print(f"   scores              {gap(z, theirs.transform(x)):.1e}")
    back = theirs.inverse_transform(theirs.transform(x))
    print(f"   reconstruction      {np.abs(model.inverse(z) - back).max():.1e}")
    ours = log_likelihood(model, x)
    print(f"   mean log-density    {abs(ours - theirs.score(x)):.1e}, at {ours:.4f}")
    lost = ((x - model.inverse(z)) ** 2).sum() / (len(x) - 1)
    print(
        f"   variance {model.variances.sum():.2f} = kept {model.variances[:k].sum():.2f}"
        f" + lost {lost:.2f}; kept {model.variances[:k].sum() / model.variances.sum():.1%}"
    )

    print("\n2. The same scores without the features")
    print(f"   from inner products {gap(z, from_gram(x @ x.T, k)):.1e}")
    d2 = squared_distances(x, x)
    print(f"   from distances      {gap(z, from_gram(-d2 / 2, k)):.1e}")
    print(f"   ClassicalMDS        {gap(z, ClassicalMDS(k).fit_transform(x)):.1e}")

    print("\n3. Two rings, one inside the other: a line that separates them")
    x, y = make_circles(400, factor=0.4, noise=0.05, random_state=0)
    gram = np.exp(-2 * squared_distances(x, x))
    z = from_gram(gram, 3)
    theirs = KernelPCA(3, kernel="rbf", gamma=2).fit_transform(x)
    print(f"   kernel PCA against scikit-learn: gap {gap(z, theirs):.1e}")
    for name, a in (
        ("PCA, both components", fit(x, 2).transform(x)),
        ("kernel PCA, components 1 and 2", z[:, :2]),
        ("kernel PCA, component 3 alone", z[:, 2:]),
    ):
        print(f"   {name:32s} {LogisticRegression().fit(a, y).score(a, y):.1%} right")
