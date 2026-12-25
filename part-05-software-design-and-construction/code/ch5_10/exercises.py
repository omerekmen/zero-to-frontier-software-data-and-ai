"""The programs behind some of the answers."""

from collections.abc import Callable
from copy import deepcopy

from compat import Guard
from contract import API
from graph import parse, things
from scroll import after, skip
from wire import varint, write


def exercise_4() -> None:
    rides = list(range(10, 0, -1))
    first = rides[:4]
    now = [12, 11, *rides]
    print(f"   the first page {first}, then 11 and 12 come")
    print(f"   skip four      {skip(now, 4, first)}")
    print(f"   after ride 7   {after(now, 4, first)}")


def exercise_5() -> None:
    """Three rides were ordered in the same minute, and the bookmark only holds the time."""
    rides = [("22:55", 6), ("22:52", 5), ("22:52", 4), ("22:52", 3), ("22:50", 2)]
    plans: dict[str, Callable[[tuple[str, int], tuple[str, int]], bool]] = {
        "earlier than the last one": lambda ride, last: ride[0] < last[0],
        "not later than the last one": lambda ride, last: ride[0] <= last[0],
        "time and number": lambda ride, last: ride < last,
    }
    for name, belongs in plans.items():
        first = rides[:2]
        second = [ride for ride in rides if belongs(ride, first[-1])]
        print(f"   {name:29}{[ride[1] for ride in first + second]}")


def exercise_9() -> None:
    """Six changes, and what the guard says. The price with the tip is not among its notes."""
    api = deepcopy(API)
    schemas, paths = api["components"]["schemas"], api["paths"]
    paths["/places"] = {"get": {"responses": {"200": {"description": "All of them"}}}}
    schemas["Order"]["properties"]["note"] = {"type": "string"}
    paths["/rides"]["get"]["parameters"][0]["schema"]["maximum"] = 50
    schemas["Money"]["properties"]["amount"]["description"] = "The tip is a part of it"
    place = {"$ref": "#/components/schemas/Place"}
    schemas["Ride"]["properties"]["to"] = {"anyOf": [place, {"type": "null"}]}
    schemas["Place"]["enum"].append("harbour")
    for note in Guard(API, api).look():
        print(f"   {note.mark} {note.where}: {note.text}")


def exercise_10() -> None:
    print(f"   300 is {varint(300).hex(' ')}")
    print(f"   field 3 with the text ok is {write({3: 'ok'}).hex(' ')}")


def exercise_12() -> None:
    question = "{ rides(first: 50) { driver { rides(first: 20) { number } } } }"
    print(f"   {things(parse(question)):,} things")


def main() -> None:
    for number, exercise in (
        (4, exercise_4),
        (5, exercise_5),
        (9, exercise_9),
        (10, exercise_10),
        (12, exercise_12),
    ):
        print(f"{number}.")
        exercise()


if __name__ == "__main__":
    main()
