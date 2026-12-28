"""How quickly does a change stop fitting, while it waits? 4,000 real ones."""

import csv
from pathlib import Path
from statistics import median
from typing import NamedTuple

HISTORY = Path(__file__).parent / "history"
DAYS = (1, 2, 4, 7, 14, 30, 60, 90, 180, 365)
SIZES = ((1, 10), (11, 100), (101, 1_000), (1_001, 10**9))
NO_MORE_LIST = "2024-10-17"  # since then, scikit-learn has one file for each change


class Change(NamedTuple):
    program: str
    commit: str
    day: str
    lines: int
    seen: str  # one letter for each number of days, see history/measure.py
    others: str  # so many changes of others came in while this one waited

    def misfit(self, days: int) -> bool:
        return self.seen[DAYS.index(days)] != "."

    def hits_the_list(self, days: int) -> bool:
        return self.seen[DAYS.index(days)] in "lL"


def changes() -> list[Change]:
    with (HISTORY / "stale.csv").open(newline="") as file:
        rows = list(csv.reader(file))[1:]
    return [Change(p, c, day, int(n), seen, many) for p, c, day, n, seen, many in rows]


def of_100(answers: list[bool]) -> int:
    return round(100 * sum(answers) / len(answers))


def row(name: str, found: list[Change]) -> str:
    numbers = (of_100([change.misfit(days) for change in found]) for days in DAYS)
    return f"{name:19}" + "".join(f"{number:5}" for number in numbers)


def size(low: int, high: int) -> str:
    return f"{low:,} to {high:,} lines" if high < 10**9 else "even more"


def main() -> None:
    found = changes()
    programs = {
        name: [change for change in found if change.program == name]
        for name in dict.fromkeys(change.program for change in found)
    }
    print("of 100 changes, so many do not fit any more after … days")
    print(f"{'':19}" + "".join(f"{days:5}" for days in DAYS))
    for name, own in programs.items():
        print(row(name, own))
    for low, high in SIZES:
        print(row(size(low, high), [c for c in found if low <= c.lines <= high]))

    scikit = programs["scikit-learn"]
    print("\nafter a week, of 100 changes           do not fit   meet in the list")
    for name, own in (
        ("pandas, one list for all", programs["pandas"]),
        ("scikit-learn, with one list for all", [c for c in scikit if c.day < NO_MORE_LIST]),
        ("scikit-learn, with one file for each", [c for c in scikit if c.day >= NO_MORE_LIST]),
    ):  # fmt: skip
        misfits = of_100([change.misfit(7) for change in own])
        meet = of_100([change.hits_the_list(7) for change in own])
        print(f"{name:37}{misfits:12}{meet:19}")

    with (HISTORY / "merged.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    waited = [(int(r["lines"]), float(r["days"])) for r in rows]
    print(
        f"\n{len(rows):,} changes of cargo and numpy, from the first commit to the door"
    )
    for low, high in SIZES:
        times = sorted(days for lines, days in waited if low <= lines <= high)
        print(
            f"{size(low, high):19}{len(times):6,}   half within{median(times):5.1f} days,"
            f"{of_100([days > 30 for days in times]):4} of 100 later than a month"
        )
    middle = {
        name: median(int(r["lines"]) for r in rows if r["program"] == name)
        for name in ("cargo", "numpy")
    }
    print(
        ", ".join(
            f"{name}: half have {n:g} lines or less" for name, n in middle.items()
        )
    )


if __name__ == "__main__":
    main()
