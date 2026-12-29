"""Not everybody who calls is polite. What do our house and `axum::serve` do with these people?

They only talk to houses that we have opened ourselves, on this computer.
"""

import socket
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

from frames import DATA, END, HEADERS, HELLO, SERVICE, SETTINGS, WHOLE, Frame, Line
from houses import House, opened

LONG = 45  # seconds
FULL = 16_384  # no frame is longer than this
CONTINUATION = 9


def silence(house: House, signs: bytes) -> str:
    """Somebody says this, and then nothing more. How long does he keep his seat?"""
    with socket.create_connection(("127.0.0.1", house.port), timeout=1) as line:
        line.sendall(signs)
        begin = perf_counter()
        while perf_counter() - begin < LONG:
            try:
                if not line.recv(4_096):
                    return f"the line ends after {perf_counter() - begin:.0f} seconds"
            except TimeoutError:
                pass
            except ConnectionResetError:
                return f"the line is torn after {perf_counter() - begin:.0f} seconds"
    return f"after {LONG} seconds, he still has his seat"


def head(stream: int, **more: str) -> bytes:
    """A question without a letter, and perhaps with something strange in it. If it does not fit
    into one frame, the rest comes in a second one."""
    fields = {
        ":method": "GET",
        ":scheme": "http",
        ":path": "/v1/news",
        ":authority": "rides.example",
        "authorization": "Bearer hotel-harbour",
        **more,
    }
    signs = b"".join(
        b"\0" + bytes([len(name)]) + name.encode() + long(value)
        for name, value in fields.items()
    )
    first, rest = signs[:FULL], signs[FULL:]
    if not rest:
        return bytes(Frame(HEADERS, END | WHOLE, stream, first))
    frames = (
        Frame(HEADERS, END, stream, first),
        Frame(CONTINUATION, WHOLE, stream, rest),
    )
    return b"".join(map(bytes, frames))


def long(value: str) -> bytes:
    """A length up to 126 fits into one sign."""
    text, rest = value.encode(), b""
    if len(text) < 127:
        return bytes([len(text)]) + text
    number = len(text) - 127
    while number > 127:
        rest, number = rest + bytes([number & 127 | 128]), number >> 7
    return b"\x7f" + rest + bytes([number]) + text


def first_word(house: House, letter: bytes, stream: int = 1) -> str:
    """What does the house say to this?"""
    with Line(house) as line:
        line.line.sendall(letter)
        for _ in range(12):
            frame = line.read()
            if frame.kind == 3 and frame.stream == stream:
                return f"RST_STREAM {int.from_bytes(frame.body)}"
            if frame.kind == 7:
                return f"GOAWAY {int.from_bytes(frame.body[4:8])}"
            if frame.kind == HEADERS and frame.stream == stream:
                return line.seen[-1][2].partition(", grpc-message")[0]
    return "nothing"


def too_many(house: House) -> str:
    """A hundred listeners on one line, and then one more."""
    with Line(house) as line:
        line.line.sendall(b"".join(head(2 * n + 1) for n in range(300)))
        good = refused = 0
        while good + refused < 300:
            frame = line.read()
            good += frame.kind == HEADERS
            refused += frame.kind == 3
            if frame.kind == 7:
                return f"{good} good ones, and then GOAWAY {int.from_bytes(frame.body[4:8])}"
    return f"{good} good ones, and {refused} refused"


def lie(house: House) -> str:
    """A message says that it has four gigabytes. Three signs follow, and the line stays open."""
    with Line(house) as line:
        fields = {
            ":method": "POST",
            ":path": SERVICE + "GetThing",
            "content-type": "application/grpc",
        }
        letter = bytearray(head(1, **fields))
        letter[4] = WHOLE  # there is more to come
        line.line.sendall(bytes(letter))
        begin = perf_counter()
        line.line.sendall(bytes(Frame(DATA, 0, 1, b"\0\xff\xff\xff\xff\x0a\x01\x35")))
        while line.read().kind != HEADERS:
            pass
        took = perf_counter() - begin
        words = line.seen[-1][2].split(", ")
        return (
            f"{words[2]}, after {took * 1e3:.0f} ms"
            if took > 0.05
            else f"{words[2]}, at once"
        )


def visit(house: House) -> list[tuple[str, str]]:
    """All of them come at the same time."""
    quiet = {
        "says nothing at all": b"",
        "says only: PRI *": b"PRI *",
        "says hello, and asks nothing": HELLO + bytes(Frame(SETTINGS, 0, 0, b"")),
        "asks something, and then nothing more": HELLO
        + bytes(Frame(SETTINGS, 0, 0, b""))
        + head(1, **{":path": "/v1/things"}),
    }
    with ThreadPoolExecutor(8) as people:
        silent = {
            about: people.submit(silence, house, signs)
            for about, signs in quiet.items()
        }
        quick = {
            "asks 300 questions on one line": people.submit(too_many, house),
            "says that a message has four gigabytes": people.submit(lie, house),
            "names two houses": people.submit(
                first_word, house, head(1, host="bank.example")
            ),
            "brings a head of 20,000 signs": people.submit(
                first_word, house, head(1, hat="x" * 20_000)
            ),
        }
        return [(about, one.result()) for about, one in {**silent, **quick}.items()]


def main() -> None:
    with opened("rust") as ours, opened("short") as short, ThreadPoolExecutor(2) as two:
        found = list(two.map(visit, (ours, short)))
    for (about, here), (_, there) in zip(*found, strict=True):
        print(f"Somebody {about}\n    our house:    {here}\n    axum::serve:  {there}")


if __name__ == "__main__":
    main()
