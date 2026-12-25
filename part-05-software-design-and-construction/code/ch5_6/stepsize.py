"""How large should a step be? A calculation, and the same with dice."""

import csv
import math
import random

from nights import HERE

LINES = 200  # so many lines have to change
WRONG = 0.01  # one changed line in a hundred is wrong
LOOK = 1.0  # minutes for one suspicious line, when the tests are red
TESTS = {"2 seconds": 1 / 30, "1 minute": 1.0, "10 minutes": 10.0}


def search(step: int) -> float:
    """If you look at one line after the other: where do you find the last mistake?"""
    right = 1 - WRONG
    return step - right * (1 - right**step) / WRONG


def minutes(step: int, test: float) -> float:
    """For all steps together: run the tests, and look for the mistakes."""
    return LINES / step * (test + search(step) * LOOK)


def rule(test: float) -> float:
    """The formula of the chapter."""
    return math.sqrt(2 * test / (WRONG * LOOK))


def play(step: int, test: float, dice: random.Random) -> float:
    """The same with dice."""
    spent = 0.0
    for _ in range(LINES // step):
        wrong = [line for line in range(1, step + 1) if dice.random() < WRONG]
        spent += test + (wrong[-1] if wrong else 0) * LOOK
    return spent


def main() -> None:
    dice = random.Random(5)
    sizes = [1, 2, 5, 10, 20, 50, 100, 200]
    print("changed lines in a step " + "".join(f"{size:6}" for size in sizes))
    rows = []
    for name, test in TESTS.items():
        line = [minutes(size, test) for size in sizes]
        thrown = [sum(play(n, test, dice) for _ in range(5000)) / 5000 for n in sizes]
        print(f"tests take {name:13}" + "".join(f"{m:6.0f}" for m in line))
        print(" " * 15 + "with dice" + "".join(f"{m:6.0f}" for m in thrown))
        best = min(range(1, 201), key=lambda n: minutes(n, test))
        print(
            f"  best: {best} lines and {minutes(best, test):.0f} minutes, "
            f"formula: {rule(test):.1f} lines"
        )
        rows += [(name, n, round(minutes(n, test), 1)) for n in range(1, 201)]
    with open(HERE / "stepsize.csv", "w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerows([("tests", "step", "minutes"), *rows])


if __name__ == "__main__":
    main()
