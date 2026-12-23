"""Gaussian processes beyond ten thousand rows: the price of 53,920 diamonds. The settings
come from 2,000 rows; what changes is how the predictions use the other rows."""

import time

import numpy as np
from scipy.linalg import cho_solve, cholesky, solve_triangular
from scipy.spatial.distance import cdist
from scipy.stats import norm
from sklearn.neighbors import NearestNeighbors
from xgboost import XGBRegressor

from data import diamonds
from gp import GP, fit, matern

type Array = np.ndarray


def neighbours(x: Array, y: Array, new: Array, gp: GP, k: int) -> tuple[Array, Array]:
    """An exact Gaussian process on the k nearest rows of every new point."""
    z, z_new = x / gp.scales, new / gp.scales
    near = NearestNeighbors(n_neighbors=k, n_jobs=2).fit(z).kneighbors(z_new)[1]
    mean, variance = np.empty(len(new)), np.empty(len(new))
    for rows in np.array_split(np.arange(len(new)), max(1, len(new) * k // 200_000)):
        a = z[near[rows]]  # points x k x features
        square = (a**2).sum(-1)
        r2 = square[:, :, None] + square[:, None] - 2 * a @ a.transpose(0, 2, 1)
        cov = gp.signal * matern(np.maximum(r2, 0))[0] + gp.noise * np.eye(k)
        r2 = ((a - z_new[rows, None]) ** 2).sum(-1)
        cross = gp.signal * matern(r2)[0]
        both = np.stack([y[near[rows]], cross], axis=-1)
        solved = np.linalg.solve(cov, both)
        mean[rows] = (cross * solved[..., 0]).sum(1)
        variance[rows] = gp.signal + gp.noise - (cross * solved[..., 1]).sum(1)
    return mean, np.sqrt(variance)


def inducing(x: Array, y: Array, new: Array, gp: GP, m: int) -> tuple[Array, Array]:
    """The rows speak to the new points only through m of them (Titsias, 2009)."""
    middle = x[np.random.default_rng(0).permutation(len(x))[:m]] / gp.scales

    def kernel(a: Array) -> Array:
        return gp.signal * matern(cdist(middle, a / gp.scales, "sqeuclidean"))[0]

    root = cholesky(kernel(middle * gp.scales) + 1e-6 * np.eye(m), lower=True)
    total, right = np.eye(m), np.zeros(m)
    for rows in np.array_split(np.arange(len(x)), max(1, len(x) * m // 20_000_000)):
        a = solve_triangular(root, kernel(x[rows]), lower=True)
        total += a @ a.T / gp.noise
        right += a @ y[rows] / gp.noise
    inner = cholesky(total, lower=True)
    a = solve_triangular(root, kernel(new), lower=True)
    b = solve_triangular(inner, a, lower=True)
    variance = gp.signal + gp.noise - (a**2).sum(0) + (b**2).sum(0)
    return a.T @ cho_solve((inner, True), right), np.sqrt(variance)


if __name__ == "__main__":
    x, y = diamonds()
    order = np.random.default_rng(0).permutation(len(y))
    x, y = x[order], y[order]
    new, truth, x, y = x[:10_000], y[:10_000], x[10_000:], y[10_000:]
    centre, spread, level, unit = x.mean(0), x.std(0), y.mean(), y.std()
    x, new, y, truth = (
        (x - centre) / spread,
        (new - centre) / spread,
        (y - level) / unit,
        (truth - level) / unit,
    )
    t = time.perf_counter()
    gp = fit(x[:2_000], y[:2_000])
    print(f"{len(y):,} rows, 9 features; 10,000 new diamonds; errors of the log price")
    print(f"time settings from 2,000 rows   {time.perf_counter() - t:.1f} s")

    def report(name: str, seconds: float, mean: Array, sd: Array | None) -> None:
        error = truth - mean
        line = f"time {name:28s} {seconds:7.1f} s   error {unit * error.std():.4f}"
        if sd is not None:
            inside = (abs(error) < 1.96 * sd).mean()
            density = np.mean(norm.logpdf(truth, mean, sd)) - np.log(unit)
            line += f"   inside 95%: {inside:.1%}   log density {density:.3f}"
        print(line, flush=True)

    for n in (2_000, 5_000, 10_000):
        t = time.perf_counter()
        mean, sd = GP(x[:n], y[:n], gp.settings).predict(new)
        report(f"exact, {n:6,d} rows", time.perf_counter() - t, mean, sd)
    for m in (100, 300, 1_000, 2_000):
        t = time.perf_counter()
        mean, sd = inducing(x, y, new, gp, m)
        report(f"all rows, {m:5,d} inducing", time.perf_counter() - t, mean, sd)
    for k in (30, 100):
        t = time.perf_counter()
        mean, sd = neighbours(x, y, new, gp, k)
        report(f"all rows, {k:3d} neighbours", time.perf_counter() - t, mean, sd)
    t = time.perf_counter()
    model = XGBRegressor(n_estimators=1_000, learning_rate=0.05, max_depth=6, n_jobs=2)
    mean = model.fit(x, y).predict(new)
    report("all rows, boosting", time.perf_counter() - t, mean, None)
