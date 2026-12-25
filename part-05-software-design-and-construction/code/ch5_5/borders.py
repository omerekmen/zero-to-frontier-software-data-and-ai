"""How long does it take to meet a border? Pure chance against Hypothesis."""

import random
from statistics import median

from hypothesis import HealthCheck, Phase, given, seed, settings
from hypothesis import strategies as st

import fee
import late


def broken(seconds: int, minutes: int) -> bool:
    return fee.fee(seconds, minutes) != late.fee(seconds, minutes)


def by_chance(number: int) -> int:
    """How many random cancellations until one of them shows the mistake?"""
    dice = random.Random(number)
    tries = 1
    while not broken(dice.randint(0, 3600), dice.randint(0, 60)):
        tries += 1
    return tries


def by_hypothesis(number: int) -> int:
    tries = 0

    @seed(number)
    @settings(
        max_examples=100_000,
        phases=[Phase.generate],  # we only want to find it, and not to shrink it
        database=None,
        deadline=None,
        suppress_health_check=list(HealthCheck),
    )
    @given(st.integers(0, 3600), st.integers(0, 60))
    def rule(seconds: int, minutes: int) -> None:
        nonlocal tries
        tries += 1
        assert not broken(seconds, minutes)

    try:
        rule()
    except AssertionError:
        return tries
    raise RuntimeError("the mistake was never found")


def main() -> None:
    print("tries until somebody cancels after exactly 300 seconds (21 searches)")
    for name, search in (("pure chance", by_chance), ("Hypothesis", by_hypothesis)):
        tries = sorted(search(number) for number in range(21))
        print(f"  {name}: half of them needed {median(tries):,} or more")
        quick = sum(number <= 100 for number in tries)
        print(f"    the best {tries[0]:,}, the worst {tries[-1]:,}, {quick} within 100")


if __name__ == "__main__":
    main()
