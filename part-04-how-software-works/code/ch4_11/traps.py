"""Six lines that look harmless. Each program runs with n things, and then with 2n."""

import heapq
import random
import time
from collections import deque
from collections.abc import Callable

type Work = Callable[[int], object]
dice = random.Random(1)


def is_it_new(n: int) -> list[int]:
    seen: list[int] = []
    for number in range(n):
        if number not in seen:
            seen.append(number)
    return seen


def is_it_new_better(n: int) -> list[int]:
    seen, known = [], set[int]()
    for number in range(n):
        if number not in known:
            known.add(number)
            seen.append(number)
    return seen


def queue(n: int) -> int:
    waiting, last = list(range(n)), -1
    while waiting:
        last = waiting.pop(0)
    return last


def queue_better(n: int) -> int:
    waiting, last = deque(range(n)), -1
    while waiting:
        last = waiting.popleft()
    return last


def one_more(n: int) -> list[int]:
    numbers: list[int] = []
    while len(numbers) < n:
        numbers = numbers + [len(numbers)]
    return numbers


def one_more_better(n: int) -> list[int]:
    numbers: list[int] = []
    while len(numbers) < n:
        numbers.append(len(numbers))
    return numbers


def receive(n: int) -> bytes:
    data = b""
    for _ in range(n):
        data += b"a hundred bytes from the network" * 3
    return data


def receive_better(n: int) -> bytes:
    data = bytearray()
    for _ in range(n):
        data += b"a hundred bytes from the network" * 3
    return bytes(data)


def drivers_of_rides(n: int) -> list[str]:
    drivers = [(number, f"driver {number}") for number in range(n)]
    rides = [dice.randrange(n) for _ in range(n)]
    return [name for ride in rides for number, name in drivers if number == ride]


def drivers_of_rides_better(n: int) -> list[str]:
    drivers = {number: f"driver {number}" for number in range(n)}
    rides = [dice.randrange(n) for _ in range(n)]
    return [drivers[ride] for ride in rides]


def who_is_next(n: int) -> int:
    waiting, last = [dice.random() for _ in range(n)], 0
    while waiting:
        waiting.remove(min(waiting))
        last += 1
    return last


def who_is_next_better(n: int) -> int:
    waiting, last = [dice.random() for _ in range(n)], 0
    heapq.heapify(waiting)
    while waiting:
        heapq.heappop(waiting)
        last += 1
    return last


def milliseconds(work: Work, n: int) -> float:
    begin = time.perf_counter()
    work(n)
    return (time.perf_counter() - begin) * 1e3


TRAPS: list[tuple[str, Work, Work, int]] = [
    ("if x not in list", is_it_new, is_it_new_better, 10_000),
    ("list.pop(0)", queue, queue_better, 100_000),
    ("list = list + [x]", one_more, one_more_better, 10_000),
    ("bytes += part", receive, receive_better, 10_000),
    ("a loop in a loop", drivers_of_rides, drivers_of_rides_better, 3_000),
    ("remove(min(list))", who_is_next, who_is_next_better, 5_000),
]

if __name__ == "__main__":
    print("                          n        n       2n   factor    better, 2n")
    for name, slow, quick, n in TRAPS:
        once, twice = milliseconds(slow, n), milliseconds(slow, 2 * n)
        better = milliseconds(quick, 2 * n)
        print(
            f"{name:18}{n:9,}{once:6.0f} ms{twice:6.0f} ms{twice / once:9.1f}"
            f"{better:11.1f} ms"
        )
