"""Command. Free to change: what is done, and when, and whether it is undone."""

from collections.abc import Callable

type WayBack = Callable[[], object]


def cook(dishes: list[str], dish: str) -> WayBack:
    dishes.append(dish)
    return dishes.pop


def show() -> list[str]:
    dishes: list[str] = []
    history = [cook(dishes, "soup"), cook(dishes, "fish")]
    before = ", ".join(dishes)
    history.pop()()
    return [f"ordered: {before}", f"after undo: {', '.join(dishes)}"]
