"""The road to the house of the map, see decision 5. Here, it is only a small table."""

WAYS = {
    ("station", "castle"): 2_500,
    ("station", "airport"): 9_000,
    ("castle", "airport"): 7_400,
}


def metres(start: str, goal: str) -> int:
    return WAYS[(start, goal) if (start, goal) in WAYS else (goal, start)]
