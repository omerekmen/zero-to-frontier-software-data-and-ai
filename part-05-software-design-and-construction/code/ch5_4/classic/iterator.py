"""Iterator. Free to change: how one walks through many things."""

from abc import ABC, abstractmethod


class Walk(ABC):
    @abstractmethod
    def is_done(self) -> bool: ...

    @abstractmethod
    def current(self) -> int: ...

    @abstractmethod
    def next(self) -> None: ...


class Room(ABC):
    @abstractmethod
    def walk(self) -> Walk: ...


class Cafe(Room):
    def __init__(self) -> None:
        self.inside = [1, 2, 3]
        self.terrace = [21, 22]

    def walk(self) -> Walk:
        return CafeWalk(self)


class CafeWalk(Walk):
    def __init__(self, cafe: Cafe) -> None:
        self.cafe = cafe
        self.place = 0

    def is_done(self) -> bool:
        return self.place == len(self.cafe.inside) + len(self.cafe.terrace)

    def current(self) -> int:
        if self.place < len(self.cafe.inside):
            return self.cafe.inside[self.place]
        return self.cafe.terrace[self.place - len(self.cafe.inside)]

    def next(self) -> None:
        self.place += 1


def show() -> list[str]:
    tables = []
    walk = Cafe().walk()
    while not walk.is_done():
        tables.append(str(walk.current()))
        walk.next()
    return [f"tables {', '.join(tables)}"]
