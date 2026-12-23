"""A short test does not find the race in lost.py, unless the threads change very often."""

import sys
from threading import Thread

import lost

THREADS, TIMES, ATTEMPTS = 4, 10_000, 200


def drive() -> None:
    for _ in range(TIMES):
        lost.get()


def loses_something() -> bool:
    lost.numbers["answered"] = 0
    threads = [Thread(target=drive) for _ in range(THREADS)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return lost.numbers["answered"] < THREADS * TIMES


if __name__ == "__main__":
    for seconds in sys.getswitchinterval(), 0.000001:
        sys.setswitchinterval(seconds)
        found = sum(loses_something() for _ in range(ATTEMPTS))
        print(f"a change every {seconds:.6f} s: {found:3} of {ATTEMPTS} tests find it")
