"""Timings for 1,000,000 rows x 10 features, one thread: NumPy IRLS against the libraries."""

import time
from collections.abc import Callable
from typing import TypeVar

import numpy as np
import statsmodels.api as sm
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits

T = TypeVar("T")


def best_of(f: Callable[[], T], runs: int = 3) -> tuple[float, T]:
    """The fastest of `runs` calls, in seconds, and the last result."""
    best, out = float("inf"), None
    for _ in range(runs):
        t0 = time.perf_counter()
        out = f()
        best = min(best, time.perf_counter() - t0)
    assert out is not None
    return best, out


def irls(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, int]:
    w = np.zeros(X.shape[1])
    for it in range(1, 51):
        p = 1.0 / (1.0 + np.exp(-(X @ w)))
        s = p * (1 - p)
        step = np.linalg.solve(X.T @ (X * s[:, None]), X.T @ (y - p))
        w += step
        if np.max(np.abs(step)) < 1e-10:
            return w, it
    raise RuntimeError("no convergence")


rng = np.random.default_rng(42)
n, d = 1_000_000, 10
F = rng.standard_normal((n, d))
w_true = np.array([0.5, -1.0, 0.75, 0.0, 0.0, 0.25, 0.0, -0.5, 0.0, 0.1])
y = (rng.random(n) < 1 / (1 + np.exp(-(-1.0 + F @ w_true)))).astype(float)
X = np.column_stack([np.ones(n), F])
print(f"{n:,} rows x {d} features, {y.mean():.3f} positive")

with threadpool_limits(limits=1):
    p0 = np.full(n, 0.5)
    t_pass, _ = best_of(lambda: X.T @ (X * (p0 * (1 - p0))[:, None]))
    t_irls, (w_ref, it_irls) = best_of(lambda: irls(X, y))
    t_lbfgs, lb = best_of(lambda: LogisticRegression(alpha=0.0).fit(F, y))
    t_nc, nc = best_of(
        lambda: LogisticRegression(alpha=0.0, solver="newton-cholesky").fit(F, y)
    )
    t_sm, smr = best_of(lambda: sm.Logit(y, X).fit(disp=0))


def gap(m: LogisticRegression) -> float:
    return float(np.max(np.abs(np.concatenate([m.intercept_, m.coef_[0]]) - w_ref)))


rows = [
    ("one weighted pass X^T W X (NumPy)", t_pass, ""),
    (f"NumPy IRLS, {it_irls} iterations", t_irls, ""),
    (f"scikit-learn lbfgs, {int(lb.n_iter_[0])} iterations", t_lbfgs, f"{gap(lb):.1e}"),
    (
        f"scikit-learn newton-cholesky, {int(nc.n_iter_[0])} iterations",
        t_nc,
        f"{gap(nc):.1e}",
    ),
    ("statsmodels Logit (Newton)", t_sm, f"{np.max(np.abs(smr.params - w_ref)):.1e}"),
]
print(f"  {'method':45s} {'time (ms)':>10s}   max |w - IRLS|")
for name, sec, diff in rows:
    print(f"  {name:45s} {sec * 1e3:10.1f}   {diff}")
print(f"max |IRLS - true weights| = {np.max(np.abs(w_ref[1:] - w_true)):.4f}")
