"""A small machine that looks for counterexamples, and then makes them smaller."""

import random
from collections import Counter
from collections.abc import Callable, Iterator

from split.round_3 import split

type Case = tuple[int, ...]


def smaller(case: Case, lowest: Case) -> Iterator[Case]:
    """The same case with one number that is nearer to its lowest value."""
    for place, (number, low) in enumerate(zip(case, lowest, strict=True)):
        step = number - low
        while step > 0:
            yield (*case[:place], number - step, *case[place + 1 :])
            step //= 2


def shrink(rule: Callable[..., bool], case: Case, lowest: Case) -> list[Case]:
    """Walks down as long as the rule is still broken, and gives back the whole way."""
    way = [case]
    while found := next((c for c in smaller(way[-1], lowest) if not rule(*c)), None):
        way.append(found)
    return way


def search(
    rule: Callable[..., bool], lowest: Case, highest: Case, seed: int
) -> list[Case]:
    dice = random.Random(seed)
    for _ in range(1000):
        case = tuple(map(dice.randint, lowest, highest))
        if not rule(*case):
            return shrink(rule, case, lowest)
    return []


def fair(cents: int, people: int) -> bool:
    parts = split(cents, people)
    return sum(parts) == cents and max(parts) - min(parts) <= 1


def main() -> None:
    way = search(fair, lowest=(0, 1), highest=(20_000, 50), seed=5)
    for cents, people in way:
        first, *others = split(cents, people)
        print(
            f"split({cents}, {people}): the first pays {first}, the others {others[0]}"
        )
    ends = Counter(search(fair, (0, 1), (20_000, 50), seed)[-1] for seed in range(1000))
    print(f"\n1,000 searches end at: {dict(ends.most_common())}")


if __name__ == "__main__":
    main()
