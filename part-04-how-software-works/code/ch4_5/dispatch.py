"""Twenty riders and twenty free drivers. Does everybody get a car?"""

import asyncio
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from threading import Lock


def ask_price() -> None:
    """The pause stands for a question to the price service."""
    time.sleep(0.002)


class Fleet:
    def __init__(self, drivers: list[str], ask: Callable[[], None] = ask_price) -> None:
        self.drivers = drivers
        self.ask = ask
        self.rides: dict[str, str] = {}  # driver: rider
        self.lock = Lock()

    def careless(self, rider: str) -> str | None:
        for driver in self.drivers:
            if driver not in self.rides:  # look
                self.ask()
                self.rides[driver] = rider  # act
                return driver
        return None

    def patient(self, rider: str) -> str | None:
        with self.lock:
            return self.careless(rider)

    def quick(self, rider: str) -> str | None:
        self.ask()  # everything slow comes first
        with self.lock:
            for driver in self.drivers:
                if driver not in self.rides:
                    self.rides[driver] = rider
                    return driver
        return None


async def careless_task(fleet: Fleet, rider: str) -> str | None:
    """The careless way once more, this time as a task in an event loop."""
    for driver in fleet.drivers:
        if driver not in fleet.rides:
            await asyncio.sleep(0.002)
            fleet.rides[driver] = rider
            return driver
    return None


async def all_tasks(fleet: Fleet, riders: list[str]) -> list[str | None]:
    return await asyncio.gather(*(careless_task(fleet, rider) for rider in riders))


if __name__ == "__main__":
    riders = [f"rider {number}" for number in range(20)]
    for way in Fleet.careless, Fleet.patient, Fleet.quick:
        fleet = Fleet([f"driver {number}" for number in range(20)])
        with ThreadPoolExecutor(20) as threads:
            begin = time.perf_counter()
            answers = list(threads.map(partial(way, fleet), riders))
            took = (time.perf_counter() - begin) * 1000
        print(
            f"{way.__name__:9} {len(set(answers)):2} different drivers, {took:4.1f} ms"
        )
    fleet = Fleet([f"driver {number}" for number in range(20)])
    answers = asyncio.run(all_tasks(fleet, riders))
    print(f"careless tasks: {len(set(answers))} different driver")
