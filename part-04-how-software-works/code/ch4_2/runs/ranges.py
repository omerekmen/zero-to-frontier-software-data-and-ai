"""The smallest and the largest value of every timed line over the four runs."""

import re
from pathlib import Path

for name in ("speeds", "latency", "branches", "layout", "wide", "builds"):
    print(name)
    runs = [Path(f"{name}_{i}.txt").read_text().splitlines() for i in (1, 2, 3, 4)]
    for lines in zip(*runs, strict=True):
        found = [re.search(r"([\d.]+) (ns|ms)\b", line) for line in lines]
        if all(found):
            values = sorted((float(m[1]), m[1]) for m in found if m)
            label = re.split(r"\s+[\d.]+ (?:ns|ms)\b", lines[0])[0].strip()
            print(f"  {label:42}{values[0][1]:>8} to {values[-1][1]:>8} {found[0][2]}")  # type: ignore[index]
