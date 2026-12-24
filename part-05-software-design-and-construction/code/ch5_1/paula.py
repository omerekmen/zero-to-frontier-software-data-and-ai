"""Paula writes procedures: orders, one after the other, and a blackboard for the numbers."""

type Rides = list[tuple[str, int, str]]  # the kind, the kilometres, and how it ended

EVENING: Rides = [
    ("city", 5, "done"),
    ("airport", 12, "done"),
    ("city", 9, "cancelled"),
    ("city", 3, "done"),
    ("city", 7, "done"),
    ("airport", 14, "done"),
]


def payout(rides: Rides) -> int:
    """How many cents does the driver get for this evening?"""
    total = 0
    number = 0
    for kind, km, end in rides:
        if end == "cancelled":
            continue
        if kind == "airport":
            total += 2000
        else:
            total += 325 + 95 * km
        number += 1
    total = total * 80 // 100  # Rides keeps 20 percent
    if number >= 5:
        total += 1000  # the bonus
    return total


if __name__ == "__main__":
    print(f"{payout(EVENING) / 100:.2f} euros")
