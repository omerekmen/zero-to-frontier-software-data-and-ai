"""How good are our own tests? Breaks the programs of four chapters, and runs their tests."""

import csv
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from itertools import repeat
from pathlib import Path

from mutants import Mutant, mutants

HERE = Path(__file__).parent
PROGRAMS = {
    "ch5_2": ("test_clean.py", ["invoice.py"]),
    "ch5_3": ("test_principles.py", ["parts/*.py"]),
    "ch5_4": ("test_patterns.py", ["week/*.py", "states.py"]),
    "ch5_5": ("test_testing.py", ["split/round_4.py", "mutants.py"]),
}
PYTEST = [sys.executable, "-B", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider"]
run = partial(subprocess.run, check=False, capture_output=True, timeout=60)


def red(folder: Path, tests: str) -> bool:
    try:
        return run([*PYTEST, tests], cwd=folder).returncode != 0
    except subprocess.TimeoutExpired:
        return True  # a program that never ends is noticed, too


def who_notices(chapter: str, file: Path, mutant: Mutant) -> str:
    """The old tests, the new ones that we have written for this chapter, or nobody."""
    with tempfile.TemporaryDirectory() as folder:
        for neighbour in HERE.parent.glob("ch5_*"):
            if neighbour.name != chapter:
                Path(folder, neighbour.name).symlink_to(neighbour)
        copy = Path(folder, chapter)
        shutil.copytree(HERE.parent / chapter, copy)
        (copy / file).write_text(mutant.program)
        if red(copy, PROGRAMS[chapter][0]):
            return "old tests"
        more = HERE / "more" / f"test_{chapter[2:]}.py"
        if more.exists():
            shutil.copy(more, copy / "test_more.py")
            if red(copy, "test_more.py"):
                return "new tests"
        return "nobody"


def broken(chapter: str) -> list[tuple[Path, Mutant]]:
    """Every mistake in every file, one after the other."""
    home = HERE.parent / chapter
    files = sorted(file for name in PROGRAMS[chapter][1] for file in home.glob(name))
    return [(f.relative_to(home), m) for f in files for m in mutants(f.read_text())]


def main() -> None:
    rows = []
    for chapter in PROGRAMS:
        files, mistakes = zip(*broken(chapter), strict=True)
        with ThreadPoolExecutor(2) as pool:
            seen = list(pool.map(who_notices, repeat(chapter), files, mistakes))
        print(f"{chapter}: {seen.count('old tests')} of {len(seen)} mistakes noticed")
        results = list(zip(files, mistakes, seen, strict=True))
        for file, m, who in sorted(results, key=lambda row: row[2], reverse=True):
            if who != "old tests":
                print(f"  {file!s:14} {m.old[:42]:42} {m!s:12} {who}")
        rows += [(chapter, file, m.old, m.new, who) for file, m, who in results]
    with open(HERE / "nets.csv", "w", newline="") as out:
        csv.writer(out).writerows([("chapter", "file", "old", "new", "who"), *rows])


if __name__ == "__main__":
    main()
