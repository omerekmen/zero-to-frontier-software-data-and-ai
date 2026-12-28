"""Measure the histories of six real programs. It needs clones of them, see the README.

python3.15 measure.py CLONES stale|merged|notes|door

This program reads the histories, and never starts anything in them. It writes a table
next to itself. The other programs of this chapter only read these tables.
"""

import csv
import random
import re
import subprocess
import sys
from bisect import bisect_right
from collections import defaultdict
from collections.abc import Iterable
from itertools import islice
from pathlib import Path
from statistics import median

HERE = Path(__file__).parent
# the newest commit on the main line of each program, as we have found it
NEWEST = {
    "cargo": "547f5f31a464845475af9b51faf3260e3c292762",
    "numpy": "506924f675cf461a8a87626f849f687a7a075899",
    "scikit-learn": "d7914e80432c3d0ae44911ab67b4aeb0e3c2d391",
    "pandas": "e398c4f39b69f77267604d3497d8a5d25175c459",
    "django": "bb4be85f88aa6535bcebf2cf2f7ea5661d8b45b5",
    "rust": "8ef94ed76b11b93ad5dd7fd369b63cd6cd24ac17",
}
SINCE = "2023-01-01"
DAY = 24 * 60 * 60
DAYS = (1, 2, 4, 7, 14, 30, 60, 90, 180, 365)
MACHINE = re.compile(r"(\[bot\]|-bot)$")
LIST = re.compile(r"whats_?new|CHANGELOG\.md$|/release/")
NOTE = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")
DATED = re.compile(r"\bTODO ?\(\s*v?\d+\.\d+\s*\)")
CODE = ("*.py", "*.pyx", "*.rs", "*.c", "*.h", "*.cpp", "*.src")

type Row = Iterable[object]


def git(folder: Path, *args: str, given: str | None = None) -> str:
    """One question to Git. It may answer with a 1, for example if grep finds nothing."""
    done = subprocess.run(
        ["git", "-C", str(folder), *args],
        input=given,
        capture_output=True,
        check=False,
        encoding="utf-8",
        errors="replace",
    )
    if done.returncode not in (0, 1):
        raise RuntimeError(done.stderr)
    return done.stdout


def main_line(folder: Path) -> list[tuple[str, int]]:
    """All commits of the main line with their times, the oldest one first."""
    form = ("--first-parent", "--format=%H %ct")
    lines = git(folder, "log", *form, NEWEST[folder.name]).splitlines()[::-1]
    result: list[tuple[str, int]] = []
    for line in lines:
        commit, time = line.split()
        earlier = result[-1][1] if result else 0
        result.append((commit, max(int(time), earlier)))  # a clock may go wrong
    return result


def by_people(folder: Path, commit: str) -> bool:
    """Machines change version numbers every night. They are not in our way."""
    names = git(folder, "log", "--format=%an", "--no-merges", f"{commit}^1..{commit}")
    return any(not MACHINE.search(name) for name in names.splitlines())


def size(folder: Path, commit: str) -> int:
    """How many lines have come or gone?"""
    lines = git(folder, "diff", "--numstat", f"{commit}^1", commit).splitlines()
    return sum(int(n) for line in lines for n in line.split("\t")[:2] if n != "-")


def date(folder: Path, commit: str) -> str:
    return git(folder, "log", "-1", "--format=%cs", commit).strip()


def letter(answer: str) -> str:
    """. it fits, x it does not, l only in the list of news, L there and elsewhere."""
    clean, _tree, *files = answer.split("\0")
    if clean == "1":
        return "."
    lists = [bool(LIST.search(file)) for file in files]
    return "x" if not any(lists) else "l" if all(lists) else "L"


def fits(folder: Path, questions: list[str]) -> str:
    """One letter for every question. If Git itself falls over one, this is a ?"""
    form = ("--write-tree", "--stdin", "--name-only", "--no-messages")
    try:
        answer = git(folder, "merge-tree", *form, given="\n".join(questions) + "\n")
    except RuntimeError:
        alone = len(questions) == 1
        return "?" if alone else "".join(fits(folder, [q]) for q in questions)
    return "".join(letter(part) for part in answer.split("\0\0")[:-1])


