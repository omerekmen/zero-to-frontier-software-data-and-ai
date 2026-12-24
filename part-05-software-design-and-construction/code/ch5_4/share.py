"""A million rides from a file. How often does the same word lie in memory?"""

import csv
import random
import sys
import tracemalloc
from collections.abc import Iterator

CARS = ["Renault Zoe", "Toyota Corolla", "Tesla Model 3", "Fiat 500e", "Peugeot e-208"]
KINDS = ["city", "airport"]

type Ride = tuple[str, str, str]


def lines(number: int) -> Iterator[str]:
    """The lines of a file with rides: who, in which car, and what kind of ride."""
    dice = random.Random(54)
    drivers = [f"driver-{number:03}" for number in range(200)]
    for _ in range(number):
        words = dice.choice(drivers), dice.choice(CARS), dice.choice(KINDS)
        yield ",".join(words)


def load(number: int) -> list[Ride]:
    return [(who, car, kind) for who, car, kind in csv.reader(lines(number))]


def load_and_share(number: int) -> list[Ride]:
    share = sys.intern
    rows = csv.reader(lines(number))
    return [(share(who), share(car), share(kind)) for who, car, kind in rows]


def megabytes(number: int, *, share: bool) -> tuple[float, int]:
    tracemalloc.start()
    rides = load_and_share(number) if share else load(number)
    size, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    texts = {id(text) for ride in rides for text in ride}
    return size / 1e6, len(texts)


if __name__ == "__main__":
    for share in [False, True]:
        size, texts = megabytes(1_000_000, share=share)
        name = "shared" if share else "as it comes"
        print(f"{name:12} {size:6.0f} MB   {texts:9,} texts in memory")
