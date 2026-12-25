"""Who needs which part of an order? A real shop program, Saleor 3.23.50 of November 2026."""

import csv
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
HOME = ("order", "graphql/order")  # the home of the class, and its screens


def load() -> tuple[list[str], dict[str, set[str]]]:
    """All fields of the class, and the fields that each part of the program reads."""
    readers: defaultdict[str, set[str]] = defaultdict(set)
    with open(HERE / "shop.csv") as file:
        for row in csv.DictReader(file):
            readers[row["part"]].add(row["field"])
    fields = readers.pop("(class)")
    return sorted(fields), dict(readers)


def main() -> None:
    fields, readers = load()
    print(f"the class Order has {len(fields)} fields")
    at_home = set().union(*(readers[part] for part in HOME))
    print(f"{len(at_home):3} of them are read at home")
    others = {part: read for part, read in readers.items() if part not in HOME}
    for part, read in sorted(others.items(), key=lambda item: -len(item[1])):
        if len(read) > 2:
            print(f"{len(read):3} {part}")
    outside = set().union(*others.values())
    common = [name for name in outside if sum(name in r for r in others.values()) > 1]
    print(f"{len(outside):3} fields are read by others, {len(common)} by more than one")
    print(
        f"tax and payment have in common: {sorted(others['tax'] & others['payment'])}"
    )


if __name__ == "__main__":
    main()
