"""Writes the log of one evening on the server of Rides, the same lines every time.

A line has six fields: time, address, method, page, status and milliseconds.
Usage: python3 make_log.py [LINES] > rides.log
"""

import sys
from datetime import datetime, timedelta
from itertools import accumulate
from random import Random

START = datetime(2026, 12, 23, 17)
SECONDS = 4 * 3600
STRANGER = "198.51.100.23"
PAGES = [  # method, page, status, typical milliseconds, how often
    ("GET", "/", 200, 4, 30),
    ("GET", "/price", 200, 9, 30),
    ("GET", "/drivers", 200, 160, 20),
    ("POST", "/rides", 201, 35, 8),
    ("GET", "/rides", 200, 20, 5),
    ("POST", "/login", 200, 60, 4),
    ("POST", "/pay", 201, 90, 2),
    ("GET", "/robots.txt", 404, 1, 1),
]


def show(event: tuple[float, str, str, str, int, float]) -> str:
    second, address, method, page, status, ms = event
    time = (START + timedelta(seconds=int(second))).isoformat()
    return f"{time} {address} {method} {page} {status} {max(1, round(ms))}"


def evening(lines: int) -> list[str]:
    random = Random(44)
    nets = ("192.0.2", "198.51.100", "203.0.113")  # they exist only in examples
    people = [f"{net}.{number}" for net in nets for number in range(1, 255)]
    people.remove(STRANGER)
    weights = list(accumulate(often for *_, often in PAGES))
    found = []
    for _ in range(lines - 816):
        second = random.triangular(0, SECONDS, 0.45 * SECONDS)
        method, page, status, typical, _ = random.choices(PAGES, cum_weights=weights)[0]
        if page == "/login" and random.random() < 0.12:
            status = 401  # a wrong password
        ms = typical * random.lognormvariate(0, 0.4)
        if 9060 <= second < 9240 and page in ("/rides", "/login", "/pay"):
            status, ms = 500, 2  # for three minutes, the database does not answer
        found.append((second, random.choice(people), method, page, status, ms))
    for attempt in range(813):  # somebody tries one password after the other
        second = 4320 + 2.6 * attempt
        status = 200 if attempt == 812 else 401
        found.append((second, STRANGER, "POST", "/login", status, random.gauss(60, 4)))
    for page in ("/rides", "/rides", "/pay"):
        second += 7
        found.append((second, STRANGER, "GET", page, 200, 20))
    return [show(event) for event in sorted(found)]


if __name__ == "__main__":
    print("\n".join(evening(int(sys.argv[1]) if len(sys.argv) > 1 else 20_000)))
