"""Strategy. Free to change: how something is worked out."""

from abc import ABC, abstractmethod

type Eaten = dict[str, int]


class Split(ABC):
    @abstractmethod
    def shares(self, eaten: Eaten) -> list[int]: ...


class EqualParts(Split):
    def shares(self, eaten: Eaten) -> list[int]:
        return [sum(eaten.values()) // len(eaten)] * len(eaten)


class EachHisOwn(Split):
    def shares(self, eaten: Eaten) -> list[int]:
        return list(eaten.values())


class Bill:
    def __init__(self, eaten: Eaten, split: Split) -> None:
        self.eaten = eaten
        self.split = split

    def text(self) -> str:
        shares = zip(self.eaten, self.split.shares(self.eaten), strict=True)
        return ", ".join(f"{name} {cents / 100:.2f}" for name, cents in shares)


def show() -> list[str]:
    eaten = {"ana": 400, "ben": 1800}
    return [
        f"in equal parts: {Bill(eaten, EqualParts()).text()}",
        f"each his own: {Bill(eaten, EachHisOwn()).text()}",
    ]
