"""The real house, and everybody who tries to come in: the right ones, and the others."""

import hashlib
import json
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest

import homes
import sealed
from apps import SITE, App, Said, ask
from homes import House, Shelves, digits_for, messages, opened
from passkey import No, text
from pocket import Phone

HARBOUR = 9  # the number of the hotel in our tables
ANA = "+351912000017"


@pytest.fixture(scope="module")
def new() -> Iterator[Shelves]:
    with homes.shelves() as new:
        yield new


@pytest.fixture
def shelf(new: Shelves) -> str:
    homes.empty_board()
    return new()


@pytest.fixture
def house(shelf: str) -> Iterator[House]:
    with opened(shelf, SITE=SITE) as house:
        yield house


def tell(shelf: str, words: str, *values: object) -> list[tuple[object, ...]]:
    """Somebody types something into the database."""
    with psycopg.connect(shelf) as line:
        done = line.execute(words.encode(), values)
        return done.fetchall() if done.description else []


def employ(shelf: str, house: House, name: str, role: str, number: str) -> App:
    """Somebody works for the hotel, and has a key already."""
    app = App.with_everything(house, number)
    person = app.me()["holder"]["person"]
    tell(shelf, "UPDATE people SET name = %s WHERE person = %s", name, person)
    tell(shelf, "DELETE FROM belongs WHERE person = %s", person)
    tell(shelf, "INSERT INTO belongs VALUES (%s, %s, %s)", person, HARBOUR, role)
    assert app.with_key().status == 200
    assert app.me()["role"] == role
    return app


def same(one: Said, two: Said) -> bool:
    """Would somebody notice a difference?"""
    less = [
        {k: v for k, v in said.fields.items() if k != "date"} for said in (one, two)
    ]
    return (one.status, one.json, less[0]) == (two.status, two.json, less[1])


# Digits


def test_somebody_new_and_somebody_whom_we_know(house: House) -> None:
    ana = App(house, ANA)
    assert ana.with_digits().status == 200
    me = ana.me()
    assert (me["role"], me["proof"], me["keys"]) == ("guest", "digits", 0)
    assert ana.ask("GET /v1/things").status == 200
    again = App(house, "+351 (912) 000-017")
    again.number = ANA
    again.with_digits(2)
    assert again.me()["holder"] == me["holder"]
    known, unknown = ({"phone": number} for number in (ANA, "+351912999999"))
    page = "POST /v1/door/digits"
    assert same(ask(house, page, known), ask(house, page, unknown))


def test_the_digits_are_good_once(house: House) -> None:
    ana = App(house, ANA)
    ana.with_digits()
    shows = {"digits": {"phone": ANA, "digits": digits_for(house, ANA)}}
    assert ask(house, "POST /v1/door/badge", shows).word == "who-are-you"


def test_five_tries_and_no_more(house: House) -> None:
    ask(house, "POST /v1/door/digits", {"phone": ANA})
    right = digits_for(house, ANA)
    ana = App(house, ANA)
    wrong = f"{(int(right) + 1) % 1_000_000:06}"
    for _ in range(5):
        assert ana.come_in(digits={"phone": ANA, "digits": wrong}).status == 401
    assert ana.come_in(digits={"phone": ANA, "digits": right}).status == 401


def test_fifty_at_the_same_moment(house: House) -> None:
    """A thief does not try one number after the other. And she may tap twice."""
    ask(house, "POST /v1/door/digits", {"phone": ANA})
    right = digits_for(house, ANA)

    def come(digits: str) -> int:
        return App(house, ANA).come_in(digits={"phone": ANA, "digits": digits}).status

    with ThreadPoolExecutor(50) as people:
        assert sorted(people.map(come, [right] * 50)) == [200] + [401] * 49
        ask(house, "POST /v1/door/digits", {"phone": ANA})
        right = digits_for(house, ANA, 2)
        others = [f"{(int(right) + n) % 1_000_000:06}" for n in range(1, 51)]
        assert [*people.map(come, others)] == [401] * 50
    assert come(right) == 401


def test_no_more_than_ten_messages_in_a_day(house: House) -> None:
    answers = [ask(house, "POST /v1/door/digits", {"phone": ANA}) for _ in range(12)]
    assert all(same(answer, answers[0]) for answer in answers)
    assert len(messages(house, ANA)) == 10


