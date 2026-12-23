"""Chapter 2.6: torch.compile: measured speedups, compile cost, and graph breaks."""

import csv
import os
import tempfile
import time
from collections.abc import Callable
from functools import partial

# A fresh compiler cache, so first-call times include real compilation
os.environ["TORCHINDUCTOR_CACHE_DIR"] = tempfile.mkdtemp()

import torch
from torch import nn

torch.manual_seed(0)


def relu_chain(x: torch.Tensor) -> torch.Tensor:
    y = x
    for _ in range(8):
        y = torch.relu(y * 1.01 + 0.1) * 0.9 + x * 0.05
    return y


def gelu_chain(x: torch.Tensor) -> torch.Tensor:
    y = x
    for _ in range(4):
        y = nn.functional.gelu(y * 1.01 + 0.1) + x * 0.05
    return y


def tanh_chain(x: torch.Tensor) -> torch.Tensor:
    y = x
    for _ in range(8):
        y = torch.tanh(y * 1.01 + 0.1) * 0.9 + x * 0.05
    return y


def best_us(fn: Callable[[], object], repeat: int) -> float:
    fn()
    times = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return 1e6 * min(times)


# 1. Eager against compiled, one fresh static compile per function and size
rows = []
for f in [relu_chain, gelu_chain, tanh_chain]:
    for n in [1_000, 100_000, 1_000_000, 16_000_000]:
        torch._dynamo.reset()
        x = torch.randn(n)
        compiled = torch.compile(f, dynamic=False)
        t0 = time.perf_counter()
        out = compiled(x)
        first = time.perf_counter() - t0
        assert torch.allclose(out, f(x), atol=1e-5)
        reps = 50 if n <= 100_000 else 7
        eager = best_us(partial(f, x), reps)
        comp = best_us(partial(compiled, x), reps)
        rows.append(
            (f.__name__, n, round(eager, 1), round(comp, 1), round(eager / comp, 2))
        )
        print(
            f"1. {f.__name__:<10} n={n:>10,}: eager {eager:>10.1f} us, compiled {comp:>10.1f} us,"
            f" speedup {eager / comp:5.2f}x (first call {first:.1f} s)"
        )
with open("ch2_6_compile.csv", "w", newline="") as fh:
    csv.writer(fh).writerows(
        [("function", "n", "eager_us", "compiled_us", "speedup"), *rows]
    )

# 2. A training step of the small fare network from earlier in the chapter
X, y = torch.randn(256, 8), torch.randn(256, 1)


def step(
    run: Callable[[torch.Tensor], torch.Tensor], opt: torch.optim.Optimizer
) -> None:
    opt.zero_grad()
    nn.functional.mse_loss(run(X), y).backward()
    opt.step()


for label in ["eager", "compiled"]:
    torch._dynamo.reset()
    torch.manual_seed(0)
    model = nn.Sequential(
        nn.Linear(8, 32), nn.ReLU(), nn.Linear(32, 32), nn.ReLU(), nn.Linear(32, 1)
    )
    run = torch.compile(model) if label == "compiled" else model
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    for _ in range(5):
        step(run, opt)  # includes compilation for the compiled model
    print(
        f"2. training step, {label:<8}: {best_us(partial(step, run, opt), 200):6.1f} us"
    )


# 3. Graph breaks: Python that depends on tensor values splits the graph
def branchy(x: torch.Tensor) -> torch.Tensor:
    y = torch.relu(x) * 2
    if y.sum() > 0:  # needs the value of a tensor, so Dynamo must leave the graph
        y = y - 1
    return y.exp()


torch._dynamo.reset()
report = torch._dynamo.explain(branchy)(torch.randn(100))
print(f"3. graphs {report.graph_count}, graph breaks {report.graph_break_count}")
print(
    "   reason:",
    report.break_reasons[0].reason.splitlines()[0] if report.break_reasons else None,
)
