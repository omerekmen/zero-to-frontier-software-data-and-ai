"""What the office needs from the world: a shelf, a bank, a clock. It says what, and not how."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from types import TracebackType
from typing import Protocol

from .model.billing import Bill
from .model.booking import Request
from .model.driving import Trip
from .model.money import Money

type Clock = Callable[[], datetime]


class Drawer[Box](Protocol):
    """A dictionary would do. So would a table in a database."""

    def __len__(self) -> int: ...
    def __contains__(self, number: object, /) -> bool: ...
    def __getitem__(self, number: int, /) -> Box: ...
    def __setitem__(self, number: int, box: Box, /) -> None: ...


class Boxes(Protocol):
    @property
    def requests(self) -> Drawer[Request]: ...
    @property
    def guests(self) -> Drawer[str]: ...
    @property
    def trips(self) -> Drawer[Trip]: ...
    @property
    def bills(self) -> Drawer[Bill]: ...
    def open_trip(self, driver: int) -> Trip | None: ...
    def unpaid(self) -> list[int]: ...


class Shelf(Protocol):
    """What happens inside of one `with` is kept together, or forgotten together."""

    def __enter__(self) -> Boxes: ...
    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
        /,
    ) -> None: ...


class Refused(Exception):
    """The bank says no."""


class Bank(Protocol):
    def charge(self, bill: int, guest: str, amount: Money) -> None:
        """The bank knows the card of the guest. It takes the money for a bill only once."""


@dataclass(frozen=True)
class Line:
    """One line on the screen on Maya's wall."""

    driver: int
    guests: int
    money: Money


class Board(Protocol):
    """It answers questions, and never changes anything."""

    def today(self) -> list[Line]: ...
