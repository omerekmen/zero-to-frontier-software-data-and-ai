"""TLS 1.3 by hand (RFC 9846), for both sides of a connection.

The standard offers a choice for everything, and we know exactly one of each: X25519 for
the secret, ChaCha20-Poly1305 for the letters, SHA-256, and signatures with P-256."""

import hmac as library
import secrets
import socket
import struct
from collections.abc import Callable
from datetime import UTC, datetime
from enum import IntEnum
from typing import Self

from certificate import Certificate, complaint, pair, unpair
from chacha import seal, unseal
from curve import x25519
from sha256 import expand, hmac, sha256
from sign import is_right, sign

ALARM, HANDSHAKE, TEXT, OLD_HABIT = 21, 22, 23, 20  # what a record can contain
X25519, CHACHA20, P256, VERSION = b"\x00\x1d", b"\x13\x03", b"\x04\x03", b"\x03\x04"
NAME, GROUPS, SIGNATURES = 0, 10, 13  # the numbers of the extensions
LANGUAGES, VERSIONS, KEYS = 16, 43, 51
RETRY = bytes.fromhex(
    "cf21ad74e59a6111be1d8c021e65b891c2a211167abb8c5e079e09e2c8a8339c"
)
PROOF = b" " * 64 + b"TLS 1.3, server CertificateVerify\0"
LARGEST = 2**14


class Say(IntEnum):
    CLIENT_HELLO = 1
    SERVER_HELLO = 2
    NEW_TICKET = 4
    ENCRYPTED_EXTENSIONS = 8
    CERTIFICATE = 11
    CERTIFICATE_VERIFY = 15
    FINISHED = 20


type Watcher = Callable[[str, Say, int, bool], None]


class Refused(Exception):
    """We do not talk with this side, and the text says why."""


def packed(data: bytes, width: int) -> bytes:
    """The length first, then the content. Almost everything here looks like this."""
    return len(data).to_bytes(width) + data


class Reader:
    def __init__(self, data: bytes) -> None:
        self.data = data

    def take(self, size: int) -> bytes:
        if len(self.data) < size:
            raise Refused("this message is too short")
        part, self.data = self.data[:size], self.data[size:]
        return part

    def unpack(self, width: int) -> bytes:
        return self.take(int.from_bytes(self.take(width)))


def extension(kind: int, content: bytes) -> bytes:
    return kind.to_bytes(2) + packed(content, 2)


def read_extensions(data: bytes) -> dict[int, bytes]:
    reader, found = Reader(data), {}
    while reader.data:
        kind = int.from_bytes(reader.take(2))
        found[kind] = reader.unpack(2)
    return found


def derive(secret: bytes, label: str, context: bytes, size: int = 32) -> bytes:
    """One secret becomes many. The label says what for, so that no two are the same."""
    purpose = (
        size.to_bytes(2) + packed(b"tls13 " + label.encode(), 1) + packed(context, 1)
    )
    return expand(secret, purpose, size)


class Schedule:
    """Which key is made from what. Every step also stirs in what has been said so far."""

    def __init__(self, shared: bytes, hellos: bytes) -> None:
        nothing, silence = bytes(32), sha256(b"")
        early = hmac(nothing, nothing)
        secret = hmac(derive(early, "derived", silence), shared)
        self.client = derive(secret, "c hs traffic", sha256(hellos))
        self.server = derive(secret, "s hs traffic", sha256(hellos))
        self.main = hmac(derive(secret, "derived", silence), nothing)

    def for_text(self, said: bytes) -> tuple[bytes, bytes]:
        labels = ("c ap traffic", "s ap traffic")
        client, server = (derive(self.main, label, sha256(said)) for label in labels)
        return client, server


class Line:
    """One direction: a key, and a number for every letter that never comes twice."""

    def __init__(self, secret: bytes) -> None:
        self.key = derive(secret, "key", b"")
        self.mask = derive(secret, "iv", b"", 12)
        self.number = 0

    def nonce(self) -> bytes:
        number = self.number.to_bytes(12)
        self.number += 1
        return bytes(a ^ b for a, b in zip(self.mask, number, strict=True))


