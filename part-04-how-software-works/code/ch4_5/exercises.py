"""Checks the answers of the exercises 2, 3, 4, 5, 7 and 9."""

import asyncio
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from threading import Lock
from types import SimpleNamespace as World

from orders import Thread, every_order
from swap import Driver


def double(world: World) -> Thread:
    yield None
    old = world.x
    yield None
    world.x = old * 2


def add_ten(world: World) -> Thread:
    yield None
    old = world.x
    yield None
    world.x = old + 10


def double_and_add(world: World) -> list[Thread]:
    world.x = 1
    return [double(world), add_ten(world)]


def steps(*counts: int) -> Callable[[World], list[Thread]]:
    """Threads that do nothing, each with so many steps."""

    def rest(count: int) -> Thread:
        for _ in range(count):
            yield None

    return lambda world: [rest(count) for count in counts]


def ring(careful: bool) -> Callable[[World], list[Thread]]:
    """Three drivers. Everybody needs the own lock and the lock of the next one."""

    def pass_on(world: World, one: int, other: int) -> Thread:
        first, second = sorted((one, other)) if careful else (one, other)
        yield lambda: first not in world.locked
        world.locked.add(first)
        yield lambda: second not in world.locked
        world.locked.add(second)
        yield None
        world.locked -= {first, second}

    def program(world: World) -> list[Thread]:
        world.locked = set()
        return [pass_on(world, 0, 1), pass_on(world, 1, 2), pass_on(world, 2, 0)]

    return program


loads = 0
prices: dict[str, str] = {}
lock = Lock()


def load(city: str) -> str:
    global loads
    loads += 1
    time.sleep(0.01)
    return f"the prices of {city}"


def careless(city: str) -> str:
    if city not in prices:
        prices[city] = load(city)
    return prices[city]


def locked(city: str) -> str:
    with lock:
        return careless(city)


def impatient(one: Driver, other: Driver) -> bool:
    """Gives up when the second lock does not open soon."""
    with one.lock:
        time.sleep(0)  # lets the other thread go first, so that they meet often
        if not other.lock.acquire(timeout=0.01):
            return False
        one.ride, other.ride = other.ride, one.ride
        other.lock.release()
        return True


def one_second_of(one: Driver, other: Driver) -> Counter[bool]:
    end = time.perf_counter() + 1
    results: Counter[bool] = Counter()
    while time.perf_counter() < end:
        results[impatient(one, other)] += 1
    return results


async def two_hundred_questions(at_once: int) -> float:
    places = asyncio.Semaphore(at_once)

    async def ask() -> None:
        async with places:
            await asyncio.sleep(0.05)

    begin = time.perf_counter()
    async with asyncio.TaskGroup() as group:
        for _ in range(200):
            group.create_task(ask())
    return time.perf_counter() - begin


if __name__ == "__main__":
    print("2.", sorted({world.x for world, _, _ in every_order(double_and_add)}))
    for counts in (3, 3), (2, 2, 2):
        orders = sum(1 for _ in every_order(steps(*counts)))
        print(f"3. threads with {counts} steps: {orders} orders")
    with ThreadPoolExecutor(8) as threads:
        for way in careless, cache(load), locked:
            loads = 0
            prices.clear()
            list(threads.map(way, ["Lisbon"] * 8))
            print(f"4. {way.__name__}: loaded {loads} times")
    for careful in False, True:
        ends = Counter(stuck for _, _, stuck in every_order(ring(careful)))
        name = "smaller number first" if careful else "own lock first"
        print(f"5. {name}: stuck in {ends[True]} of {ends.total()} orders")
    ana, rui = Driver(1, "airport"), Driver(2, "station")
    with ThreadPoolExecutor(2) as threads:
        results = sum(threads.map(one_second_of, (ana, rui), (rui, ana)), Counter())
    print(f"7. {results[True]} swaps, and {results[False]} times given up")
    print(f"9. {asyncio.run(two_hundred_questions(10)):.2f} s")
