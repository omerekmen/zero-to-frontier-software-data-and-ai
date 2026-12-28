"""How quickly does a true picture get old? Nine programs, year after year."""

import csv
from collections import defaultdict
from pathlib import Path
from statistics import fmean
from typing import NamedTuple

type Arrows = set[tuple[str, str]]
type Years = dict[int, Arrows]


class Age(NamedTuple):
    missing: float  # this share of today's arrows is not on the old picture
    gone: float  # this share of the old picture is not there any more


def read() -> dict[str, Years]:
    programs: dict[str, Years] = defaultdict(lambda: defaultdict(set))
    with (Path(__file__).parent / "aging" / "arrows.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            for year in row["years"].split():
                programs[row["program"]][int(year)].add((row["from"], row["to"]))
    return programs


def compare(old: Arrows, new: Arrows) -> Age:
    return Age(len(new - old) / len(new), len(old - new) / len(old))


def after(years: Years, wait: int) -> Age | None:
    """The mean over all pairs of pictures with so many years in between."""
    ages = [
        compare(years[y], years[y + wait]) for y in list(years) if y + wait in years
    ]
    return Age(*map(fmean, zip(*ages, strict=True))) if ages else None


def main() -> None:
    programs = read()
    print(f"{len(programs)} programs, the mean over all of them\n")
    print("the picture is     not on it yet     not true any more")
    for wait in (1, 2, 3, 5, 7):
        ages = [age for years in programs.values() if (age := after(years, wait))]
        missing, gone = map(fmean, zip(*ages, strict=True))
        old = f"{wait} year{'s' if wait > 1 else ''} old"
        print(f"  {old:12}{missing:13.0%}{gone:21.0%}     ({len(ages)} programs)")
    print("\nthe oldest picture and the newest program")
    for name, years in sorted(programs.items()):
        first, last = min(years), max(years)
        missing, gone = compare(years[first], years[last])
        arrows = f"{len(years[first])} -> {len(years[last])} arrows"
        shares = f"{missing:6.0%} missing{gone:6.0%} gone"
        print(f"  {name:13}{first} -> {last}{arrows:>21}{shares}")


if __name__ == "__main__":
    main()
