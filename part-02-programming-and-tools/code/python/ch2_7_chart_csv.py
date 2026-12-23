"""Chapter 2.7: collect the sum-of-squares timings of the saved outputs into the chart's CSV."""

import csv
import re
from pathlib import Path


def grab(path: str, key: str) -> float:
    """The first 'N ms' figure on the first line of `path` that contains `key`."""
    for line in Path(path).read_text().splitlines():
        if key in line:
            return float(re.findall(r"([\d.]+) ms", line)[0])
    raise ValueError(f"{key!r} not found in {path}")


rows = [
    ("Python loop", grab("ch2_7_sumsq_python.out", "python loop")),
    ("NumPy (a * a).sum()", grab("ch2_7_sumsq_python.out", "(a * a)")),
    ("Rust debug, index loop", grab("../rust/ch2_7/perf.out", "debug   index loop")),
    ("Rust release, index loop", grab("../rust/ch2_7/perf.out", "release index loop")),
    ("Rust release, 8 accumulators", grab("../rust/ch2_7/perf.out", "release eight")),
    (
        "Rust release, native CPU, 8 accumulators",
        grab("../rust/ch2_7/perf_native.out", "eight"),
    ),
    ("NumPy dot(a, a)", grab("ch2_7_sumsq_python.out", "dot")),
]
with Path("ch2_7_sumsq.csv").open("w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["approach", "ms"])
    writer.writerows(rows)
print(rows)
