"""One door, and the guest says exactly what he wants: the idea of GraphQL in a hundred lines."""

import re
from collections.abc import Callable, Iterator
from typing import Any, NamedTuple

MOST = 10_000


class Wish(NamedTuple):
    name: str
    first: int  # how many of them, if it is a list
    inside: list[Wish]


def parse(question: str) -> list[Wish]:
    """`{ rides(first: 10) { number driver { name } } }` becomes a tree of wishes."""
    words = iter(re.findall(r"\w+|[{}]", question))
    next(words)
    return level(words)


def level(words: Iterator[str]) -> list[Wish]:
    wishes: list[Wish] = []
    for word in words:
        if word == "}":
            break
        if word == "{":
            wishes[-1].inside.extend(level(words))
        elif word == "first":
            wishes[-1] = wishes[-1]._replace(first=int(next(words)))
        else:
            wishes.append(Wish(word, 1, []))
    return wishes


def things(wishes: list[Wish]) -> int:
    """How many things can come back? One can know this before anybody has begun to work."""
    return sum(wish.first * (1 + things(wish.inside)) for wish in wishes if wish.inside)


class Shelf:
    """Rides and drivers, and a counter for the questions to the database."""

    def __init__(self) -> None:
        self.asked = 0
        self.rides = [
            {"number": number, "cents": 325 + 95 * number, "driver": number % 4}
            for number in range(1, 101)
        ]

    def newest(self, first: int) -> list[dict[str, Any]]:
        self.asked += 1
        return self.rides[-first:]

    def drivers(self, numbers: set[int]) -> dict[int, dict[str, Any]]:
        self.asked += 1
        names = ("Ben", "Eva", "Finn", "Dana")
        return {number: {"name": names[number], "stars": 5} for number in numbers}


def one_by_one(shelf: Shelf, rides: list[dict[str, Any]]) -> list[Any]:
    """Every ride asks for its own driver."""
    return [shelf.drivers({ride["driver"]})[ride["driver"]] for ride in rides]


def collected(shelf: Shelf, rides: list[dict[str, Any]]) -> list[Any]:
    """First collect all the numbers, and then ask once."""
    found = shelf.drivers({ride["driver"] for ride in rides})
    return [found[ride["driver"]] for ride in rides]


type Drivers = Callable[[Shelf, list[dict[str, Any]]], list[Any]]


def answer(question: str, shelf: Shelf, drivers: Drivers = collected) -> Any:
    [wish] = wishes = parse(question)
    if (many := things(wishes)) > MOST:
        raise ValueError(f"this could be {many:,} things, and we only give {MOST:,}")
    rides = shelf.newest(wish.first)
    rows: list[dict[str, Any]] = [{} for _ in rides]
    for field in wish.inside:
        values = (
            drivers(shelf, rides)
            if field.name == "driver"
            else [ride[field.name] for ride in rides]
        )
        for row, value in zip(rows, values, strict=True):
            inside = {part.name: value[part.name] for part in field.inside}
            row[field.name] = inside if field.inside else value
    return {wish.name: rows}


def main() -> None:
    question = "{ rides(first: 10) { number cents driver { name } } }"
    print(question)
    for plan in (one_by_one, collected):
        shelf = Shelf()
        answer(question, shelf, plan)
        print(f"  {plan.__name__:12}{shelf.asked:3} questions to the database")
    print("\nhow many things can one question ask for?")
    inner = "rides(first: 100) { number }"
    for what in (
        "a hundred rides",
        "... their drivers, and a hundred rides of each",
        "... and once more",
        "... and once more",
    ):
        print(f"  {what:48}{things(parse(f'{{ {inner} }}')):12,}")
        inner = f"rides(first: 100) {{ driver {{ {inner} }} }}"
    try:
        answer(f"{{ {inner} }}", Shelf())
    except ValueError as no:
        print(f"the door: {no}")


if __name__ == "__main__":
    main()
