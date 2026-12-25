"""Ana and Carl do not know each other, and share a car. Then Carl changes his mind."""

from datetime import datetime, timedelta

from three.booking import Request, offer
from three.office import Office

TAP = datetime(2026, 12, 18, 22, 4)


def main() -> None:
    office = Office()
    names = {1: "Ana", 2: "Carl"}
    for number, km in ((1, 4.2), (2, 7.0)):
        request = Request(number, TAP, offer(km, shared=True), shared=True)
        print(f"{names[number]} pays {request.price}, and alone {offer(km)}")
        office.requests[number] = request
        office.tell(request.accept(driver=8, promised=TAP + timedelta(minutes=9)))
    [trip] = office.trips[8]
    print(f"one trip, and {len(trip.expected)} guests are expected")
    trip.get_in(1)
    office.tell(office.requests[2].cancel(TAP + timedelta(minutes=9)))
    print(f"Carl cancels. In the car: {[names[guest] for guest in trip.on_board]}")
    office.tell(trip.get_out(1))
    for number, bill in office.bills.items():
        print(f"{names[number]} gets a bill for {bill.reason}: {bill.amount}")


if __name__ == "__main__":
    main()
