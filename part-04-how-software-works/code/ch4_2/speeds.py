"""The same price in Python: how long does one call of fare() take?"""

import os
import statistics
import subprocess
import sys
import time


def fare(km: int) -> int:
    return 325 + 95 * km


def call(prices: int) -> None:
    for km in range(prices):
        fare(km)


def main() -> None:
    call(100_000)  # Python looks at a function while it runs, and then makes it faster
    rounds = []
    for _ in range(15):
        start = time.perf_counter()
        call(1_000_000)
        rounds.append((time.perf_counter() - start) * 1000)  # ns for one price
    jit = os.environ.get("PYTHON_JIT") == "1"
    name = "Python with its new compiler" if jit else "Python"
    print(f"{'':9}{name:28}{statistics.median(rounds):8.2f} ns", flush=True)


if len(sys.argv) == 2:
    call(int(sys.argv[1]))  # for count.sh
else:
    main()
    if "PYTHON_JIT" not in os.environ:
        subprocess.run([sys.executable, __file__], env={"PYTHON_JIT": "1"}, check=True)
