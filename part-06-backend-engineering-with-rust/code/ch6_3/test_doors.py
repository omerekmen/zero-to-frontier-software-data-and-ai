"""One list of questions for all doors. Whoever stands behind them, the answers are the same."""

import os
import signal
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter, sleep

import pytest

from doors import NOTE, RUST, Door, Phone, ask, letter, office, opened
from ways import STACKS, way_to

JSON = "application/json"
UMBRELLA = {"thing": 3, "what": "black umbrella", "home": "7.20 euros"}
WALLET = {"thing": 4, "what": 'a "red" wallet', "home": "5.55 euros"}
COMING = {"on its way": "black umbrella", "home": "7.20 euros"}
DOORS = RUST + [name for name in STACKS if name in os.environ.get("DOORS", "").split()]
HASTY = {
    "with_actix"
}  # it says "go on" to everybody, before one of us has seen the letter


@pytest.fixture(params=DOORS, scope="module")
def way(request: pytest.FixtureRequest) -> list[str]:
    """Every test is asked once for every door."""
    return way_to(request.param)


@pytest.fixture
def folder() -> Iterator[Path]:
    """The papers of this evening."""
    with office() as papers:
        yield papers


@pytest.fixture
def door(way: list[str], folder: Path) -> Iterator[Door]:
    """An open door. The bank needs a quarter of a second."""
    with opened(way, folder) as house:
        yield house


def test_somebody_is_here(door: Door) -> None:
    here = ask(door.port, "GET /health")
    assert (here.status, here.json()) == (200, {"ok": True})
    head = ask(door.port, "HEAD /health")
    assert (head.status, head.body) == (200, b"")
    assert "date" in head.fields
    assert here.fields["server-timing"].startswith("desk;dur=")


def test_everybody_sees_only_his_own_things(door: Door) -> None:
    assert ask(door.port, "GET /things", "ana-17").json() == [UMBRELLA]
    assert ask(door.port, "GET /things", "joao-04").json() == [WALLET]
    for badge in ("", "ana-18"):
        stranger = ask(door.port, "GET /things", badge)
        assert (stranger.status, stranger.json()) == (401, {"error": "who are you?"})


def test_two_taps_are_one_wish(door: Door, folder: Path) -> None:
    def tap(_: int) -> tuple[int, object]:
        wish = "POST /things/3/bring"
        answer = ask(door.port, wish, "ana-17", NOTE, content_type=JSON)
        return answer.status, answer.json()

    with ThreadPoolExecutor(5) as people:
        answers = sorted(people.map(tap, range(5)), key=lambda answer: -answer[0])
    assert answers == [(201, COMING)] + 4 * [(200, COMING)]
    assert tap(0) == (200, COMING)
    assert (folder / "day.log").read_text().count("bring 3 1 720 black umbrella") == 1


def test_we_do_not_say_whether_it_is_somebody_elses(door: Door) -> None:
    nothing = {"error": "nothing here"}
    for wish in (
        "POST /things/99/bring",
        "POST /things/4/bring",
        "POST /things/x/bring",
    ):
        answer = ask(door.port, wish, "ana-17", NOTE, content_type=JSON)
        assert (answer.status, answer.json()) == (404, nothing), wish
    for wish in ("GET /", "GET /thing", "GET /things/3/photo", "GET /things/4/photo"):
        answer = ask(door.port, wish, "ana-17")
        assert (answer.status, answer.json()) == (404, nothing), wish


@pytest.mark.parametrize(
    ("body", "kind", "status"),
    [
        (b'{"ring":"Costa"', JSON, 400),
        (b"", JSON, 400),
        (b'{"floor":3}', JSON, 422),
        (b'{"ring":""}', JSON, 422),
        (b'{"ring":7}', JSON, 422),
        (b'{"ring":"Costa","flor":3}', JSON, 422),
        (NOTE, "text/plain", 415),
        (b'{"ring":"' + 5_000 * b"x" + b'"}', JSON, 413),
    ],
)
def test_a_note_has_to_be_right(
    door: Door, body: bytes, kind: str, status: int
) -> None:
    answer = ask(door.port, "POST /things/3/bring", "ana-17", body, content_type=kind)
    assert answer.status == status
    assert isinstance(answer.json(), dict)
    assert ask(door.port, "GET /health").status == 200


