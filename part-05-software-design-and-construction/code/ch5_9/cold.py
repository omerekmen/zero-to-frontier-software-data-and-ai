"""A cook who sleeps if nobody orders. How many guests have to wake him up?"""

import csv
import subprocess
import sys
import tempfile
from collections.abc import Callable
from itertools import pairwise
from math import exp
from pathlib import Path
from time import perf_counter

from rides.road import Far

HERE = Path(__file__).parent
FRIDAY = HERE.parent / "ch5_7" / "friday.csv"
PATIENCE = 10  # after so many minutes without an order, he goes to sleep
DAY = 24 * 60


def orders() -> list[int]:
    """The minutes of all 1,157 wishes of the Friday in chapter 5.7."""
    with FRIDAY.open() as file:
        times = [row["asked"].split(":") for row in csv.DictReader(file)]
    return sorted(int(hour) * 60 + int(minute) for hour, minute in times)


def asleep(times: list[int]) -> int:
    """The first guest wakes him up, and everybody who comes after a long pause."""
    pauses = [later - time for time, later in pairwise(times)]
    return 1 + sum(pause > PATIENCE for pause in pauses)


def middle(job: Callable[[], object], rounds: int) -> float:
    times = []
    for _ in range(rounds):
        start = perf_counter()
        job()
        times.append((perf_counter() - start) * 1000)
    return sorted(times)[rounds // 2]


def times() -> None:
    """One question to a cook who is awake, and one to a cook who has to come first."""
    with tempfile.TemporaryDirectory() as folder:
        command = [sys.executable, "-m", "rides.village", "billing", "0", folder]
        with subprocess.Popen(
            command, cwd=HERE, stdout=subprocess.PIPE, text=True
        ) as house:
            assert house.stdout
            awake = Far(int(house.stdout.readline()))
            comes = [sys.executable, "cook.py", "4.2"]
            print(f"awake        {middle(lambda: awake.price(4.2), 1001):8.2f} ms")
            called = middle(
                lambda: subprocess.run(
                    comes, cwd=HERE, check=True, stdout=subprocess.DEVNULL
                ),
                21,
            )
            print(f"comes first  {called:8.2f} ms")
            house.kill()


def main() -> None:
    friday = orders()
    print("orders a day   wake him up          if they came evenly")
    for part in (1, 3, 10, 30, 100):
        some = friday[::part]
        share = asleep(some) / len(some)
        evenly = exp(-len(some) * PATIENCE / DAY)
        print(f"{len(some):12,} {asleep(some):6} = {share:6.1%} {evenly:20.1%}")


if __name__ == "__main__":
    times() if sys.argv[1:] == ["times"] else main()
