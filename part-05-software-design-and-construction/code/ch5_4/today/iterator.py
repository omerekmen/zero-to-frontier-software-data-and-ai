"""Iterator. Free to change: how one walks through many things."""

from collections.abc import Iterator

INSIDE = [1, 2, 3]
TERRACE = [21, 22]


def walk() -> Iterator[int]:
    yield from INSIDE
    yield from TERRACE


def show() -> list[str]:
    return [f"tables {', '.join(str(table) for table in walk())}"]
