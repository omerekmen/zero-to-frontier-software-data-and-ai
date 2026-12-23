"""Four threads count the same answers. How many of them get lost?"""

import sys
import time
from collections.abc import Callable
from threading import Lock, Thread

THREADS, TIMES = 4, 1_000_000


class Door:
    answered = 0


numbers: dict[str, int] = {}
lock = Lock()


def plus() -> None:
    Door.answered += 1  # the line from rides.py


def get() -> None:
    numbers["answered"] = numbers.get("answered", 0) + 1


def locked() -> None:
    with lock:
        Door.answered += 1


def drive(count: Callable[[], None]) -> None:
    for _ in range(TIMES):
        count()


if __name__ == "__main__":
    kind = "standard" if sys._is_gil_enabled() else "free-threaded"
    print(f"Python {sys.version.split()[0]}, {kind}")
    total = THREADS * TIMES
    for count in plus, get, locked:
        Door.answered = numbers["answered"] = 0
        threads = [Thread(target=drive, args=(count,)) for _ in range(THREADS)]
        begin = time.perf_counter()
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        each = (time.perf_counter() - begin) / total * 1e9
        found = Door.answered or numbers["answered"]
        lost = f"{1 - found / total:.0%}"
        print(
            f"{count.__name__:7} {found:9,} counted {lost:>4} lost {each:4.0f} ns each"
        )
