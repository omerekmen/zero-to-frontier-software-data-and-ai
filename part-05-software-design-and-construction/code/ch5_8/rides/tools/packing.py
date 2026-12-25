"""How a box becomes a text for the database, and a box again. The model knows nothing of it."""

import json
from datetime import datetime

from ..model.billing import Bill
from ..model.booking import Request
from ..model.driving import Trip
from ..model.money import Money


def pack(box: Request | Trip | Bill | str) -> str:
    match box:
        case Request():
            what: object = {
                "asked": box.asked.isoformat(),
                "cents": box.price.cents,
                "shared": box.shared,
                "driver": box.driver,
                "promised": box.promised and box.promised.isoformat(),
                "cancelled": box.cancelled,
            }
        case Trip():
            what = {
                "driver": box.driver,
                "shared": box.shared,
                "seats": box.seats,
                "expected": sorted(box.expected),
                "on_board": sorted(box.on_board),
                "arrived": box.arrived,
                "over": box.is_over,
            }
        case Bill():
            what = {
                "reason": box.reason,
                "cents": box.amount.cents,
                "parts": [part.cents for part in box.parts],
                "paid": sorted(box.paid),
                "over": box.is_paid,
            }
        case str():
            what = box
    return json.dumps(what)


def request(number: int, text: str) -> Request:
    it = json.loads(text)
    box = Request(
        number,
        datetime.fromisoformat(it["asked"]),
        Money(it["cents"]),
        shared=it["shared"],
    )
    box.driver, box.cancelled = it["driver"], it["cancelled"]
    box.promised = it["promised"] and datetime.fromisoformat(it["promised"])
    return box


def guest(number: int, text: str) -> str:
    return str(json.loads(text))


def trip(number: int, text: str) -> Trip:
    it = json.loads(text)
    box = Trip(it["driver"], shared=it["shared"], seats=it["seats"])
    box.expected, box.on_board = set(it["expected"]), set(it["on_board"])
    box.arrived = it["arrived"]
    return box


def bill(number: int, text: str) -> Bill:
    it = json.loads(text)
    box = Bill(it["reason"], Money(it["cents"]))
    box.parts = [Money(cents) for cents in it["parts"]]
    box.paid = set(it["paid"])
    return box
