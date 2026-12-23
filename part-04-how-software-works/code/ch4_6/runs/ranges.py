"""Puts the four rounds of every program together. A number that changes becomes a range."""

import re
from pathlib import Path

NUMBER = re.compile(r"\d+(?:\.\d+)?")
NAMES = [
    "look",
    "trace",
    "ten",
    "visit",
    "doors",
    "stairs",
    "lossy",
    "stall",
    "by_post",
]
NAMES += ["too_large", "cut", "unread", "ports", "routes"]

for name in NAMES:
    print(name)
    rounds = [Path(f"{name}_{n}.txt").read_text().splitlines() for n in (1, 2, 3, 4)]
    if len({len(lines) for lines in rounds}) > 1:
        print("  the rounds have different numbers of lines")
        continue
    for lines in zip(*rounds, strict=True):
        words = {NUMBER.sub("#", re.sub(r" +", " ", line)) for line in lines}
        if len(words) > 1:
            print("  different:", " | ".join(sorted(words)))
            continue
        numbers = zip(*(NUMBER.findall(line) for line in lines), strict=True)
        ranges = [
            n[0] if len(set(n)) == 1 else f"{min(n, key=float)}-{max(n, key=float)}"
            for n in numbers
        ]
        parts = NUMBER.split(lines[0])
        text = "".join(a + b for a, b in zip(parts, [*ranges, ""], strict=True))
        print("  " + text)
