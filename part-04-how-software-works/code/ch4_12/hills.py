"""An electric car in a city with hills. Downhill it gains energy, so a street can cost
less than nothing. This breaks the promise that the search for the quickest way needs."""

import math
from heapq import heappop, heappush

HEIGHT = {"Ben": 20, "castle": 54, "square": 40, "river": 10, "Ana": 15}  # metres
STREETS = {  # metres
    ("Ben", "castle"): 400,
    ("castle", "Ana"): 300,
    ("Ben", "river"): 700,
    ("river", "Ana"): 700,
    ("Ben", "square"): 500,
    ("square", "castle"): 350,
}
FLAT, UP, DOWN = 0.16, 5, 3  # watt-hours for each metre: forward, higher, and lower

type Costs = dict[str, dict[str, int]]


def energy(metres: int, higher: int) -> int:
    """What the battery gives. Below zero, it gets something back."""
    return round(FLAT * metres + (UP if higher > 0 else DOWN) * higher)


def city() -> Costs:
    costs: Costs = {place: {} for place in HEIGHT}
    for (a, b), metres in STREETS.items():
        costs[a][b] = energy(metres, HEIGHT[b] - HEIGHT[a])
        costs[b][a] = energy(metres, HEIGHT[a] - HEIGHT[b])
    return costs


def cheapest(costs: Costs, start: str, goal: str) -> int:
    """Stops as soon as the goal is the next one. Is this right?"""
    known, waiting, done = {start: 0}, [(0, start)], set()
    while waiting:
        now, here = heappop(waiting)
        if here == goal:
            return now
        if here in done:
            continue
        done.add(here)
        for there, cost in costs[here].items():
            if there not in done and now + cost < known.get(there, math.inf):
                known[there] = now + cost
                heappush(waiting, (now + cost, there))
    raise LookupError(goal)


def bellman_ford(costs: Costs, start: str, goal: str) -> int:
    """Tries every street again and again, until nothing becomes better."""
    known = dict.fromkeys(costs, math.inf) | {start: 0}
    for _ in costs:
        better = False
        for here, streets in costs.items():
            for there, cost in streets.items():
                if known[here] + cost < known[there]:
                    known[there], better = known[here] + cost, True
        if not better:
            return int(known[goal])
    raise ValueError("a circle that gives energy for nothing")


def with_heights(costs: Costs) -> Costs:
    """Whoever stands high owns energy. If we count it, no street costs less than nothing."""
    return {
        here: {
            there: cost - DOWN * (HEIGHT[there] - HEIGHT[here])
            for there, cost in streets.items()
        }
        for here, streets in costs.items()
    }


if __name__ == "__main__":
    costs = city()
    for here, streets in costs.items():
        print(
            f"{here:8}", ", ".join(f"{there} {cost}" for there, cost in streets.items())
        )
    print("\nfrom Ben to Ana, in watt-hours:")
    print("  the quick search:         ", cheapest(costs, "Ben", "Ana"))
    print("  every street, many times: ", bellman_ford(costs, "Ben", "Ana"))
    fair = with_heights(costs)
    assert min(min(streets.values()) for streets in fair.values()) >= 0
    owned = DOWN * (HEIGHT["Ana"] - HEIGHT["Ben"])
    print("  the quick search, heights:", cheapest(fair, "Ben", "Ana") + owned)

    costs["castle"]["Ben"] = -300  # nobody can build such a hill
    try:
        bellman_ford(costs, "Ben", "Ana")
    except ValueError as error:
        print("with a mistake in the map:", error)