def stale(folder: Path) -> Iterable[Row]:
    """Would this change still fit if its author had begun k days before?"""
    line = main_line(folder)
    commits, times = [c for c, _ in line], [t for _, t in line]
    start = commits.index(git(folder, "rev-list", "--first-parent", "--reverse",
                              f"--since={SINCE}", NEWEST[folder.name]).split()[0])  # fmt: skip
    places = list(range(start, len(line)))
    random.Random(512).shuffle(places)
    drawn = (n for n in places if by_people(folder, commits[n]))
    places = sorted(islice(drawn, 1_000))
    for n in places:
        before = [bisect_right(times, times[n - 1] - k * DAY) - 1 for k in DAYS]
        ways = [f"{commits[n - 1]} -- {commits[b]} {commits[n]}" for b in before]
        others = " ".join(str(n - 1 - b) for b in before)
        yield (folder.name, commits[n][:10], date(folder, commits[n]),
               size(folder, commits[n]), fits(folder, ways), others)  # fmt: skip


def merged(folder: Path) -> Iterable[Row]:
    """How old was a change when it came in? Counted from its first commit."""
    form = ("--first-parent", "--merges", f"--since={SINCE}", "--format=%H %ct")
    for line in git(folder, "log", *form, NEWEST[folder.name]).splitlines():
        commit, time = line.split()
        if by_people(folder, commit):
            own = ("--no-merges", "--format=%at", f"{commit}^1..{commit}^2")
            begun = min(map(int, git(folder, "log", *own).split()))
            days = (int(time) - begun) / DAY
            yield folder.name, commit[:10], size(folder, commit), f"{days:.2f}"


def lines_of(folder: Path, commit: str) -> list[tuple[str, str]]:
    """Every line of code, with its file."""
    found = git(folder, "grep", "-I", "-e", ".", commit, "--", *CODE).splitlines()
    parts = [line.split(":", 2) for line in found if line.startswith(commit)]
    return [(part[1], part[2].strip()) for part in parts]


def notes(folder: Path) -> Iterable[Row]:
    """How many lines of old years can still be found today, word for word?"""
    now = lines_of(folder, NEWEST[folder.name])
    today = {line for _, line in now}
    later = {(file, DATED.sub("", line)) for file, line in now if DATED.search(line)}
    for year in range(2020, 2026):
        when = (f"--before={year}-12-24", NEWEST[folder.name])
        old = git(folder, "rev-list", "--first-parent", "-n", "1", *when).strip()
        kinds: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for file, line in lines_of(folder, old):
            dated, note = DATED.search(line), NOTE.search(line)
            kind = "with a version" if dated else "a note" if note else "code"
            if kind != "code" or len(line) >= 20:
                kinds[kind].append((file, line))
        for kind, lines in kinds.items():
            gone = [(file, line) for file, line in lines if line not in today]
            put_off = sum((file, DATED.sub("", line)) in later for file, line in gone)
            yield folder.name, year, kind, len(lines), len(lines) - len(gone), put_off


def door(folder: Path) -> Iterable[Row]:
    """How many changes came into the compiler of Rust with one run of all its tests?"""
    form = ("--first-parent", "--since=2016-01-01", "--format=%cs%x01%s%x01%b%x00")
    years: dict[str, list[int]] = defaultdict(list)
    for entry in git(folder, "log", *form, NEWEST[folder.name]).split("\0")[:-1]:
        day, title, text = entry.strip("\n").split("\x01")
        if title.startswith("Auto merge of"):
            batch = re.search(r"Rollup of (\d+) pull requests?", text)
            years[day[:4]].append(int(batch[1]) if batch else 1)
    for year, sizes in sorted(years.items()):
        batches = [n for n in sizes if n > 1]
        yield (year, len(sizes), sum(sizes), len(batches), sum(batches),
               median(batches), max(batches))  # fmt: skip


JOBS = {
    "stale": (stale, ("cargo", "numpy", "scikit-learn", "pandas"),
              "program,commit,day,lines,seen,others"),
    "merged": (merged, ("cargo", "numpy"), "program,commit,lines,days"),
    "notes": (notes, ("cargo", "django", "numpy", "scikit-learn", "pandas"),
              "program,year,kind,lines,left,put_off"),
    "door": (door, ("rust",), "year,runs,changes,batches,in_batches,median,largest"),
}  # fmt: skip


def main() -> None:
    clones, name = Path(sys.argv[1]), sys.argv[2]
    job, programs, head = JOBS[name]
    rows = [row for program in programs for row in job(clones / program)]
    with (HERE / f"{name}.csv").open("w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow(head.split(","))
        table.writerows(rows)
    print(f"{name}.csv: {len(rows)} rows")


if __name__ == "__main__":
    main()
