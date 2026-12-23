"""Chapter 12.1: NumPy timings for the performance table, on the same problem as the Rust programs.

1,000,000 rows x 10 features plus an intercept, uniform features in [-0.5, 0.5). Each method is
timed five times and the best time is printed; run the script several times for a range.
"""

import time

import numpy as np

n, d = 1_000_000, 10
rng = np.random.default_rng(42)
X = rng.uniform(-0.5, 0.5, (n, d))
w_true = np.arange(d + 1, dtype=float)  # 0, 1, ..., 10
y = w_true[0] + X @ w_true[1:] + 0.1 * rng.uniform(-0.5, 0.5, n)
Xb = np.hstack([np.ones((n, 1)), X])  # the design matrix with its ones column, built once


def best_ms(f, repeats=5):
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        f()
        times.append(time.perf_counter() - start)
    return min(times) * 1e3


def normal(A):
    return np.linalg.solve(A.T @ A, A.T @ y)


def normal_with_build():
    return normal(np.hstack([np.ones((n, 1)), X]))


def svd_lstsq():
    return np.linalg.lstsq(Xb, y, rcond=None)[0]


for name, f in [
    ("normal equations, data already in one matrix", lambda: normal(Xb)),
    ("normal equations, building the matrix first", normal_with_build),
    ("lstsq (SVD-based)", svd_lstsq),
]:
    err = np.abs(f() - w_true).max()
    print(f"{name:<46} {best_ms(f):7.1f} ms   max |w - w_true| = {err:.4f}")
print(f"NumPy {np.__version__}, BLAS: {np.show_config(mode='dicts')['Build Dependencies']['blas']['name']}")
