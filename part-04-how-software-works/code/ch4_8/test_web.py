"""Tests for the server, the client, the memory of a browser, and HTTP/2."""

import random
import socket
import threading

import pytest

import two
import web
from client import Client, Reply, read_answer, write_request
from hpack import (
    Broken,
    Table,
    read_headers,
    squeeze,
    unsqueeze,
    write_headers,
    write_number,
)
from memory import Memory
from web import Answer, Refused, Request, Server, Stream, read_request, write_answer

HEAD = b"POST /rides?city=Lisbon HTTP/1.1\r\nHost: rides.example\r\n"


def read(data: bytes, piece: int = 65_536) -> Request:
    """Reads a request that arrives in pieces."""
    ours, theirs = socket.socketpair()
    with ours, theirs:

        def send() -> None:
            for place in range(0, len(data), piece):
                theirs.sendall(data[place : place + piece])
            theirs.shutdown(socket.SHUT_WR)

        helper = threading.Thread(target=send)
        helper.start()
        stream = Stream(ours)
        stream.be_patient(2)
        try:
            return read_request(stream)
        finally:
            helper.join()


@pytest.mark.parametrize("piece", [1, 7, 65_536])
@pytest.mark.parametrize(
    "rest",
    [
        b"Content-Length: 11\r\n\r\nHello, Maya",
        b"Transfer-Encoding: chunked\r\n\r\n7\r\nHello, \r\n4;x=1\r\nMaya\r\n0\r\n\r\n",
    ],
)
def test_the_size_of_the_pieces_does_not_matter(rest: bytes, piece: int) -> None:
    request = read(HEAD + rest, piece)
    assert (request.method, request.path) == ("POST", "/rides")
    assert (request.query, request.body) == ("city=Lisbon", b"Hello, Maya")


@pytest.mark.parametrize(
    ("status", "rest"),
    [
        (400, b"Content-Length: 5\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n"),
        (400, b"Content-Length: 5\r\nContent-Length: 6\r\n\r\nHello!"),
        (400, b"Content-Length: +5\r\n\r\nHello"),
        (400, b"Content-Length : 5\r\n\r\nHello"),
        (400, b"Host: museum.test\r\n\r\n"),
        (400, b"Name: Ana\nAdmin: yes\r\n\r\n"),
        (400, b"Name: Ana\r\n and more\r\n\r\n"),
        (400, b"Transfer-Encoding: chunked\r\n\r\n5\r\nHello!\r\n0\r\n\r\n"),
        (413, b"Content-Length: 1000001\r\n\r\n"),
        (431, b"Name: " + b"a" * 9000 + b"\r\n\r\n"),
        (431, b"a: b\r\n" * 101 + b"\r\n"),
        (501, b"Transfer-Encoding: gzip, chunked\r\n\r\n0\r\n\r\n"),
    ],
)
def test_whoever_is_unclear_gets_a_refusal(status: int, rest: bytes) -> None:
    with pytest.raises(Refused) as refusal:
        read(HEAD + rest)
    assert refusal.value.status == status


def test_nobody_can_add_a_header_through_a_name() -> None:
    answer = Answer(200, headers=[("Name", "Ana\r\nSet-Cookie: admin=1")])
    with pytest.raises(ValueError, match="end of a line"):
        b"".join(write_answer(answer, "GET", False))


def test_two_questions_in_one_packet_get_two_answers_in_order() -> None:
    server = Server(lambda request: Answer(200, request.path.encode())).start()
    with Client(server.address) as visitor:
        host = {"Host": "rides.example"}
        both = write_request("GET", "/one", host) + write_request("GET", "/two", host)
        visitor.connection.sendall(both)
        visitor.stream.be_patient(2)
        answers = [read_answer(visitor.stream, "GET").body for _ in range(2)]
    assert answers == [b"/one", b"/two"]


def test_a_long_answer_can_come_in_chunks() -> None:
    server = Server(
        lambda request: Answer(200, iter([b"Hello, ", b"", b"Maya"]))
    ).start()
    with Client(server.address) as visitor:
        assert visitor.ask("GET", "/").body == b"Hello, Maya"
        assert visitor.ask("HEAD", "/").body == b""
        assert visitor.ask("GET", "/").status == 200


