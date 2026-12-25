"""The rules of Rides. Read the names aloud to somebody who knows the company (`aloud.py`)."""

from datetime import datetime, timedelta

import pytest

from three import booking, driving
from three.billing import Bill, NotPossible
from three.booking import Request, offer
from three.driving import Trip
from three.money import Money, OtherCurrency
from three.office import Office

TAP = datetime(2026, 12, 18, 22, 4)
BEN, RUI = 8, 17


def minutes(number: int) -> datetime:
    """So many minutes after the tap on the button."""
    return TAP + timedelta(minutes=number)


def office(*guests: int, shared: bool = False) -> Office:
    """All these guests want a car, and Ben accepts. He promises to be there after nine minutes."""
    office = Office()
    for guest in guests:
        request = Request(guest, TAP, offer(4.2, shared=shared), shared=shared)
        office.requests[guest] = request
        office.tell(request.accept(BEN, minutes(9)))
    return office


def bills(office: Office) -> dict[int, str]:
    return {
        guest: f"{bill.reason}: {bill.amount}" for guest, bill in office.bills.items()
    }


def test_a_request_has_only_one_driver() -> None:
    request = office(1).requests[1]
    with pytest.raises(booking.NotPossible):
        request.accept(RUI, minutes(3))


def test_whoever_cancels_in_the_first_five_minutes_pays_nothing() -> None:
    rides = office(1)
    rides.tell(rides.requests[1].cancel(minutes(5)))
    assert bills(rides) == {}


def test_whoever_cancels_later_pays_4_euros() -> None:
    rides = office(1)
    rides.tell(rides.requests[1].cancel(minutes(6)))
    assert bills(rides) == {1: "a late no: 4.00 EUR"}


def test_but_if_the_driver_is_more_than_ten_minutes_late_it_costs_nothing() -> None:
    for late, reasons in ((10, {1: "a late no: 4.00 EUR"}), (11, {})):
        rides = office(1)
        rides.tell(rides.requests[1].cancel(minutes(9 + late)))
        assert bills(rides) == reasons


def test_a_driver_has_only_one_trip_at_a_time() -> None:
    rides = office(1, 2, shared=True)
    assert [trip.expected for trip in rides.trips[BEN]] == [{1, 2}]


def test_nobody_has_to_sit_next_to_a_stranger() -> None:
    with pytest.raises(driving.NotPossible, match="does not want to share"):
        office(1, 2, shared=False)


def test_whoever_shares_a_car_pays_30_percent_less() -> None:
    assert offer(4.2) == Money(724)
    assert offer(4.2, shared=True) == Money(507)


def test_a_full_car_takes_nobody() -> None:
    trip = office(1, 2, 3, 4, shared=True).trips[BEN][0]
    with pytest.raises(driving.NotPossible, match="full"):
        trip.take(5, shared=True)


def test_if_a_car_has_no_seat_another_driver_may_come() -> None:
    rides = office(1, 2, 3, 4, shared=True)
    request = rides.requests[5] = Request(5, TAP, offer(4.2, shared=True), shared=True)
    with pytest.raises(driving.NotPossible, match="full"):
        rides.tell(request.accept(BEN, minutes(9)))
    rides.tell(request.accept(RUI, minutes(9)))
    assert rides.trips[RUI][0].expected == {5}


def test_if_one_guest_cancels_the_trip_of_the_other_goes_on() -> None:
    rides = office(1, 2, shared=True)
    [trip] = rides.trips[BEN]
    trip.get_in(1)
    rides.tell(rides.requests[2].cancel(minutes(9)))
    assert trip.on_board == {1}
    rides.tell(trip.get_out(1))
    assert bills(rides) == {2: "a late no: 4.00 EUR", 1: "a trip: 5.07 EUR"}


def test_whoever_sits_in_the_car_gets_a_bill_for_the_trip_and_not_for_a_late_no() -> (
    None
):
    rides = office(1)
    [trip] = rides.trips[BEN]
    trip.get_in(1)
    rides.tell(rides.requests[1].cancel(minutes(9)))
    rides.tell(trip.get_out(1))
    assert bills(rides) == {1: "a trip: 7.24 EUR"}


def test_if_a_guest_has_cancelled_nobody_waits_for_him() -> None:
    rides = office(1)
    rides.tell(rides.requests[1].cancel(minutes(9)))
    with pytest.raises(driving.NotPossible, match="nobody expects"):
        rides.trips[BEN][0].get_in(1)


def test_if_the_same_news_comes_twice_there_is_only_one_bill() -> None:
    rides = office(1)
    [trip] = rides.trips[BEN]
    trip.get_in(1)
    news = trip.get_out(1)
    rides.tell(news)
    rides.bills[1].pay(0)
    rides.tell(news)
    assert rides.bills[1].is_paid


def test_the_parts_of_a_bill_always_add_up() -> None:
    for people in range(1, 8):
        bill = Bill("a trip", Money(1000))
        bill.split(people)
        assert sum(bill.parts, start=Money(0)) == bill.amount


def test_nobody_pays_the_same_part_twice() -> None:
    bill = Bill("a trip", Money(724))
    bill.pay(0)
    with pytest.raises(NotPossible):
        bill.pay(0)


def test_euros_and_francs_cannot_be_added() -> None:
    with pytest.raises(OtherCurrency):
        Money(1000) + Money(1000, "CHF")


def test_a_trip_is_over_when_the_last_guest_has_got_out() -> None:
    trip = Trip(BEN, shared=True)
    trip.take(1, shared=True)
    trip.take(2, shared=True)
    trip.get_in(1)
    trip.get_out(1)
    assert not trip.is_over
    trip.does_not_come(2)
    assert trip.is_over
