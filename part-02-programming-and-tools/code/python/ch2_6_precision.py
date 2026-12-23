"""Chapter 2.6: CPU threads, number formats, and mixed precision with autocast."""

import time
from collections.abc import Callable

import torch
from torch import nn


def gflops(n: int, dtype: torch.dtype, repeat: int = 5) -> float:
    a, b = torch.randn(n, n).to(dtype), torch.randn(n, n).to(dtype)
    a @ b  # warm up
    best = min(_time(lambda: a @ b) for _ in range(repeat))
    return 2 * n**3 / best / 1e9


def _time(fn: Callable[[], object]) -> float:
    t0 = time.perf_counter()
    fn()
    return time.perf_counter() - t0


# 1. Threads: PyTorch uses one per core by default
print(f"1. default threads: {torch.get_num_threads()}")
for threads in [1, 2]:
    torch.set_num_threads(threads)
    print(
        f"   float32 matmul 2048 x 2048, {threads} thread(s): {gflops(2048, torch.float32):6.0f} GFLOP/s"
    )

# 2. Smaller formats: what they store and how fast this CPU multiplies them
for dt in [torch.float32, torch.bfloat16, torch.float16]:
    fi = torch.finfo(dt)
    print(
        f"2. {dt!s:<15} bits {fi.bits:>2}, eps {fi.eps:.1e}, max {fi.max:.1e},"
        f" matmul {gflops(2048, dt):6.0f} GFLOP/s"
    )

# 3. What precision costs: matmul error against float64, and two classic failures
g = torch.Generator().manual_seed(0)
a, b = (
    torch.randn(512, 512, generator=g, dtype=torch.float64),
    torch.randn(512, 512, generator=g, dtype=torch.float64),
)
ref = a @ b
for dt in [torch.float32, torch.bfloat16, torch.float16]:
    err = ((a.to(dt) @ b.to(dt)).double() - ref).abs().max() / ref.abs().max()
    print(
        f"3. {dt!s:<15} largest matmul error, relative to the largest entry: {err:.1e}"
    )
print(
    f"   70000 in float16: {torch.tensor(70000.0).half().item()} | 1 + 1/512 in bfloat16: {torch.tensor(1 + 1 / 512).bfloat16().item()}"
)

# 4. autocast runs matrix multiplies in bfloat16 and keeps sensitive ops in float32
model = nn.Sequential(nn.Linear(512, 2048), nn.ReLU(), nn.Linear(2048, 512))
x = torch.randn(4096, 512)
with torch.no_grad():
    full = model(x)
    with torch.autocast("cpu", dtype=torch.bfloat16):
        mixed = model(x)
        t_auto = min(_time(lambda: model(x)) for _ in range(5))
    t_f32 = min(_time(lambda: model(x)) for _ in range(5))
print(
    f"4. weights stay {model[0].weight.dtype}; output under autocast is {mixed.dtype}"
)
print(f"   autocast forward {t_auto * 1000:.1f} ms vs float32 {t_f32 * 1000:.1f} ms")
rel = ((mixed.float() - full).norm() / full.norm()).item()
print(f"   relative difference of the outputs: {rel:.1e}")
