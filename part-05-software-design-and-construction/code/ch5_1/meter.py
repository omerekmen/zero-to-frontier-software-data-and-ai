"""One taximeter, built three times: as an object, as two functions, and without any memory."""

from collections.abc import Callable
from functools import reduce


class Meter:
    """The box with the seal. It has one button and one window."""

    def __init__(self) -> None:
        self._cents = 325

    def drive(self, km: int) -> None:
        self._cents += 95 * km

    def read(self) -> int:
        return self._cents


def new_meter() -> tuple[Callable[[int], None], Callable[[], int]]:
    """The same box without a class: two functions that share one name."""
    cents = 325

    def drive(km: int) -> None:
        nonlocal cents
        cents += 95 * km

    def read() -> int:
        return cents

    return drive, read


def drive(cents: int, km: int) -> int:
    """The meter of Fatma remembers nothing: old number in, new number out."""
    return cents + 95 * km


if __name__ == "__main__":
    meter = Meter()
    meter.drive(2)
    meter.drive(1)
    print("the object says    ", meter.read(), "  and inside is", vars(meter))

    press, window = new_meter()
    press(2)
    press(1)
    print("the functions say  ", window(), end="   and inside is ")
    print([cell.cell_contents for cell in window.__closure__ or ()])

    print("without a memory   ", drive(drive(325, 2), 1))
    print("the same in one go ", reduce(drive, [2, 1], 325))

    meter._cents = 0
    print("the seal is broken:", meter.read())
