"""Timings on 1,000,000 rows x 10 features (4 of them matter), one thread, best of 3 calls.

The same problem as the Rust crate's: uniform features in [-0.5, 0.5), y = 1 + x w + uniform noise.
"""

import time
import warnings
from collections.abc import Callable
from typing import TypeVar

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import Ridge, lasso_path
from threadpoolctl import threadpool_limits

warnings.filterwarnings("ignore", category=ConvergenceWarning)
rng = np.random.default_rng(42)
n, d = 1_000_000, 10
true_w = np.array([3.0, -2.0, 0.0, 0.0, 1.5, 0.0, 0.0, 0.0, 0.5, 0.0])
X = rng.random((n, d)) - 0.5
y = 1.0 + X @ true_w + rng.random(n) - 0.5


T = TypeVar("T")


def best_of(f: Callable[[], T], runs: int = 3) -> tuple[float, T]:
    t = time.perf_counter()
    out = f()
    best = time.perf_counter() - t
    for _ in range(runs - 1):
        t = time.perf_counter()
        out = f()
        best = min(best, time.perf_counter() - t)
    return best, out


with threadpool_limits(limits=1):
    t_std, (Xs, yc) = best_of(
        lambda: ((X - X.mean(axis=0)) / X.std(axis=0), y - y.mean())
    )
    t_gram, _ = best_of(lambda: (Xs.T @ Xs / n, Xs.T @ yc / n))
    t_pre, (lams, coefs, _) = best_of(
        lambda: lasso_path(Xs, yc, alphas=100, eps=1e-3, precompute=True)
    )
    t_raw, _ = best_of(
        lambda: lasso_path(Xs, yc, alphas=100, eps=1e-3, precompute=False), runs=1
    )
    t_ridge, _ = best_of(lambda: Ridge(alpha=1.0, solver="cholesky").fit(Xs, yc))

print(f"1,000,000 x {d}, one thread")
print(f"  standardize X, center y:                 {t_std * 1e3:7.1f} ms")
print(f"  Gram matrix X^T X / n and X^T y / n:     {t_gram * 1e3:7.1f} ms")
print(
    f"  lasso_path, 100 lambdas, precompute=True:  {t_pre * 1e3:7.1f} ms (Gram included)"
)
print(
    f"  lasso_path, 100 lambdas, precompute=False: {t_raw * 1e3:7.1f} ms (a pass over the rows per update)"
)
print(f"  one Ridge fit (cholesky):                {t_ridge * 1e3:7.1f} ms")
k = 60
print(
    f"  at lambda = {lams[k]:.4f} the lasso keeps "
    + ", ".join(f"x{j}" for j in np.flatnonzero(coefs[:, k]))
)
