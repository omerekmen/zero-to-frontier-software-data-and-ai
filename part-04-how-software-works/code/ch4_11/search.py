"""Finding a place in a sorted shelf, with the smallest possible number of looks."""

from collections.abc import Sequence


def place(numbers: Sequence[int], number: int) -> int:
    """The first place whose number is not smaller than the one we look for."""
    low, high = 0, len(numbers)
    while low < high:
        # All before low are smaller. From high on, none is smaller.
        middle = (low + high) // 2
        if numbers[middle] < number:
            low = middle + 1
        else:
            high = middle
    return low


def is_there(numbers: Sequence[int], number: int) -> bool:
    here = place(numbers, number)
    return here < len(numbers) and numbers[here] == number


class Watched(Sequence[int]):
    """A shelf that writes down where somebody looks."""

    def __init__(self, numbers: Sequence[int]) -> None:
        self.numbers, self.looks = numbers, list[int]()

    def __len__(self) -> int:
        return len(self.numbers)

    def __getitem__(self, place):  # type: ignore[no-untyped-def]
        self.looks.append(place)
        return self.numbers[place]


if __name__ == "__main__":
    shelf = Watched([4711, 4718, 4721, 4732, 4739, 4748, 4755, 4760])
    print("4748 stands at place", place(shelf, 4748), "after looks at", *shelf.looks)
    for size in (1_000, 1_000_000, 1_000_000_000):
        shelf = Watched(range(size))
        place(shelf, size // 3)
        print(f"{size:13,} numbers: {len(shelf.looks)} looks")
