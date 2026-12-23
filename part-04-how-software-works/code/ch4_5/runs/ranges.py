"""The smallest and the largest value of every number over the four runs."""

import re
from pathlib import Path

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
NAMES = [
    "lost",
    "lost_free",
    "visits",
    "visits_free",
    "dispatch",
    "together",
    "heartbeat",
    "jobs",
    "jobs_free",
    "two_servers",
    "compare",
    "compare_free",
    "counters",
    "locks",
    "exercise_10",
    "reorder",
    "allowed",
    "pool_size",
    "rush",
    "crowd",
]


def value(number: str) -> float:
    return float(number.replace(",", ""))


for name in NAMES:
    print(name)
    runs = [Path(f"{name}_{i}.txt").read_text().splitlines() for i in (1, 2, 3, 4)]
    for lines in zip(*runs, strict=True):
        if name in ("pool_size", "rush"):  # these are tables with commas
            lines = tuple(line.replace(",", " | ") for line in lines)
        words = NUMBER.split(lines[0])
        columns = zip(*(NUMBER.findall(line) for line in lines), strict=True)
        ends = [sorted(column, key=value) for column in columns]
        spans = [low if low == high else f"{low}-{high}" for low, *_, high in ends]
        print("  " + "".join(a + b for a, b in zip(words, [*spans, ""], strict=True)))
