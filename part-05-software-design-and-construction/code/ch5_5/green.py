"""All random tests are green. What do we know now?"""

import random


def worst(tests: int) -> float:
    """So often could the program still be wrong, if we want to be 95 percent sure."""
    return float(1 - 0.05 ** (1 / tests))


def all_green(tests: int, rate: float, dice: random.Random) -> bool:
    return all(dice.random() >= rate for _ in range(tests))


def main() -> None:
    print("green tests   still possible   rule: 3 / tests")
    for tests in (10, 100, 1000, 10_000, 100_000):
        print(f"{tests:11,}   {worst(tests):14.4%}   {3 / tests:15.4%}")
    dice = random.Random(5)
    lucky = sum(all_green(1000, 0.003, dice) for _ in range(10_000))
    print("a program that is wrong for 3 of 1,000 inputs, and 1,000 random tests:")
    print(f"in {lucky} of 10,000 trials, all tests are green")


if __name__ == "__main__":
    main()
