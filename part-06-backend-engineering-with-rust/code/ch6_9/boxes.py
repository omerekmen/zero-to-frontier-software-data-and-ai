"""Three stacks, and the same small door in front of each. What is in the box, and what is not?

    uv run --frozen boxes.py            the table: as it comes, and with our settings

It needs .NET 10, Java 25 and Maven. The small doors stand in the folder `stacks`."""

import json
import os
import re
import socket
import statistics
import subprocess
import sys
import time
from base64 import b64decode
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import cache
from http.client import HTTPConnection
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from passkey import text
from pocket import Browser, Phone, packed

STACKS = Path(__file__).resolve().parent / "stacks"
OUT = Path(os.environ.get("HOUSE_OUT", STACKS.parent / "out"))
SITE, NAME = "https://rides.example", "rides.example"
GOOD, PLAIN = "A grey hat and 14 oranges!", "a grey hat and 14 oranges"

# Spring Security has pages of its own for passkeys. The other two have ours.
OURS = ("/passkey/new/question", "/passkey/new", "/passkey/question", "/passkey")
PAGES = dict.fromkeys(("fastapi", "aspnet"), OURS) | {
    "spring": ("/webauthn/register/options", "/webauthn/register",
               "/webauthn/authenticate/options", "/login/webauthn"),
}  # fmt: skip


@cache
def way_to(name: str) -> list[str]:
    """Builds a house, and says how one opens it."""
    match name:
        case "fastapi":
            place = os.environ | {"UV_PROJECT_ENVIRONMENT": str(OUT / "python-house")}
            here = STACKS / "python"
            subprocess.run(
                ["uv", "sync", "-q", "--frozen"], cwd=here, env=place, check=True
            )
            return [str(OUT / "python-house/bin/python"), str(here / "house.py")]
        case "aspnet":
            build = ["dotnet", "build", "-c", "Release", "-v", "q", "--nologo"]
            build += ["--artifacts-path", str(OUT / "dotnet-house")]
            here = STACKS / "dotnet/house"
            subprocess.run(build, cwd=here, check=True, stdout=sys.stderr)
            return ["dotnet", str(OUT / "dotnet-house/bin/house/release/house.dll")]
        case _:
            build = ["mvn", "-q", "-B", f"-Dout={OUT}/java-house", "package"]
            subprocess.run(build, cwd=STACKS / "java", check=True, stdout=sys.stderr)
            return ["java", "-jar", str(OUT / "java-house/house.jar")]


@dataclass
class Guest:
    """Somebody with a browser. It keeps the cookies, and sends them along each time."""

    house: str
    port: int
    cookies: dict[str, str] = field(default_factory=dict)
    set: list[str] = field(default_factory=list)  # as the house has written them
    phone: Phone = field(default_factory=Phone)
    handle: str = ""

    def ask(self, wish: str, letter: Any = None, origin: str = SITE) -> tuple[int, Any]:
        method, _, page = wish.partition(" ")
        fields = {"origin": origin, "accept": "application/json"}
        if self.cookies:
            fields["cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        if lock := self.cookies.get(
            "XSRF-TOKEN"
        ):  # only a page of our own can read this cookie
            fields |= {"x-xsrf-token": lock} if origin == SITE else {}
        body = None
        if isinstance(letter, str):
            body, fields["content-type"] = letter, "application/x-www-form-urlencoded"
        elif letter is not None:
            body, fields["content-type"] = json.dumps(letter), "application/json"
        line = HTTPConnection("127.0.0.1", self.port, timeout=20)
        line.request(method, page, body, fields)
        answer = line.getresponse()
        signs = answer.read()
        for cookie in answer.msg.get_all("set-cookie", []):
            name, _, value = cookie.partition(";")[0].partition("=")
            self.cookies[name] = value
            self.set.append(cookie)
        line.close()
        return answer.status, json.loads(signs) if signs[:1] in (b"{", b"[") else None

    def register(self, name: str, password: str) -> int:
        return self.ask("POST /register", {"name": name, "password": password})[0]

    def login(self, name: str, password: str, origin: str = SITE) -> int:
        both = {"name": name, "password": password}
        if self.house != "spring":
            return self.ask("POST /login", both, origin)[0]
        self.ask("GET /me")  # here we get the lock against other pages
        return self.ask("POST /login", urlencode(both), origin)[0]

    def new_key(self) -> int:
        asks, bring, _, _ = PAGES[self.house]
        _, wants = self.ask(f"POST {asks}")
        self.handle = wants["user"]["id"]
        letter = Browser(self.phone).create(SITE, NAME, self.handle, wants["challenge"])
        box = {"fmt": "none", "attStmt": {}, "authData": letter.slip}
        both = {
            "clientDataJSON": text(letter.browser),
            "attestationObject": text(packed(box)),
        }
        made = self.as_json(letter.key, both | {"transports": ["internal"]})
        if self.house == "spring":
            made = {"publicKey": {"credential": made, "label": "my phone"}}
        return self.ask(f"POST {bring}", made)[0]

    def with_key(self, door: str = SITE) -> int:
        _, _, asks, bring = PAGES[self.house]
        if self.house == "spring":
            self.ask("GET /me")
        _, wants = self.ask(f"POST {asks}")
        letter = Browser(self.phone).get(door, NAME, wants["challenge"])
        both = {
            "clientDataJSON": text(letter.browser),
            "authenticatorData": text(letter.slip),
        }
        both |= {"signature": text(letter.seal), "userHandle": self.handle}
        return self.ask(f"POST {bring}", self.as_json(letter.key, both))[0]

    @staticmethod
    def as_json(key: bytes, response: dict[str, Any]) -> dict[str, Any]:
        name, more = (
            text(key),
            {"clientExtensionResults": {}, "authenticatorAttachment": "platform"},
        )
        return {
            "id": name,
            "rawId": name,
            "type": "public-key",
            "response": response,
        } | more


