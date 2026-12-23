"""A test that does not wait for bad luck: it makes two riders meet at the worst place."""

from collections.abc import Callable
from contextlib import suppress
from threading import Barrier, BrokenBarrierError, Thread

import pytest

from dispatch import Fleet

type Way = Callable[[Fleet, str], str | None]


def two_riders_one_driver(way: Way) -> list[str | None]:
    """Both riders ask for the only driver, and meet while they wait for the price."""
    barrier = Barrier(2)

    def meet() -> None:
        with suppress(BrokenBarrierError):  # the other one cannot come? Then go on
            barrier.wait(timeout=0.2)

    fleet = Fleet(["Rui"], ask=meet)
    answers: list[str | None] = []
    riders = [
        Thread(target=lambda name=name: answers.append(way(fleet, name)))
        for name in ("Maya", "Tom")
    ]
    for rider in riders:
        rider.start()
    for rider in riders:
        rider.join()
    return answers


@pytest.mark.parametrize("way", [Fleet.patient, Fleet.quick])
def test_only_one_rider_gets_the_driver(way: Way) -> None:
    assert sorted(two_riders_one_driver(way), key=str) == [None, "Rui"]


def test_the_careless_way_is_caught_every_time() -> None:
    for _ in range(100):
        assert two_riders_one_driver(Fleet.careless) == ["Rui", "Rui"]
