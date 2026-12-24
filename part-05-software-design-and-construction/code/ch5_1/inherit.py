"""Inheritance gives you more than you wanted to know: a list that counts its rides."""


class CountingList(list[int]):
    """A list, and it counts how often somebody has put something in. Does it?"""

    def __init__(self) -> None:
        super().__init__()
        self.added = 0

    def append(self, km: int) -> None:
        self.added += 1
        super().append(km)


class Counting:
    """It has a list, and does not pretend to be one. There is only one door."""

    def __init__(self) -> None:
        self._rides: list[int] = []
        self.added = 0

    def add(self, *kilometres: int) -> None:
        for km in kilometres:
            self.added += 1
            self._rides.append(km)


if __name__ == "__main__":
    rides = CountingList()
    rides.append(5)
    rides.extend([12, 3])
    rides += [7]
    print("it is a list:  ", rides, "has counted", rides.added)

    better = Counting()
    better.add(5)
    better.add(12, 3)
    better.add(7)
    print("it has a list: ", better._rides, "has counted", better.added)
