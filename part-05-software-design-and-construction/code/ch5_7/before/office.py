"""The office carries the news from one context to the next. It has no rules of its own."""

from collections import defaultdict

from three import billing
from three.money import Money

from . import booking, driving

type News = booking.RequestAccepted | booking.RequestCancelled | driving.GuestGotOut


class Office:
    def __init__(self) -> None:
        self.requests: dict[int, booking.Request] = {}
        self.trips: defaultdict[int, list[driving.Trip]] = defaultdict(list)
        self.bills: dict[int, billing.Bill] = {}

    def tell(self, news: News) -> None:
        """Whenever something has happened here, something has to happen there."""
        match news:
            case booking.RequestAccepted(request, driver):
                try:
                    self.start_trip(driver, request)
                except driving.NotPossible:
                    self.requests[request].reopen()
                    raise
            case booking.RequestCancelled(request, driver, late):
                if driver and self.trips[driver][-1].does_not_come() and late:
                    self.write_bill(request, "a late no", billing.LATE_NO)
            case driving.GuestGotOut(request):
                self.write_bill(request, "a trip", self.requests[request].price)

    def start_trip(self, driver: int, request: int) -> None:
        """A driver has only one trip at a time."""
        trips = self.trips[driver]
        if trips and trips[-1].request == request:
            return  # the same news has come twice
        if trips and not trips[-1].is_over:
            raise driving.NotPossible("this driver already has a trip")
        trips.append(driving.Trip(driver, request))

    def write_bill(self, request: int, reason: str, amount: Money) -> None:
        """If the same news comes twice, there is still only one bill."""
        self.bills.setdefault(request, billing.Bill(reason, amount))
