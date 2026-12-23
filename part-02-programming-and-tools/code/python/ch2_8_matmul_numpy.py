"""Chapter 2.8, layer 8: NumPy's matrix multiplication (OpenBLAS dgemm) at the sizes of matmul.rs.
Run with OPENBLAS_NUM_THREADS=1 or 2."""

import os
import time

import numpy as np

rng = np.random.default_rng(5)
print(
    f"GFLOP/s, f64, OPENBLAS_NUM_THREADS={os.environ.get('OPENBLAS_NUM_THREADS', 'default')}"
)
for n in [64, 128, 256, 512, 1024]:
    a, b = rng.uniform(-1, 1, (n, n)), rng.uniform(-1, 1, (n, n))
    best = float("inf")
    for _ in range(3):
        t = time.perf_counter()
        calls = 0
        while calls == 0 or (time.perf_counter() - t < 0.2 and calls < 50):
            a @ b
            calls += 1
        best = min(best, (time.perf_counter() - t) / calls)
    print(f"{n:>5} {2 * n**3 / best / 1e9:9.2f}")
