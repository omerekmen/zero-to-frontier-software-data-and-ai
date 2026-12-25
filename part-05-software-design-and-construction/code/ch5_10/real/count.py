"""Reads the descriptions that fetch.sh has fetched, and writes real.csv and real/found.txt."""

import csv
import json
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

from compat import Guard, Json, operations


def read(folder: Path, name: str) -> Json:
    api: Json = json.loads((folder / f"{name}.json").read_text())
    return api


def main(folder: Path) -> None:
    rows = []
    for who in ("github", "stripe"):
        days = sorted(path.stem for path in folder.glob(f"{who}-20*.json"))
        for old, new in pairwise(days):
            apis = read(folder, old), read(folder, new)
            marks = Counter(note.mark for note in Guard(*apis).look())
            doors = [len(operations(api)) for api in apis]
            since, until = (day.removeprefix(f"{who}-") for day in (old, new))
            rows.append([who, since, until, *doors, marks["+"], marks["?"], marks["!"]])
    with (HERE.parent / "real.csv").open("w", newline="") as file:
        write = csv.writer(file, lineterminator="\n")
        write.writerow(
            [
                "who",
                "since",
                "until",
                "doors_before",
                "doors",
                "more",
                "depends",
                "breaks",
            ]
        )
        write.writerows(rows)
    versions = read(folder, "github-2026-12-22"), read(folder, "github-new")
    found = [
        f"{note.mark} {note.where}: {note.text}" for note in Guard(*versions).look()
    ]
    (HERE / "found.txt").write_text("\n".join(found) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
