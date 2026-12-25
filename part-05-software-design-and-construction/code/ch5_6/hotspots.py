"""Where is it worth tidying up? Two years of changes to the modules of pytest."""

import csv
from collections import Counter
from pathlib import Path

import _pytest

from nights import HERE

HISTORY = HERE.parent / "ch5_3" / "history" / "pytest.csv"
SOURCE = Path(_pytest.__file__).parent
SINCE = "2024-10-14"  # two years before version 9.2.0
DAY, SAVED = 8 * 60, 20  # minutes for tidying up a module, and for every later change


def modules() -> set[str]:
    """All modules of today, with the names that the history uses."""
    files = (file.relative_to(SOURCE) for file in SOURCE.rglob("*.py"))
    names = (".".join(file.with_suffix("").parts) for file in files)
    return {name.removesuffix(".__init__") for name in names}


def recent_changes() -> Counter[str]:
    """How often has every module changed? Zero counts, too."""
    with HISTORY.open() as file:
        rows = [
            row["modules"].split()
            for row in csv.DictReader(file)
            if row["date"] >= SINCE
        ]
    changes = Counter({name: 0 for name in sorted(modules())})
    changes.update(name for names in rows for name in names if name in changes)
    return changes


def main() -> None:
    changes = recent_changes()
    ranking = changes.most_common()
    total = changes.total()
    print(f"{len(changes)} modules, and {total} changes since {SINCE}")
    for top in (5, 10, 20, 40):
        share = sum(number for _, number in ranking[:top]) / total
        print(f"the first {top:2} get {share:3.0%} of the changes")
    quiet = sum(number <= 2 for number in changes.values())
    print(f"{quiet} modules have changed twice at most")
    needed = DAY / SAVED
    worth = [name for name, number in ranking if number >= needed]
    print(f"a day pays off after {needed:.0f} changes: {len(worth)} modules")
    print("  " + ", ".join(worth))
    with open(HERE / "hotspots.csv", "w", newline="") as out:
        csv.writer(out, lineterminator="\n").writerows(
            [("module", "changes"), *ranking]
        )


if __name__ == "__main__":
    main()
