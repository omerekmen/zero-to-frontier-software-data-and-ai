"""A list of lost numbers that forgets nothing, but is sometimes wrong. It is very small."""

import hashlib
import math
import sys
from collections.abc import Iterator


class Filter:
    def __init__(self, things: int, bits_each: int = 10) -> None:
        self.size = things * bits_each
        self.bits = bytearray(self.size // 8 + 1)
        self.marks = round(bits_each * math.log(2))  # so many bits for each thing

    def places(self, thing: str) -> Iterator[int]:
        numbers = hashlib.blake2b(thing.encode(), digest_size=16).digest()
        first, step = int.from_bytes(numbers[:8]), int.from_bytes(numbers[8:])
        return ((first + n * step) % self.size for n in range(self.marks))

    def add(self, thing: str) -> None:
        for place in self.places(thing):
            self.bits[place // 8] |= 1 << place % 8

    def __contains__(self, thing: str) -> bool:
        """False means: certainly not. True means: probably."""
        return all(
            self.bits[place // 8] >> place % 8 & 1 for place in self.places(thing)
        )


if __name__ == "__main__":
    things = [f"phone {number}" for number in range(500_000)]
    others = [f"hat {number}" for number in range(200_000)]
    real = set(things)
    memory = sys.getsizeof(real) + sum(map(sys.getsizeof, things))
    print(f"a set:               {memory / 1e6:6.1f} MB, and never wrong")
    for bits in (5, 10, 15):
        small = Filter(len(things), bits)
        for thing in things:
            small.add(thing)
        assert all(thing in small for thing in things[::10])
        wrong = sum(other in small for other in others) / len(others)
        formula = (1 - math.exp(-small.marks / bits)) ** small.marks
        print(
            f"{bits:2} bits for each:    {len(small.bits) / 1e6:6.1f} MB, "
            f"wrong for {wrong:6.2%} of the others (formula: {formula:.2%})"
        )
