"""How large may an aggregate be? The more guests share one, the more often they disturb each other."""

import csv
import random
from heapq import heappop, heappush
from pathlib import Path

HERE = Path(__file__).parent
LOOK = 0.05  # seconds from looking to writing
SECONDS = 600
TOO_MANY = 1_000  # if so many people are waiting at once, we give up
SIZES = {"the whole city": 1, "a district": 10, "a car": 300}
CROWDS = [1, 2, 5, 10, 15, 18, 19, 25, 50, 100, 200]  # requests per second in the city


def evening(groups: int, crowd: float, dice: random.Random) -> float | None:
    """How often does a guest have to try? None if more and more people are waiting."""
    written = [0.0] * groups  # when was each group changed for the last time?
    waiting: list[
        tuple[float, float, int]
    ] = []  # when they write, when they have looked
    guests, tries, now = 0, 0, dice.expovariate(crowd)
    while now < SECONDS or waiting:
        if now < SECONDS and (not waiting or now < waiting[0][0]):
            guests += 1
            heappush(waiting, (now + LOOK, now, dice.randrange(groups)))
            now += dice.expovariate(crowd)
            if len(waiting) > TOO_MANY:
                return None
            continue
        write, look, group = heappop(waiting)
        tries += 1
        if written[group] > look:  # somebody was faster, so look again
            heappush(waiting, (write + LOOK, write, group))
        else:
            written[group] = write
    return tries / guests


def main() -> None:
    dice = random.Random(5)
    rows = []
    print("requests per second" + "".join(f"{crowd:6}" for crowd in CROWDS))
    for name, groups in SIZES.items():
        tries = [evening(groups, crowd, dice) for crowd in CROWDS]
        shown = [f"{number:6.2f}" if number else "     -" for number in tries]
        print(f"{name:19}" + "".join(shown))
        rows += [(name, *pair) for pair in zip(CROWDS, tries, strict=True)]
    print(f"one group can be changed at most {1 / LOOK:.0f} times in a second")
    with open(HERE / "crowd.csv", "w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(("aggregate", "requests per second", "tries"))
        writer.writerows((name, crowd, tries or "") for name, crowd, tries in rows)


if __name__ == "__main__":
    main()
