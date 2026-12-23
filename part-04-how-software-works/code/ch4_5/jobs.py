"""Twenty-four calculations, and two cores. Who uses both of them?"""

import asyncio
import sys
import time
from collections.abc import Callable
from concurrent.futures import (
    InterpreterPoolExecutor,
    ProcessPoolExecutor,
    ThreadPoolExecutor,
)

JOBS = [120_000] * 24


def primes(limit: int) -> int:
    """Counts the prime numbers below the limit, and takes its time."""
    return sum(
        all(number % other for other in range(2, int(number**0.5) + 1))
        for number in range(2, limit)
    )


def one_after_another() -> list[int]:
    return [primes(job) for job in JOBS]


async def polite(job: int) -> int:
    return primes(job)


def tasks() -> list[int]:
    async def main() -> list[int]:
        return await asyncio.gather(*map(polite, JOBS))

    return asyncio.run(main())


def threads() -> list[int]:
    with ThreadPoolExecutor(2) as pool:
        return list(pool.map(primes, JOBS))


def interpreters() -> list[int]:
    with InterpreterPoolExecutor(2) as pool:
        return list(pool.map(primes, JOBS))


def processes() -> list[int]:
    with ProcessPoolExecutor(2) as pool:
        return list(pool.map(primes, JOBS))


def measure(way: Callable[[], list[int]]) -> None:
    begin = time.perf_counter()
    assert way() == [11301] * 24
    print(f"{way.__name__:18}{time.perf_counter() - begin:5.2f} s")


if __name__ == "__main__":
    print("standard" if sys._is_gil_enabled() else "free-threaded")
    for way in one_after_another, tasks, threads, interpreters, processes:
        measure(way)
