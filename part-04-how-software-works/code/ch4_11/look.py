"""One question to a list and to a set: is this number there? Prints microseconds."""

import random
import time
from collections.abc import Collection


def measure(numbers: Collection[int], questions: list[int]) -> float:
    begin = time.perf_counter()
    for question in questions:
        assert question in numbers
    return (time.perf_counter() - begin) / len(questions) * 1e6


if __name__ == "__main__":
    dice = random.Random(1)
    print("    numbers        list      set")
    for size in (10, 1_000, 100_000, 10_000_000):
        numbers = [2 * number for number in range(size)]
        dice.shuffle(numbers)
        questions = dice.choices(numbers, k=100_000)
        slow = measure(numbers, questions[: max(20, min(100_000, 10**7 // size))])
        quick = measure(set(numbers), questions)
        print(f"{size:11,}{slow:12,.2f}{quick:9.2f}")
