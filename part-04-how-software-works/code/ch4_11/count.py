"""Exercise 15: how many different visitors have come? Nearly right, in 2 KB of memory."""

import hashlib
import math

CUPS = 2_048  # one byte for each


class Counter:
    def __init__(self) -> None:
        self.records = bytearray(CUPS)

    def add(self, visitor: str) -> None:
        number = int.from_bytes(
            hashlib.blake2b(visitor.encode(), digest_size=8).digest()
        )
        cup, rest = number % CUPS, number // CUPS
        # How many zeros stand at the end? Ten of them come once in a thousand times.
        zeros = (rest & -rest).bit_length()
        self.records[cup] = max(self.records[cup], zeros)

    def result(self) -> float:
        mean = CUPS / sum(2.0**-record for record in self.records)
        guess = 0.7213 / (1 + 1.079 / CUPS) * CUPS * mean
        empty = self.records.count(0)
        if (
            guess < 2.5 * CUPS and empty
        ):  # a few visitors are counted better by empty cups
            return CUPS * math.log(CUPS / empty)
        return guess


if __name__ == "__main__":
    counter, visitors = Counter(), 0
    print("     different     guessed    error")
    for goal in (100, 10_000, 1_000_000):
        while visitors < goal:
            visitors += 1
            for _ in range(2):  # everybody comes twice, and is counted once
                counter.add(f"visitor {visitors}")
        guess = counter.result()
        print(f"{visitors:14,}{guess:12,.0f}{guess / visitors - 1:9.1%}")
