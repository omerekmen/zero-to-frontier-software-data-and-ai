"""Two real doors in four years. The numbers come from real/count.py."""

import csv
from pathlib import Path


def rows() -> list[dict[str, str]]:
    with Path(__file__).with_name("real.csv").open() as file:
        return list(csv.DictReader(file))


def main() -> None:
    print("          until       doors    more   depends   breaks")
    for row in rows():
        doors, more = int(row["doors"]), int(row["more"])
        print(
            f"{row['who']:10}{row['until']}{doors:7,}{more:8,}"
            f"{row['depends']:>10}{row['breaks']:>9}"
        )


if __name__ == "__main__":
    main()
