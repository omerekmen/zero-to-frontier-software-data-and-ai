"""One visitor wants the report, for which our program calculates for 200 ms. The others ask
for prices. How long do they wait?

Usage: python busy.py FOLDER, with the programs that the compiler has written."""

import statistics
import sys
import threading
import time
from pathlib import Path

from client import Client

from waiting import ADDRESS, running

KINDS = {"loop": "an event loop", "both": "a loop and a pool of 4"}


def ask_for_prices(seconds: float) -> list[float]:
    """One question every 10 ms. Returns the waiting times in milliseconds."""
    times = []
    with Client(ADDRESS) as visitor:
        end = time.perf_counter() + seconds
        while (begin := time.perf_counter()) < end:
            assert visitor.ask("GET", "/price?city=Lisbon&km=6.4").body == b"9.33\n"
            times.append((time.perf_counter() - begin) * 1000)
            time.sleep(0.01)
    return times


def ask_for_the_report() -> None:
    with Client(ADDRESS) as visitor:
        for _ in range(4):
            time.sleep(0.2)
            visitor.ask("GET", "/report")


if __name__ == "__main__":
    for kind, name in KINDS.items():
        address = "{}:{}".format(*ADDRESS)
        with running(Path(sys.argv[1]) / "rides", kind, address):
            accounting = threading.Thread(target=ask_for_the_report)
            accounting.start()
            times = ask_for_prices(2)
            accounting.join()
        typical, longest = statistics.median(times), max(times)
        print(f"{name:24} typical {typical:5.1f} ms, longest {longest:6.1f} ms")