def test_what_is_no_number_of_a_phone(house: House) -> None:
    for wrong in ("912 000 017", "+351", "hello", ""):
        assert (
            ask(house, "POST /v1/door/digits", {"phone": wrong}).word
            == "no-such-number"
        )


# Badges


def test_every_proof_gives_a_new_badge(house: House) -> None:
    ana = App(house, ANA)
    ana.with_digits()
    old = ana.badge
    ana.new_key()
    ana.with_key()
    assert ana.badge != old
    assert ask(house, "GET /v1/me", authorization=f"Bearer {old}").word == "who-are-you"
    assert ana.me()["proof"] == "key"


def test_go_home(house: House) -> None:
    ana, tablet = App(house, ANA), App(house, ANA)
    ana.with_digits()
    tablet.with_digits(2)
    assert ana.ask("DELETE /v1/door/badge").status == 204
    assert ana.ask("GET /v1/me").status == 401
    assert tablet.ask("GET /v1/me").status == 200


def test_go_home_everywhere_also_in_the_other_house(shelf: str, house: House) -> None:
    with opened(shelf, SITE=SITE) as other:
        ana, tablet = App(house, ANA), App(other, ANA)
        ana.with_digits()
        tablet.number = "+351912000018"
        tablet.with_digits()
        people = (ana.me()["holder"]["person"], tablet.me()["holder"]["person"])
        tell(shelf, "UPDATE badges SET person = %s, guest = (SELECT guest FROM belongs"
             " WHERE person = %s) WHERE person = %s", people[0], people[0], people[1])  # fmt: skip
        time.sleep(0.3)
        assert (
            tablet.me()["holder"]["person"] == people[0]
        )  # the other house has a note now
        assert ana.ask("DELETE /v1/door/badges").json == {"badges": 2}
        begin = time.monotonic()
        while tablet.ask("GET /v1/me").status == 200:
            time.sleep(0.005)
        assert time.monotonic() - begin < 1


def test_a_badge_gets_too_old(shelf: str, house: House) -> None:
    nuno = employ(shelf, house, "Nuno", "reception", "+351912000020")
    tell(
        shelf, "UPDATE badges SET until = now() + interval '1 s' WHERE program IS NULL"
    )
    time.sleep(0.3)
    assert nuno.ask("GET /v1/me").status == 200
    time.sleep(1)
    assert nuno.ask("GET /v1/me").status == 401
    nuno.badge = None
    nuno.with_key()
    tell(
        shelf,
        "UPDATE badges SET seen = now() - interval '61 min' WHERE program IS NULL",
    )
    assert (
        nuno.ask("GET /v1/me").status == 401
    )  # nobody has used it for more than an hour


# Browsers


def test_a_browser_gets_a_cookie_and_the_page_never_sees_the_badge(
    house: House,
) -> None:
    ask(house, "POST /v1/door/digits", {"phone": ANA})
    shows = {"digits": {"phone": ANA, "digits": digits_for(house, ANA)}}
    said = ask(house, "POST /v1/door/badge", shows, origin=SITE)
    assert said.json == {"good_for": 30 * 86_400}
    cookie, *words = said.fields["set-cookie"].split("; ")
    assert cookie.startswith("__Host-badge=rides_")
    assert {*words} == {
        "Max-Age=2592000",
        "Path=/",
        "Secure",
        "HttpOnly",
        "SameSite=Lax",
    }
    assert said.fields["cache-control"] == "no-store"

    assert ask(house, "GET /v1/me", cookie=cookie).json["role"] == "guest"
    assert ask(house, "GET /v1/things", cookie=cookie).status == 200
    order = {"ring": "Ana", "floor": 3}
    bring = "PUT /v1/things/5/delivery"
    assert ask(house, bring, order, cookie=cookie, origin=SITE).status == 404
    for origin in ("https://evil.example", "null", "https://rides.example.evil", None):
        said = ask(house, bring, order, cookie=cookie, origin=origin)
        assert said.word == "not-from-there"
    twice = f"{cookie}; __Host-badge=rides_of_a_thief"
    assert ask(house, "GET /v1/me", cookie=twice).status == 401
    home = ask(house, "DELETE /v1/door/badge", cookie=cookie, origin=SITE)
    assert "Max-Age=0" in home.fields["set-cookie"]
    assert ask(house, "GET /v1/me", cookie=cookie).status == 401


