"""Chapter 2.2: checks for the answer sketches to the exercises."""

import json
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

from ch2_2_classes import Standardizer

# Exercise 1: remove duplicates, keep first-seen order
tokens = ["the", "cat", "the", "mat", "cat", "on"]
print(
    "1.",
    list(dict.fromkeys(tokens)),
    "| set loses the order:",
    len(set(tokens)),
    "items",
)

# Exercise 2: JSON and the types it does not have
print("2. tuple round trip:", json.loads(json.dumps({"shape": (150, 4)})))
try:
    json.dumps({"labels": {"cat", "dog"}})
except TypeError as err:
    print("   set:", err)


# Exercise 3: refuse to transform before fit
class SafeStandardizer(Standardizer):
    def __init__(self) -> None:
        super().__init__()
        self.fitted = False

    def fit(self, xs: list[float]) -> "SafeStandardizer":  # type: ignore[override]
        super().fit(xs)
        self.fitted = True
        return self

    def transform(self, x: float) -> float:
        if not self.fitted:
            raise RuntimeError("call fit() before transform()")
        return super().transform(x)


try:
    SafeStandardizer().transform(1.0)
except RuntimeError as err:
    print("3.", err)
print("   after fit:", SafeStandardizer().fit([1.0, 3.0]).transform(3.0))


# Exercise 4: a generator object is used up after one epoch
def batches(n: int, size: int) -> Iterator[list[int]]:
    for start in range(0, n, size):
        yield list(range(start, min(start + size, n)))


once = batches(10, 4)
print("4. reused generator:", [len(list(once)) for _ in range(2)], "batches per epoch")
print(
    "   fresh each epoch:",
    [len(list(batches(10, 4))) for _ in range(2)],
    "batches per epoch",
)

# Exercise 5: what mypy says
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "ex5.py"
    path.write_text("def double(x: int) -> str:\n    return x * 2\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "mypy", "--no-error-summary", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    print("5.", result.stdout.strip().replace(str(path), "ex5.py"))

# Exercise 7: 70% pure Python, 30% in NumPy that releases the GIL, two cores
python_part, numpy_part = 0.7, 0.3
threads = python_part + numpy_part / 2
print(f"7. two threads: time {threads:.2f} of serial, speed-up {1 / threads:.2f}x")
