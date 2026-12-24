"""A list grows. When does it need more room, and how many things must be carried?"""

import sys
from collections.abc import Callable

NOTHING, PLACE = sys.getsizeof([]), 8  # bytes of an empty list, and of one place


def rooms(most: int) -> list[int]:
    """The rooms of a real list, while so many things are put into it."""
    things: list[None] = []
    found = [0]
    for _ in range(most):
        things.append(None)
        room = (sys.getsizeof(things) - NOTHING) // PLACE
        if room != found[-1]:
            found.append(room)
    return found


def carried(most: int, larger: Callable[[int], int]) -> tuple[int, int]:
    """How often does the list move, and how many things are carried in total?"""
    moves = things = 0
    room = 4
    while room < most:
        moves, things = moves + 1, things + room
        room = larger(room)
    return moves, things


RULES: dict[str, Callable[[int], int]] = {
    "one place more": lambda room: room + 1,
    "a thousand more": lambda room: room + 1_000,
    "an eighth more (Python)": lambda room: (room + (room + 1) // 8 + 7) & ~3,
    "twice as many (Rust)": lambda room: 2 * room,
}

if __name__ == "__main__":
    print("the rooms of a list:", *rooms(100), "...")
    print("a million things:            moves           carried")
    for name, larger in RULES.items():
        moves, things = carried(1_000_000, larger)
        print(f"  {name:24}{moves:9,}{things:18,}")
