"""Counts the answers of CAPphrase, a quiz about words such as "likely" with 5,174 people.

Usage: python3.15 words/count.py FOLDER
(the folder `data` in a copy of https://github.com/adamkucharski/CAPphrase)

The data are by Adam Kucharski, https://doi.org/10.5281/zenodo.18750055, CC BY 4.0. This
program writes two tables: how many people gave which number to a word, and how many
chose the other word when the same two came back a few minutes later.
"""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def write(name: str, head: list[str], lines: list[list[object]]) -> None:
    with (HERE / name).open("w", newline="") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(head)
        out.writerows(lines)


def main(data: Path) -> None:
    answers = Counter(
        (row["term"].lower(), round(float(row["probability"])))
        for row in rows(data / "absolute_judgements.csv")
    )
    write(
        "answers.csv",
        ["words", "percent", "people"],
        [[*k, n] for k, n in sorted(answers.items())],
    )

    shown: dict[tuple[str, frozenset[str]], list[str]] = defaultdict(list)
    for row in rows(data / "pairwise_comparisons.csv"):
        pair = frozenset((row["term1"].lower(), row["term2"].lower()))
        shown[row["response_id"], pair].append(row["selected"].lower())
    twice = {key: chosen for key, chosen in shown.items() if len(chosen) == 2}
    people = Counter(pair for _, pair in twice)
    changed = Counter(pair for (_, pair), (one, other) in twice.items() if one != other)
    lines: list[list[object]] = [
        [*sorted(pair), n, changed[pair]] for pair, n in people.items()
    ]
    write("again.csv", ["one", "other", "people", "changed"], sorted(lines, key=str))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
