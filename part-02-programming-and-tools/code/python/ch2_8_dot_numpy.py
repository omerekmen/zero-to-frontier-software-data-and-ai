"""Chapter 2.8, layer 5: NumPy's float32 dot product (OpenBLAS sdot) at the sizes of simd.rs."""

import time

import numpy as np

rng = np.random.default_rng(3)
for n, reps in [(1 << 12, 50_000), (1 << 16, 3_000), (1 << 26, 2)]:
    a = rng.uniform(-1, 1, n).astype(np.float32)
    b = rng.uniform(-1, 1, n).astype(np.float32)
    best = float("inf")
    for _ in range(5):
        t = time.perf_counter()
        for _ in range(reps):
            np.dot(a, b)
        best = min(best, (time.perf_counter() - t) / reps)
    print(
        f"n = 2^{n.bit_length() - 1}: {best * 1e9:10.0f} ns {2 * n / best / 1e9:6.1f} GF/s"
    )
