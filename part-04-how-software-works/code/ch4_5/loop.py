"""An event loop, made by hand: many tasks take turns in a single thread."""

import heapq
import time
from collections import deque
from collections.abc import Coroutine, Generator
from itertools import count
from selectors import EVENT_READ, DefaultSelector
from socket import socket
from types import coroutine

type Wish = float | socket  # a moment, or a connection on which something arrives
type Task = Coroutine[Wish, None, None]

ready: deque[Task] = deque()  # these tasks can go on
asleep: list[tuple[float, int, Task]] = []  # these wait for a moment
doors = DefaultSelector()  # and these for a message
tickets = count()


@coroutine
def wait_for(wish: Wish) -> Generator[Wish]:
    """Here a task steps back, and tells the loop when it wants to go on."""
    yield wish


async def pause(seconds: float) -> None:
    await wait_for(time.perf_counter() + seconds)


async def read(connection: socket) -> bytes:
    await wait_for(connection)
    return connection.recv(1000)


def go_on(task: Task) -> None:
    """Lets a task run up to its next wish."""
    try:
        wish = task.send(None)
    except StopIteration:
        return  # the task has finished
    if isinstance(wish, float):
        heapq.heappush(asleep, (wish, next(tickets), task))
    else:
        doors.register(wish, EVENT_READ, task)


def run(*tasks: Task) -> None:
    ready.extend(tasks)
    while True:
        while ready:
            go_on(ready.popleft())
        if not asleep and not doors.get_map():
            return  # nobody waits for anything any more
        rest = max(0, asleep[0][0] - time.perf_counter()) if asleep else None
        for key, _ in doors.select(rest):  # the only place where the thread sleeps
            doors.unregister(key.fileobj)
            ready.append(key.data)
        while asleep and asleep[0][0] <= time.perf_counter():
            ready.append(heapq.heappop(asleep)[2])


async def cook(dish: str, minutes: int) -> None:
    for minute in range(minutes):
        print(f"{dish}: minute {minute + 1}")
        await pause(0.01)
    print(f"{dish}: ready")


if __name__ == "__main__":
    begin = time.perf_counter()
    run(cook("rice", 3), cook("soup", 2), cook("tea", 1))
    print(f"{(time.perf_counter() - begin) * 1000:.0f} ms instead of 60")
