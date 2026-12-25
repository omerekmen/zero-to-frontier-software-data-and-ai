"""How often does a wish come true, if every part is missing for a small part of the time?

A part that everybody needs has to be awake. So count the parts that one wish needs at once."""

HOURS = 24 * 365
PARTS = {  # how many of the four parts have to be awake at the same moment
    "one house": {"a car, please": 4, "we have arrived": 4},
    "four houses": {"a car, please": 3, "we have arrived": 3},
    "slips on a rail": {"a car, please": 2, "we have arrived": 1},
}


def works(parts: int, one: float) -> float:
    """All of them have to be there."""
    return one**parts


def main() -> None:
    print("every part is there for 99.9 % of the time")
    print(f"{'':18}{'a car, please':30}we have arrived")
    for house, wishes in PARTS.items():
        cells = []
        for parts in wishes.values():
            share = works(parts, 0.999)
            cells.append(f"{parts} parts, {HOURS * (1 - share):4.1f} hours a year")
        print(f"{house:18}{cells[0]:30}{cells[1]}")
    print("\nand if one wish needs many houses")
    for parts in (1, 5, 10, 30, 100):
        share = works(parts, 0.999)
        print(
            f"{parts:5} houses: {share:7.2%}, {HOURS * (1 - share):4.0f} hours a year without it"
        )


if __name__ == "__main__":
    main()
