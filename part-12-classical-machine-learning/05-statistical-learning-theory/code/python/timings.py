"""Two timings for the scale layer, on one thread.

1. Ridge regression with n = 500 rows and p = 250 to 4,000 features, solved three ways:
   the primal form (p x p system), the dual form (n x n system) and SVD-based lstsq
   (minimum norm, no penalty). Primal and dual give the same coefficients.
2. The empirical Rademacher complexity of intervals on 100,000 points, estimated from 1,000
   sign vectors with NumPy prefix sums (the Rust crate slt-rs does the same).
Each time is the best of three calls.
"""

import time
from collections.abc import Callable
from functools import partial

import numpy as np
from threadpoolctl import threadpool_limits


def best_of_three(fn: Callable[[], object]) -> float:
    times = []
    for _ in range(3):
        start = time.perf_counter()
        fn()
        times.append(time.perf_counter() - start)
    return min(times) * 1000


def primal(x: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    return np.linalg.solve(x.T @ x + lam * np.eye(x.shape[1]), x.T @ y)


def dual(x: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    return x.T @ np.linalg.solve(x @ x.T + lam * np.eye(x.shape[0]), y)


def interval_rademacher(n: int, draws: int, seed: int) -> float:
    rng = np.random.default_rng(seed)
    total = 0.0
    for _ in range(draws // 100):
        s = rng.choice(np.array([-1.0, 1.0]), size=(100, n))
        prefix = np.concatenate([np.zeros((100, 1)), np.cumsum(s, axis=1)], axis=1)
        best = np.max(prefix - np.minimum.accumulate(prefix, axis=1), axis=1)
        total += float(np.sum(2 * best - prefix[:, -1]))
    return total / draws / n


rng = np.random.default_rng(6)
N, LAM = 500, 1e-3
with threadpool_limits(limits=1):
    print(f"1. Ridge, n = {N}, lambda = {LAM}: milliseconds, best of three")
    print("      p    primal      dual     lstsq   max |primal - dual|")
    for p in (250, 500, 1000, 2000, 4000):
        x = rng.normal(size=(N, p)) / np.sqrt(p)
        y = rng.normal(size=N)
        diff = float(np.max(np.abs(primal(x, y, LAM) - dual(x, y, LAM))))
        t_primal = best_of_three(partial(primal, x, y, LAM))
        t_dual = best_of_three(partial(dual, x, y, LAM))
        t_lstsq = best_of_three(partial(np.linalg.lstsq, x, y, rcond=None))
        print(f"  {p:5d} {t_primal:9.1f} {t_dual:9.1f} {t_lstsq:9.1f}   {diff:.1e}")

    print("\n2. Rademacher complexity of intervals, n = 100,000, 1,000 sign vectors")
    estimate = interval_rademacher(100_000, 1000, seed=7)
    t_rad = best_of_three(partial(interval_rademacher, 100_000, 1000, seed=7))
    print(f"  estimate {estimate:.5f}; NumPy {t_rad:.1f} ms")
