"""How many hooks must we look at, if the wall is nearly full? Usage: python full.py [SEED]"""

import random
import sys

SIZE = 1 << 16
EMPTY = -1


def looks(hooks: list[int], number: int) -> int:
    """Until we find the number, or an empty hook."""
    place, count = number % SIZE, 1
    while hooks[place] not in (number, EMPTY):
        place, count = (place + 1) % SIZE, count + 1
    return count


def hang(hooks: list[int], number: int) -> None:
    place = number % SIZE
    while hooks[place] != EMPTY:
        place = (place + 1) % SIZE
    hooks[place] = number


if __name__ == "__main__":
    dice = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    hooks, there = [EMPTY] * SIZE, list[int]()
    print("  full   it is there   formula   it is not   formula")
    for percent in (10, 30, 50, 60, 67, 75, 80, 85, 90, 95):
        while len(there) < SIZE * percent // 100:
            there.append(dice.getrandbits(60))
            hang(hooks, there[-1])
        found = sum(looks(hooks, number) for number in there) / len(there)
        missed = sum(looks(hooks, dice.getrandbits(60)) for _ in range(SIZE)) / SIZE
        empty = 1 - percent / 100
        print(
            f"{percent:5}%{found:13.2f}{(1 + 1 / empty) / 2:10.2f}"
            f"{missed:12.2f}{(1 + 1 / empty**2) / 2:10.2f}"
        )
