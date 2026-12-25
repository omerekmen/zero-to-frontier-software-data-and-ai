"""Three people count the rides of the same Friday."""

import csv
from collections import Counter
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).parent
type Row = dict[str, str]

# What is a ride? How many of them are in this row?
PEOPLE: dict[str, tuple[str, Callable[[Row], int]]] = {
    "Maya": ("every tap on the button", lambda row: 1),
    "Ben": ("every time that a guest gets into a car", lambda row: bool(row["got_in"])),
    "Marta": ("every payment that has to come in", lambda row: int(row["payers"] or 0)),
}


def load() -> list[Row]:
    with open(HERE / "friday.csv") as file:
        return list(csv.DictReader(file))


def busy(rows: list[Row], rides: Callable[[Row], int]) -> int:
    """How many drivers have ten rides or more?"""
    count: Counter[str] = Counter()
    for row in rows:
        if row["driver"]:
            count[row["driver"]] += rides(row)
    return sum(number >= 10 for number in count.values())


def main() -> None:
    rows = load()
    money = sum(int(row["cents"] or 0) for row in rows)
    print("       rides  average  bonus for")
    for name, (meaning, rides) in PEOPLE.items():
        number = sum(map(rides, rows))
        average = money / number / 100
        drivers = busy(rows, rides)
        print(f"{name:5} {number:6,} {average:8.2f} {drivers:3} drivers   {meaning}")


if __name__ == "__main__":
    main()