@contextmanager
def opened(name: str, *, as_it_comes: bool = False) -> Iterator[Guest]:
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    last = f"--server.port={port}" if name == "spring" else str(port)
    told = os.environ | ({"AS_IT_COMES": "1"} if as_it_comes else {})
    with subprocess.Popen([*way_to(name), last], env=told, stdout=sys.stderr) as house:
        try:
            for _ in range(600):
                try:
                    socket.create_connection(("127.0.0.1", port), 1).close()
                    break
                except OSError:
                    time.sleep(0.05)
            yield Guest(name, port)
        finally:
            house.kill()


def yes(status: int | bool) -> str:
    """A status, or an answer that we know already."""
    fine = status if isinstance(status, bool) else status < 300
    return "yes" if fine else "no"


def cookie(guest: Guest) -> str:
    """The words on the cookie that shows who somebody is."""
    ours = [one for one in guest.set if not re.match(r"XSRF|__Host-question", one)]
    assert "httponly" in ours[-1].lower()
    words = {word.strip().lower() for word in ours[-1].split(";")[1:]}
    named = {"secure": "Secure", "samesite=lax": "Lax"}
    return " ".join(name for word, name in named.items() if word in words) or "-"


def keeps(kept: str) -> str:
    """With what has it stirred the password, and how much?"""
    if found := re.match(r"\{bcrypt\}\$2.\$(\d+)\$", kept):
        return f"bcrypt {found[1]}"
    if found := re.match(r"\$argon2id\$v=19\$m=(\d+)", kept):
        return f"Argon2id {int(found[1]) // 1024} MiB"
    # ASP.NET Core writes one byte for the form, then the method, and then the times.
    return f"PBKDF2 {int.from_bytes(b64decode(kept)[5:9]):,}"


def look(name: str, *, as_it_comes: bool) -> dict[str, str]:
    """All questions to one house."""
    with opened(name, as_it_comes=as_it_comes) as boss:
        boss.register("teresa", GOOD)

        def new(name: str, password: str) -> bool:
            return Guest(boss.house, boss.port).register(name, password) < 300

        def wrong(who: str) -> float:
            guest = Guest(name, boss.port)
            guest.ask("GET /me")
            start = time.perf_counter()
            assert guest.login(who, "wrong, and quite long") == 401
            return time.perf_counter() - start

        said = {"new password: Ab1!ef": yes(new("ben", "Ab1!ef"))}
        said[f"new password: {PLAIN}"] = yes(new("eva", PLAIN))
        assert boss.login("teresa", GOOD) == 204
        said["what it keeps of a password"] = keeps(boss.ask("GET /kept")[1]["teresa"])

        long, twin = "A1!" + "x" * 69, Guest(name, boss.port)
        same = twin.login("long", long + "2") < 300 if new("long", long + "1") else None
        said["two passwords, equal up to sign 72"] = {
            None: "refused",
            True: "the same",
            False: "different",
        }[same]

        for who in "abc":
            new(who, GOOD)
        known, unknown = (
            statistics.median(wrong(who) for _ in range(3) for who in names) * 1e3
            for names in ("abc", "xyz")
        )
        said["no after ... ms: known, unknown name"] = f"{known:.0f}, {unknown:.0f}"
        said["on the cookie, besides HttpOnly"] = cookie(boss)

        boss.new_key()
        assert boss.with_key() < 300
        boss.phone.owner = lambda: False
        said["comes in: a key without a finger"] = yes(boss.with_key())
        boss.phone.owner = lambda: True
        other = boss.with_key("https://old.rides.example")
        said["comes in: a key at another page"] = yes(other)
        foreign = boss.ask("POST /logout", "", origin="https://evil.example")[0]
        said["works: a form on a foreign page"] = yes(foreign)

        assert boss.with_key() < 300
        copy = Guest(name, boss.port, dict(boss.cookies))
        assert copy.ask("GET /me")[0] == 200
        assert boss.ask("POST /logout", "")[0] == 204
        said["works: her cookie, after she has left"] = yes(copy.ask("GET /me")[0])
        for _ in range(9):
            wrong("teresa")
        said["comes in: her key, after 9 wrong tries"] = yes(boss.with_key())
        return said


def main() -> None:
    names = ("fastapi", "aspnet", "spring")
    for as_it_comes in (True, False):
        title = "as it comes" if as_it_comes else "\nwith our settings"
        rows = {name: look(name, as_it_comes=as_it_comes) for name in names}
        print(f"{title:42}" + "".join(f"{name:>17}" for name in names))
        for question in rows[names[0]]:
            cells = "".join(f"{rows[name][question]:>17}" for name in names)
            print(f"{question:42}{cells}", flush=True)


if __name__ == "__main__":
    main()
