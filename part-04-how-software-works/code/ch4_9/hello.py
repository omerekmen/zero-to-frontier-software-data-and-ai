"""What does a real browser offer in its first message? Needs Chrome and chapter 4.8."""

import socket
import threading
from collections.abc import Iterator

from browser import Browser, Visitor

from tls import (
    KEYS,
    LANGUAGES,
    NAME,
    VERSIONS,
    Connection,
    Reader,
    Say,
    read_extensions,
)

GROUPS = {0x11EC: "X25519MLKEM768", 0x001D: "X25519", 0x0017: "P-256", 0x0018: "P-384"}
CIPHERS = {0x1301: "AES-128-GCM", 0x1302: "AES-256-GCM", 0x1303: "ChaCha20-Poly1305"}
OTHERS = {
    0x002B: "versions",
    0x000A: "groups",
    0xFE0D: "encrypted hello",
    0x001B: "zipped passports",
}


def numbers(data: bytes) -> Iterator[int]:
    """Two bytes each. Numbers such as 0x1A1A mean nothing. Chrome mixes them in, so that
    no server gets used to a fixed list (RFC 8701)."""
    for place in range(0, len(data), 2):
        number = int.from_bytes(data[place : place + 2])
        if number & 0x0F0F != 0x0A0A or number >> 8 != number & 0xFF:
            yield number


door = socket.create_server(("127.0.0.1", 0))
with (
    Browser(names={"rides.example": "127.0.0.1"}) as browser,
    Visitor(browser) as visitor,
):
    address = f"https://rides.example:{door.getsockname()[1]}/"
    details = {"url": address}
    # Chrome gets no answer, so this call takes as long as the connection lives.
    question = threading.Thread(
        target=visitor.call, args=("Page.navigate",), kwargs=details
    )
    question.start()
    wire, _ = door.accept()
    with wire:
        message = Connection(wire).hear(Say.CLIENT_HELLO)
    door.close()
    question.join()  # two at the same time would steal answers from each other

reader = Reader(message)
reader.take(34)
reader.unpack(1)
ciphers = [CIPHERS[number] for number in numbers(reader.unpack(2)) if number in CIPHERS]
reader.unpack(1)
wishes = read_extensions(reader.unpack(2))
print(f"Chrome begins with {len(message) + 4:,} bytes")
print("the name of the server:", wishes[NAME][5:].decode())
versions = [f"1.{number - 0x0301}" for number in numbers(wishes[VERSIONS][1:])]
print("versions of TLS:       ", ", ".join(versions))
print("ciphers of TLS 1.3:    ", ", ".join(ciphers))
shares = Reader(Reader(wishes[KEYS]).unpack(2))
while shares.data:
    (group,) = [*numbers(shares.take(2))] or [0]
    share = shares.unpack(2)
    if group:
        print(f"a public number for     {GROUPS[group]}, {len(share):,} bytes")
languages, names = Reader(Reader(wishes[LANGUAGES]).unpack(2)), []
while languages.data:
    names.append(languages.unpack(1).decode())
print("languages after that:  ", ", ".join(names))
