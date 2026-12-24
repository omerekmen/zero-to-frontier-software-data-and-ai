"""Four small patterns that solve many questions. Each one stands beside its slow twin."""

from bisect import bisect_left
from itertools import accumulate


class Income:
    """Sums in advance: what did we earn from one day to another?"""

    def __init__(self, euros: list[int]) -> None:
        self.until = [0, *accumulate(euros)]  # all days before this one

    def between(self, first: int, last: int) -> int:
        return self.until[last + 1] - self.until[first]


def without_repeats(drivers: list[str]) -> int:
    """A window that slides: the longest row of rides in which nobody drives twice."""
    longest, begin = 0, 0
    last_ride: dict[str, int] = {}
    for now, driver in enumerate(drivers):
        if last_ride.get(driver, -1) >= begin:
            begin = last_ride[driver] + 1  # the window begins behind his last ride
        last_ride[driver] = now
        longest = max(longest, now - begin + 1)
    return longest


def tours(weights: list[int], van: int) -> int:
    """How often must Ben drive, if he loads the things in this order?"""
    number, loaded = 1, 0
    for weight in weights:
        if loaded + weight > van:
            number, loaded = number + 1, 0
        loaded += weight
    return number


def smallest_van(weights: list[int], most: int) -> int:
    """A binary search for the answer itself: too small, too small, enough, enough ..."""
    sizes = range(max(weights), sum(weights) + 1)
    return sizes[bisect_left(sizes, True, key=lambda van: tours(weights, van) <= most)]


def closed_streets(works: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Sorts by the beginning. Then only the last interval can touch the next one."""
    merged: list[tuple[int, int]] = []
    for start, end in sorted(works):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


if __name__ == "__main__":
    week = Income([310, 280, 295, 350, 610, 720, 480])
    print("from Friday to Sunday:", week.between(4, 6), "euros")
    drivers = ["Ben", "Eva", "Rui", "Ben", "Tom", "Eva", "Ana", "Rui", "Tom"]
    print("rides without the same driver:", without_repeats(drivers))
    weights = [4, 7, 3, 8, 2, 6, 5, 9, 1]
    van = smallest_van(weights, most=3)
    print(f"three tours: a van for {van} kg, and with {van - 1} kg:", end=" ")
    print(tours(weights, van - 1), "tours")
    print("closed:", closed_streets([(9, 12), (14, 16), (11, 13), (15, 15), (16, 18)]))