class Connection:
    """Behaves like a socket, so the server of chapter 4.8 does not notice any difference."""

    def __init__(self, wire: socket.socket, watch: Watcher | None = None) -> None:
        self.wire, self.watch = wire, watch
        self.reads: Line | None = None
        self.writes: Line | None = None
        self.said = self.letters = self.text = b""
        self.language: str | None = None
        self.settimeout, self.is_over = wire.settimeout, False

    # Records: pieces of up to 16 KB, open in the beginning, and closed later

    def exactly(self, size: int) -> bytes:
        data = b""
        while len(data) < size:
            piece = self.wire.recv(size - len(data))
            if not piece:
                raise EOFError("the other side has hung up")
            data += piece
        return data

    def write(self, kind: int, content: bytes) -> None:
        for place in range(0, len(content), LARGEST):
            piece = content[place : place + LARGEST]
            if self.writes:
                piece += bytes([kind])
                head = struct.pack("!BHH", TEXT, 0x0303, len(piece) + 16)
                piece = seal(self.writes.key, self.writes.nonce(), piece, head)
            else:
                head = struct.pack("!BHH", kind, 0x0303, len(piece))
            self.wire.sendall(head + piece)

    def read(self) -> tuple[int, bytes]:
        head = self.exactly(5)
        kind, _, size = struct.unpack("!BHH", head)
        if size > LARGEST + 256:
            raise Refused("this record is too large")
        content = self.exactly(size)
        if kind == OLD_HABIT:
            return self.read()
        if self.reads:
            content = unseal(self.reads.key, self.reads.nonce(), content, head)
            content = content.rstrip(b"\0")
            kind, content = content[-1], content[:-1]
        if kind == ALARM and content[1] != 0:
            raise Refused(f"the other side rings the alarm: number {content[1]}")
        return kind, content

    # Messages of the handshake: both sides write down every word

    def say(self, what: Say, content: bytes) -> None:
        message = bytes([what]) + packed(content, 3)
        self.said += message
        if self.watch:
            self.watch(">", what, len(message), self.writes is not None)
        self.write(HANDSHAKE, message)

    def hear(self, what: Say) -> bytes:
        while len(self.letters) < 4 + int.from_bytes(self.letters[1:4]):
            kind, content = self.read()
            if kind != HANDSHAKE:
                raise Refused("this does not belong into a handshake")
            self.letters += content
        size = 4 + int.from_bytes(self.letters[1:4])
        message, self.letters = self.letters[:size], self.letters[size:]
        if message[0] != what:
            raise Refused(f"we wait for {what.name}, and not for number {message[0]}")
        self.said += message
        if self.watch:
            self.watch("<", what, size, self.reads is not None)
        return message[4:]

    def finish(self, secret: bytes) -> bytes:
        """The fingerprint of everything that was said, under the new key."""
        return hmac(derive(secret, "finished", b""), sha256(self.said))

    def alarm(self, number: int) -> None:
        self.write(ALARM, bytes([2 if number else 1, number]))

    # What a socket can do

    def recv(self, size: int) -> bytes:
        while not self.text and not self.is_over:
            try:
                kind, content = self.read()
            except EOFError:
                raise EOFError("the end came without a goodbye") from None
            if kind == TEXT:
                self.text = content
            elif kind == ALARM:
                self.is_over = True  # number 0 means goodbye
            elif content[0] != Say.NEW_TICKET:  # we do not collect tickets
                raise Refused("we have no answer to this")
        part, self.text = self.text[:size], self.text[size:]
        return part

    def sendall(self, data: bytes) -> None:
        self.write(TEXT, data)

    def selected_alpn_protocol(self) -> str | None:
        return self.language

    def pending(self) -> int:
        return len(self.text)

    def fileno(self) -> int:
        return self.wire.fileno()

    def shutdown(self, how: int) -> None:
        self.alarm(0)
        self.wire.shutdown(how)

    def close(self) -> None:
        self.wire.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


