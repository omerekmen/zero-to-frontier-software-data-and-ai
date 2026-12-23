"""Chapter 2.3: strides, contiguity, and why the direction of a loop matters."""

import time
from collections.abc import Callable

import numpy as np


def best_ms(work: Callable[[], object], repeats: int = 5) -> float:
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        work()
        best = min(best, time.perf_counter() - start)
    return best * 1000


# 1. Strides: how many bytes to step for one move along each axis
m = np.arange(12, dtype=np.float64).reshape(3, 4)
print(
    "1. m.shape", m.shape, "strides", m.strides, "| C-contiguous", m.flags.c_contiguous
)
print(
    "   m.T.shape",
    m.T.shape,
    "strides",
    m.T.strides,
    "| same memory:",
    np.shares_memory(m, m.T),
)
f = np.asfortranarray(m)
print("   Fortran order strides", f.strides, "| F-contiguous", f.flags.f_contiguous)
print(
    "   m[:, ::2] strides",
    m[:, ::2].strides,
    "| contiguous:",
    m[:, ::2].flags.c_contiguous,
)
print("   memory order of m:  ", m.ravel(order="K").astype(int).tolist())
print("   memory order of m.T:", m.T.ravel(order="K").astype(int).tolist())

# 2. Same arithmetic, different memory order
n = 4000
a = np.random.default_rng(0).random((n, n))  # 128 MB, C order
print(f"2. {n} x {n} float64 array, {a.nbytes / 1e6:.0f} MB")
t_rows = best_ms(lambda: [a[i, :].sum() for i in range(n)])
t_cols = best_ms(lambda: [a[:, j].sum() for j in range(n)])
print(f"   sum each row (contiguous):          {t_rows:7.1f} ms")
print(f"   sum each column (stride {a.strides[0]} bytes): {t_cols:7.1f} ms")
print(
    f"   a.sum(axis=1): {best_ms(lambda: a.sum(axis=1)):5.1f} ms | a.sum(axis=0): {best_ms(lambda: a.sum(axis=0)):5.1f} ms"
)

# 3. A transpose is free; making it contiguous is a real copy
print(
    f"3. a.T: {best_ms(lambda: a.T) * 1000:.1f} us | np.ascontiguousarray(a.T): {best_ms(lambda: np.ascontiguousarray(a.T)):.0f} ms | a.copy(): {best_ms(lambda: a.copy()):.0f} ms"
)
