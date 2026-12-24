"""The same table with 5,000 numbers of four kinds. What happens if they have a pattern?"""

import random
import time

from hooks import Hooks

NUMBERS = {
    "drawn by lot": random.Random(1).sample(range(10**9), 5_000),
    "one after the other": list(range(5_000)),
    "all end with 0000": [10_000 * number for number in range(5_000)],
    "steps of 10,240": [10_240 * number for number in range(5_000)],
}


def milliseconds(table: Hooks | dict[int, str], numbers: list[int]) -> float:
    begin = time.perf_counter()
    for number in numbers:
        table[number] = "a thing"
    return (time.perf_counter() - begin) * 1e3


if __name__ == "__main__":
    print("                         our table        dict")
    for name, numbers in NUMBERS.items():
        ours, theirs = milliseconds(Hooks(), numbers), milliseconds({}, numbers)
        print(f"{name:22}{ours:9.0f} ms{theirs:9.1f} ms")
