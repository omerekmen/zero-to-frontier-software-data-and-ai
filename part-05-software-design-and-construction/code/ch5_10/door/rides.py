"""The door of Rides for strangers: what one can ask, and what the answers look like."""

import json
import sys
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Any

from . import pages
from .keys import once
from .problem import Problem
from .shelf import Row, Shelf
from .web import Answer, Question, serve

KM = {  # the map has moved out (chapter 5.9), and these are its answers
    ("station", "castle"): 2.1,
    ("market", "airport"): 6.9,
    ("station", "airport"): 8.1,
    ("castle", "market"): 0.9,
}
PLACES = {place for way in KM for place in way}


def now() -> datetime:
    return datetime.now(UTC)


class Door:
    def __init__(self, path: Path | str, clock: Callable[[], datetime] = now) -> None:
        self.shelf, self.clock = Shelf(path), clock

    def __call__(self, question: Question) -> Answer:
        try:
            return self.answer(question)
        except Problem as problem:
            return problem.answer()

    def answer(self, question: Question) -> Answer:
        match question.method, question.path.strip("/").split("/"):
            case "POST", ["rides"]:
                order = read(question)
                return once(self.shelf, question, lambda: self.order(order))
            case "GET", ["rides"]:
                return self.list(question.asked)
            case "GET", ["rides", number]:
                return Answer(200, show(self.find(number)))
            case "PUT", ["rides", number, "cancellation"]:
                return self.cancel(self.find(number))
            case _, ["rides"]:
                raise Problem(405, "method", "Not like this", {"Allow": "GET, POST"})
        raise Problem(404, "nothing-here", "There is nothing at this address")

    def order(self, order: dict[str, Any]) -> Answer:
        way = (order["from"], order["to"])
        cents = 325 + round(95 * KM[way])
        number = self.shelf.add(*way, cents, self.time())
        ride = self.shelf.find(number)
        assert ride
        return Answer(201, show(ride), {"Location": f"/rides/{number}"})

    def list(self, asked: Mapping[str, str]) -> Answer:
        wish = asked.get("limit", "20")
        if not wish.isdecimal() or int(wish) == 0:
            raise Problem(400, "limit", "The limit is a number from 1 on")
        limit = min(int(wish), 100)
        last = pages.find(asked["after"]) if "after" in asked else sys.maxsize
        rows = self.shelf.before(last, limit + 1)  # is there one more?
        following = None
        if len(rows) > limit:
            mark = pages.bookmark(rows[limit - 1].number)
            following = f"/rides?limit={limit}&after={mark}"
        return Answer(200, {"rides": list(map(show, rows[:limit])), "next": following})

    def cancel(self, ride: Row) -> Answer:
        if ride.state == "arrived":
            title = "This ride is over"
            raise Problem(409, "ride-is-over", title, state=ride.state)
        if ride.state != "cancelled":  # twice is the same as once
            self.shelf.move(ride.number, "cancelled", self.time())
        return Answer(200, show(self.find(str(ride.number))))

    def find(self, number: str) -> Row:
        ride = self.shelf.find(int(number)) if number.isdecimal() else None
        if not ride:
            raise Problem(404, "no-such-ride", f"There is no ride {number}")
        return ride

    def time(self) -> str:
        return self.clock().astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def read(question: Question) -> dict[str, Any]:
    """Finds everything that is wrong, and not only the first thing."""
    try:
        order = json.loads(question.body)
    except ValueError as error:
        raise Problem(400, "not-json", "This is not JSON") from error
    if not isinstance(order, dict):
        raise Problem(400, "not-json", "Please send an object")
    errors = [
        {"field": name, "problem": f"we do not know the place {order.get(name)!r}"}
        for name in ("from", "to")
        if order.get(name) not in PLACES
    ]
    if not errors and (order["from"], order["to"]) not in KM:
        errors = [{"field": "to", "problem": "there is no way from here to there"}]
    if errors:
        title = "We cannot send a car"
        raise Problem(422, "order-is-wrong", title, errors=errors)
    return order


def show(ride: Row) -> dict[str, Any]:
    """The ride as strangers see it. The shelf may change, and this may not."""
    return {
        "number": str(ride.number),
        "state": ride.state,
        "from": ride.start,
        "to": ride.goal,
        "price": {"amount": ride.cents, "currency": "EUR"},
        "asked_at": ride.asked_at,
    }


if __name__ == "__main__":
    port, path, *stopped = sys.argv[
        1:
    ]  # for a demonstration, the clock can stand still
    clock = partial(datetime.fromisoformat, *stopped) if stopped else now
    serve(int(port), Door(path, clock))
