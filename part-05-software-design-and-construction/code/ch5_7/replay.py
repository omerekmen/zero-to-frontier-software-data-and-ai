"""The same Friday once more, with three words in place of one."""

from datetime import datetime, timedelta

from friday import load
from three.booking import Request
from three.money import Money
from three.office import Office

NOON = datetime(2026, 12, 18, 12)


def at(clock: str) -> datetime:
    """After midnight, it is still Friday for us."""
    hours, minutes = map(int, clock.split(":"))
    return NOON + timedelta(hours=hours - 12 + 24 * (hours < 6), minutes=minutes)


def replay() -> Office:
    office = Office()
    for row in load():
        number = int(row["number"])
        price = Money(int(row["cents"] or 0))
        request = Request(number, at(row["asked"]), price)
        office.requests[number] = request
        if row["accepted"]:
            driver = int(row["driver"])
            office.tell(
                request.accept(driver, at(row["accepted"]) + timedelta(minutes=9))
            )
        if row["cancelled"]:
            office.tell(request.cancel(at(row["cancelled"])))
        if row["got_in"]:
            trip = office.trips[driver][-1]
            trip.get_in(number)
            office.tell(trip.get_out(number))
            office.bills[number].split(int(row["payers"]))
    return office


def main() -> None:
    office = replay()
    trips = [trip for trips in office.trips.values() for trip in trips]
    real = sum(bool(trip.arrived) for trip in trips)
    bills = office.bills.values()
    parts = sum(len(bill.parts) for bill in bills)
    print(f"{len(office.requests):6,} requests")
    print(
        f"{real:6,} trips, and {len(trips) - real} times a driver set off for nothing"
    )
    print(f"{len(bills):6,} bills with {parts:,} parts")


if __name__ == "__main__":
    main()
