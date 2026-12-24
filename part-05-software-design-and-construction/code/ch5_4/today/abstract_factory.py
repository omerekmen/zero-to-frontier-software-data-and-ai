"""Abstract factory. Free to change: a whole set of things that fit together."""

from collections.abc import Callable
from typing import NamedTuple


def cup() -> str:
    return "a cup"


def glass() -> str:
    return "a glass"


def window() -> str:
    return "an open window"


def candle() -> str:
    return "a candle"


class Table(NamedTuple):
    vessel: Callable[[], str]
    light: Callable[[], str]


MORNING = Table(cup, window)
EVENING = Table(glass, candle)


def lay(table: Table) -> str:
    return f"{table.vessel()} and {table.light()}"


def show() -> list[str]:
    return [f"in the morning: {lay(MORNING)}", f"in the evening: {lay(EVENING)}"]
