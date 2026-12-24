"""Puts the four rounds of every program together. A number that changes becomes a range."""

import re
from pathlib import Path

NUMBER = re.compile(r"(?<![\d.])\d+(?:\.\d+)?(?![\d.]*\.\d)")

for name in ("walk", "tools", "speed", "load"):
    print(name)
    rounds = [Path(f"{name}_{n}.txt").read_text().splitlines() for n in (1, 2, 3, 4)]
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
