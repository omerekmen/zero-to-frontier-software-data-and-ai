"""Facade. Free to change: everything behind one door."""


def _cook(dish: str) -> str:
    return f"kitchen: {dish}"


def _pour(drink: str) -> str:
    return f"bar: {drink}"


def _charge(cents: int) -> str:
    return f"till: {cents / 100:.2f} euros"


def lunch() -> list[str]:
    return [_cook("soup"), _pour("water"), _charge(750)]


def show() -> list[str]:
    return lunch()
