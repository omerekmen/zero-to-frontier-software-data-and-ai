"""Three seats are taken, and several guests want the last one at the same moment. Tries every order."""

from collections import Counter
from collections.abc import Callable, Generator

SEATS = 4
type Shelf = dict[str, int]  # how many guests, and which version
type Steps = Generator[None, None, bool]  # every `yield` lets the others go first


def hasty(shelf: Shelf) -> Steps:
    """Looks, and writes."""
    guests = shelf["guests"]
    yield
    if guests == SEATS:
        return False
    shelf["guests"] = guests + 1
    return True


def with_plus(shelf: Shelf) -> Steps:
    """Looks, and then lets the database add one."""
    guests = shelf["guests"]
    yield
    if guests == SEATS:
        return False
    shelf["guests"] += 1
    return True


def guarded(shelf: Shelf) -> Steps:
    """Looks, and writes only if nobody else has written since. Otherwise, it begins again."""
    while True:
        guests, version = shelf["guests"], shelf["version"]
        yield
        if guests == SEATS:
            return False
        if shelf["version"] == version:
            shelf |= {"guests": guests + 1, "version": version + 1}
            return True


def orders(steps: Callable[[Shelf], Steps], people: int) -> Counter[tuple[int, int]]:
    """For every order: how many guests stand on the shelf, and how many believe they have a seat?"""
    ends: Counter[tuple[int, int]] = Counter()

    def go(turns: list[int]) -> None:
        shelf = {"guests": 3, "version": 7}
        running = {number: steps(shelf) for number in range(people)}
        happy = 0
        for turn in turns:
            try:
                next(running[turn])
            except StopIteration as end:
                happy += end.value
                del running[turn]
        if not running:
            ends[shelf["guests"], 3 + happy] += 1
        for number in running:
            go([*turns, number])

    go([])
    return ends


def main() -> None:
    for people in (2, 3):
        print(f"{people} guests want the last seat")
        for name, steps in (
            ("look, then write", hasty),
            ("look, then + 1", with_plus),
            ("with a version", guarded),
        ):
            ends = orders(steps, people)
            wrong = sum(n for (_, happy), n in ends.items() if happy > SEATS)
            print(f"  {name:17} {wrong:4} of {ends.total():4} orders are wrong")


if __name__ == "__main__":
    main()
