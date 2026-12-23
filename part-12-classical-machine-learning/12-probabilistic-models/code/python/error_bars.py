"""What the error bars of a Gaussian process promise: they are a worst case over smooth
functions, and they are honest only if the kernel is as rough as the truth."""

import warnings

import numpy as np
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, Matern, WhiteKernel

type Array = np.ndarray

KERNELS = {
    "Matern 1/2": Matern(0.2, nu=0.5),
    "Matern 3/2": Matern(0.2, nu=1.5),
    "Matern 5/2": Matern(0.2, nu=2.5),
    "RBF": RBF(0.2),
}


def worst_case(rng: np.random.Generator) -> None:
    """Functions of norm 1 that vanish at eight points, looked at in a ninth place."""
    at, place = rng.random(8), np.array([0.5])
    kernel = Matern(0.2, nu=2.5)
    k = kernel(at[:, None])
    near = kernel(at[:, None], place[:, None])[:, 0]
    sd = np.sqrt(1 - near @ np.linalg.solve(k, near))
    values = []
    for _ in range(20_000):
        others = rng.random(5)
        centres = np.concatenate([others, [0.5] * (rng.random() < 0.5), at])
        gram = kernel(centres[:, None])
        m = len(centres) - 8
        weights = rng.normal(size=m)
        # the weights at the eight points that make the function 0 there
        fix = -np.linalg.solve(gram[m:, m:], gram[m:, :m] @ weights)
        w = np.concatenate([weights, fix])
        norm = np.sqrt(w @ gram @ w)
        values.append(abs(kernel(place[:, None], centres[:, None])[0] @ w) / norm)
    best = np.concatenate([[1.0], -np.linalg.solve(k, near)])
    gram = kernel(np.concatenate([place, at])[:, None])
    top = best @ gram[0] / np.sqrt(best @ gram @ best)
    print("Noise-free measurements at 8 places, prediction at 0.5")
    print(f"  standard deviation of the Gaussian process {sd:.4f}")
    print(f"  largest value of 20,000 random functions of norm 1 {max(values):.4f}")
    print(f"  the function from the proof {top:.4f}")


def coverage(truth: str, n: int, runs: int, noise: float) -> list[Array]:
    """For every kernel: the share of the curve inside the 95% band, and its half width."""
    grid = np.linspace(0, 1, 101)
    cov = KERNELS[truth](grid[:, None])
    root = np.linalg.cholesky(cov + 1e-9 * np.eye(101))
    result = []
    for run in range(runs):
        rng = np.random.default_rng([run, n])
        f = root @ rng.normal(size=101)
        seen = np.sort(rng.permutation(101)[:n])
        y = f[seen] + noise * rng.normal(size=n)
        hidden = np.setdiff1d(np.arange(101), seen)
        row = []
        for kernel in KERNELS.values():
            whole = ConstantKernel(1.0, (1e-2, 1e2)) * kernel + WhiteKernel(noise**2)
            gp = GaussianProcessRegressor(whole, n_restarts_optimizer=2, random_state=0)
            gp.fit(grid[seen, None], y)
            gp.kernel_.k2.noise_level_bounds = "fixed"
            mean, sd = gp.predict(grid[hidden, None], return_std=True)
            sd = np.sqrt(np.maximum(sd**2 - gp.kernel_.k2.noise_level, 0))
            row.append([(abs(mean - f[hidden]) < 1.96 * sd).mean(), 1.96 * sd.mean()])
        result.append(np.array(row))
    return result


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    worst_case(np.random.default_rng(0))
    print("\nShare of the true curve inside the 95% band (half width of the band)")
    print("30 of 101 points measured with noise 0.1, 200 curves per row")
    print(f"{'the truth is':14s}", *(f"{'fit ' + name:>16s}" for name in KERNELS))
    for truth in KERNELS:
        r = np.mean(coverage(truth, 30, 200, 0.1), 0)
        print(f"{truth:14s}", *(f"{a:9.1%} ({b:.2f})" for a, b in r), flush=True)
