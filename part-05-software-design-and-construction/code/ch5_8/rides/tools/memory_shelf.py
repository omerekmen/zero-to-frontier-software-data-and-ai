"""A shelf in the memory, for tests. When the program ends, everything is gone."""

from copy import deepcopy
from dataclasses import dataclass, field
from types import TracebackType

from ..model.billing import Bill
from ..model.booking import Request
from ..model.driving import Trip
from ..model.money import Money
from ..needs import Line


@dataclass
class Dictionaries:
    requests: dict[int, Request] = field(default_factory=dict)
    guests: dict[int, str] = field(default_factory=dict)
    trips: dict[int, Trip] = field(default_factory=dict)
    bills: dict[int, Bill] = field(default_factory=dict)

    def open_trip(self, driver: int) -> Trip | None:
        for trip in self.trips.values():
            if trip.driver == driver and not trip.is_over:
                return trip
        return None

    def unpaid(self) -> list[int]:
        return [number for number, bill in self.bills.items() if not bill.is_paid]


class MemoryShelf:
    def __init__(self) -> None:
        self.kept = Dictionaries()

    def __enter__(self) -> Dictionaries:
        self.copy = deepcopy(self.kept)
        return self.copy

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        if error is None:
            self.kept = self.copy

    def today(self) -> list[Line]:
        """The same shelf can also answer the questions of the board."""
        lines: dict[int, Line] = {}
        for number, bill in self.kept.bills.items():
            driver = self.kept.requests[number].driver
            if driver and bill.reason == "a trip":
                old = lines.get(driver, Line(driver, 0, Money(0)))
                lines[driver] = Line(driver, old.guests + 1, old.money + bill.amount)
        return [lines[driver] for driver in sorted(lines)]
