"""Few tests for many switches: every pair of choices must come up once."""

import random
from itertools import combinations, product
from math import prod

ORDER = {
    "tariff": ["day", "night"],
    "goal": ["city", "airport", "harbour"],
    "payment": ["card", "cash", "voucher", "invoice"],
    "car": ["small", "large", "electric", "with a ramp"],
    "phone": ["iPhone", "Android", "none"],
    "language": ["Portuguese", "English", "Spanish", "Turkish", "Japanese"],
    "seats": ["one", "four", "six"],
    "child seat": ["no", "yes"],
    "pet": ["no", "yes"],
    "cancelled": ["no", "early", "late"],
}
type Choice = tuple[str, str]  # what it is about, and what somebody has chosen
type Test = tuple[Choice, ...]


def groups(size: int) -> set[Test]:
    """Every combination of so many choices about different things."""
    return {
        tuple(zip(names, values, strict=True))
        for names in combinations(ORDER, size)
        for values in product(*(ORDER[name] for name in names))
    }


def inside(test: Test, size: int) -> set[Test]:
    return set(combinations(test, size))


def new_pairs(mine: Choice, test: dict[str, str], missing: set[Test]) -> int:
    """With how many of the choices so far would this one make a pair that is missing?"""
    return sum((mine, old) in missing or (old, mine) in missing for old in test.items())


def one_test(missing: set[Test], dice: random.Random) -> Test:
    """Takes one choice after the other, each with as many new pairs as possible."""
    test: dict[str, str] = {}
    for name in dice.sample(list(ORDER), len(ORDER)):
        values = dice.sample(ORDER[name], len(ORDER[name]))
        gains = [new_pairs((name, value), test, missing) for value in values]
        test[name] = values[gains.index(max(gains))]
    return tuple((name, test[name]) for name in ORDER)


def tests_for_all_pairs(seed: int) -> list[Test]:
    dice = random.Random(seed)
    missing = groups(2)
    tests = []
    while missing:
        some = [one_test(missing, dice) for _ in range(30)]
        tests.append(max(some, key=lambda test: len(inside(test, 2) & missing)))
        missing -= inside(tests[-1], 2)
    return tests


def main() -> None:
    print(f"all orders:          {prod(map(len, ORDER.values())):,}")
    print(f"pairs of choices:    {len(groups(2))}")
    tests = min((tests_for_all_pairs(seed) for seed in range(20)), key=len)
    print(f"tests for all pairs: {len(tests)}")
    dice = random.Random(5)
    chance = [tuple((n, dice.choice(v)) for n, v in ORDER.items()) for _ in tests]
    print("\nshare of what they meet   pairs   threes   fours")
    for name, some in (("chosen tests", tests), ("random tests", chance)):
        shares = [
            len(set().union(*(inside(test, size) for test in some))) / len(groups(size))
            for size in (2, 3, 4)
        ]
        print(f"{name:23}" + "".join(f"{share:8.0%}" for share in shares))
    print("\nthe first three:")
    for test in tests[:3]:
        print("  " + ", ".join(value for _, value in test))


if __name__ == "__main__":
    main()
