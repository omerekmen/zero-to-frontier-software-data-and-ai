"""What one can ask Rides to do. The office has no rules of its own: it takes boxes from the
shelf, asks the model, and tells the others."""

from datetime import timedelta

from .model import billing, booking, driving
from .model.money import Money
from .needs import Bank, Boxes, Clock, Refused, Shelf

type News = booking.RequestAccepted | booking.RequestCancelled | driving.GuestGotOut

NO = (booking.NotPossible, driving.NotPossible, billing.NotPossible)


class Unknown(Exception):
    """There is no request with this number."""


class Office:
    def __init__(self, shelf: Shelf, bank: Bank, now: Clock) -> None:
        self.shelf, self.bank, self.now = shelf, bank, now

    def ask(self, guest: str, km: float, *, shared: bool = False) -> tuple[int, Money]:
        """Somebody wants to go somewhere."""
        price = booking.offer(km, shared=shared)
        with self.shelf as boxes:
            number = len(boxes.requests) + 1
            request = booking.Request(number, self.now(), price, shared=shared)
            boxes.requests[number], boxes.guests[number] = request, guest
        return number, price

    def accept(self, number: int, driver: int, minutes: int) -> None:
        """A driver takes a request, and says when he will be there."""
        promised = self.now() + timedelta(minutes=minutes)
        with self.shelf as boxes:
            self.tell(self.request(number, boxes).accept(driver, promised), boxes)

    def get_in(self, number: int) -> None:
        with self.shelf as boxes:
            self.trip_with(number, boxes).get_in(number)

    def get_out(self, number: int) -> Money:
        """The guest has arrived. What does she have to pay? You may ask twice."""
        with self.shelf as boxes:
            if number not in boxes.bills:
                self.tell(self.trip_with(number, boxes).get_out(number), boxes)
            amount = boxes.bills[number].amount
        self.collect(number)
        return amount

    def cancel(self, number: int) -> Money:
        """The guest does not want the car any more. What does this cost?"""
        with self.shelf as boxes:
            self.tell(self.request(number, boxes).cancel(self.now()), boxes)
            if number not in boxes.bills:
                return Money(0)
            amount = boxes.bills[number].amount
        self.collect(number)
        return amount

    def collect(self, number: int) -> None:
        """First the paper, then the bank, then the paper again."""
        with self.shelf as boxes:
            guest, bill = boxes.guests[number], boxes.bills[number]
        if bill.is_paid:
            return
        try:
            self.bank.charge(number, guest, bill.amount)
        except Refused:
            return  # the bill stays open, and Marta will see it
        with self.shelf as boxes:
            boxes.bills[number].pay(0)

    def collect_the_rest(self) -> None:
        """After a power cut, and once in every night."""
        with self.shelf as boxes:
            unpaid = boxes.unpaid()
        for number in unpaid:
            self.collect(number)

    def tell(self, news: News, boxes: Boxes) -> None:
        """Whenever something has happened here, something has to happen there."""
        match news:
            case booking.RequestAccepted(request, driver, shared):
                trip = boxes.open_trip(driver)
                if trip is None:
                    trip = driving.Trip(driver, shared=shared)
                    boxes.trips[len(boxes.trips) + 1] = trip
                trip.take(request, shared=shared)
            case booking.RequestCancelled(request, driver, late):
                trip = boxes.open_trip(driver) if driver else None
                if trip and trip.does_not_come(request) and late:
                    boxes.bills[request] = billing.Bill("a late no", billing.LATE_NO)
            case driving.GuestGotOut(request):
                price = boxes.requests[request].price
                boxes.bills[request] = billing.Bill("a trip", price)

    def request(self, number: int, boxes: Boxes) -> booking.Request:
        if number not in boxes.requests:
            raise Unknown(number)
        return boxes.requests[number]

    def trip_with(self, number: int, boxes: Boxes) -> driving.Trip:
        driver = self.request(number, boxes).driver
        trip = boxes.open_trip(driver) if driver else None
        if trip is None:
            raise driving.NotPossible("no car is on its way to this guest")
        return trip
