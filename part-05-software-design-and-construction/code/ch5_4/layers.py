"""What does one more box cost? Every box asks the one inside, and adds a cent."""

from __future__ import annotations

from timeit import repeat

BOXES = [0, 1, 2, 4, 8]


class City:
    def price(self, km: int) -> int:
        return 325 + 95 * km


class Plus:
    def __init__(self, inner: City | Plus) -> None:
        self.inner = inner

    def price(self, km: int) -> int:
        return self.inner.price(km) + 1


def boxed(boxes: int) -> City | Plus:
    price: City | Plus = City()
    for _ in range(boxes):
        price = Plus(price)
    return price


def nanoseconds(boxes: int, calls: int = 200_000) -> float:
    ask = boxed(boxes).price
    empty = min(repeat(lambda: None, number=calls, repeat=7))
    full = min(repeat(lambda: ask(5), number=calls, repeat=7))
    return (full - empty) / calls * 1e9


if __name__ == "__main__":
    print("boxes          " + "".join(f"{boxes:8}" for boxes in BOXES))
    times = "".join(f"{nanoseconds(boxes):8.1f}" for boxes in BOXES)
    print(f"Python         {times}  nanoseconds")
