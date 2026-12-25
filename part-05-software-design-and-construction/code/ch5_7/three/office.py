"""The office carries the news from one context to the next. It has no rules of its own."""

from collections import defaultdict

from . import billing, booking, driving
from .money import Money

type News = booking.RequestAccepted | booking.RequestCancelled | driving.GuestGotOut


class Office:
    def __init__(self) -> None:
        self.requests: dict[int, booking.Request] = {}
        self.trips: defaultdict[int, list[driving.Trip]] = defaultdict(list)
        self.bills: dict[int, billing.Bill] = {}

    def tell(self, news: News) -> None:
        """Whenever something has happened here, something has to happen there."""
        match news:
            case booking.RequestAccepted(request, driver, shared):
                try:
                    self.trip_of(driver, shared=shared).take(request, shared=shared)
                except driving.NotPossible:
                    self.requests[request].reopen()
                    raise
            case booking.RequestCancelled(request, driver, late):
                if driver and self.trips[driver][-1].does_not_come(request) and late:
                    self.write_bill(request, "a late no", billing.LATE_NO)
            case driving.GuestGotOut(request):
                self.write_bill(request, "a trip", self.requests[request].price)

    def trip_of(self, driver: int, *, shared: bool) -> driving.Trip:
        """A driver has only one trip at a time."""
        trips = self.trips[driver]
        if not trips or trips[-1].is_over:
            trips.append(driving.Trip(driver, shared=shared))
        return trips[-1]

    def write_bill(self, request: int, reason: str, amount: Money) -> None:
        """If the same news comes twice, there is still only one bill."""
        self.bills.setdefault(request, billing.Bill(reason, amount))
