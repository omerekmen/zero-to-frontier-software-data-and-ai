"""Sorting by merging, and how often Python compares when it sorts."""

import math
import random
from itertools import chain

compared = 0


def merge(left: list[int], right: list[int]) -> list[int]:
    """Two sorted piles become one. Only the two uppermost cards are ever compared."""
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if right[j] < left[i]:
            result.append(right[j])
            j += 1
        else:  # if both are equal, the left one goes first
            result.append(left[i])
            i += 1
    return result + left[i:] + right[j:]


def merge_sort(numbers: list[int]) -> list[int]:
    if len(numbers) < 2:
        return numbers
    middle = len(numbers) // 2
    return merge(merge_sort(numbers[:middle]), merge_sort(numbers[middle:]))


class Watched(float):
    """A number that counts how often it is compared."""

    def __lt__(self, other: float) -> bool:
        global compared
        compared += 1
        return float.__lt__(self, other)


def comparisons(numbers: list[float]) -> int:
    global compared
    compared = 0
    sorted(map(Watched, numbers))
    return compared


if __name__ == "__main__":
    size, dice = 100_000, random.Random(1)
    lot = [dice.random() for _ in range(size)]
    ordered = sorted(lot)
    kinds = {
        "in random order": lot,
        "ten sorted lists": [
            *chain.from_iterable(sorted(lot[n::10]) for n in range(10))
        ],
        "sorted, and ten more": [*ordered, *lot[:10]],
        "backwards": ordered[::-1],
        "sorted already": ordered,
    }
    print(f"{size:,} numbers, and how often Python compares two of them:")
    for name, numbers in kinds.items():
        print(f"  {name:21}{comparisons(numbers):10,}")
    least = math.lgamma(size + 1) / math.log(2)
    print(f"No way needs less for a random order than {least:,.0f}.")