def test_every_letter_names_exactly_one_house(door: Door) -> None:
    whole = letter("GET /health", connection="close")
    for houses in (b"", b"host: rides\r\nhost: other\r\n"):
        with Phone(door.port) as phone:
            phone.write(whole.replace(b"host: rides\r\n", houses))
            assert phone.read().status == 400


def test_what_is_not_possible_here(door: Door) -> None:
    for wish, allow in {
        "DELETE /things": {"GET", "HEAD"},
        "GET /things/3/bring": {"POST"},
        "POST /things/3/photo": {"GET", "HEAD", "PUT"},
    }.items():
        answer = ask(door.port, wish, "ana-17")
        assert answer.status == 405, wish
        assert set(answer.fields["allow"].replace(" ", "").split(",")) == allow
        assert answer.json() == {"error": "this is not possible here"}


def test_a_photo_comes_back_as_it_was(door: Door) -> None:
    photo = os.urandom(1_500_000)
    wish = "PUT /things/3/photo"
    assert ask(door.port, wish, "ana-17", photo).status == 204
    again = ask(door.port, "GET /things/3/photo", "ana-17")
    assert (again.status, again.body == photo) == (200, True)
    assert again.fields["content-type"] == "image/jpeg"

    pieces = b"5\r\nsmall\r\n6\r\n photo\r\n0\r\n\r\n"
    assert (
        ask(door.port, wish, "ana-17", pieces, transfer_encoding="chunked").status
        == 204
    )
    assert ask(door.port, "GET /things/3/photo", "ana-17").body == b"small photo"


def test_we_say_no_before_the_photo_is_here(door: Door, way: list[str]) -> None:
    wish = "PUT /things/3/photo"
    for badge, count, status in [
        ("joao-04", "1500000", 404),
        ("", "1500000", 401),
        ("ana-17", "2097153", 413),
        ("ana-17", "11", 204),
    ]:
        with Phone(door.port, patience=3) as phone:
            phone.write(
                letter(wish, badge, expect="100-continue", content_length=count)
            )
            hears = phone.read().status
            if hears == 100:
                assert status == 204 or Path(way[0]).name in HASTY
                phone.write(b"small photo" if status == 204 else b"")
                hears = phone.read().status
            assert hears == status, badge


def test_a_letter_is_a_letter_wherever_it_is_cut(door: Door) -> None:
    signs = letter("GET /things", "ana-17") + letter("GET /health")
    for cut in (1, 9, 30, len(signs) - 40, len(signs) - 1):
        with Phone(door.port) as phone:
            phone.write(signs[:cut])
            sleep(0.01)
            phone.write(signs[cut:])
            assert [phone.read().json(), phone.read().json()] == [
                [UMBRELLA],
                {"ok": True},
            ]


def test_a_slow_bank_does_not_make_her_wait(way: list[str], folder: Path) -> None:
    with opened(way, folder, bank=900) as door:
        begin = perf_counter()
        first = ask(
            door.port, "POST /things/3/bring", "ana-17", NOTE, content_type=JSON
        )
        assert (first.status, first.json()) == (202, {"we are": "still working on it"})
        assert perf_counter() - begin < 0.8
        sleep(0.6)
        later = ask(
            door.port, "POST /things/3/bring", "ana-17", NOTE, content_type=JSON
        )
        assert (later.status, later.json()) == (200, COMING)


@pytest.mark.parametrize("bank", [250, 900])
def test_nobody_is_forgotten_when_we_close(
    way: list[str], folder: Path, bank: int
) -> None:
    with opened(way, folder, bank=bank) as door, Phone(door.port) as phone:
        assert (
            ask(door.port, "GET /health").status == 200
        )  # Java needs a moment to wake up
        wish = letter("POST /things/3/bring", "ana-17", NOTE, content_type=JSON)
        phone.write(wish)
        if bank == 900:
            assert phone.read().status == 202  # she has heard it, and the work goes on
        else:
            sleep(0.05)
        door.process.send_signal(signal.SIGTERM)
        if bank == 250:
            assert phone.read().status == 201
        phone.line.close()
        assert door.process.wait(timeout=20) in (
            0,
            143,
        )  # Java says 143: somebody has told me to
    assert "bring 3 1 720 black umbrella" in (folder / "day.log").read_text()