def test_nobody_can_send_her_into_his_account(house: House) -> None:
    """A page of a thief sends a form to our house, with his own digits."""
    his = "+351912666666"
    ask(house, "POST /v1/door/digits", {"phone": his})
    shows = {"digits": {"phone": his, "digits": digits_for(house, his)}}
    said = ask(house, "POST /v1/door/badge", shows, origin="https://evil.example")
    assert said.word == "not-from-there"
    assert "set-cookie" not in said.fields


# Keys


def test_a_signed_letter_opens_the_door_once(house: House) -> None:
    ana = App.with_everything(house, ANA)
    signed = ana.signed()
    assert App(house).come_in(key=signed).status == 200
    assert App(house).come_in(key=signed).word == "who-are-you"


def test_the_false_door_gets_nothing(house: House) -> None:
    ana = App.with_everything(house, ANA)
    ana.door = "https://rides-help.example"
    with pytest.raises(No, match="does not belong to"):
        ana.with_key()  # her browser says no before her phone has heard anything
    ana.door = "https://help.rides.example"  # a page of our own house, but not this one
    assert ana.with_key().word == "who-are-you"


def test_without_a_finger(house: House) -> None:
    ana = App.with_everything(house, ANA)
    ana.phone.owner = lambda: False
    assert ana.with_key().word == "who-are-you"


def test_a_copy_of_her_key_ring(shelf: str, house: House) -> None:
    ana = App(house, ANA, Phone(travels=False, counts=True))
    ana.with_digits()
    ana.new_key("my key ring")
    ana.with_key()
    ana.with_key()
    ana.phone.count -= 1  # the copy does not know that the other one was used
    assert ana.with_key().word == "who-are-you"
    what = tell(shelf, "SELECT about FROM journal WHERE what = 'a key was refused'")
    assert "Compromise" in str(what)


def test_the_first_key_is_easy_and_the_second_one_is_not(
    shelf: str, house: House
) -> None:
    ana = App(house, ANA)
    ana.with_digits()
    assert ana.new_key().status == 201
    # Somebody has taken over her number for an hour. He can come in, but he cannot stay.
    thief = App(house, ANA)
    assert (
        thief.with_digits(3).status == 200
    )  # between them came the news about her key
    said = thief.new_key("the phone of a thief")
    assert (said.status, said.word) == (401, "show-your-key")
    assert "insufficient_user_authentication" in said.fields["www-authenticate"]
    assert ana.with_key().status == 200
    assert ana.new_key("my tablet").status == 201
    tell(shelf, "UPDATE badges SET proved = now() - interval '6 min'")
    time.sleep(0.3)
    assert ana.new_key("another one").word == "show-your-key"
    assert ana.with_key().status == 200
    assert ana.new_key("another one").status == 201
    assert len([words for words in messages(house, ANA) if "new key" in words]) == 3


def test_nobody_answers_the_question_of_somebody_else(house: House) -> None:
    ana, ben = App(house, ANA), App(house, "+351912000099")
    ana.with_digits()
    ben.with_digits()
    hers = ana.ask("POST /v1/me/keys/question").json
    his = ben.ask("POST /v1/me/keys/question").json
    assert hers["publicKey"]["user"]["id"] != his["publicKey"]["user"]["id"]
    assert ben.make(hers, "a key for her account").word == "who-are-you"
    ben.phone.keys.clear()  # his phone does not know that the house has said no
    assert ben.make(his, "his own").status == 201
    assert ben.with_key().status == 200
    assert ben.make(his, "his own, again").word == "who-are-you"
    assert (ana.me()["keys"], ben.me()["keys"]) == (0, 1)


def test_a_key_belongs_to_one_person(house: House) -> None:
    """Ben has seen the name of her key. He says that it is his."""
    ana, ben = App(house, ANA), App(house, "+351912000099")
    ana.with_digits()
    ana.new_key()
    ben.with_digits()
    ben.phone.next_name = next(iter(ana.phone.keys))
    assert ben.new_key().word == "who-are-you"
    assert ana.with_key().status == 200


