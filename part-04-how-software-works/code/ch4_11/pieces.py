"""Sorts a file that is larger than the memory which the program may use.

Usage: python pieces.py all FILE, or python pieces.py pieces FILE. Without words, it makes a
file with four million rides, and compares both."""

import heapq
import random
import resource
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from itertools import islice, pairwise
from pathlib import Path

PIECE = 200_000  # so many lines may be in the memory at once


def all_at_once(source: Path, goal: Path) -> None:
    with source.open() as lines, goal.open("w") as out:
        out.writelines(sorted(lines))


def in_pieces(source: Path, goal: Path) -> None:
    with source.open() as lines, tempfile.TemporaryDirectory(dir=goal.parent) as folder:
        pieces: list[Iterator[str]] = []
        while piece := sorted(islice(lines, PIECE)):
            path = Path(folder, str(len(pieces)))
            path.write_text("".join(piece))
            pieces.append(path.open())
        with goal.open("w") as out:
            out.writelines(heapq.merge(*pieces))  # holds one line of each piece


def is_sorted(path: Path) -> bool:
    with path.open() as lines:
        return all(before <= after for before, after in pairwise(lines))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        way = {"all": all_at_once, "pieces": in_pieces}[sys.argv[1]]
        source = Path(sys.argv[2])
        begin = time.perf_counter()
        way(source, source.with_suffix(".sorted"))
        seconds = time.perf_counter() - begin
        memory = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e3
        print(f"{sys.argv[1]:7} {seconds:5.1f} s, and {memory:4.0f} MB of memory")
    else:
        dice = random.Random(1)
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, "rides.txt")
            with file.open("w") as out:
                for number in range(4_000_000):
                    out.write(f"{dice.randrange(10**9):09} ride {number}\n")
            print(f"a file of {file.stat().st_size / 1e6:.0f} MB")
            for name in "all", "pieces":
                subprocess.run([sys.executable, __file__, name, file], check=True)
                assert is_sorted(file.with_suffix(".sorted"))
