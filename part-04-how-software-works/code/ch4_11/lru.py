"""Exercise 9: a memory with a limited size. It forgets what nobody has used for the longest time."""

import time
from collections import OrderedDict


class Memory:
    def __init__(self, size: int) -> None:
        self.size = size
        self.things: OrderedDict[int, str] = (
            OrderedDict()
        )  # the last used one stands last

    def get(self, key: int) -> str | None:
        if key not in self.things:
            return None
        self.things.move_to_end(key)
        return self.things[key]

    def put(self, key: int, value: str) -> None:
        self.things[key] = value
        self.things.move_to_end(key)
        if len(self.things) > self.size:
            self.things.popitem(last=False)


def empty_from_the_front(table: dict[int, None]) -> float:
    """Milliseconds to take the oldest thing out, again and again."""
    begin = time.perf_counter()
    while table:
        del table[next(iter(table))]
    return (time.perf_counter() - begin) * 1e3


if __name__ == "__main__":
    memory = Memory(3)
    for city in "Lisbon", "Porto", "Faro":
        memory.put(len(memory.things), city)
    memory.get(0)
    memory.put(3, "Braga")
    print("The memory has forgotten Porto, and still knows:", *memory.things.values())
    print("always the oldest one out       dict   OrderedDict")
    for size in (10_000, 20_000, 40_000):
        plain = empty_from_the_front(dict.fromkeys(range(size)))
        linked = empty_from_the_front(OrderedDict.fromkeys(range(size)))
        print(f"  {size:8,} things{plain:18.1f} ms{linked:11.1f} ms")
