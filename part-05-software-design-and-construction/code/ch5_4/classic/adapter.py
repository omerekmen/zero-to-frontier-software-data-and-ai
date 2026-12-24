"""Adapter. Free to change: the shape of a thing that somebody else has built."""

from abc import ABC, abstractmethod

ESCUDOS_PER_EURO = 200.482


class Jukebox:
    """It is from 1970, and only takes escudos."""

    def insert(self, escudos: int) -> str:
        return f"the jukebox plays for {escudos} escudos"


class Slot(ABC):
    @abstractmethod
    def pay(self, cents: int) -> str: ...


class JukeboxSlot(Slot):
    def __init__(self, jukebox: Jukebox) -> None:
        self.jukebox = jukebox

    def pay(self, cents: int) -> str:
        return self.jukebox.insert(round(cents * ESCUDOS_PER_EURO / 100))


def show() -> list[str]:
    slot: Slot = JukeboxSlot(Jukebox())
    return [slot.pay(50)]
