"""54 real caches. For how long do they keep an answer, and how many questions find nothing?

    python3.15 clusters.py

The table in `twitter/` comes from https://github.com/twitter/cache-trace (CC BY 4.0), and it belongs to
the paper of Juncheng Yang, Yao Yue and K. V. Rashmi (OSDI 2020). Twitter has measured it in March 2020.
"""

import re
from pathlib import Path
from statistics import median
from typing import NamedTuple

TABLE = Path(__file__).resolve().parent / "twitter/2020Mar.md"
SECONDS = {"s": 1, "m": 60, "h": 3_600, "d": 86_400}


class Cache(NamedTuple):
    """One of them."""

    name: str
    misses: float  # of 100 questions
    good_for: float  # seconds. Half of all answers are kept for less, and half for more
    writes: float  # of 100 questions, so many do not only want to read


def middle(times: str) -> float:
    """`1d:0.65, 14d:0.27` means that 65 of 100 answers are good for a day."""
    shares = re.findall(r"([\d.]+)([smhd]):([\d.]+)", times)
    rows = sorted((float(n) * SECONDS[unit], float(share)) for n, unit, share in shares)
    half, seen = sum(share for _, share in rows) / 2, 0.0
    for time, share in rows:
        seen += share
        if seen >= half:
            return time
    raise ValueError(times)


def read() -> list[Cache]:
    """All caches for which the table knows everything."""
    caches = []
    for line in TABLE.read_text().splitlines():
        cells = [cell.strip() for cell in line.strip("| ").split("|")]
        if (
            cells[0].startswith("cluster")
            and cells[0] != "cluster"
            and "N/A" not in cells
        ):
            parts = dict(part.split(":") for part in cells[12].split())
            reads = sum(float(parts.get(name, 0)) for name in ("get", "gets"))
            misses, writes = 100 * float(cells[1]), 100 * (1 - reads)
            caches.append(Cache(cells[0], misses, middle(cells[9]), writes))
    return caches


def told(seconds: float) -> str:
    """Seconds, in the unit that fits."""
    unit = max((u for u in SECONDS if SECONDS[u] <= seconds), key=SECONDS.__getitem__)
    return f"{seconds / SECONDS[unit]:g} {unit}"


if __name__ == "__main__":
    caches = read()
    print(f"{len(caches)} caches of Twitter in March 2020\n")
    print(
        f"{'they keep an answer for':28}{'caches':>8}{'of 100 questions find nothing':>34}"
    )
    steps = [0, 60, 3_600, 86_400, 30 * 86_400]
    names = ["a minute or less", "up to an hour", "up to a day", "longer"]
    for name, low, high in zip(names, steps, steps[1:]):
        here = [cache.misses for cache in caches if low < cache.good_for <= high]
        row = f"{min(here):.2f} to {max(here):.0f}, the middle one {median(here):.1f}"
        print(f"{name:28}{len(here):>8}{row:>34}")
    print(
        f"\nthe middle one of all: {median(cache.misses for cache in caches):.1f} of 100,",
        end=" ",
    )
    print(
        f"and it keeps an answer for {told(median(cache.good_for for cache in caches))}"
    )
    print(
        f"at most 1 of 100: {sum(cache.misses <= 1 for cache in caches)} caches,",
        end=" ",
    )
    print(f"more than half: {sum(cache.misses > 50 for cache in caches)}")
    print(
        f"at least 30 of 100 questions write something: {sum(c.writes > 29.9 for c in caches)}"
    )
    ends = sorted(caches, key=lambda cache: cache.good_for)
    print(
        f"the shortest time is {told(ends[0].good_for)}, the longest {told(ends[-1].good_for)}"
    )
