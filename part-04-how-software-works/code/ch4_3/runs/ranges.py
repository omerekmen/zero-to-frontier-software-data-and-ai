"""The smallest and the largest value of every number over the four runs."""

import re
from pathlib import Path

NUMBER = re.compile(r"\d+(?:\.\d+)?")
NAMES = [
    "costs",
    "pages",
    "buffer",
    "durable",
    "cold",
    "turns",
    "late",
    "quota",
    "crowd",
    "fork",
    "walls",
]

for name in NAMES:
    print(name)
    runs = [Path(f"{name}_{i}.txt").read_text().splitlines() for i in (1, 2, 3, 4)]
    for lines in zip(*runs, strict=True):
        words = NUMBER.split(lines[0])
        columns = zip(*(NUMBER.findall(line) for line in lines), strict=True)
        ends = [sorted(column, key=float) for column in columns]
        spans = [low if low == high else f"{low}-{high}" for low, *_, high in ends]
        print("  " + "".join(a + b for a, b in zip(words, [*spans, ""], strict=True)))
