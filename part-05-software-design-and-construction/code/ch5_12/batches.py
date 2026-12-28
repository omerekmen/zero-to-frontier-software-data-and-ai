"""The door is too narrow: one run of all tests takes hours. So we let in several at once."""

import csv
import random
from pathlib import Path

TABLE = Path(__file__).parent / "history" / "door.csv"


def runs_for_each(batch: int, bad: float) -> float:
    """Test all together. If this is red, test every single one of them."""
    if batch == 1:
        return 1.0
    return 1 / batch + 1 - (1 - bad) ** batch


def best(bad: float) -> int:
    return min(range(1, 101), key=lambda batch: runs_for_each(batch, bad))


def halves(changes: list[bool]) -> int:
    """If a batch is red, cut it in the middle, until the culprits stand alone."""
    if len(changes) == 1 or all(changes):
        return 1
    middle = len(changes) // 2
    return 1 + halves(changes[:middle]) + halves(changes[middle:])


def dice(batch: int, bad: float, rounds: int = 20_000) -> float:
    """Runs for each change, if we cut red batches in halves."""
    rng = random.Random(512)
    drawn = ([rng.random() >= bad for _ in range(batch)] for _ in range(rounds))
    return sum(halves(changes) for changes in drawn) / (rounds * batch)


def main() -> None:
    print("one change in …   best batch   runs for 100 changes   with halves")
    for one_in in (10, 20, 50, 100, 200):
        size = best(1 / one_in)
        alone, cut = runs_for_each(size, 1 / one_in), dice(size, 1 / one_in)
        print(f"{one_in:8} is bad{size:13}{100 * alone:23.0f}{100 * cut:14.0f}")

    print("\nthe compiler of Rust: changes, runs that let them in, changes in one run")
    with TABLE.open(newline="") as file:
        for row in csv.DictReader(file):
            changes, runs = int(row["changes"]), int(row["runs"])
            if int(row["year"]) % 2 == 0:
                part = int(row["in_batches"]) / changes
                print(f"{row['year']}{changes:8,}{runs:8,}{changes / runs:7.1f}"
                      f"   {part:.0%} came in a batch, half of the batches had"
                      f" {float(row['median']):g} or more")  # fmt: skip


if __name__ == "__main__":
    main()
