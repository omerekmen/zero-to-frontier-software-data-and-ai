"""Ana cancels at the very moment when she gets into the car. What does she pay?

Every piece of news needs some time, and it may even come twice. Tries every order.
"""

from collections import Counter
from collections.abc import Callable
from datetime import datetime, timedelta
from itertools import combinations

from three.billing import LATE_NO, Bill
from three.booking import Request, RequestCancelled, offer
from three.driving import GuestGotOut, NotPossible
from three.office import News, Office

TAP = datetime(2026, 12, 18, 22, 4)


class TwoJudges(Office):
    """Billing believes everybody: a late no brings a bill, and a trip brings one, too."""

    def tell(self, news: News) -> None:
        match news:
            case RequestCancelled(request, driver, late) if driver and late:
                self.trips[driver][-1].does_not_come(request)
                self.bills[request] = Bill("a late no", LATE_NO)
            case GuestGotOut(request):
                self.bills[request] = Bill("a trip", self.requests[request].price)
            case _:
                super().tell(news)


def play(office: Office, order: list[str]) -> tuple[bool, int]:
    """Has Ana had a trip, and how many cents has she paid?"""
    ana = office.requests[1] = Request(1, TAP, offer(4.2))
    office.tell(ana.accept(driver=8, promised=TAP + timedelta(minutes=9)))
    [trip] = office.trips[8]
    news: dict[str, News] = {}
    paid = 0
    for step in order:
        if step == "cancel":
            news["no"] = ana.cancel(TAP + timedelta(minutes=9))
        elif step == "get in":
            try:
                trip.get_in(1)
            except (
                NotPossible
            ):  # nobody expects her any more, so she stays on the street
                break
        elif step == "get out":
            news["arrived"] = trip.get_out(1)
        else:
            office.tell(news[step])
        if 1 in office.bills and not office.bills[1].is_paid:
            paid += office.bills[1].pay(0).cents
    return bool(trip.arrived), paid


def orders() -> list[list[str]]:
    """Her tap and its news, mixed in every way with the trip and its news."""
    tap, way = ["cancel", "no", "no"], ["get in", "get out", "arrived", "arrived"]
    mixed = []
    for places in combinations(range(len(tap) + len(way)), len(tap)):
        one, other = iter(tap), iter(way)
        every = range(len(tap) + len(way))
        mixed.append([next(one if place in places else other) for place in every])
    return mixed


def main() -> None:
    print(
        f"{len(orders())} orders. She should pay 7.24 for a trip, or 4.00 for a late no"
    )
    kinds: list[tuple[str, Callable[[], Office]]] = [
        ("two judges", TwoJudges),
        ("one judge", Office),
    ]
    for name, kind in kinds:
        ends = Counter(play(kind(), order) for order in orders())
        right = ends[True, 724] + ends[False, 400]
        most = max(cents for _, cents in ends)
        print(
            f"{name:10} {right:2} orders are right. The most that she pays: {most / 100}"
        )


if __name__ == "__main__":
    main()
