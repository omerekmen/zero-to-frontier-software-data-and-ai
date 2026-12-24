"""Three laws from school, and what they have to do with patterns. Everything is counted."""

from itertools import product

KM = [1, 2, 3]
LANES = ["left", "right"]
ANSWERS = ["yes", "no"]

type Ride = tuple[str, int | str]
type Question = tuple[tuple[Ride, str], ...]  # a function, written down as a table
type Visitor = tuple[tuple[str, ...], tuple[str, ...]]  # one table for each kind


def questions() -> list[Question]:
    """All functions that answer yes or no for every ride, city or airport."""
    rides: list[Ride] = [("city", km) for km in KM] + [("airport", x) for x in LANES]
    choices = product(ANSWERS, repeat=len(rides))
    return [tuple(zip(rides, choice, strict=True)) for choice in choices]


def visitors() -> list[Visitor]:
    """All pairs of functions: one only for cities, and one only for airports."""
    for_cities = product(ANSWERS, repeat=len(KM))
    for_airports = list(product(ANSWERS, repeat=len(LANES)))
    return [(city, airport) for city in for_cities for airport in for_airports]


def to_visitor(question: Question) -> Visitor:
    city = tuple(answer for (kind, _), answer in question if kind == "city")
    airport = tuple(answer for (kind, _), answer in question if kind == "airport")
    return city, airport


def functions(inputs: int, outputs: int) -> int:
    """How many functions are there? Every input chooses one of the outputs."""
    return sum(1 for _ in product(range(outputs), repeat=inputs))


if __name__ == "__main__":
    print("A ride is a city ride (3 distances) or an airport ride (2 lanes).")
    print("questions with yes or no:", len(questions()))
    print("visitors with two methods:", len(visitors()))
    turned = {to_visitor(question) for question in questions()}
    print("different visitors made from the questions:", len(turned))
    print("every visitor is there:", turned == set(visitors()))

    print(
        "A price depends on the tariff (2) and on the distance (3), and may be 1 of 4."
    )
    print("functions with two inputs:", functions(2 * 3, 4))
    print("functions that return a function:", functions(2, functions(3, 4)))

    print("How many rides can there be?")
    print("five switches:", 2 * 2 * 2 * 2 * 2)
    print("six states:", 1 + 1 + 1 + 1 + 1 + 1)
