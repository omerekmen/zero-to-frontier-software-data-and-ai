"""Tests for everything that is made by hand: against the standards, and against OpenSSL."""

import hashlib
import hmac
import secrets
import socket
import ssl
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

import chacha
import sha256
import tls
from certificate import Certificate, complaint, load
from curve import P256, SMALL, Point, x25519
from offices import Papers
from sign import is_right, new_key, number_for, sign

PAPERS = Papers.new("rides.example", "*.rides.example")


def test_fingerprints() -> None:
    for size in [*range(130), 1000]:
        key, text = secrets.token_bytes(size // 2), secrets.token_bytes(size)
        assert sha256.sha256(text) == hashlib.sha256(text).digest()
        assert sha256.hmac(key, text) == hmac.digest(key, text, "sha256")
    # RFC 5869, the first example
    secret = sha256.hmac(bytes(range(13)), b"\x0b" * 22)
    keys = sha256.expand(secret, bytes(range(0xF0, 0xFA)), 42)
    assert keys.hex().startswith("3cb25f25faacd57a90434f64d0362f2a")


def test_cipher() -> None:
    # RFC 8439, the examples of 2.3.2 and 2.5.2
    nonce = bytes.fromhex("000000090000004a00000000")
    noise = chacha.block(bytes(range(32)), nonce, 1)
    assert noise.hex().startswith("10f1e7e4d13b5915500fdd1fa32071c4")
    key = "85d6be7857556d337f4452fe42d506a80103808afb0db2fd4abff6af4149f51b"
    tag = chacha.tag(bytes.fromhex(key), b"Cryptographic Forum Research Group")
    assert tag.hex() == "a8061dc1305136c6c22b8baf0c0127a9"


@pytest.mark.parametrize("size", [0, 1, 63, 64, 65, 500])
def test_whoever_changes_a_letter_is_noticed(size: int) -> None:
    key, nonce, text = (secrets.token_bytes(n) for n in (32, 12, size))
    letter = chacha.seal(key, nonce, text, b"to Maya")
    assert chacha.unseal(key, nonce, letter, b"to Maya") == text
    for place in range(0, len(letter), 7):
        changed = bytearray(letter)
        changed[place] ^= 1
        with pytest.raises(chacha.Forged):
            chacha.unseal(key, nonce, bytes(changed), b"to Maya")
    for wrong in (letter[:-1], b""):
        with pytest.raises(chacha.Forged):
            chacha.unseal(key, nonce, wrong, b"to Maya")


def test_two_people_agree() -> None:
    # RFC 7748, the first example of 5.2
    secret = "a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4"
    public = "e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c"
    shared = "c3da55379de9c6908e94ea4df28d084f32eccf03491c71f754b4075577a28552"
    assert x25519(bytes.fromhex(secret), bytes.fromhex(public)).hex() == shared
    ana, rides = secrets.token_bytes(32), secrets.token_bytes(32)
    assert x25519(ana, x25519(rides)) == x25519(rides, x25519(ana))


def test_the_small_curve_is_a_circle() -> None:
    points: list[Point | None] = [None]
    points += [(x, y) for x in range(97) for y in range(97) if SMALL.contains((x, y))]
    for p in points[::7]:
        for q in points:
            total = SMALL.add(p, q)
            assert total in points and total == SMALL.add(q, p)
            assert SMALL.add(total, points[5]) == SMALL.add(p, SMALL.add(q, points[5]))
    assert SMALL.times(SMALL.order) is None and P256.times(P256.order) is None


def test_signature() -> None:
    # RFC 6979, the example of A.2.5
    secret = 0xC9AFA9D845BA75166B5C215767B1D6934E50C3DB36E89B127B8A622B120F6721
    assert f"{number_for(secret, b'sample'):X}".startswith(
        "A6E3C57DD01ABE90086538398355DD4C"
    )
    r, s = sign(secret, b"sample")
    assert f"{r:X}".startswith("EFD48B2AACB6A8FD1140DD9CD45E81D6")
    assert f"{s:X}".startswith("F7CB1C942D657C41D436C7A1B6E29F65")
    public = P256.times(secret)
    assert public and is_right(public, b"sample", (r, s))
    for wrong in ((r, s + 1), (s, r), (0, 0), (r, 0), (r + P256.order, s)):
        assert not is_right(public, b"sample", wrong)
    assert not is_right(public, b"simple", (r, s))
    assert not is_right(new_key()[1], b"sample", (r, s))


def test_a_changed_passport_is_never_good() -> None:
    now, (passport, office) = datetime.now(UTC), PAPERS.chain
    assert complaint(PAPERS.chain, "www.rides.example", [PAPERS.root], now) is None
    assert complaint(PAPERS.chain, "rides.example.org", [PAPERS.root], now)
    assert complaint(PAPERS.chain, "rides.example", [PAPERS.root], now + timedelta(99))
    assert complaint(PAPERS.chain, "rides.example", [PAPERS.root], now - timedelta(9))
    for place in range(0, len(passport.whole), 17):
        changed = bytearray(passport.whole)
        changed[place] ^= 1
        try:
            chain = [Certificate.read(bytes(changed)), office]
        except ValueError, IndexError:
            continue  # nobody can read it any more
        assert complaint(chain, "rides.example", [PAPERS.root], now), place


type Job = Callable[[socket.socket], bytes]


def together(server: Job, visitor: Job) -> tuple[bytes, bytes]:
    """Both ends of one connection, each in a thread of its own."""
    ends = socket.socketpair()
    for end in ends:
        end.settimeout(5)
    with ThreadPoolExecutor(2) as pool, ends[0], ends[1]:
        jobs = [pool.submit(job, end) for job, end in zip((server, visitor), ends)]
        return jobs[0].result(), jobs[1].result()


TEXT = secrets.token_bytes(40_000)  # more than one record


def answer(talk: tls.Connection | ssl.SSLSocket) -> bytes:
    """Reads everything, and sends it back."""
    text = b""
    while len(text) < len(TEXT):
        text += talk.recv(65_536)
    talk.sendall(text)
    return text


def ask(talk: tls.Connection | ssl.SSLSocket) -> bytes:
    talk.sendall(TEXT)
    text = b""
    while len(text) < len(TEXT):
        text += talk.recv(65_536)
    return text


def ours(wire: socket.socket) -> tls.Connection:
    return tls.accept(wire, PAPERS.chain, PAPERS.secret, ("h2", "http/1.1"))


def test_we_understand_ourselves() -> None:
    def visitor(wire: socket.socket) -> bytes:
        return ask(tls.connect(wire, "rides.example", [PAPERS.root]))

    assert together(lambda wire: answer(ours(wire)), visitor) == (TEXT, TEXT)


def test_openssl_understands_our_visitor(tmp_path: Path) -> None:
    keys, _ = PAPERS.for_openssl(tmp_path)
    keys.set_alpn_protocols(["h2", "http/1.1"])

    def server(wire: socket.socket) -> bytes:
        return answer(keys.wrap_socket(wire, server_side=True))

    def visitor(wire: socket.socket) -> bytes:
        talk = tls.connect(wire, "rides.example", [PAPERS.root], ("http/1.1", "h2"))
        assert talk.selected_alpn_protocol() == "h2"
        return ask(talk)

    assert together(server, visitor) == (TEXT, TEXT)


def test_openssl_understands_our_server(tmp_path: Path) -> None:
    _, trust = PAPERS.for_openssl(tmp_path)
    trust.set_alpn_protocols(["http/1.1"])

    def visitor(wire: socket.socket) -> bytes:
        talk = trust.wrap_socket(wire, server_hostname="www.rides.example")
        assert (
            talk.version() == "TLSv1.3" and talk.selected_alpn_protocol() == "http/1.1"
        )
        return ask(talk)

    assert together(lambda wire: answer(ours(wire)), visitor) == (TEXT, TEXT)


def test_a_stolen_passport_is_worth_nothing() -> None:
    """The passport is public. Without the secret key, nobody can use it."""

    def thief(wire: socket.socket) -> bytes:
        with pytest.raises(tls.Refused, match="number 51"):
            tls.accept(wire, PAPERS.chain, new_key()[0])
        return b""

    def visitor(wire: socket.socket) -> bytes:
        with pytest.raises(tls.Refused, match="does not own the key"):
            tls.connect(wire, "rides.example", [PAPERS.root])
        return b""

    together(thief, visitor)


def test_an_old_visitor_has_to_go(tmp_path: Path) -> None:
    _, trust = PAPERS.for_openssl(tmp_path)
    trust.maximum_version = ssl.TLSVersion.TLSv1_2

    def server(wire: socket.socket) -> bytes:
        with pytest.raises(tls.Refused, match="something that we do not know"):
            ours(wire)
        return b""

    def visitor(wire: socket.socket) -> bytes:
        with pytest.raises(ssl.SSLError):
            trust.wrap_socket(wire, server_hostname="rides.example")
        return b""

    together(server, visitor)


class Meddler:
    """A wire that changes one byte of what our visitor hears."""

    def __init__(self, wire: socket.socket, place: int) -> None:
        self.wire, self.place = wire, place
        self.sendall, self.settimeout = wire.sendall, wire.settimeout

    def recv(self, size: int) -> bytes:
        data = bytearray(self.wire.recv(size))
        if 0 <= self.place < len(data):
            data[self.place] ^= 1
        self.place -= len(data)
        return bytes(data)


# The bytes 1 and 2 say an old version, and the standard wants that everybody ignores them.
@pytest.mark.parametrize(
    "place", [0, 3, 5, 9, 20, 60, 90, 101, 150, 400, 900, 1100, 1190]
)
def test_whoever_meddles_ends_the_conversation(place: int) -> None:
    def server(wire: socket.socket) -> bytes:
        try:
            ours(wire).recv(1)
        except (tls.Refused, chacha.Forged, EOFError, OSError) as error:
            return type(error).__name__.encode()
        return b"nothing noticed"

    def visitor(wire: socket.socket) -> bytes:
        meddler: socket.socket = Meddler(wire, place)  # type: ignore[assignment]
        try:
            tls.connect(meddler, "rides.example", [PAPERS.root])
        except (tls.Refused, chacha.Forged, EOFError, OSError) as error:
            wire.close()
            return type(error).__name__.encode()
        return b"nothing noticed"

    assert b"nothing noticed" not in together(server, visitor)


def test_files_survive(tmp_path: Path) -> None:
    PAPERS.save(tmp_path)
    assert load(tmp_path / "chain.pem") == PAPERS.chain
    assert (tmp_path / "key.pem").stat().st_mode & 0o077 == 0  # only for the owner
