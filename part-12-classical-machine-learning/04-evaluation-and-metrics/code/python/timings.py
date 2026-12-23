"""ROC AUC over 10,000,000 scores: exact by sorting, and approximate in one pass by binning.

One thread; each time is the best of three calls. The binned version is what streaming and
distributed systems compute: two histograms, one per class, merged by adding counts.
"""

import time
from collections.abc import Callable
from functools import partial

import numpy as np
from sklearn.metrics import roc_auc_score
from threadpoolctl import threadpool_limits

from metrics import auc_rank, auc_trapezoid, roc_points


def binned_auc(y: np.ndarray, s: np.ndarray, bins: int) -> float:
    """AUC from per-class histograms of the scores on [0, 1]; ties within a bin count half."""
    b = np.minimum((s * bins).astype(np.int64), bins - 1)
    pos = np.bincount(b[y == 1], minlength=bins).astype(float)
    neg = np.bincount(b[y == 0], minlength=bins).astype(float)
    neg_below = np.cumsum(neg) - neg  # negatives in lower bins
    return float(np.sum(pos * (neg_below + 0.5 * neg)) / (pos.sum() * neg.sum()))


def best_of_three(f: Callable[[], float]) -> tuple[float, float]:
    times, value = [], 0.0
    for _ in range(3):
        t0 = time.perf_counter()
        value = f()
        times.append(time.perf_counter() - t0)
    return value, min(times) * 1e3


rng = np.random.default_rng(0)
n = 10_000_000
y = (rng.random(n) < 0.05).astype(np.int64)
s = 1 / (1 + np.exp(-(rng.normal(size=n) + 1.0 * y - 3.0)))
print(f"{n:,} scores, {y.sum():,} positive")

with threadpool_limits(1):
    exact, t_sk = best_of_three(lambda: roc_auc_score(y, s))
    rank, t_rank = best_of_three(lambda: auc_rank(y, s))
    trap, t_trap = best_of_three(lambda: auc_trapezoid(*roc_points(y, s)))
    print(f"scikit-learn roc_auc_score      {exact:.6f}  {t_sk:8.1f} ms")
    print(f"rank sum (scipy rankdata)       {rank:.6f}  {t_rank:8.1f} ms")
    print(f"sort, sweep and trapezoid       {trap:.6f}  {t_trap:8.1f} ms")
    for bins in (100, 1_000, 100_000):
        approx, t_bin = best_of_three(partial(binned_auc, y, s, bins))
        print(
            f"binned, {bins:>7,} bins            {approx:.6f}  {t_bin:8.1f} ms"
            f"   error {approx - exact:+.1e}"
        )
