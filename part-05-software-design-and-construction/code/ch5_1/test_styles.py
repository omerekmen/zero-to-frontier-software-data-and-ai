"""Four styles and one answer, and everything else that this chapter promises."""

import random
from pathlib import Path

import pytest

import belt
import blackboard
import exercises
import fatma
import inherit
import meter
import night
import office
import oscar
import paula
import selim
from change import (
    classes,
    classes_kind,
    classes_question,
    cost,
    functions,
    functions_kind,
    functions_question,
)
from million import an_evening, for_fatma, for_oscar


@pytest.mark.parametrize("seed", range(60))
def test_four_styles_and_one_answer(seed: int) -> None:
    dice = random.Random(seed)
    rides = an_evening(dice.randrange(12), dice)
    right = paula.payout(rides)
    assert oscar.payout(for_oscar(rides)) == right
    assert fatma.payout(for_fatma(rides)) == right
    assert selim.payout(rides) == right


def test_the_evening_of_ben() -> None:
    assert paula.payout(paula.EVENING) == 6120
    assert oscar.payout(oscar.EVENING) == fatma.payout(fatma.EVENING) == 6120


def test_the_blackboard() -> None:
    assert blackboard.first_ride()[0] == "18:05"
    assert blackboard.longest_rides_on_paper()[0] == ("20:50", 14)
    assert blackboard.first_ride()[0] == "18:05"
    assert blackboard.longest_rides()[0] == ("20:50", 14)
    assert blackboard.first_ride()[0] == "20:50"


def test_three_meters() -> None:
    box = meter.Meter()
    press, window = meter.new_meter()
    cents = 325
    for km in (2, 1, 14):
        box.drive(km)
        press(km)
        cents = meter.drive(cents, km)
        assert box.read() == window() == cents


def test_two_belts() -> None:
    assert belt.with_lists(belt.rides(1_000)) == belt.with_a_belt(belt.rides(1_000))


def test_all_hours_of_a_day() -> None:
    assert [night.price_at(5, hour) for hour in range(24)] == [800] * 22 + [1000] * 2


def test_the_letter() -> None:
    lines = Path(__file__).with_name("evening.csv").read_text().split()
    rides = [office.to_ride(*line.split(",")) for line in lines]
    assert rides == list(fatma.EVENING)
    assert office.letter("Ben", rides).endswith("5 rides, and you get 61.20 euros.")
    assert office.letter("Ana", []).endswith("0 rides, and you get 0.00 euros.")
    with pytest.raises(ValueError, match="hourly"):
        office.to_ride("hourly", "3", "done")


def test_the_changes() -> None:
    for before, after in (
        (classes, classes_kind),
        (classes, classes_question),
    ):
        for km in (1, 12):
            for kind in ("City", "Airport"):
                old, new = getattr(before, kind)(km), getattr(after, kind)(km)
                assert old.price() == new.price() and old.minutes() == new.minutes()
                assert old.line() == new.line()
    for km in (1, 12):
        city, airport = classes_question.City(km), classes_question.Airport(km)
        assert city.co2() == functions_question.co2(functions_question.City(km))
        assert airport.co2() == functions_question.co2(functions_question.Airport(km))
        assert functions.price(functions.City(km)) == classes.City(km).price()
    hourly, value = classes_kind.Hourly(3), functions_kind.Hourly(3)
    assert hourly.price() == functions_kind.price(value) == 8400
    assert hourly.minutes() == functions_kind.minutes(value) == 180
    assert hourly.line() == functions_kind.line(value) == "by the hour, 3 h"


def test_the_cost_of_a_change() -> None:
    assert cost.cost("a\nb\nc", "a\nx\nb\nc\ny") == (2, 2, 0)
    assert cost.cost("a\nb\nc", "a\nx\nc") == (1, 1, 1)


def test_a_list_that_cannot_count() -> None:
    rides = inherit.CountingList()
    rides.extend([5, 12])
    better = inherit.Counting()
    better.add(5, 12)
    assert (rides.added, better.added) == (0, 2)


def test_the_answers() -> None:
    assert exercises.add_repaired(5) == (5,) and exercises.add_repaired(12) == (12,)
    assert [tariff(10) for tariff in exercises.new_tariffs()] == [1300] * 3
    assert exercises.new_tariff(300)(10) == 1250
