"""Flyweight. Free to change: how many things share the same heavy part."""

from functools import cache


@cache
def recipe(number: int) -> str:
    """The heavy part: a whole page of text."""
    return f"number {number}: " + "first cut the onions, " * 50


def show() -> list[str]:
    slips = [(table, recipe(14 if table % 2 else 7)) for table in range(100)]
    recipes = {id(text) for _, text in slips}
    return [f"{len(slips)} slips, and {len(recipes)} recipes"]
