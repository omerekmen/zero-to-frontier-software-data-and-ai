"""Puts the four rounds of every program together. A number that changes becomes a range."""

import re
from pathlib import Path

PYTHON = ("game", "look", "near", "traps", "pieces", "unlucky", "lru", "full")
RUST = ("find", "costs", "sorts", "small", "pause", "wide", "streets")
NUMBER = re.compile(r"(?<![\d.])\d+(?:,\d{3})*(?:\.\d+)?(?![\d.]*\.\d)")


def size(number: str) -> float:
    return float(number.replace(",", ""))


for name in PYTHON + RUST:
    print(name)
    rounds = [Path(f"{name}_{n}.txt").read_text().splitlines() for n in (1, 2, 3, 4)]
    for lines in zip(*rounds, strict=True):
        words = {NUMBER.sub("#", re.sub(r" +", " ", line)) for line in lines}
        if len(words) > 1:
            print("  different:", " | ".join(sorted(words)))
            continue
        numbers = zip(*(NUMBER.findall(line) for line in lines), strict=True)
        ranges = [
            n[0] if len(set(n)) == 1 else f"{min(n, key=size)}-{max(n, key=size)}"
            for n in numbers
        ]
        parts = NUMBER.split(lines[0])
        text = "".join(a + b for a, b in zip(parts, [*ranges, ""], strict=True))
        print("  " + text)
