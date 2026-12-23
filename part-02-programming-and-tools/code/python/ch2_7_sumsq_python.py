"""Chapter 2.7: the sum of squares of perf.rs, in a Python loop and in NumPy."""

import time
from collections.abc import Callable

import numpy as np

xs = [(i % 1000) * 0.001 for i in range(10_000_000)]
arr = np.array(xs)


def python_loop() -> float:
    s = 0.0
    for x in xs:
        s += x * x
    return s


def best_ms(fn: Callable[[], float], repeat: int) -> tuple[float, float]:
    times, out = [], 0.0
    for _ in range(repeat):
        t0 = time.perf_counter()
        out = fn()
        times.append(time.perf_counter() - t0)
    return 1000 * min(times), out


for name, fn, reps in [
    ("python loop", python_loop, 3),
    ("numpy (a * a).sum()", lambda: float((arr * arr).sum()), 5),
    ("numpy dot(a, a)", lambda: float(arr @ arr), 5),
]:
    ms, out = best_ms(fn, reps)
    print(f"{name:<20} sum {out:.1f}  {ms:8.2f} ms")