def connect(
    wire: socket.socket,
    name: str,
    trusted: list[Certificate],
    languages: tuple[str, ...] = ("http/1.1",),
    watch: Watcher | None = None,
) -> Connection:
    """The side of the visitor."""
    us = Connection(wire, watch)
    secret = secrets.token_bytes(32)
    extensions = [
        extension(NAME, packed(b"\0" + packed(name.encode(), 2), 2)),
        extension(GROUPS, packed(X25519, 2)),
        extension(SIGNATURES, packed(P256, 2)),
        extension(
            LANGUAGES, packed(b"".join(packed(x.encode(), 1) for x in languages), 2)
        ),
        extension(VERSIONS, packed(VERSION, 1)),
        extension(KEYS, packed(X25519 + packed(x25519(secret), 2), 2)),
    ]
    hello = b"\3\3" + secrets.token_bytes(32) + packed(b"", 1) + packed(CHACHA20, 2)
    us.say(Say.CLIENT_HELLO, hello + b"\1\0" + packed(b"".join(extensions), 2))

    reader = Reader(us.hear(Say.SERVER_HELLO))
    _, chance, _ = reader.take(2), reader.take(32), reader.unpack(1)
    cipher, _ = reader.take(2), reader.take(1)
    answers = read_extensions(reader.unpack(2))
    if chance == RETRY or cipher != CHACHA20 or answers.get(VERSIONS) != VERSION:
        raise Refused("the server wants something that we do not know")
    schedule = agree(secret, answers[KEYS], us.said)
    us.reads, us.writes = Line(schedule.server), Line(schedule.client)

    answers = read_extensions(Reader(us.hear(Say.ENCRYPTED_EXTENSIONS)).unpack(2))
    if LANGUAGES in answers:
        us.language = answers[LANGUAGES][3:].decode()
    reader = Reader(us.hear(Say.CERTIFICATE)[1:])
    reader, chain = Reader(reader.unpack(3)), []
    while reader.data:
        chain.append(Certificate.read(reader.unpack(3)))
        reader.unpack(2)
    if reason := complaint(chain, name, trusted, datetime.now(UTC)):
        us.alarm(42)
        raise Refused(reason)
    said = PROOF + sha256(us.said)
    reader = Reader(us.hear(Say.CERTIFICATE_VERIFY))
    if reader.take(2) != P256 or not is_right(
        chain[0].key, said, unpair(reader.unpack(2))
    ):
        us.alarm(51)
        raise Refused("this server does not own the key in its certificate")
    expected = us.finish(schedule.server)
    if not library.compare_digest(us.hear(Say.FINISHED), expected):
        us.alarm(51)
        raise Refused("somebody has changed a word on the way")
    client, server = schedule.for_text(us.said)
    us.say(Say.FINISHED, us.finish(schedule.client))
    us.reads, us.writes = Line(server), Line(client)
    return us


def accept(
    wire: socket.socket,
    chain: list[Certificate],
    key: int,
    languages: tuple[str, ...] = ("http/1.1",),
    watch: Watcher | None = None,
) -> Connection:
    """The side of the server."""
    us = Connection(wire, watch)
    reader = Reader(us.hear(Say.CLIENT_HELLO))
    _, _, session = reader.take(2), reader.take(32), reader.unpack(1)
    ciphers, _ = reader.unpack(2), reader.unpack(1)
    wishes = read_extensions(reader.unpack(2))
    offers, shares = Reader(Reader(wishes.get(KEYS, b"\0\0")).unpack(2)), {}
    while offers.data:
        group = offers.take(2)
        shares[group] = offers.unpack(2)
    if X25519 not in shares or CHACHA20 not in (
        ciphers[i : i + 2] for i in range(0, len(ciphers), 2)
    ):
        us.alarm(40)
        raise Refused("this visitor wants something that we do not know")

    secret = secrets.token_bytes(32)
    answers = extension(VERSIONS, VERSION)
    answers += extension(KEYS, X25519 + packed(x25519(secret), 2))
    hello = b"\3\3" + secrets.token_bytes(32) + packed(session, 1) + CHACHA20 + b"\0"
    us.say(Say.SERVER_HELLO, hello + packed(answers, 2))
    schedule = agree(secret, X25519 + packed(shares[X25519], 2), us.said)
    us.reads, us.writes = Line(schedule.client), Line(schedule.server)

    answers = b""
    if LANGUAGES in wishes:
        reader, known = Reader(Reader(wishes[LANGUAGES]).unpack(2)), []
        while reader.data:
            known.append(reader.unpack(1).decode())
        us.language = next(
            (language for language in languages if language in known), None
        )
    if us.language:
        choice = packed(us.language.encode(), 1)
        answers = extension(LANGUAGES, packed(choice, 2))
    us.say(Say.ENCRYPTED_EXTENSIONS, packed(answers, 2))
    whole = b"".join(packed(one.whole, 3) + packed(b"", 2) for one in chain)
    us.say(Say.CERTIFICATE, packed(b"", 1) + packed(whole, 3))
    proof = pair(sign(key, PROOF + sha256(us.said)))
    us.say(Say.CERTIFICATE_VERIFY, P256 + packed(proof, 2))
    us.say(Say.FINISHED, us.finish(schedule.server))
    client, server = schedule.for_text(us.said)
    us.writes = Line(server)
    expected = us.finish(schedule.client)
    if not library.compare_digest(us.hear(Say.FINISHED), expected):
        raise Refused("somebody has changed a word on the way")
    us.reads = Line(client)
    return us


def agree(secret: bytes, share: bytes, hellos: bytes) -> Schedule:
    """Our secret and their public number make the same secret as theirs with ours."""
    if share[:2] != X25519 or len(share) != 36:
        raise Refused("the other side has chosen another curve")
    shared = x25519(secret, share[4:])
    if not any(shared):
        raise Refused("this number would make the secret worthless")
    return Schedule(shared, hellos)
