"""Four designs of the same server, with 50 visitors who ask, and many who say nothing.

Usage: python designs.py FOLDER, with the programs that the compiler has written."""

import subprocess
import sys
import time
from pathlib import Path

PORT, TALKING, SECONDS = 8000, 50, 3
DESIGNS = {
    "threads": "a thread for each",
    "pool": "a pool of 100",
    "loop": "an event loop",
    "both": "a loop and a pool",
}


def memory(process: int) -> int:
    """What a program holds in memory, in KiB."""
    lines = Path(f"/proc/{process}/status").read_text().splitlines()
    return int(next(line for line in lines if line.startswith("VmRSS")).split()[1])


def measure(programs: Path, kind: str, silent: int) -> tuple[int, float]:
    server = subprocess.Popen([programs / "rides", kind, f"127.0.0.1:{PORT}"])
    time.sleep(0.3)
    before = memory(server.pid)
    numbers = map(str, (PORT, silent, TALKING, SECONDS))
    words: list[str | Path] = [programs / "crowd", *numbers]
    with subprocess.Popen(words, stdout=subprocess.PIPE, text=True) as crowd:
        assert crowd.stdout
        crowd.stdout.readline()  # now the silent ones are there
        time.sleep(0.5)
        each = (memory(server.pid) - before) / silent if silent else 0
        answers = int(crowd.stdout.readline())
    server.terminate()
    server.wait()
    return answers, each


if __name__ == "__main__":
    print(f"{'':20}{'silent':>8}{'answers per second':>22}{'KiB for each silent':>24}")
    for kind, name in DESIGNS.items():
        for silent in (0, 1_000, 10_000):
            answers, each = measure(Path(sys.argv[1]), kind, silent)
            print(f"{name:20}{silent:8,}{answers:22,}{each:24.1f}")