# Programs


@pytest.mark.parametrize("write", sealed.LETTERS, ids=lambda write: write.__name__)
def test_ten_letters_and_only_one_opens(
    shelf: str, house: House, write: Callable[[sealed.Scene], str]
) -> None:
    """The same letters as in `sealed.py`, but now they come to the real house."""
    scene = sealed.Scene(int(time.time()))
    for key, (program, (x, y)) in scene.door.keys.items():
        half = {
            "kty": "EC",
            "crv": "P-256",
            "x": text(x.to_bytes(32)),
            "y": text(y.to_bytes(32)),
        }
        new = "INSERT INTO programs VALUES (%s, %s, %s, %s)"
        tell(shelf, new, program, HARBOUR, key, json.dumps(half))
    if write is sealed.the_same_letter_again:
        letter = sealed.the_right_one(scene)
        assert App(house).come_in(letter=letter).status == 200
    else:
        letter = write(scene)
    app = App(house)
    said = app.come_in(letter=letter)
    if write is not sealed.the_right_one:
        assert said.word == "who-are-you"
        return
    assert said.json["good_for"] == 3_600
    assert app.me()["role"] == "program"
    assert app.ask("GET /v1/things").status == 200
    assert app.ask("GET /v1/colleagues").word == "not-for-you"
    assert app.ask("POST /v1/me/keys/question").word == "not-for-you"


def test_an_old_word_is_still_good_but_not_for_everything(
    shelf: str, house: House
) -> None:
    old = App(house, badge="hotel-harbour")
    assert old.ask("GET /v1/things").status == 200
    assert old.ask("GET /v1/colleagues").word == "not-for-you"
    assert old.ask("GET /v1/journal").word == "not-for-you"
    assert old.new_key().word == "not-for-you"
    tell(shelf, "UPDATE badges SET until = now() - interval '1 s' WHERE proof = 'word'")
    time.sleep(0.3)
    assert old.ask("GET /v1/things").status == 401


# Who works here?


def test_she_comes_and_she_goes(shelf: str, house: House) -> None:
    teresa = employ(shelf, house, "Teresa", "manager", "+351912000021")
    nuno = employ(shelf, house, "Nuno", "reception", "+351912000020")
    new = {"name": "Eva", "role": "reception"}
    assert nuno.ask("POST /v1/colleagues", new).word == "not-for-you"
    for role in ("guest", "program", "courier", "boss"):
        said = teresa.ask("POST /v1/colleagues", new | {"role": role})
        assert said.word == "not-for-you"
    word = teresa.ask("POST /v1/colleagues", new).json["invitation"]

    eva = App(house)
    assert eva.come_in(invitation=word).status == 200
    assert App(house).come_in(invitation=word).word == "who-are-you"
    assert eva.new_key().status == 201
    assert eva.with_key().status == 200
    everybody = nuno.ask("GET /v1/colleagues").json
    assert [(one["name"], one["role"], one["keys"]) for one in everybody] == [
        ("Teresa", "manager", 1),
        ("Nuno", "reception", 1),
        ("Eva", "reception", 1),
    ]

    person = eva.me()["holder"]["person"]
    with opened(shelf, SITE=SITE) as other:
        eva.house = other
        assert eva.ask("GET /v1/things").status == 200
        assert nuno.ask(f"DELETE /v1/colleagues/{person}").word == "not-for-you"
        assert teresa.ask(f"DELETE /v1/colleagues/{person}").status == 204
        begin = time.monotonic()
        while eva.ask("GET /v1/things").status == 200:
            time.sleep(0.005)
        assert time.monotonic() - begin < 1
        assert (
            eva.with_key().status == 401
        )  # her key is fine, but she belongs to nobody
    what = [line["what"] for line in teresa.ask("GET /v1/journal").json]
    assert {"invited", "dismissed", "came in"} <= {*what}


