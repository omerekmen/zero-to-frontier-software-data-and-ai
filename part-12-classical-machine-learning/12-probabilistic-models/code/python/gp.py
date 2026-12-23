"""Gaussian process regression: predictions with error bars through one Cholesky factor,
and the evidence with its gradient, which chooses the settings of the kernel."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import cho_solve, cholesky, solve_triangular
from scipy.optimize import minimize
from scipy.spatial.distance import cdist
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

from data import concrete

type Array = np.ndarray


def matern(r2: Array) -> tuple[Array, Array]:
    """The Matern 5/2 kernel for squared distances, and -2 times its derivative."""
    r = np.sqrt(5 * r2)
    decay = np.exp(-r)
    return (1 + r + r * r / 3) * decay, 5 / 3 * (1 + r) * decay


def evidence(settings: Array, x: Array, y: Array) -> tuple[float, Array]:
    """log p(y | x, settings) and its gradient. The settings are the logarithms of the
    signal variance, the noise variance and one length scale per feature."""
    signal, noise, *scales = np.exp(settings)
    z = x / scales
    k, slope = matern(cdist(z, z, "sqeuclidean"))
    root = cholesky(signal * k + noise * np.eye(len(y)), lower=True)
    alpha = cho_solve((root, True), y)
    value = -0.5 * y @ alpha - np.log(np.diag(root)).sum()
    w = np.outer(alpha, alpha) - cho_solve((root, True), np.eye(len(y)))
    m = signal * w * slope
    by_scale = m.sum(1) @ z**2 - np.einsum("ij,ij->j", z, m @ z)
    gradient = [0.5 * signal * (w * k).sum(), 0.5 * noise * np.trace(w), *by_scale]
    return value - 0.5 * len(y) * np.log(2 * np.pi), np.array(gradient)


@dataclass
class GP:
    """A Gaussian process with mean 0, a Matern 5/2 kernel and normal noise."""

    x: Array
    y: Array
    settings: Array

    def __post_init__(self) -> None:
        self.signal, self.noise, *self.scales = np.exp(self.settings)
        k = self.kernel(self.x) + self.noise * np.eye(len(self.y))
        self.root = cholesky(k, lower=True)
        self.alpha = cho_solve((self.root, True), self.y)

    def kernel(self, a: Array) -> Array:
        r2 = cdist(a / self.scales, self.x / self.scales, "sqeuclidean")
        return self.signal * matern(r2)[0]

    def predict(self, new: Array) -> tuple[Array, Array]:
        """Mean and standard deviation of a new measurement."""
        near = self.kernel(new)
        v = solve_triangular(self.root, near.T, lower=True)
        return near @ self.alpha, np.sqrt(self.signal - (v**2).sum(0) + self.noise)


def fit(x: Array, y: Array, start: Array | None = None) -> GP:
    """The settings with the largest evidence, by gradient ascent from one start."""

    def loss(settings: Array) -> tuple[float, Array]:
        value, gradient = evidence(settings, x, y)
        return -value, -gradient

    begin = np.append([0.0, np.log(0.1)], np.zeros(x.shape[1]))
    bounds = [(-10, 10)] * len(begin)
    found = minimize(loss, begin if start is None else start, jac=True, bounds=bounds)
    return GP(x, y, found.x)


if __name__ == "__main__":
    np.set_printoptions(precision=3, suppress=True)
    raw, strength, names = concrete()
    order = np.random.default_rng(0).permutation(len(raw))
    train, test = order[:300], order[300:]
    centre, spread = raw[train].mean(0), raw[train].std(0)
    x, new = ((raw[rows] - centre) / spread for rows in (train, test))
    level, unit = strength[train].mean(), strength[train].std()
    y = (strength[train] - level) / unit

    gp = fit(x, y)
    value, gradient = evidence(gp.settings, x, y)
    print("300 samples of concrete, 8 features; strength in MPa")
    print(f"  evidence {value:.3f}, largest slope {abs(gradient).max():.0e}")
    print(
        f"  noise {np.sqrt(gp.noise) * unit:.2f} MPa, signal {gp.signal**0.5 * unit:.1f}"
    )
    for name, scale in sorted(zip(names, gp.scales, strict=True), key=lambda p: p[1]):
        print(f"  length scale {scale:8.2f}  {name}")

    step = 1e-5
    slopes = []
    at = gp.settings + 0.3
    for unit_vector in np.eye(len(at)):
        up, down = (evidence(at + s * step * unit_vector, x, y)[0] for s in (1, -1))
        slopes.append((up - down) / (2 * step))
    gap = abs(np.array(slopes) - evidence(at, x, y)[1]).max()
    print(f"  gradient against differences: {gap:.0e}")

    kernel = ConstantKernel(1.0) * Matern(np.ones(8), nu=2.5) + WhiteKernel(0.1)
    theirs = GaussianProcessRegressor(kernel).fit(x, y)
    mean, sd = gp.predict(new)
    their_mean, their_sd = theirs.predict(new, return_std=True)
    print("\nAgainst scikit-learn")
    print(f"  evidence {theirs.log_marginal_likelihood_value_:.3f}")
    print(
        f"  predictions differ by at most {abs(mean - their_mean).max() * unit:.0e} MPa"
    )
    print(f"  standard deviations by {abs(sd - their_sd).max() * unit:.0e} MPa")

    error = strength[test] - (level + unit * mean)
    print("\n730 other samples")
    print(f"  root mean squared error {np.sqrt((error**2).mean()):.2f} MPa")
    inside = abs(error) < 1.96 * unit * sd
    print(f"  inside the 95% interval: {inside.mean():.1%}")
    print(f"  half width of the interval {(1.96 * unit * sd).min():.1f} to ", end="")
    print(f"{(1.96 * unit * sd).max():.1f} MPa")
