"""With our settings, all three small houses keep the same promises."""

from collections.abc import Iterator

import pytest

from boxes import GOOD, PLAIN, Guest, look, opened

HOUSES = ("fastapi", "aspnet", "spring")
PROMISES = {
    "new password: Ab1!ef": "no",
    f"new password: {PLAIN}": "yes",
    "on the cookie, besides HttpOnly": "Secure Lax",
    "comes in: a key without a finger": "no",
    "comes in: a key at another page": "no",
    "works: a form on a foreign page": "no",
    "works: her cookie, after she has left": "no",
    "comes in: her key, after 9 wrong tries": "yes",
}


@pytest.fixture(params=HOUSES)
def boss(request: pytest.FixtureRequest) -> Iterator[Guest]:
    with opened(request.param) as boss:
        assert boss.register("teresa", GOOD) == 204
        yield boss


@pytest.mark.parametrize("house", HOUSES)
def test_our_settings(house: str) -> None:
    said = look(house, as_it_comes=False)
    assert {question: said[question] for question in PROMISES} == PROMISES
    times = said["no after ... ms: known, unknown name"]
    known, unknown = map(float, times.split(", "))
    assert 0.4 < known / unknown < 2.5  # the time does not say whose name we know


def test_who_may_do_what(boss: Guest) -> None:
    nuno, stranger = Guest(boss.house, boss.port), Guest(boss.house, boss.port)
    assert nuno.register("nuno", GOOD) == 204
    assert nuno.register("nuno", GOOD) == 422
    for guest, name in ((boss, "teresa"), (nuno, "nuno")):
        assert guest.login(name, "wrong, and quite long") == 401
        assert guest.login(name, GOOD) == 204
    assert boss.ask("GET /colleagues") == (200, ["nuno", "teresa"])
    assert nuno.ask("GET /colleagues")[0] == 403
    assert stranger.ask("GET /colleagues")[0] == 401
    assert nuno.ask("GET /me") == (200, {"name": "nuno", "role": "reception"})


def test_a_new_badge_after_every_proof(boss: Guest) -> None:
    """Whoever has slipped a cookie into her pocket before does not come in with her."""
    boss.ask("GET /me")
    before = dict(boss.cookies)
    assert boss.login("teresa", GOOD) == 204
    assert Guest(boss.house, boss.port, before).ask("GET /me")[0] == 401
