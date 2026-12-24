"""How far is it? One agreement, and everybody who keeps to it."""

from typing import Protocol

KM_PER_MILE = 1.609344


class Map(Protocol):
    def km(self, start: str, end: str) -> int: ...


class MilesAhead:
    """The library of a company in Boston. It is not ours, so we cannot change it."""

    STOPS = "museum station airport harbour hospital market castle beach zoo park"

    def __init__(self) -> None:
        self.requests = 0

    def find_route(self, places: list[str]) -> dict[str, float]:
        self.requests += 1
        start, end = (self.STOPS.split().index(place) for place in places)
        return {"miles": 1.25 * abs(start - end) + 0.62, "minutes": 9.0}


class MilesMap:
    """An adapter: a Map on the outside, and MilesAhead on the inside."""

    def __init__(self, service: MilesAhead) -> None:
        self.service = service

    def km(self, start: str, end: str) -> int:
        answer = self.service.find_route([start, end])
        return round(answer["miles"] * KM_PER_MILE)


class Remembering:
    """A decorator: it asks every question only once."""

    def __init__(self, inner: Map) -> None:
        self.inner = inner
        self.known: dict[tuple[str, str], int] = {}

    def km(self, start: str, end: str) -> int:
        if (start, end) not in self.known:
            self.known[start, end] = self.inner.km(start, end)
        return self.known[start, end]


class Counting:
    """A decorator: it counts the questions that come past."""

    def __init__(self, inner: Map) -> None:
        self.inner = inner
        self.questions = 0

    def km(self, start: str, end: str) -> int:
        self.questions += 1
        return self.inner.km(start, end)


class Limited:
    """A decorator: after so many questions, it says no."""

    def __init__(self, inner: Map, limit: int) -> None:
        self.inner = inner
        self.left = limit

    def km(self, start: str, end: str) -> int:
        if self.left == 0:
            raise PermissionError("no more questions today")
        self.left -= 1
        return self.inner.km(start, end)