def test_the_last_manager_and_other_hotels(shelf: str, house: House) -> None:
    teresa = employ(shelf, house, "Teresa", "manager", "+351912000021")
    ana = App.with_everything(house, ANA)
    herself, stranger = (app.me()["holder"]["person"] for app in (teresa, ana))
    assert teresa.ask(f"DELETE /v1/colleagues/{herself}").word == "not-for-you"
    answers = [teresa.ask(f"DELETE /v1/colleagues/{who}") for who in (stranger, 99_999)]
    assert same(*answers)
    assert answers[0].word == "nothing-here"
    tell(shelf, "UPDATE badges SET proved = now() - interval '6 min'")
    time.sleep(0.3)
    new = {"name": "Eva", "role": "reception"}
    assert teresa.ask("POST /v1/colleagues", new).word == "show-your-key"


def test_only_the_courier_who_carries_it(shelf: str, house: House) -> None:
    rui, ines = App(house, "+351912000001"), App(house, "+351912000002")
    for app, name in ((rui, "Rui"), (ines, "Inês")):
        app.with_digits()
        person = app.me()["holder"]["person"]
        tell(shelf, "DELETE FROM belongs WHERE person = %s", person)
        tell(shelf, "UPDATE people SET courier = %s WHERE person = %s", name, person)
        app.badge = None
        app.with_digits(2)
        assert app.me()["role"] == "courier"
    hotel = App(house, badge="hotel-harbour")
    order = {"ring": "Reception", "floor": 0}
    assert hotel.ask("PUT /v1/things/5/delivery", order).status in (200, 201)
    ((carrier,),) = tell(shelf, "SELECT courier FROM deliveries WHERE thing = 5")
    carries, does_not = (rui, ines) if carrier == "Rui" else (ines, rui)
    assert carries.ask("GET /v1/visits/5").json == {"ring": "Reception", "floor": 0}
    assert same(does_not.ask("GET /v1/visits/5"), carries.ask("GET /v1/visits/77"))
    assert hotel.ask("GET /v1/visits/5").status == 404
    assert (
        carries.ask("GET /v1/things").word == "who-are-you"
    )  # this door is not for him


# A bad day


def test_her_phone_is_in_the_river(house: House) -> None:
    ana, tablet = App.with_everything(house, ANA), App(house, ANA)
    first = ana.ask("POST /v1/me/spares").json["codes"]
    codes = ana.ask("POST /v1/me/spares").json["codes"]
    assert len({*first, *codes}) == 20
    ((lost,),) = [[key["key"] for key in ana.ask("GET /v1/me/keys").json]]

    def come(code: str) -> int:
        return tablet.come_in(spare={"phone": ANA, "code": code}).status

    assert come(first[0]) == 401  # the old sheet
    typed = codes[3].upper().replace("-", " ").replace("0", "O").replace("1", "l")
    assert come(f" {typed} ") == 200
    assert "spare codes" in messages(house, ANA)[-1]
    assert tablet.new_key("my new phone").status == 201
    assert tablet.ask("DELETE /v1/me/keys/nonsense").word == "nothing-here"
    assert tablet.ask(f"DELETE /v1/me/keys/{lost}").status == 204
    assert (
        ana.ask("GET /v1/me").status == 401
    )  # whoever finds the old phone is not inside
    assert ana.with_key().word == "who-are-you"
    assert [key["label"] for key in tablet.ask("GET /v1/me/keys").json] == [
        "my new phone"
    ]
    assert tablet.with_key().status == 200
    assert come(codes[3]) == 401


def test_digits_do_not_take_her_key_away(house: House) -> None:
    ana, thief = App.with_everything(house, ANA), App(house, ANA)
    ((key,),) = [[key["key"] for key in ana.ask("GET /v1/me/keys").json]]
    thief.with_digits(3)
    assert thief.ask(f"DELETE /v1/me/keys/{key}").word == "show-your-key"
    assert thief.ask("POST /v1/me/spares").word == "show-your-key"
    other = App.with_everything(house, "+351912000099")
    assert other.ask(f"DELETE /v1/me/keys/{key}").word == "nothing-here"


