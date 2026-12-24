"""Tests for the programs of chapter 5.4."""

import csv
import random
from collections.abc import Iterator
from pathlib import Path

import pytest

import back
import boxes
import cafe
import count
import exercises
import hooks
import layers
import monkey
import names
import powers
import server
import share
import shared
import states
import switches
import traps
from classic.singleton import Till
from week.bell import Bell, Ride, SturdyBell
from week.maps import Counting, Limited, MilesAhead, MilesMap, Remembering
from week.trips import Ride as OneRide
from week.trips import Trip
from week.undo import Assign, History, Plan


@pytest.fixture(autouse=True)
def a_new_till() -> Iterator[None]:
    shared.new_program()
    yield
    shared.new_program()


# The ride


def test_a_ride_goes_its_way() -> None:
    ride = states.Ride()
    for button in ("accept", "start", "finish", "pay"):
        ride.press(button)
    assert ride.state == "paid"


def test_a_paid_ride_cannot_be_cancelled() -> None:
    ride = states.Ride()
    for button in ("accept", "start", "finish", "pay"):
        ride.press(button)
    with pytest.raises(ValueError, match="a ride that is paid cannot cancel"):
        ride.press("cancel")


def test_every_state_can_be_reached() -> None:
    assert set(states.NEXT.values()) | {"new"} == {
        "new",
        "accepted",
        "driving",
        "finished",
        "paid",
        "cancelled",
    }


def test_the_switches_allow_nonsense() -> None:
    ways = monkey.all_ways()
    assert len(ways) == 14
    assert sum(on in monkey.MAKES_SENSE for on in ways) == 7


def test_the_shortest_ways_are_right() -> None:
    for on, way in monkey.all_ways().items():
        ride = switches.Ride()
        for button in way:
            getattr(ride, button)()
        assert monkey.is_on(ride) == on


def test_the_monkey_stays_inside_of_what_can_be_reached() -> None:
    assert set(monkey.play(2_000, 12, seed=1)) <= set(monkey.all_ways())


# The café


@pytest.mark.parametrize("name", cafe.PATTERNS)
def test_both_versions_play_the_same_scene(name: str) -> None:
    assert cafe.scene("today", name) == cafe.scene("classic", name)


@pytest.mark.parametrize("name", cafe.PATTERNS)
def test_the_short_version_is_not_longer(name: str) -> None:
    row = count.count(name)
    assert row.lines_today <= row.lines_1994
    assert row.classes_today <= row.classes_1994


def test_there_are_23() -> None:
    assert len(set(cafe.PATTERNS)) == 23


def test_lines_are_counted_without_docstrings_and_imports() -> None:
    source = '"""Doc."""\nimport os\n\n\ndef one():\n    """Doc."""\n    return 1\n'
    assert count.lines(source) == 2
    assert count.lines(source + "\n\ndef show():\n    return 2\n") == 2


# The week


def test_the_adapter_speaks_of_kilometres() -> None:
    assert MilesMap(MilesAhead()).km("museum", "airport") == 5


def test_a_box_that_remembers_asks_once() -> None:
    inside = Counting(MilesMap(MilesAhead()))
    outside = Counting(Remembering(inside))
    asked = [outside.km("museum", "airport") for _ in range(5)]
    assert asked == [5] * 5
    assert (outside.questions, inside.questions) == (5, 1)


def test_boxes_do_not_change_an_answer() -> None:
    plain = MilesMap(MilesAhead())
    boxed = Limited(Remembering(Counting(plain)), limit=10_000)
    for start, end in boxes.questions(500, seed=3):
        assert boxed.km(start, end) == plain.km(start, end)


def test_the_order_of_the_boxes_matters() -> None:
    asked = boxes.questions(1_000, seed=54)
    service = MilesMap(MilesAhead())
    assert boxes.answered(Limited(Remembering(service), 100), asked) == 100
    assert boxes.answered(Remembering(Limited(service, 100)), asked) == 1_000


def test_the_bell_calls_everybody_in_order() -> None:
    called: list[str] = []
    bell = Bell()
    bell.listeners.append(lambda ride: called.append(f"one {ride.number}"))
    bell.listeners.append(lambda ride: called.append(f"two {ride.number}"))
    bell.ring(Ride(7, "ana", "ben", 1060))
    assert called == ["one 7", "two 7"]


def no_number(_: Ride) -> None:
    int("x")


def no_ride(_: Ride) -> None:
    raise LookupError("which ride?")


def test_the_sturdy_bell_reports_all_problems() -> None:
    bell = SturdyBell()
    bell.listeners = [no_number, no_ride, lambda _: None]
    with pytest.raises(ExceptionGroup) as caught:
        bell.ring(traps.RIDE)
    kinds = [type(problem) for problem in caught.value.exceptions]
    assert kinds == [ValueError, LookupError]


