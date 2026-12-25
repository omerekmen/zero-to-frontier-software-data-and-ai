"""What chapter 5.7 says about its programs."""

import ast
import random
import sqlite3
from pathlib import Path

import pytest

import crowd
import dice
import exercises
import friday
import guard
import names
import shop
import wish
import words
from empty import MAY_BE_EMPTY, patterns
from interpreter import for_the_cellar
from islands import LATE, RULES, islands
from moment import TwoJudges, orders, play
from replay import replay
from seat import guarded, hasty
from seat import orders as orders_for_a_seat
from shelf import MemoryTrips, SomebodyWasFaster, SqliteTrips, Trips, book
from three.driving import NotPossible, Trip
from three.money import Money
from three.office import Office

HERE = Path(__file__).parent


def test_the_dice_always_throw_the_same_friday() -> None:
    rows = [
        {column: str(value) for column, value in row.items()}
        for row in dice.friday(random.Random(57))
    ]
    assert rows == friday.load()


def test_three_words_give_the_three_numbers_of_friday() -> None:
    office = replay()
    rows = friday.load()
    maya, ben, marta = (sum(map(rides, rows)) for _, rides in friday.PEOPLE.values())
    trips = [trip for trips in office.trips.values() for trip in trips]
    assert len(office.requests) == maya
    assert sum(bool(trip.arrived) for trip in trips) == ben
    assert sum(len(bill.parts) for bill in office.bills.values()) == marta
    money = sum((bill.amount for bill in office.bills.values()), start=Money(0))
    assert money == Money(sum(int(row["cents"] or 0) for row in rows))


def test_the_cellar_gets_one_line_for_every_trip() -> None:
    assert len(for_the_cellar(replay())) == 940


def test_most_of_what_the_big_class_can_say_makes_no_sense() -> None:
    assert 2 ** len(MAY_BE_EMPTY) == 8192
    assert len(patterns()) == 14


def test_nobody_outside_reads_more_than_14_of_76_fields() -> None:
    fields, readers = shop.load()
    outside = [len(read) for part, read in readers.items() if part not in shop.HOME]
    assert (len(fields), max(outside)) == (76, 14)


def test_a_protocol_is_two_things() -> None:
    _, found = names.homes()
    assert found["Protocol"] == {"asyncio", "typing"}


def test_three_late_rules_make_four_islands_out_of_two() -> None:
    assert len(islands(RULES.values())) == 2
    strict = [data for rule, data in RULES.items() if rule not in LATE]
    assert len(islands(strict)) == 4


def test_islands_do_not_depend_on_the_order_of_the_rules() -> None:
    rules = list(RULES.values())
    shuffle = random.Random(3)
    for _ in range(100):
        shuffle.shuffle(rules)
        assert islands(rules) == islands(RULES.values())


@pytest.mark.parametrize("people", [2, 3])
def test_with_a_version_nobody_gets_a_seat_that_is_not_there(people: int) -> None:
    assert {ends for ends in orders_for_a_seat(guarded, people)} == {(4, 4)}
    assert (4, 5) in orders_for_a_seat(hasty, people)


@pytest.fixture(params=["memory", "sqlite"])
def trips(request: pytest.FixtureRequest) -> Trips:
    """Both shelves have to pass the same tests."""
    if request.param == "memory":
        return MemoryTrips()
    return SqliteTrips(sqlite3.connect(":memory:"))


def test_a_shelf_gives_back_the_whole_trip(trips: Trips) -> None:
    trip = Trip(17, shared=True)
    trips.add(1, trip)
    for request in (101, 102):
        assert book(trips, 1, request) == 1
    again, version = trips.get(1)
    assert (again.driver, again.expected, version) == (17, {101, 102}, 3)
    again.get_in(101)
    again.get_out(101)
    trips.put(1, again, version)
    assert trips.get(1)[0].arrived == [101]


def test_nobody_can_overwrite_a_newer_trip(trips: Trips) -> None:
    trips.add(1, Trip(17, shared=True, seats=1))
    ana, first = trips.get(1)
    carl, second = trips.get(1)
    ana.take(101, shared=True)
    carl.take(102, shared=True)
    trips.put(1, ana, first)
    with pytest.raises(SomebodyWasFaster):
        trips.put(1, carl, second)
    with pytest.raises(NotPossible):
        book(trips, 1, 102)
    assert trips.get(1)[0].expected == {101}


def test_whoever_changes_a_copy_does_not_change_the_shelf(trips: Trips) -> None:
    trips.add(1, Trip(17, shared=True))
    trips.get(1)[0].take(101, shared=True)
    assert trips.get(1)[0].expected == set()


def test_one_line_in_the_database_can_guard_a_rule_about_two_trips() -> None:
    db = sqlite3.connect(":memory:")
    db.execute(
        "CREATE TABLE trips (number INTEGER PRIMARY KEY, driver INT, ended INT) STRICT"
    )
    db.execute(
        "CREATE UNIQUE INDEX one_trip_at_a_time ON trips (driver) WHERE ended IS NULL"
    )
    insert = "INSERT INTO trips (driver) VALUES (?)"
    db.execute(insert, (17,))
    db.execute(insert, (18,))
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(insert, (17,))
    db.execute("UPDATE trips SET ended = 1140 WHERE driver = 17")
    db.execute(insert, (17,))


def test_the_formula_is_near_the_dice() -> None:
    for crowd_size in (5, 10, 15):
        load = crowd_size * crowd.LOOK
        tries = crowd.evening(1, crowd_size, random.Random(1))
        assert tries == pytest.approx(1 / (1 - load), rel=0.1)
    assert crowd.evening(1, 25, random.Random(1)) is None


def test_which_rules_need_a_guard() -> None:
    free = [rule.name for rule in guard.RULES if not guard.broken(rule)]
    assert len(free) == 4
    assert all("never more" not in name for name in free)


@pytest.mark.parametrize("context", list(words.DICTIONARY))
def test_the_code_speaks_the_language_of_its_context(context: str) -> None:
    source = (HERE / "three" / f"{context}.py").read_text()
    assert list(words.remarks(context, source)) == []


def test_the_dictionary_catches_a_word_from_next_door() -> None:
    assert len(list(words.remarks("driving", words.OSCAR))) == 4


def test_one_judge_is_right_in_every_order() -> None:
    assert {play(Office(), order) for order in orders()} == {(True, 724), (False, 400)}
    assert (True, 2248) in {play(TwoJudges(), order) for order in orders()}


def test_the_contexts_do_not_know_each_other() -> None:
    for name in ("booking", "driving", "billing"):
        tree = ast.parse((HERE / "three" / f"{name}.py").read_text())
        inside = {
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.level
        }
        assert inside <= {"money"}


def test_billing_did_not_change_for_the_wish(
    capsys: pytest.CaptureFixture[str],
) -> None:
    wish.main()
    assert capsys.readouterr().out.splitlines()[-1].split()[-2:] == ["0", "0"]


def test_the_answers_to_the_exercises() -> None:
    ends = orders_for_a_seat(exercises.own_row, 2)
    assert all(happy == 4 for _, happy in ends)
