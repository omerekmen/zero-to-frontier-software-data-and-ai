"""A heart should beat every 10 ms. How long does it stand still while a report is made?"""

import asyncio
import time
from collections.abc import Awaitable, Callable
from concurrent.futures import ProcessPoolExecutor

HALF_A_SECOND = 0.5


def calculate() -> None:
    """Keeps a core busy, and never steps back."""
    end = time.perf_counter() + HALF_A_SECOND
    while time.perf_counter() < end:
        sum(range(1000))


async def nothing() -> None:
    await asyncio.sleep(HALF_A_SECOND)


async def sleeping() -> None:
    time.sleep(HALF_A_SECOND)  # noqa: ASYNC251 (this puts the whole thread to sleep)


async def calculating() -> None:
    calculate()


async def in_a_thread() -> None:
    await asyncio.to_thread(calculate)


async def in_a_process() -> None:
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(processes, calculate)


async def beat(pauses: list[float]) -> None:
    while True:
        begin = time.perf_counter()
        await asyncio.sleep(0.01)
        pauses.append(time.perf_counter() - begin)


async def measure(report: Callable[[], Awaitable[None]]) -> float:
    """The longest time between two beats, in milliseconds."""
    pauses: list[float] = []
    heart = asyncio.create_task(beat(pauses))
    await asyncio.sleep(0.1)
    await report()
    await asyncio.sleep(0.1)
    heart.cancel()
    return max(pauses) * 1000


async def main() -> None:
    for report in nothing, sleeping, calculating, in_a_thread, in_a_process:
        print(f"{report.__name__:13}{await measure(report):5.0f} ms")


if __name__ == "__main__":
    with ProcessPoolExecutor(1) as processes:
        processes.submit(calculate).result()  # starts the process
        asyncio.run(main())
