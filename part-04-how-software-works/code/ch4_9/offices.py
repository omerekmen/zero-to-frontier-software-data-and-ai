"""A small world of passports: an office that everybody knows, a second one, and Rides.

python offices.py FOLDER writes them down, so that OpenSSL, curl and others can use them."""

import base64
import socket
import ssl
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import NamedTuple, Self

import tls
from certificate import BITS, OUR_KEYS, ROW, Certificate, box, save, save_key, write
from curve import Point
from sha256 import sha256
from sign import new_key

DAY = timedelta(days=1)


class Papers(NamedTuple):
    """Everything that a server needs, and the office that its visitors have to know."""

    root: Certificate
    chain: list[Certificate]
    secret: int
    public: Point

    @classmethod
    def new(
        cls, *names: str, office: str = "Rides", days: int = 90, age: int = 1
    ) -> Self:
        now = datetime.now(UTC).replace(microsecond=0)
        start = now - age * DAY  # at least one, because some clocks are late
        root, second, shop = (new_key() for _ in range(3))
        top, below = f"{office} Root", f"{office} Office"
        known = write(top, root[1], top, root[1], root[0], start, now + 3650 * DAY)
        middle = write(below, second[1], top, root[1], root[0], start, now + 365 * DAY)
        until = start + days * DAY
        passport = write(names[0], shop[1], below, *second[::-1], start, until, names)
        return cls(known, [passport, middle], *shop)

    def save(self, folder: Path) -> None:
        folder.mkdir(exist_ok=True)
        save(folder / "root.pem", [self.root])
        save(folder / "chain.pem", self.chain)
        save_key(folder / "key.pem", self.secret, self.public)

    def for_openssl(self, folder: Path) -> tuple[ssl.SSLContext, ssl.SSLContext]:
        """The same papers for the ssl module: for the server, and for its visitors."""
        self.save(folder)
        keys = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        keys.load_cert_chain(folder / "chain.pem", folder / "key.pem")
        return keys, ssl.create_default_context(cafile=folder / "root.pem")

    def fingerprint(self) -> str:
        """Chrome trusts a key that it does not know only if we tell it this number."""
        ours = b"\4" + self.public[0].to_bytes(32) + self.public[1].to_bytes(32)
        return base64.b64encode(
            sha256(box(ROW, OUR_KEYS, box(BITS, b"\0", ours)))
        ).decode()


class OurTls:
    """Takes the place of ssl.SSLContext in the server of chapter 4.8."""

    def __init__(self, papers: Papers, *languages: str) -> None:
        self.papers, self.languages = papers, languages or ("http/1.1",)

    def wrap_socket(self, wire: socket.socket, server_side: bool) -> tls.Connection:
        assert server_side
        return tls.accept(wire, self.papers.chain, self.papers.secret, self.languages)


if __name__ == "__main__":
    Papers.new("rides.example", "*.rides.example").save(Path(sys.argv[1]))
