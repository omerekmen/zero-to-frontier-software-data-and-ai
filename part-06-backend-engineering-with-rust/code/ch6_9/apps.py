"""Somebody with a phone in her pocket, at the door of our real house. The phone and the browser are
those that we have built by hand in `pocket.py`. So two programs that know nothing of each other have
to understand the same standard: ours, and the library `webauthn-rs` in the house."""

import json
from dataclasses import dataclass, field
from http.client import HTTPConnection
from typing import Any, Self

from homes import House, digits_for
from passkey import Letter, text
from pocket import Browser, Phone, packed

SITE, NAME = "https://rides.example", "rides.example"


@dataclass
class Said:
    """An answer of the house."""

    status: int
    fields: dict[str, str]
    json: Any

    @property
    def word(self) -> str:
        """Why not? The last word of the address says it."""
        return str(self.json["type"]).rpartition("/")[2]


def ask(house: House, wish: str, letter: object = None, **fields: str | None) -> Said:
    """One letter, with exactly these fields. `authorization` becomes `Authorization`, and so on."""
    method, _, page = wish.partition(" ")
    line = HTTPConnection("127.0.0.1", house.port, timeout=10)
    named = {k.replace("_", "-"): v for k, v in fields.items() if v is not None}
    body = None if letter is None else json.dumps(letter)
    if body is not None:
        named["content-type"] = "application/json"
    line.request(method, page, body, named)
    answer = line.getresponse()
    signs = answer.read()
    line.close()
    said = json.loads(signs) if signs[:1] in (b"{", b"[") else None
    return Said(answer.status, {k.lower(): v for k, v in answer.getheaders()}, said)


def as_json(letter: Letter, handle: str) -> dict[str, Any]:
    """What a browser sends (`toJSON`). If there is no seal, this is a new key."""
    both: dict[str, Any] = {"clientDataJSON": text(letter.browser)}
    if letter.seal:
        both |= {"authenticatorData": text(letter.slip), "signature": text(letter.seal)}
        both |= {"userHandle": handle}
    else:
        box = {"fmt": "none", "attStmt": {}, "authData": letter.slip}
        both |= {"attestationObject": text(packed(box)), "transports": ["internal"]}
    name = text(letter.key)
    return {
        "id": name,
        "rawId": name,
        "type": "public-key",
        "response": both,
        "clientExtensionResults": {},
    }


@dataclass
class App:
    """Our app on somebody's phone. It keeps the badge, and it shows it each time."""

    house: House
    number: str = "+351912000017"
    phone: Phone = field(default_factory=Phone)
    door: str = SITE
    badge: str | None = None
    handle: str = ""

    def ask(self, wish: str, letter: object = None, **fields: str) -> Said:
        badge = None if self.badge is None else f"Bearer {self.badge}"
        return ask(self.house, wish, letter, authorization=badge, **fields)

    def come_in(self, **shows: object) -> Said:
        said = self.ask("POST /v1/door/badge", shows)
        if said.status == 200:
            self.badge = said.json["badge"]
        return said

    def with_digits(self, count: int = 1) -> Said:
        assert self.ask("POST /v1/door/digits", {"phone": self.number}).status == 202
        digits = digits_for(self.house, self.number, count)
        return self.come_in(digits={"phone": self.number, "digits": digits})

    def new_key(self, label: str = "my phone") -> Said:
        asks = self.ask("POST /v1/me/keys/question")
        if asks.status != 200:
            return asks
        return self.make(asks.json, label)

    def make(self, asks: Any, label: str) -> Said:
        """Her phone makes a key, as the house has asked for it."""
        wants, browser = asks["publicKey"], Browser(self.phone)
        self.handle = wants["user"]["id"]
        letter = browser.create(self.door, NAME, self.handle, wants["challenge"])
        made = {"question": asks["question"], "made": as_json(letter, "")}
        return self.ask("POST /v1/me/keys", made | {"label": label})

    def signed(self) -> dict[str, Any]:
        """She has looked into her phone, and it has signed the question of the house."""
        asks = self.ask("POST /v1/door/question").json
        letter = Browser(self.phone).get(
            self.door, NAME, asks["publicKey"]["challenge"]
        )
        return {"question": asks["question"], "signed": as_json(letter, self.handle)}

    def with_key(self) -> Said:
        return self.come_in(key=self.signed())

    def me(self) -> Any:
        return self.ask("GET /v1/me").json

    @classmethod
    def with_everything(cls, house: House, number: str) -> Self:
        """She has come with digits, and she has made a key and shown it."""
        app = cls(house, number)
        assert app.with_digits().status == 200
        assert app.new_key().status == 201
        assert app.with_key().status == 200
        return app