def test_the_long_way(shelf: str, house: House) -> None:
    """She has lost everything, and only her number is left."""
    ana = App.with_everything(house, ANA)
    later = App(house, ANA)
    later.with_digits(3)
    assert later.new_key().word == "show-your-key"
    assert later.ask("POST /v1/me/wait").status == 202
    assert "In three days" in messages(house, ANA)[-1]
    assert ana.me()["new_key_from"] - time.time() > 2 * 86_400  # her old phone shows it
    assert later.new_key().word == "show-your-key"
    three_days = "UPDATE waits SET opens = opens - interval '3 days'"

    # If it was a thief, she comes in with her key, and it is over.
    assert ana.with_key().status == 200
    assert ana.me()["new_key_from"] is None
    tell(shelf, three_days)
    assert later.new_key().word == "show-your-key"

    later.ask("POST /v1/me/wait")
    tell(shelf, three_days)
    assert later.new_key("my new phone").status == 201
    assert later.new_key("and another one").word == "show-your-key"
    tell(
        shelf, "INSERT INTO waits SELECT person, now() - interval '2 days' FROM people"
    )
    assert later.new_key("much too late").word == "show-your-key"


def test_two_managers_at_the_same_moment(shelf: str, house: House) -> None:
    """Each of them dismisses the other one. One of them has to stay."""
    first = employ(shelf, house, "Teresa", "manager", "+351912000021")
    second = employ(shelf, house, "Paulo", "manager", "+351912000022")
    both = [(first, second), (second, first)]
    people = {app.badge: app.me()["holder"]["person"] for app in (first, second)}
    for _ in range(20):
        tell(shelf, "INSERT INTO belongs SELECT person, %s, 'manager' FROM people"
             " WHERE name IN ('Teresa', 'Paulo') ON CONFLICT DO NOTHING", HARBOUR)  # fmt: skip
        for app in (first, second):
            app.badge = None
            app.with_key()
            people[app.badge] = (
                people[app.badge]
                if app.badge in people
                else app.me()["holder"]["person"]
            )

        def dismiss(who: tuple[App, App]) -> int:
            return who[0].ask(f"DELETE /v1/colleagues/{people[who[1].badge]}").status

        with ThreadPoolExecutor(2) as hands:
            assert 204 in [*hands.map(dismiss, both)]
        ((left,),) = tell(shelf, "SELECT count(*) FROM belongs WHERE role = 'manager'")
        assert left == 1


def test_letters_that_nobody_can_read(house: House) -> None:
    ana = App.with_everything(house, ANA)
    strange: list[object] = [
        {},
        {"digits": 5},
        {"digits": {}, "letter": ""},
        {"word": "please"},
        [],
    ]
    for letter in strange:
        assert ana.ask("POST /v1/door/badge", letter).word == "not-readable"
    much = {"letter": "x" * 20_000}
    assert ana.ask("POST /v1/door/badge", much).word == "not-readable"


def test_a_thief_who_reads_all_our_tables(shelf: str, house: House) -> None:
    ana = App.with_everything(house, ANA)
    teresa = employ(shelf, house, "Teresa", "manager", "+351912000021")
    secrets = [str(ana.badge), str(teresa.badge), "hotel-harbour"]
    secrets += ana.ask("POST /v1/me/spares").json["codes"]
    new = {"name": "Eva", "role": "reception"}
    secrets.append(teresa.ask("POST /v1/colleagues", new).json["invitation"])
    tables = [
        str(name)
        for (name,) in tell(
            shelf, "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        )
    ]
    assert "badges" in tables
    everything = "".join(
        str(tell(shelf, f"SELECT t::text FROM {name} AS t")) for name in tables
    )
    seal = hashlib.sha256(str(ana.badge).encode()).hexdigest()
    assert seal in everything  # so this look would find a badge
    for secret in secrets:
        assert secret not in everything
        assert secret.replace("-", "") not in everything
        assert secret not in house.log.read_text()


def test_without_the_board_nobody_new_comes_in(
    shelf: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("BOARD", "/there/is/nothing")
    with opened(shelf, SITE=SITE) as house:
        hotel = App(house, badge="hotel-harbour")
        assert (
            hotel.ask("GET /v1/things").status == 200
        )  # whoever is inside does not notice it
        assert ask(house, "POST /v1/door/digits", {"phone": ANA}).word == "not-now"
        assert ask(house, "POST /v1/door/question").word == "not-now"
