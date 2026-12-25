"""How the map finds the shortest way. Nobody outside needs to know this."""

from heapq import heappop, heappush

STREETS = {  # invented, in kilometres
    ("station", "market"): 1.2,
    ("station", "harbour"): 2.6,
    ("market", "castle"): 0.9,
    ("market", "theatre"): 1.1,
    ("harbour", "castle"): 1.4,
    ("castle", "hospital"): 2.3,
    ("theatre", "hospital"): 1.7,
    ("theatre", "airport"): 5.8,
    ("hospital", "airport"): 4.4,
}
NEIGHBOURS: dict[str, dict[str, float]] = {}
for (one, other), km in STREETS.items():
    NEIGHBOURS.setdefault(one, {})[other] = km
    NEIGHBOURS.setdefault(other, {})[one] = km


def shortest(start: str, goal: str) -> float:
    todo, seen = [(0.0, start)], set()
    while todo:
        so_far, here = heappop(todo)
        if here == goal:
            return round(so_far, 1)
        if here in seen:
            continue
        seen.add(here)
        for there, more in NEIGHBOURS[here].items():
            heappush(todo, (so_far + more, there))
    raise ValueError(f"there is no way from {start} to {goal}")
