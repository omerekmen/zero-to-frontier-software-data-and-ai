"""What everybody may rely on. Most of these tests need no database and no network."""

import json
import subprocess
import sys
import time
import tomllib
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from socket import socket
from threading import Thread
from urllib.error import URLError
from urllib.request import urlopen

import pytest

import board
import captive
import crash
import evening
import plug
import promise
import rings
import two_doors
from page import hotel, page
from rides.doors import console, guests, machines
from rides.doors.web import Question
from rides.model import booking, driving
from rides.model.money import Money
from rides.needs import Line, Refused
from rides.office import Office
from rides.tools.card_bank import CardBank
from rides.tools.memory_shelf import MemoryShelf
from rides.tools.paper_bank import PaperBank
from rides.tools.sqlite_shelf import SqliteShelf

HERE = Path(__file__).parent
TAP = datetime(2026, 12, 18, 22, 4)

type AnyShelf = MemoryShelf | SqliteShelf
type Heard = list[tuple[str, str | None, dict[str, str]]]


@pytest.fixture(params=["memory", "sqlite"])
def shelf(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[AnyShelf]:
    """Every test with a shelf runs twice. This is the exam for new shelves."""
    if request.param == "memory":
        yield MemoryShelf()
    else:
        file = SqliteShelf(tmp_path / "rides.db")
        yield file
        file.close()


@pytest.fixture
def toy() -> Iterator[tuple[str, Heard]]:
    """A bank of our own at the other end of a real line. Eva has no money."""
    heard: Heard = []

    class ToyBank(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            heard.append((self.path, self.headers["Idempotency-Key"], body))
            self.send_response(402 if body["customer"] == "eva" else 201)
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            pass

    with HTTPServer(("127.0.0.1", 0), ToyBank) as bank:
        Thread(target=bank.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{bank.server_port}", heard
        bank.shutdown()


@pytest.fixture
def clock() -> evening.ToyClock:
    return evening.ToyClock()


@pytest.fixture
def bank() -> PaperBank:
    return PaperBank("eva")


@pytest.fixture
def office(shelf: AnyShelf, bank: PaperBank, clock: evening.ToyClock) -> Office:
    return Office(shelf, bank, clock)


# The office, on both shelves


def test_a_trip_from_the_wish_to_the_money(office: Office, bank: PaperBank) -> None:
    assert office.ask("ana", 4.2) == (1, Money(724))
    office.accept(1, driver=8, minutes=9)
    office.get_in(1)
    assert office.get_out(1) == Money(724)
    assert bank.paid == {1: ("ana", Money(724))}


def test_if_the_car_says_no_the_request_stays_open(office: Office) -> None:
    office.ask("ana", 4.2)
    office.ask("dana", 3.0)
    office.accept(1, driver=8, minutes=9)
    with pytest.raises(driving.NotPossible, match="share the car"):
        office.accept(2, driver=8, minutes=9)
    office.accept(2, driver=17, minutes=9)
    with office.shelf as boxes:
        assert boxes.requests[2].driver == 17


def test_whoever_asks_twice_pays_once(office: Office, bank: PaperBank) -> None:
    office.ask("ana", 4.2)
    office.accept(1, driver=8, minutes=9)
    office.get_in(1)
    assert office.get_out(1) == office.get_out(1)
    assert len(bank.paid) == 1


def test_if_the_bank_says_no_the_bill_stays_open(
    office: Office, bank: PaperBank
) -> None:
    office.ask("eva", 4.2)
    office.accept(1, driver=8, minutes=9)
    office.get_in(1)
    office.get_out(1)
    with office.shelf as boxes:
        assert boxes.unpaid() == [1]
    bank.without_money = ()
    office.collect_the_rest()
    with office.shelf as boxes:
        assert boxes.unpaid() == []


def test_a_late_no_costs_four_euros(office: Office, clock: evening.ToyClock) -> None:
    clock.set("22:04")
    office.ask("ana", 4.2)
    office.accept(1, driver=8, minutes=9)
    clock.set("22:12")
    assert office.cancel(1) == Money(400)
    with pytest.raises(booking.NotPossible):
        office.cancel(1)


def test_nobody_comes_if_nobody_has_accepted(office: Office) -> None:
    office.ask("ana", 4.2)
    with pytest.raises(driving.NotPossible):
        office.get_in(1)
    assert office.cancel(1) == Money(0)


def test_after_an_error_nothing_is_on_the_shelf(shelf: AnyShelf) -> None:
    with pytest.raises(RuntimeError), shelf as boxes:
        boxes.guests[1] = "ana"
        assert 1 in boxes.guests
        assert len(boxes.guests) == 1
        raise RuntimeError
    with shelf as boxes:
        assert 1 not in boxes.guests
        assert len(boxes.guests) == 0
        with pytest.raises(KeyError):
            boxes.guests[1]


def test_a_box_comes_back_as_it_was(shelf: AnyShelf) -> None:
    with shelf as boxes:
        trip = driving.Trip(8, shared=True)
        trip.take(1, shared=True)
        trip.take(2, shared=True)
        trip.get_in(1)
        boxes.trips[1] = trip
        request = booking.Request(1, TAP, Money(724), shared=True)
        request.accept(8, TAP + timedelta(minutes=9))
        boxes.requests[1] = request
    with shelf as boxes:
        assert vars(boxes.trips[1]) == vars(trip)
        assert vars(boxes.requests[1]) == vars(request)
        assert boxes.open_trip(8) is boxes.trips[1]
        assert boxes.open_trip(17) is None


def test_the_database_guards_one_trip_at_a_time(tmp_path: Path) -> None:
    shelf = SqliteShelf(tmp_path / "rides.db")
    trips = [driving.Trip(8), driving.Trip(8)]
    for number, trip in enumerate(trips, 1):
        trip.take(number)
    with pytest.raises(Exception, match="UNIQUE"), shelf as boxes:
        boxes.trips[1], boxes.trips[2] = trips
    with shelf as boxes:
        assert len(boxes.trips) == 0
    shelf.close()


# The doors


def ready(guest: str = "ana") -> Office:
    office = Office(MemoryShelf(), PaperBank(), lambda: TAP)
    office.ask(guest, 4.2)
    return office


@pytest.mark.parametrize(
    ("method", "path", "body", "status"),
    [
        ("GET", "/", "", 200),
        ("POST", "/ask", "guest=ana&km=4.2", 200),
        ("POST", "/ask", "guest=ana&km=far", 400),
        ("POST", "/ask", "guest=ana", 400),
        ("POST", "/cancel", "number=1", 200),
        ("POST", "/cancel", "number=7", 404),
        ("GET", "/secret", "", 404),
    ],
)
def test_the_door_for_guests(method: str, path: str, body: str, status: int) -> None:
    assert guests.answer(ready(), Question(method, path, body)).status == status


@pytest.mark.parametrize(
    ("path", "body", "status"),
    [
        ("requests", '{"guest": "carl", "km": 7}', 201),
        ("requests", '{"guest": "carl"}', 400),
        ("requests", "no JSON", 400),
        ("requests/1/accept", '{"driver": 8, "minutes": 9}', 200),
        ("requests/1/get_in", "", 409),
        ("requests/1/get_out", "", 409),
        ("requests/1/cancel", "", 200),
        ("requests/7/cancel", "", 404),
        ("drivers", "", 404),
    ],
)
def test_the_door_for_machines(path: str, body: str, status: int) -> None:
    question = Question("POST", f"/api/{path}", body)
    assert machines.answer(ready(), question).status == status


def test_a_strange_name_does_not_become_a_part_of_the_page() -> None:
    question = Question("POST", "/ask", "guest=%3Cscript%3E&km=1")
    assert "<script>" not in guests.answer(ready(), question).body


def test_the_door_at_the_keyboard() -> None:
    shelf = MemoryShelf()
    office = Office(shelf, PaperBank(), lambda: TAP)
    assert console.answer(office, shelf, "cancel 7") == "nobody knows request 7"
    assert console.answer(office, shelf, "sing") == "?"
    assert console.answer(office, shelf, "ask ana far") == "?"
    assert console.answer(office, shelf, "board") == ""


# The tools


def test_the_bank_hears_its_own_language(toy: tuple[str, Heard]) -> None:
    address, heard = toy
    bank = CardBank(address)
    bank.charge(7, "ana", Money(507))
    with pytest.raises(Refused):
        bank.charge(8, "eva", Money(1000))
    words = {"customer": "ana", "amount": "5.07", "currency": "EUR"}
    assert heard[0] == ("/charges", "bill-7", words)


# The whole house


def test_one_evening_through_three_doors(tmp_path: Path) -> None:
    memory, bank = MemoryShelf(), PaperBank()
    evening.at_the_keyboard(memory, bank)
    second = PaperBank()
    evening.through_the_network(tmp_path / "rides.db", second)
    shelf = SqliteShelf(tmp_path / "rides.db")
    assert shelf.today() == memory.today()
    assert memory.today() == [Line(8, 1, Money(507)), Line(17, 1, Money(610))]
    assert second.paid == bank.paid
    shelf.close()


def test_the_light_goes_on(tmp_path: Path, toy: tuple[str, Heard]) -> None:
    """The only large test. main.py has no rules, so one ride is enough for it."""
    bank, heard = toy
    with socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    file, here = str(tmp_path / "rides.db"), f"http://127.0.0.1:{port}"
    command = [sys.executable, "-m", "rides.main", file, bank, str(port)]
    with subprocess.Popen(command, cwd=HERE) as house:
        for _ in range(200):
            try:
                urlopen(here).close()
                break
            except URLError:
                time.sleep(0.05)
        assert "6.10 €" in evening.send(f"{here}/ask", "guest=dana&km=3.0")
        evening.send(f"{here}/api/requests/1/accept", '{"driver": 17, "minutes": 5}')
        evening.send(f"{here}/api/requests/1/get_in", "")
        said = evening.send(f"{here}/api/requests/1/get_out", "")
        house.terminate()
    assert json.loads(said) == {"cents": 610}
    assert [(key, body["amount"]) for _, key, body in heard] == [("bill-1", "6.10")]


def test_no_arrow_points_outwards() -> None:
    rules = tomllib.loads((HERE / "rings.toml").read_text())
    files = rings.read(HERE / "rides")
    assert rings.against(files, rules) == []
    for file, shortcut in rings.OSCAR.items():
        files[file] = shortcut + files[file]
    assert len(rings.against(files, rules)) == len(rings.OSCAR)


def test_the_model_has_not_changed_since_the_last_chapter() -> None:
    old = HERE.parent / "ch5_7" / "three"
    for name in ("money", "booking", "driving", "billing"):
        new = HERE / "rides" / "model" / f"{name}.py"
        assert new.read_text() == (old / f"{name}.py").read_text()


def test_whoever_knows_the_model_notices_a_change() -> None:
    files = rings.read(HERE / "rides")
    assert rings.who_notices(files, "main.py") == {"main.py"}
    assert "doors/guests.py" in rings.who_notices(files, "model/money.py")
    assert "model/money.py" not in rings.who_notices(files, "doors/guests.py")


# The other programs


def test_a_copied_rule_forgets_something() -> None:
    late = two_doors.SCENES["the driver is 11 minutes late"]
    assert two_doors.before(page.cancel, "number=1", late) == 0
    assert two_doors.before(hotel.cancel, '{"number": 1}', late) == 400


def test_the_container_says_what_is_missing() -> None:
    plugs = plug.Plugs()
    plugs.offer(Office, Office)
    with pytest.raises(plug.CannotBuild, match="Office needs Shelf"):
        plugs.build(Office)


@pytest.mark.parametrize(
    ("after", "answers"),
    [
        (0, ["right", "right", "right"]),
        (1, ["nobody writes a bill", "she pays twice", "right"]),
        (2, ["nobody collects the money", "right", "right"]),
        (3, ["she has paid, and the bill says no", "right", "right"]),
    ],
)
def test_the_power_fails(after: int, answers: list[str]) -> None:
    kinds: list[type[Office]] = [kind for _, kind, _ in crash.WAYS]
    assert [crash.play(kind, after) for kind in kinds] == answers


def test_a_connection_that_lives_too_long(capsys: pytest.CaptureFixture[str]) -> None:
    captive.main()
    kept = [line for line in capsys.readouterr().out.splitlines() if "database" in line]
    assert [line.split(": ")[1] for line in kept] == ["Ana, Carl", "nobody", "Ana"]


def test_three_ways_to_fill_the_screen() -> None:
    shelf = SqliteShelf(":memory:")
    shelf.db.executescript(board.KEPT)
    board.play_friday(shelf)
    lines: list[list[Line]] = [way(shelf) for way in board.WAYS.values()]
    assert lines[0] == lines[1] == lines[2]
    assert sum(line.guests for line in lines[0]) == 940
    shelf.close()


def test_the_promise_can_be_counted(capsys: pytest.CaptureFixture[str]) -> None:
    promise.main()
    assert "123 files. They know: 4 forms, 0 template" in capsys.readouterr().out


def test_every_door_only_translates() -> None:
    """There is no price, no minute and no rule in a door."""
    check: Callable[[str], bool] = lambda text: "timedelta" in text or "400)" in text
    files = rings.read(HERE / "rides")
    assert not any(check(text) for file, text in files.items() if "doors/" in file)
