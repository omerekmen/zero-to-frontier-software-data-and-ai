"""How long does a note stay in the code that says: later?"""

import csv
from collections import defaultdict
from pathlib import Path

TABLE = Path(__file__).parent / "history" / "notes.csv"
TODAY = 2026


def table() -> list[dict[str, str]]:
    with TABLE.open(newline="") as file:
        return list(csv.DictReader(file))


def left(program: str, kind: str) -> dict[int, float]:
    """Year by year: which part of the lines of that year still stands there today?"""
    rows = [r for r in table() if r["program"] == program and r["kind"] == kind]
    return {int(r["year"]): int(r["left"]) / int(r["lines"]) for r in rows}


def main() -> None:
    programs = list(dict.fromkeys(row["program"] for row in table()))
    ages = range(1, 7)
    print("of 100 notes that stood there … years ago, so many still do, word for word")
    print(f"{'':14}" + "".join(f"{age:6}" for age in ages))
    for program in programs:
        part = left(program, "a note")
        print(f"{program:14}" + "".join(f"{100 * part[TODAY - n]:6.0f}" for n in ages))

    print("\nscikit-learn   with a version   without one")
    sums: dict[str, int] = defaultdict(int)
    for age in range(1, 5):
        rows = {
            r["kind"]: r
            for r in table()
            if r["program"] == "scikit-learn" and int(r["year"]) == TODAY - age
        }
        dated, plain = rows["with a version"], rows["a note"]
        for name in ("lines", "left", "put_off"):
            sums[name] += int(dated[name])
        when = "1 year ago" if age == 1 else f"{age} years ago"
        print(
            f"{when:11} {dated['left']:>7} of {dated['lines']:>3} left"
            f" {plain['left']:>7} of {plain['lines']:>3} left"
        )
    print(f"of the {sums['lines']} with a version, {sums['put_off']} got a later one")


if __name__ == "__main__":
    main()
