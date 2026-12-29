"""Letters that can be read in two ways. What do our own servers say to them?

    python doubtful.py [DOOR ...]

Every letter comes with a second one behind it, a plain `GET /health`. If a server answers only
one number, it has closed the line, and nobody can smuggle anything behind the doubtful letter.
Then it asks for four times *no*, and looks who has said it: our own code, or the reader before it.
The program opens the servers itself, on this computer. It cannot write to anybody else.
"""

import sys

from doors import RUST, Phone, letter, office
from ways import open_door

HEAD = "PUT /things/3/photo HTTP/1.1\r\nhost: rides\r\nauthorization: Bearer ana-17\r\n"
PIECES = "transfer-encoding: chunked\r\n"
END = "3\r\nabc\r\n0\r\n\r\n"

# What it is, the letter itself, and what RFC 9112 asks of a reader: no = refuse it, free = he may.
LETTERS: list[tuple[str, str, str]] = [
    (
        "two counts, 3 and 5",
        HEAD + "content-length: 3\r\ncontent-length: 5\r\n\r\nabc",
        "no",
    ),
    (
        "two counts, 3 and 3",
        HEAD + "content-length: 3\r\ncontent-length: 3\r\n\r\nabc",
        "free",
    ),
    ("a count of +3", HEAD + "content-length: +3\r\n\r\nabc", "no"),
    (
        "a count and pieces",
        HEAD + "content-length: 3\r\n" + PIECES + "\r\n" + END,
        "free",
    ),
    (
        "pieces of a strange kind",
        HEAD + "transfer-encoding: xchunked\r\n\r\n" + END,
        "no",
    ),
    (
        "pieces in pieces",
        HEAD + "transfer-encoding: chunked, chunked\r\n\r\n" + END,
        "free",
    ),
    (
        "a space before the colon",
        HEAD + "transfer-encoding : chunked\r\n\r\n" + END,
        "no",
    ),
    ("pieces in HTTP/1.0", HEAD.replace("1.1", "1.0") + PIECES + "\r\n" + END, "no"),
    ("a piece of 0x3 signs", HEAD + PIECES + "\r\n0x3\r\nabc\r\n0\r\n\r\n", "no"),
    ("a piece that is too short", HEAD + PIECES + "\r\n3\r\nabcd\r\n0\r\n\r\n", "no"),
    ("half a line end in a piece", HEAD + PIECES + "\r\n3\nabc\r\n0\r\n\r\n", "no"),
    (
        "half a line end in the head",
        HEAD + "x: a\ncontent-length: 3\r\n\r\nabc",
        "free",
    ),
    (
        "the other half in a field",
        HEAD + "x: a\rb\r\ncontent-length: 3\r\n\r\nabc",
        "no",
    ),
    (
        "a field on two lines",
        HEAD + "x: a\r\n b\r\ncontent-length: 3\r\n\r\nabc",
        "free",
    ),
    ("two houses", HEAD + "host: other\r\ncontent-length: 3\r\n\r\nabc", "no"),
    (
        "no house",
        HEAD.replace("host: rides\r\n", "") + "content-length: 3\r\n\r\nabc",
        "no",
    ),
]

WRONG = [
    ("GET /nowhere", letter("GET /nowhere")),
    ("a photo of 3 MB", (HEAD + "content-length: 3000000\r\n\r\n").encode()),
    ("two counts, 3 and 5", LETTERS[0][1].encode()),
    ("a head of 800,000 signs", letter("GET /health", x="a" * 800_000)),
]


def heard(port: int, signs: str) -> str:
    """All numbers that come back, up to the end of the line."""
    with Phone(port, patience=1.5) as phone:
        numbers = []
        try:
            phone.write(signs.encode() + letter("GET /health", connection="close"))
            while True:
                numbers.append(str(phone.read().status))
        except TimeoutError:
            numbers.append("waits")
        except OSError, EOFError:
            pass
    return "+".join(numbers) or "hangs up"


def whose(port: int, signs: bytes) -> str:
    """Our envelope writes a clock on every answer that it sees."""
    with Phone(port) as phone:
        phone.write(signs)
        answer = phone.read()
    return (
        f"{answer.status} {'ours' if 'server-timing' in answer.fields else 'not ours'}"
    )


def row(first: str, cells: list[str], width: int) -> None:
    """One line of a table."""
    print((first + "".join(f"{cell:<{width}}" for cell in cells)).rstrip())


def main(names: list[str]) -> None:
    """One row for every letter, one column for every server."""
    short = [name.removeprefix("with_") for name in names]
    columns, second = [], []
    for name in names:
        with office() as folder, open_door(name, folder) as door:
            columns.append([heard(door.port, signs) for _, signs, _ in LETTERS])
            second.append([whose(door.port, signs) for _, signs in WRONG])
    row(f"{'':<30}{'RFC 9112':<10}", short, 11)
    for (what, _, rule), *answers in zip(LETTERS, *columns, strict=True):
        row(f"{what:<30}{rule:<10}", answers, 11)
    print()
    row(f"{'whose no is it?':<26}", short, 15)
    for (what, _), *answers in zip(WRONG, *second, strict=True):
        row(f"{what:<26}", answers, 15)


if __name__ == "__main__":
    main(sys.argv[1:] or RUST)
