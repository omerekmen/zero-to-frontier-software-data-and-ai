"""Small tests: one function or one class, and nothing around it."""

from service.desk import Desk
from service.price import price
from service.shelf import Ride


class PaperShelf:
    """A stand-in for the database: it knows one ride, and remembers its price."""

    def __init__(self) -> None:
        self.ride_7 = Ride("ana", "card of ana")

    def ride(self, number: int) -> Ride:
        assert number == 7
        return self.ride_7

    def finish(self, number: int, cents: int) -> None:
        assert number == 7
        self.ride_7 = self.ride_7._replace(cents=cents)


class ToyBank:
    """A stand-in for the bank: it takes no money, but it writes down who had to pay."""

    def __init__(self) -> None:
        self.charged: list[tuple[str, int]] = []

    def charge(self, card: str, cents: int) -> None:
        self.charged.append((card, cents))


def test_seven_kilometres_by_day() -> None:
    assert price(7, hour=14) == 990


def test_the_night_is_from_ten_to_six() -> None:
    assert price(7, hour=21) == price(7, hour=6) == 990
    assert price(7, hour=22) == price(7, hour=5) == 1237


def test_whoever_has_ordered_pays() -> None:
    shelf, bank = PaperShelf(), ToyBank()
    assert Desk(shelf, bank).finish(7, km=7, hour=14) == 990
    assert bank.charged == [("card of ana", 990)]
    assert shelf.ride_7.cents == 990
