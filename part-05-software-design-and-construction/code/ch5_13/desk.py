"""How much has it read, until it has finished? In every round, it reads the whole talk from the beginning."""

import csv
from pathlib import Path

BEGINNING = 15_000  # tokens: its instructions, our page, the first files
ROUND = 1_500  # what one wish and one answer add
DESK = 1_000_000


def on_the_desk(rounds: int) -> int:
    return BEGINNING + ROUND * rounds


def read(rounds: int) -> int:
    """The sum over all rounds. It grows with the square."""
    return sum(on_the_desk(before) for before in range(rounds))


def main() -> None:
    print("rounds   on the desk at the end   read altogether")
    for rounds in (10, 20, 40, 80, 160):
        print(f"{rounds:6}{on_the_desk(rounds):25,}{read(rounds):18,}")
    print(f"\none talk with 80 rounds:      {read(80):10,}")
    print(f"four talks with 20 rounds:    {4 * read(20):10,}")

    print("\nThe code of whole programs, if four letters are one token:")
    with (Path(__file__).parent / "history" / "sizes.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            tokens = int(row["letters"]) / 4
            print(
                f"{row['program']:13}{tokens / 1e6:5.1f} million tokens, {tokens / DESK:3.1f} desks"
            )


if __name__ == "__main__":
    main()
