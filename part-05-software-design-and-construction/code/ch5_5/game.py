"""Lena writes a test, and Fatma writes as little as she can to make it green."""

import csv
from collections.abc import Callable
from importlib import import_module

type Split = Callable[[int, int], list[int]]

EXAMPLES = [((10, 2), [5, 5]), ((9, 3), [3, 3, 3]), ((10, 3), [4, 3, 3])]
BILLS = [(cents, people) for people in range(1, 9) for cents in range(25)]
ROUNDS: list[Split] = [import_module(f"split.round_{n}").split for n in (1, 2, 3, 4)]


def fair(split: Split, cents: int, people: int) -> bool:
    """The rule that Lena writes in the fourth round."""
    parts = split(cents, people)
    return len(parts) == people and sum(parts) == cents and max(parts) - min(parts) <= 1


def show(split: Split, bill: tuple[int, int]) -> str:
    return f"split{bill} is {split(*bill)}"


def main() -> None:
    rows = []
    for number, split in enumerate(ROUNDS, 1):
        print(f"round {number}")
        before = ROUNDS[max(number - 2, 0)]
        if number < 4:
            bill, parts = EXAMPLES[number - 1]
            print(f"  new test:  split{bill} must be {parts}")
        else:
            bill = next(b for b in BILLS if not fair(before, *b))
            print("  new test:  a rule for every bill")
        if number > 1:
            print(f"  before:    {show(before, bill)}  red")
        assert all(split(*bill) == parts for bill, parts in EXAMPLES[:number])
        print(f"  after:     {show(split, bill)}  green")
        right = [int(fair(split, *bill)) for bill in BILLS]
        print(f"  really right for {sum(right)} of {len(BILLS)} bills")
        rows += [(number, *bill, ok) for bill, ok in zip(BILLS, right, strict=True)]
    with open("game.csv", "w", newline="") as file:
        csv.writer(file).writerows([("round", "cents", "people", "right"), *rows])


if __name__ == "__main__":
    main()
