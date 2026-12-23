"""Two threads let Ana and Rui swap their rides, again and again."""

import sys
import time
from dataclasses import dataclass, field
from threading import Lock, Thread


@dataclass
class Driver:
    number: int
    ride: str
    lock: Lock = field(default_factory=Lock)


def crosswise(one: Driver, other: Driver) -> None:
    with one.lock:
        ride = one.ride
        with other.lock:
            one.ride, other.ride = other.ride, ride


def in_one_order(one: Driver, other: Driver) -> None:
    """The driver with the smaller number always comes first."""
    first, second = (one, other) if one.number < other.number else (other, one)
    with first.lock, second.lock:
        one.ride, other.ride = other.ride, one.ride


if __name__ == "__main__":
    swap = in_one_order if "careful" in sys.argv else crosswise
    ana, rui = Driver(1, "airport"), Driver(2, "station")
    swaps = [0, 0]  # each thread counts only its own

    def work(me: int, one: Driver, other: Driver) -> None:
        while True:
            swap(one, other)
            swaps[me] += 1

    Thread(target=work, args=(0, ana, rui), daemon=True).start()
    Thread(target=work, args=(1, rui, ana), daemon=True).start()
    before = 0
    for second in range(1, 4):
        time.sleep(1)
        print(f"second {second}: {sum(swaps) - before:9,} swaps", flush=True)
        before = sum(swaps)
