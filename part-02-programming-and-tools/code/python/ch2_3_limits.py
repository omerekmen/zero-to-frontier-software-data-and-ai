"""Chapter 2.3: what limits numerical code: memory bandwidth or arithmetic."""

import csv
import time
from collections.abc import Callable

import numpy as np
from threadpoolctl import threadpool_limits  # type: ignore[import-untyped]


def best_s(work: Callable[[], object], repeats: int = 7) -> float:
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        work()
        best = min(best, time.perf_counter() - start)
    return best


rng = np.random.default_rng(0)
n = 25_000_000  # 200 MB of float64: far larger than any cache
x = rng.random(n)
y = np.empty_like(x)

# 1. Memory bandwidth: bytes moved per second
t_sum = best_s(lambda: x.sum())
# np.dot would otherwise use every core, so pin it to one like x.sum()
with threadpool_limits(limits=1, user_api="blas"):
    t_dot = best_s(lambda: np.dot(x, x))
t_copy = best_s(lambda: np.copyto(y, x))
read_gbs = x.nbytes / min(t_sum, t_dot) / 1e9  # the faster of two pure reads
print(
    f"1. read 200 MB with x.sum():      {t_sum * 1000:6.1f} ms = {x.nbytes / t_sum / 1e9:5.1f} GB/s"
)
print(
    f"   read 200 MB with np.dot(x, x): {t_dot * 1000:6.1f} ms = {x.nbytes / t_dot / 1e9:5.1f} GB/s"
)
print(
    f"   copy 200 MB (read + write):    {t_copy * 1000:6.1f} ms = {2 * x.nbytes / t_copy / 1e9:5.1f} GB/s"
)

# 2. Temporaries: the same y = 2x + 1, two ways
t_naive = best_s(lambda: 2.0 * x + 1.0)


def in_place() -> None:
    np.multiply(x, 2.0, out=y)
    np.add(y, 1.0, out=y)


t_inplace = best_s(in_place)
print(f"2. 2.0 * x + 1.0 (one temporary): {t_naive * 1000:6.1f} ms")
print(f"   multiply and add with out=y:   {t_inplace * 1000:6.1f} ms")

# 3. Compute: matrix multiplication on one and two cores, float64 and float32
points = [
    ("x.sum()", 1 / 8, n / t_sum / 1e9),
    ("np.dot(x, x)", 2 / 8, 2 * n / t_dot / 1e9),
    ("2.0 * x + 1.0", 2 / 32, 2 * n / t_naive / 1e9),
]


def matmul_seconds(a: np.ndarray, b: np.ndarray) -> float:
    return best_s(lambda: a @ b)


print("3. matrix multiply A @ B, n x n:")
for size in [128, 512, 2000]:
    a = rng.random((size, size))
    b = rng.random((size, size))
    flops = 2 * size**3
    for threads in [1, 2]:
        with threadpool_limits(limits=threads, user_api="blas"):
            t = matmul_seconds(a, b)
        print(
            f"   n = {size:>4}, float64, {threads} thread(s): {t * 1000:7.2f} ms = {flops / t / 1e9:6.1f} GFLOP/s"
        )
        if threads == 1:
            points.append((f"matmul n={size}", size / 12, flops / t / 1e9))
a32, b32 = a.astype(np.float32), b.astype(np.float32)
with threadpool_limits(limits=1, user_api="blas"):
    t32 = matmul_seconds(a32, b32)
print(
    f"   n = 2000, float32, 1 thread(s): {t32 * 1000:7.2f} ms = {2 * 2000**3 / t32 / 1e9:6.1f} GFLOP/s"
)

# 4. The roofline: performance against arithmetic intensity (one core)
peak = max(p[2] for p in points)
print(
    f"4. one-core roof: {read_gbs:.1f} GB/s x intensity, capped at {peak:.1f} GFLOP/s"
)
for name, intensity, gflops in points:
    bound = min(peak, read_gbs * intensity)
    print(
        f"   {name:<15} {intensity:7.3f} flop/byte  {gflops:6.2f} GFLOP/s  ({gflops / bound:4.0%} of roof)"
    )

with open("ch2_3_roofline.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["kernel", "intensity", "gflops", "bandwidth_gbs", "peak_gflops"])
    for name, intensity, gflops in points:
        writer.writerow(
            [
                name,
                f"{intensity:.4f}",
                f"{gflops:.3f}",
                f"{read_gbs:.2f}",
                f"{peak:.2f}",
            ]
        )
