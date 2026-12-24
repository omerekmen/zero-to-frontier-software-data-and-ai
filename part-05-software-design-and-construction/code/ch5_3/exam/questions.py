"""The promises of a Shelf, written down as questions."""

from collections.abc import Callable

from parts.needs import Shelf
from parts.ride import Ride

FIRST = Ride(4712, "ana@example.test", "ben@rides.test", 990)
SECOND = Ride(4711, "museum@example.test", "rosa@rides.test", 2000)


def a_new_shelf_is_empty(shelf: Shelf) -> bool:
    return shelf.rides() == []


def what_goes_in_comes_out(shelf: Shelf) -> bool:
    shelf.add(FIRST)
    return shelf.rides() == [FIRST]


def the_order_stays(shelf: Shelf) -> bool:
    shelf.add(FIRST)
    shelf.add(SECOND)
    return shelf.rides() == [FIRST, SECOND]


def the_same_ride_may_come_twice(shelf: Shelf) -> bool:
    shelf.add(FIRST)
    shelf.add(FIRST)
    return shelf.rides() == [FIRST, FIRST]


def my_list_is_my_own(shelf: Shelf) -> bool:
    shelf.add(FIRST)
    shelf.rides().clear()
    return shelf.rides() == [FIRST]


QUESTIONS: list[Callable[[Shelf], bool]] = [
    a_new_shelf_is_empty,
    what_goes_in_comes_out,
    the_order_stays,
    the_same_ride_may_come_twice,
    my_list_is_my_own,
]


def passes(question: Callable[[Shelf], bool], shelf: Shelf) -> bool:
    try:
        return question(shelf)
    except Exception:  # noqa: BLE001 - whoever falls off the chair has failed
        return False
