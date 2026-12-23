"""One page needs the answers of three services. Three ways to wait for them."""

import asyncio
import time
from concurrent.futures import ThreadPoolExecutor

SERVICES = {"prices": 0.08, "drivers": 0.12, "weather": 0.2}  # seconds
begin = 0.0


def show(name: str, start: float) -> None:
    now = time.perf_counter()
    print(
        f"    {name:8}{(start - begin) * 1000:4.0f} to {(now - begin) * 1000:3.0f} ms"
    )


def ask(name: str) -> None:
    start = time.perf_counter()
    time.sleep(SERVICES[name])  # stands for the way there and back
    show(name, start)


def one_after_another() -> None:
    for name in SERVICES:
        ask(name)


def three_threads() -> None:
    with ThreadPoolExecutor(max_workers=3) as threads:
        list(threads.map(ask, SERVICES))


async def ask_politely(name: str) -> None:
    start = time.perf_counter()
    await asyncio.sleep(SERVICES[name])  # meanwhile, others may use the thread
    show(name, start)


async def three_tasks() -> None:
    async with asyncio.TaskGroup() as group:
        for name in SERVICES:
            group.create_task(ask_politely(name))


if __name__ == "__main__":
    print("one after another")
    begin = time.perf_counter()
    one_after_another()
    print("three threads")
    begin = time.perf_counter()
    three_threads()
    print("three tasks in one thread")
    begin = time.perf_counter()
    asyncio.run(three_tasks())
