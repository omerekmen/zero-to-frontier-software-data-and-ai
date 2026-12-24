"""python3.15 pack.py log.txt pytest.csv: one line for every change."""

import csv
import sys
from pathlib import Path


def short(file: str) -> str:
    """src/_pytest/mark/__init__.py becomes mark."""
    return (
        file[len("src/_pytest/") : -len(".py")]
        .removesuffix("/__init__")
        .replace("/", ".")
    )


if __name__ == "__main__":
    changes = Path(sys.argv[1]).read_text().split("@")[1:]
    with Path(sys.argv[2]).open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("date", "modules"))
        for change in changes:
            date, *names = change.split()
            writer.writerow((date, " ".join(sorted(map(short, names)))))
