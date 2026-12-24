"""How large may n be, if a computer does a billion steps per second, and we have one second?"""

import math
from collections.abc import Callable

GROWTH: dict[str, Callable[[int], float]] = {
    "n": lambda n: n,
    "n log n": lambda n: n * math.log2(n),
    "n²": lambda n: n**2,
    "n³": lambda n: n**3,
    "2ⁿ": lambda n: 2**n,
    "n!": math.factorial,
}


def largest(steps: Callable[[int], float], budget: float) -> int:
    """Doubles until it is too much, and then searches in the middle."""
    low, high = 1, 2
    while steps(high) <= budget:
        low, high = high, 2 * high
    while high - low > 1:
        middle = (low + high) // 2
        low, high = (middle, high) if steps(middle) <= budget else (low, middle)
    return low


if __name__ == "__main__":
    print("steps          one second    a computer that is 1,000 times quicker")
    for name, steps in GROWTH.items():
        now, later = largest(steps, 1e9), largest(steps, 1e12)
        print(f"{name:8}{now:17,}{later:25,}")
    for rides in (30, 60):
        seconds = 2**rides / 1e6
        text = f"{seconds / 60:.0f} minutes" if rides == 30 else ""
        years = seconds / 3600 / 24 / 365.25
        print(f"{rides} rides, a million selections per second:", end=" ")
        print(text or f"{years:,.0f} years")
