"""Chapter 2.2: generators hand out values one at a time, so memory stays flat."""

import time
import tracemalloc
from collections.abc import Callable, Iterable, Iterator
from itertools import islice


def peak_kib(work: Callable[[], object]) -> float:
    """Peak memory allocated while `work` runs, in KiB."""
    tracemalloc.start()
    work()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak / 1024


def seconds(work: Callable[[], object]) -> float:
    start = time.perf_counter()
    work()
    return time.perf_counter() - start


# 1. A generator does nothing until asked, and can be used only once
squares = (x * x for x in range(4))
print(
    "1. first value:",
    next(squares),
    "| the rest:",
    list(squares),
    "| again:",
    list(squares),
)

# 2. Same sum, two ways: build a list first, or stream through a generator
n = 5_000_000


def as_list() -> int:
    return sum([x * x for x in range(n)])


def as_gen() -> int:
    return sum(x * x for x in range(n))


print(f"2. sum of squares below {n:,}: equal = {as_list() == as_gen()}")
print(
    f"   list comprehension: peak {peak_kib(as_list):9,.0f} KiB, {seconds(as_list):.2f} s"
)
print(
    f"   generator         : peak {peak_kib(as_gen):9,.0f} KiB, {seconds(as_gen):.2f} s"
)


# 3. A pipeline of generators: read -> parse -> filter -> batch
def read_lines(count: int) -> Iterator[str]:
    """Stands in for a large file read line by line."""
    for i in range(count):
        yield f"{i},{(i * 37) % 101 / 10:.1f}\n"


def parse(lines: Iterable[str]) -> Iterator[tuple[int, float]]:
    for line in lines:
        key, value = line.rstrip("\n").split(",")
        yield int(key), float(value)


def keep_above(
    rows: Iterable[tuple[int, float]], threshold: float
) -> Iterator[tuple[int, float]]:
    return (row for row in rows if row[1] > threshold)


def batched(
    rows: Iterable[tuple[int, float]], size: int
) -> Iterator[list[tuple[int, float]]]:
    it = iter(rows)
    while batch := list(islice(it, size)):
        yield batch


def run_pipeline() -> tuple[int, int, float]:
    n_batches = n_rows = 0
    total = 0.0
    for batch in batched(keep_above(parse(read_lines(1_000_000)), 5.0), 4096):
        n_batches += 1
        n_rows += len(batch)
        total += sum(value for _, value in batch)
    return n_batches, n_rows, total / n_rows


n_batches, n_rows, mean_value = run_pipeline()
print(f"3. pipeline over 1,000,000 lines: {n_rows:,} rows kept in {n_batches} batches")
print(f"   mean kept value {mean_value:.4f}, peak {peak_kib(run_pipeline):,.0f} KiB")
