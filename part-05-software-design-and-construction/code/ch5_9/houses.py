"""How many programs is a program? Twelve open ones, counted from the files that start them."""

import csv
from collections import Counter, defaultdict
from pathlib import Path


def count() -> dict[str, tuple[int, int, int]]:
    """For every project: its own programs, how many of them run, and what others have made."""
    own: dict[str, Counter[str]] = defaultdict(Counter)
    others: Counter[str] = Counter()
    with Path(__file__).with_name("houses.csv").open() as file:
        for row in csv.DictReader(file):
            if row["whose"] == "own":
                own[row["project"]][row["program"]] += 1
            else:
                others[row["project"]] += 1
    numbers = {
        name: (len(programs), programs.total(), others[name])
        for name, programs in own.items()
    }
    return dict(sorted(numbers.items(), key=lambda item: (sum(item[1][1:]), item[1])))


def main() -> None:
    print("project     own programs  running  from others  together")
    for name, (programs, running, others) in count().items():
        print(f"{name:12}{programs:12}{running:9}{others:13}{running + others:10}")


if __name__ == "__main__":
    main()
