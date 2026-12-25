"""What everybody may rely on. The slow ones start real programs, and switch them off."""

import random
import sqlite3
import tomllib
from collections.abc import Iterator
from math import inf
from pathlib import Path
from statistics import mean

import pytest

import attach
import chain
import cold
import fence
import fridge
import half_open
import houses
import train
from half_open import Result
from machine.core import Core, Order
from rides.billing import Billing
from rides.booking import Booking
from rides.maps import Maps
from rides.post import Post
from rides.rail import Rail

HERE = Path(__file__).parent


# The parts, each of them alone


@pytest.mark.parametrize(
    ("start", "goal", "km"),
    [
        ("station", "castle", 2.1),
        ("castle", "station", 2.1),
        ("market", "airport", 6.9),
    ],
)
def test_the_map_knows_the_shortest_way(start: str, goal: str, km: float) -> None:
    assert Maps().way(start, goal) == km


def test_there_is_no_way_to_nowhere() -> None:
    with pytest.raises(ValueError, match="no way"):
        Maps().way("station", "moon")


def test_a_ride_has_one_bill_and_one_letter(tmp_path: Path) -> None:
    billing, post = Billing(tmp_path / "a.db"), Post(tmp_path / "b.db")
    for _ in range(2):
        billing.write(1, "ana", 525)
        post.thank(1, "ana", 525)
    assert billing.books.db.execute("SELECT * FROM bills").fetchall() == [
        (1, "ana", 525)
    ]
    [text] = post.db.execute("SELECT text FROM letters").fetchall()
    assert text == ("Thank you, ana! Your ride has cost 5.25 EUR.",)


def test_booking_does_not_know_who_listens(tmp_path: Path) -> None:
    heard: list[tuple[int, str, int]] = []
    booking = Booking(
        tmp_path / "rides.db",
        way=lambda start, goal: 2.0,
        price=lambda km: 500,
        arrived=lambda *news: heard.append(news),
    )
    assert booking.ask("ana", "here", "there") == (1, 500)
    booking.arrive(1)
    assert heard == [(1, "ana", 500)]


# The rail


@pytest.fixture
def rail(tmp_path: Path) -> Iterator[Rail]:
    rail = Rail(tmp_path / "rail.db")
    yield rail
    rail.db.close()


def test_everybody_reads_every_slip_once(rail: Rail) -> None:
    heard: list[tuple[str, int]] = []
    rail.hang("arrived", 1)
    for name in ("billing", "post", "billing"):
        rail.read(name, {"arrived": lambda ride, name=name: heard.append((name, ride))})
    assert heard == [("billing", 1), ("post", 1)]


def test_whoever_was_asleep_catches_up_in_order(rail: Rail) -> None:
    heard: list[int] = []
    for ride in (1, 2, 3):
        rail.hang("arrived", ride)
    rail.hang("something else")
    rail.read("billing", {"arrived": heard.append})
    assert heard == [1, 2, 3]
    assert list(rail.unread("billing")) == []


def test_the_last_prices_count(rail: Rail) -> None:
    rail.hang("prices", 325, 95)
    rail.hang("prices", 350, 95)
    assert rail.last("prices") == [350, 95]


# Three houses


@pytest.mark.parametrize(
    ("house", "victim", "result"),
    [
        ("one", "", Result("yes", "now", "now")),
        ("one", "post", Result("no", "never", "never")),
        ("village", "billing", Result("no", "never", "never")),
        ("village", "post", Result("yes", "now", "never")),
        ("slips", "billing", Result("yes", "later", "now")),
        ("slips", "post", Result("yes", "now", "later")),
    ],
)
def test_who_can_still_work(house: str, victim: str, result: Result) -> None:
    assert half_open.play(house, victim) == result


# Everything else


def test_the_more_parts_the_worse() -> None:
    assert chain.works(1, 0.999) == 0.999
    assert chain.works(30, 0.999) == pytest.approx(0.9704, abs=1e-4)


def test_nobody_uses_a_back_door() -> None:
    rules = tomllib.loads((HERE / "fence.toml").read_text())
    files = fence.read(HERE / "rides")
    assert list(fence.remarks(files, rules)) == []
    for file, shortcut in fence.OSCAR.items():
        files[file] = shortcut + files[file]
    assert len(list(fence.remarks(files, rules))) == len(fence.OSCAR)


def test_one_fridge_for_two_kitchens() -> None:
    assert "no such column" in list(fridge.week(fridge.REPORT, door=False))[1]
    assert "15.06" in list(fridge.week(fridge.FROM_THE_DOOR, door=True))[1]


def test_a_broken_attachment_does_not_stop_the_machine() -> None:
    core = Core(HERE / "machine" / "attachments")
    assert core.price(Order("castle", 0, 2.1, raining=True)) == 630
    assert list(core.switched_off) == ["rain"]
    assert core.price(Order("castle", 12, 2.1, raining=True)) == 525  # it stays off


def test_the_attachments_of_pytest(capsys: pytest.CaptureFixture[str]) -> None:
    attach.main()
    assert "brings 30 attachments" in capsys.readouterr().out


def test_the_cook_is_awake_in_the_city() -> None:
    friday = cold.orders()
    assert (len(friday), cold.asleep(friday)) == (1157, 3)
    assert cold.asleep(friday[::30]) == len(friday[::30])


def test_one_track_for_everybody_is_full_one_day() -> None:
    def wait(plan: str, teams: int) -> float:
        return mean(train.PLANS[plan](teams, random.Random(1)))

    assert wait("one by one", 1) < 30
    assert wait("one by one", 12) == inf
    assert wait("one train", 12) < 45 < wait("one train", 100)


def test_twelve_open_programs() -> None:
    numbers = houses.count()
    assert len(numbers) == 12
    assert numbers["sentry"] == (8, 44, 9)
    assert numbers["paperless"] == (1, 1, 2)


def test_tables_of_others_are_only_strings_for_the_guard() -> None:
    """What the guard does not see: here, nobody has written the name of a table."""
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE bills (cents INTEGER)")
    text = 'db.execute(f"SELECT sum(cents) FROM {table}")'
    rules = {
        "booking": {"asks": [], "tables": []},
        "billing": {"asks": [], "tables": ["bills"]},
    }
    assert list(fence.remarks({"booking/x.py": text}, rules)) == []
    db.close()
