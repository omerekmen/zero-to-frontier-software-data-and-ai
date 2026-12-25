"""What nobody had asked the programs of one week in chapter 5.4."""

from week.maps import MilesAhead, MilesMap
from week.trips import Ride, Trip
from week.undo import Assign, History, Plan


def test_the_price_of_a_ride() -> None:
    assert Ride(5).price() == 800
    assert Trip((Ride(5), Ride(0))).price() == 1125


def test_after_a_new_step_there_is_nothing_to_do_again() -> None:
    plan: Plan = {}
    history = History(plan)
    history.do(Assign(7, "ben"))
    history.undo()
    history.do(Assign(8, "tiago"))
    assert history.undone == []


def test_every_request_is_counted_once() -> None:
    boston = MilesAhead()
    MilesMap(boston).km("museum", "airport")
    MilesMap(boston).km("museum", "airport")
    assert boston.requests == 2
