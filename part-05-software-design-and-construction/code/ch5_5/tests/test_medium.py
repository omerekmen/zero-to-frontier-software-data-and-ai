"""Medium tests: our code together with a real database."""

from pathlib import Path

import pytest

from service.shelf import Ride, Shelf


@pytest.fixture
def shelf(tmp_path: Path) -> Shelf:
    return Shelf(tmp_path / "rides.db")


def test_a_finished_ride_has_a_price(shelf: Shelf) -> None:
    anas = shelf.order("ana", "card of ana")
    bens = shelf.order("ben", "card of ben")
    shelf.finish(anas, 990)
    assert shelf.ride(anas) == Ride("ana", "card of ana", 990)
    assert shelf.ride(bens) == Ride("ben", "card of ben", None)


def test_there_is_no_ride_8(shelf: Shelf) -> None:
    with pytest.raises(LookupError, match="there is no ride 8"):
        shelf.ride(8)