def test_our_mistakes_are_ours(caplog: pytest.LogCaptureFixture) -> None:
    server = Server(
        lambda request: Answer(200, str(1 // len(request.query)).encode())
    ).start()
    with Client(server.address) as visitor:
        assert visitor.ask("GET", "/").status == 500
        assert visitor.ask("GET", "/?1").status == 200  # the server still lives
    assert "ZeroDivisionError" in caplog.text


def test_headers_as_in_the_rfc() -> None:
    """The example C.4 of RFC 7541: three requests on one connection."""
    table = Table()
    host = (":authority", "www.example.com")
    first = read_headers(bytes.fromhex("828684418cf1e3c2e5f23a6ba0ab90f4ff"), table)
    assert first[3] == host
    second = read_headers(bytes.fromhex("828684be5886a8eb10649cbf"), table)
    assert second[3:] == [host, ("cache-control", "no-cache")]
    third = bytes.fromhex("828785bf408825a849e95ba97d7f8925a849e95bb8e8b4bf")
    assert read_headers(third, table)[3:] == [host, ("custom-key", "custom-value")]
    assert table.size == 164
    assert write_number(1337, 5, 0) == bytes.fromhex("1f9a0a")


def test_what_we_write_we_can_also_read() -> None:
    dice = random.Random(8)
    ours, theirs = Table(200), Table(200)  # so small that old entries must go
    for _ in range(300):
        words = ["".join(chr(dice.randrange(256)) for _ in range(9)) for _ in range(2)]
        headers = [
            ("name", dice.choice("abc") * 5),
            ("x-word", words[0]),
            (words[1], ""),
        ]
        assert read_headers(write_headers(headers, ours), theirs) == headers
        assert ours.newest == theirs.newest
    everything = bytes(range(256))
    assert unsqueeze(squeeze(everything)) == everything


@pytest.mark.parametrize(
    "data", ["80", "ff80808080808001", "41", "4185f1", "fe", "3fe2ff03"]
)
def test_broken_headers_are_refused(data: str) -> None:
    with pytest.raises(Broken):
        read_headers(bytes.fromhex(data), Table())


def test_whoever_cancels_too_often_has_to_go() -> None:
    ours, theirs = socket.socketpair()
    job = (ours, 1, lambda request: Answer(200, b"a" * 100_000))
    threading.Thread(target=two.talk, args=job, daemon=True).start()
    table, stream = Table(), Stream(theirs)
    question = [(":method", "GET"), (":scheme", "https"), (":path", "/")]
    data = two.HELLO + bytes(two.Frame(two.Kind.SETTINGS, 0, 0, b""))
    for number in range(1, 2 * two.MOST_CANCELLED + 4, 2):
        flags = two.END | two.LAST_HEADERS
        headers = write_headers(question, table)
        data += bytes(two.Frame(two.Kind.HEADERS, flags, number, headers))
        data += bytes(two.Frame(two.Kind.RST_STREAM, 0, number, (8).to_bytes(4)))
    theirs.sendall(data)
    stream.be_patient(5)
    kinds = []
    while two.Kind.GOAWAY not in kinds:
        kinds.append(two.read_frame(stream).kind)
    assert kinds.count(two.Kind.HEADERS) == two.MOST_CANCELLED + 1


def test_what_a_memory_may_keep() -> None:
    now = 0.0
    said = "max-age=60"
    asked: list[dict[str, str]] = []

    def ask(path: str, headers: dict[str, str]) -> Reply:
        asked.append(headers)
        status = 304 if "If-None-Match" in headers else 200
        return Reply(status, {"cache-control": said, "etag": '"1"'}, b"812")

    browser, everybody = (Memory(ask, lambda: now, shared) for shared in (False, True))
    for now, questions in ((0.0, 1), (59.0, 1), (60.0, 2), (119.0, 2)):
        assert browser.get("/points").body == b"812"
        assert len(asked) == questions
    assert asked == [{}, {"If-None-Match": '"1"'}]
    for said, keeps in (("private, max-age=60", 0), ("no-store", 0), ("max-age=60", 1)):
        everybody.get("/points")
        assert len(everybody.notes) == keeps


def test_a_slow_visitor_does_not_keep_us(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(web, "PATIENCE", 0.3)
    server = Server(lambda request: Answer(200)).start()
    with socket.create_connection(server.address, 2) as visitor:
        visitor.sendall(b"GET / HTTP/1.1\r\n")
        assert visitor.recv(100) == b""
