"""One house vouches for people, and another one believes it. The dance of OAuth 2.0 and OpenID
Connect, by hand.

python3.15 vouch.py

Marta works at Rides. The office has a house that knows all its people (authorization server,
OpenID provider). The desk (client, relying party) never sees her password. All that the two
houses say to each other through her browser stands in addresses, and she could read it."""

import secrets
from collections.abc import Callable
from dataclasses import dataclass, field
from hashlib import sha256
from urllib.parse import parse_qsl, urlencode, urlsplit

import sealed
from passkey import No, data, text
from pocket import new_key

OFFICE, DESK = "https://accounts.example", "https://desk.rides.example"
BACK = f"{DESK}/back"  # the only address to which the office sends people for this desk
HOUR = 3600

# Six things that the two houses can do. `scenes.py` leaves some of them out.
STATE, RIDDLE, NONCE, EXACT, ONCE, ASKED = (
    "state",
    "riddle",
    "nonce",
    "exact",
    "once",
    "asked",
)
ALL = frozenset({STATE, RIDDLE, NONCE, EXACT, ONCE, ASKED})

type Form = dict[str, str]


def word() -> str:
    return secrets.token_urlsafe(32)


def riddle(answer: str) -> str:
    """Everybody may see the riddle. Nobody can find the answer (PKCE, RFC 7636)."""
    return text(sha256(answer.encode()).digest())


def address(place: str, form: Form) -> str:
    return f"{place}?{urlencode(form)}"


def form(address: str) -> Form:
    return dict(parse_qsl(urlsplit(address).query))


@dataclass
class Ticket:
    """What the office remembers about a code."""

    person: str
    back: str
    nonce: str
    riddle: str
    good_until: float
    used: bool = False


@dataclass
class Office:
    """The house that knows people."""

    careful: frozenset[str] = ALL
    new: Callable[[], str] = word
    now: float = sealed.NOW
    tickets: dict[str, Ticket] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.secret, self.public = new_key()

    def visit(self, person: str, question: str, *, wanted: bool = True) -> str:
        """Somebody comes with a question of the desk. The office knows this person: she has
        shown her passkey here in the morning. It sends her back with a code."""
        if ASKED in self.careful and not wanted:
            raise No("she has read our page, and she does not want to go there")
        asks = form(question)
        back = asks["redirect_uri"]
        fits = back == BACK if EXACT in self.careful else back.startswith(DESK)
        if asks["client_id"] != "desk" or not fits:
            raise No("I do not know this address")  # and nobody is sent there
        code = self.new()
        self.tickets[code] = Ticket(
            person,
            back,
            asks.get("nonce", ""),
            asks.get("code_challenge", ""),
            self.now + 60,
        )
        return address(
            back, {"code": code, "state": asks.get("state", ""), "iss": OFFICE}
        )

    def redeem(self, asks: Form) -> str:
        """The desk comes itself, without the browser, and changes the code for a letter."""
        ticket = self.tickets.get(asks["code"])
        if ticket is None or self.now > ticket.good_until:
            raise No("I do not know this code")
        if ticket.used and ONCE in self.careful:
            raise No("this code has been used")
        ticket.used = True
        if (
            RIDDLE in self.careful
            and riddle(asks.get("code_verifier", "")) != ticket.riddle
        ):
            raise No("this is not the answer to the riddle")
        return self.letter(ticket.person, ticket.nonce)

    def letter(self, person: str, nonce: str) -> str:
        """Who has been here, when, and for whom I write this (ID token)."""
        says: dict[str, object] = {"iss": OFFICE, "sub": person, "aud": "desk"}
        says |= {"nonce": nonce, "iat": int(self.now), "exp": int(self.now) + HOUR}
        seal = sealed.with_a_pair(self.secret)
        return sealed.write(says, seal, alg="ES256", kid="office-1", typ="JWT")


@dataclass
class Desk:
    """Our house. It believes the office, and nobody else."""

    office: Office
    careful: frozenset[str] = ALL
    new: Callable[[], str] = word
    pockets: dict[str, Form] = field(
        default_factory=dict
    )  # one cookie for each browser
    inside: dict[str, str] = field(default_factory=dict)

    def begin(self, browser: str) -> str:
        """Somebody wants to come in. We keep three words in the pocket of this browser."""
        pocket = {"state": self.new(), "nonce": self.new(), "answer": self.new()}
        self.pockets[browser] = pocket
        asks = {
            "response_type": "code",
            "client_id": "desk",
            "redirect_uri": BACK,
            "scope": "openid",
            "state": pocket["state"],
            "nonce": pocket["nonce"],
            "code_challenge": riddle(pocket["answer"]),
            "code_challenge_method": "S256",
        }
        return address(f"{OFFICE}/authorize", asks)

    def back(self, browser: str, where: str) -> str:
        """Somebody comes back from the office, or says so."""
        brings = form(where)
        pocket = self.pockets.pop(browser, None)
        if STATE in self.careful and (
            pocket is None or brings["state"] != pocket["state"]
        ):
            raise No("this browser has not asked for this")
        pocket = pocket or {"nonce": "", "answer": ""}
        asks = {
            "grant_type": "authorization_code",
            "code": brings["code"],
            "redirect_uri": BACK,
            "client_id": "desk",
            "code_verifier": pocket["answer"],
        }
        says = self.read(self.office.redeem(asks))
        if NONCE in self.careful and says["nonce"] != pocket["nonce"]:
            raise No("this letter answers another question")
        self.inside[browser] = says["sub"]
        return self.inside[browser]

    def read(self, letter: str) -> Form:
        """Is this letter from the office, for us, and still good?"""
        front, _, seal = letter.rpartition(".")
        head, says = sealed.parts(front)
        key, signed = self.office.public, (front.encode(), data(seal))
        for look, fine in (
            ("the seal", head["alg"] == "ES256" and sealed.fits("ES256", key, *signed)),
            ("the writer", says["iss"] == OFFICE),
            ("the reader", says["aud"] == "desk"),
            ("the clock", self.office.now < says["exp"]),
        ):
            if not fine:
                raise No(look)
        return says


def short(where: str) -> str:
    """Long words get shorter, so that a page is wide enough."""
    place, _, _ = where.partition("?")
    lines = [
        f"\n        {name} = {value if len(value) < 40 else value[:10] + '...'}"
        for name, value in form(where).items()
    ]
    return place + "".join(lines)


class Loud(Office):
    """We listen at the wall."""

    def letter(self, person: str, nonce: str) -> str:
        letter = super().letter(person, nonce)
        _, says = sealed.parts(letter.rpartition(".")[0])
        print("6  office -> desk               a letter with a seal")
        for name, value in says.items():
            shown = value if len(str(value)) < 40 else f"{value[:10]}..."
            print(f"        {name} = {shown}")
        return letter


def main() -> None:
    desk = Desk(office := Loud())
    print("1  Marta's browser -> desk      I want to come in")
    question = desk.begin("Marta's browser")
    print("2  desk -> Marta's browser      Go to", short(question))
    back = office.visit("marta", question)
    print("3  office -> Marta's browser    I know you, Marta. Go to", short(back))
    print("4  Marta's browser -> desk      Here I am again")
    print("5  desk -> office               the code, and the answer to the riddle")
    print(
        "7  desk -> Marta's browser      Come in,", desk.back("Marta's browser", back)
    )


if __name__ == "__main__":
    main()