def test_undo_and_redo_against_photos() -> None:
    dice = random.Random(5)
    for _ in range(100):
        plan: Plan = {ride: "ben" for ride in range(3)}
        history = History(plan)
        photos, here = [dict(plan)], 0
        for _ in range(40):
            what = dice.choice(["do", "do", "undo", "redo"])
            if what == "do":
                history.do(Assign(dice.randrange(6), dice.choice("abc")))
                photos[here + 1 :] = [dict(plan)]
                here += 1
            elif what == "undo" and here > 0:
                history.undo()
                here -= 1
            elif what == "redo" and here + 1 < len(photos):
                history.redo()
                here += 1
            assert plan == photos[here]


def test_a_trip_costs_what_its_rides_cost() -> None:
    inner = Trip((OneRide(5), OneRide(7)))
    outer = Trip((inner, OneRide(12), Trip(())))
    assert outer.price() == sum(OneRide(km).price() for km in (5, 7, 12))


# What can go wrong


def test_a_bell_holds_back_what_it_calls() -> None:
    assert traps.forgotten() == 1_000
    assert traps.not_held_back() == 0
    assert traps.only_a_hint() == "gone at once"


def test_a_crash_silences_the_others() -> None:
    listeners = [traps.receipt, traps.broken, traps.driver]
    assert "driver" not in traps.called(Bell(), listeners)
    assert "driver" in traps.called(SturdyBell(), listeners)


def test_whoever_leaves_takes_the_next_one_with_him() -> None:
    listeners = [traps.only_once, traps.receipt, traps.driver]
    assert traps.called(Bell(), listeners) == "welcome, driver"
    assert traps.called(SturdyBell(), listeners) == "welcome, receipt, driver"


def test_two_bells_never_come_to_an_end() -> None:
    assert traps.echo().startswith("RecursionError")


def test_one_till_makes_tests_depend_on_each_other() -> None:
    pays, new_day = shared.test_a_guest_pays, shared.test_a_new_day_begins_with_nothing
    assert "FAILS" in shared.run((pays, new_day))
    assert "FAILS" not in shared.run((new_day, pays))


def test_there_is_only_one_till() -> None:
    assert Till.instance() is Till.instance()


# Guarantees


def test_every_question_is_a_visitor() -> None:
    visitors = [powers.to_visitor(question) for question in powers.questions()]
    assert len(visitors) == len(set(visitors)) == 32
    assert set(visitors) == set(powers.visitors())


@pytest.mark.parametrize(("a", "b", "x"), [(1, 2, 2), (2, 3, 2), (2, 2, 3)])
def test_the_laws_of_powers(a: int, b: int, x: int) -> None:
    functions = powers.functions
    assert functions(a + b, x) == functions(a, x) * functions(b, x)
    assert functions(a * b, x) == functions(a, functions(b, x))


def test_every_box_adds_a_cent() -> None:
    assert [layers.boxed(n).price(5) for n in (0, 1, 8)] == [800, 801, 808]


# At scale


def test_sharing_does_not_change_the_rides() -> None:
    assert share.load(2_000) == share.load_and_share(2_000)


@pytest.mark.parametrize("distance", [10, 1_000, back.STEPS])
def test_photo_and_steps_lead_to_the_same_plan(distance: int) -> None:
    log = back.a_day(distance)
    dice = random.Random(distance)
    for moment in [0, distance, *(dice.randrange(back.STEPS) for _ in range(5))]:
        plan, again = log.at(moment)
        slowly: Plan = {}
        for step in log.steps[:moment]:
            slowly[step.ride] = step.driver
        assert plan == slowly
        assert again < distance or distance == back.STEPS


def test_a_crash_outside_of_the_log_leaves_no_line() -> None:
    log: list[str] = []
    outer = server.no_crash(server.logged(server.rides, log))
    assert outer("ana", "/crash") == (500, "sorry, this was our mistake")
    assert log == []
    inner = server.logged(server.no_crash(server.rides), log)
    assert inner("ana", "/crash")[0] == 500
    assert log == ["ana /crash 500"]


def test_strangers_do_not_get_in() -> None:
    assert server.only_friends(server.rides)("eve", "/rides")[0] == 401


def test_pytest_has_bells() -> None:
    assert {"pytest_configure", "pytest_runtest_call"} <= set(hooks.bells())


def test_the_names_fit_their_patterns() -> None:
    with Path("names/found.csv").open() as file:
        rows = list(csv.DictReader(file))
    assert rows
    assert all(row["pattern"][:4] in row["name"].lower() for row in rows)
    assert names.__doc__


# Exercises


def test_the_repair_leaves_five() -> None:
    ways = monkey.all_ways(exercises.Repaired)
    assert sum(on not in monkey.MAKES_SENSE for on in ways) == 5


def test_a_late_guest() -> None:
    assert exercises.late_guest(Bell()) == ["first", "late"]
    assert exercises.late_guest(SturdyBell()) == ["first"]
