"""Adapter. Free to change: the shape of a thing that somebody else has built."""

ESCUDOS_PER_EURO = 200.482


class Jukebox:
    """It is from 1970, and only takes escudos."""

    def insert(self, escudos: int) -> str:
        return f"the jukebox plays for {escudos} escudos"


def pay(jukebox: Jukebox, cents: int) -> str:
    return jukebox.insert(round(cents * ESCUDOS_PER_EURO / 100))


def show() -> list[str]:
    return [pay(Jukebox(), 50)]
