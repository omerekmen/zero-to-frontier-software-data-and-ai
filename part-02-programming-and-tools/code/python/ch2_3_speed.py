"""Chapter 2.3: the same sum of squares as a Python loop, a generator and NumPy."""

import csv
import timeit
from collections.abc import Callable

import numpy as np


def loop_sum(xs: list[float]) -> float:
    total = 0.0
    for x in xs:
        total += x * x
    return total


def gen_sum(xs: list[float]) -> float:
    return sum(x * x for x in xs)


def numpy_sum(a: np.ndarray) -> float:
    return float((a * a).sum())


def numpy_dot(a: np.ndarray) -> float:
    return float(np.dot(a, a))


def ns_per_element(
    func: Callable[[list[float]], float] | Callable[[np.ndarray], float],
    data: object,
    n: int,
) -> float:
    """Best of 5 repeats, each long enough to measure; nanoseconds per element."""
    timer = timeit.Timer(lambda: func(data))  # type: ignore[arg-type]
    number, _ = timer.autorange()
    return min(timer.repeat(repeat=5, number=number)) / number / n * 1e9


rng = np.random.default_rng(0)
rows = []
print(
    f"{'n':>12} {'loop':>9} {'generator':>10} {'numpy':>8} {'np.dot':>8}   ns per element"
)
for n in [10, 100, 1_000, 10_000, 100_000, 1_000_000, 10_000_000]:
    a = rng.random(n)
    xs = a.tolist()
    assert abs(loop_sum(xs) - numpy_sum(a)) <= 1e-9 * numpy_sum(a)
    per = {
        "loop": ns_per_element(loop_sum, xs, n),
        "generator": ns_per_element(gen_sum, xs, n),
        "numpy": ns_per_element(numpy_sum, a, n),
        "np.dot": ns_per_element(numpy_dot, a, n),
    }
    print(
        f"{n:>12,} {per['loop']:>9.2f} {per['generator']:>10.2f}"
        f" {per['numpy']:>8.2f} {per['np.dot']:>8.2f}"
    )
    rows += [(method, n, ns) for method, ns in per.items()]

names = {
    "loop": "Python loop",
    "generator": "generator",
    "numpy": "(a * a).sum()",
    "np.dot": "np.dot(a, a)",
}
with open("ch2_3_speed.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["method", "n", "ns_per_element"])
    writer.writerows((names[m], n, f"{ns:.3f}") for m, n, ns in rows)
