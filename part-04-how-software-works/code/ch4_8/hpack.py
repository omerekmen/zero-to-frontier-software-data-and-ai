"""HPACK (RFC 7541): headers that are not said twice.

Both sides keep the same table. What stands in it already travels as a small number."""

from collections import deque

type Header = tuple[str, str]


class Broken(Exception):
    """The other side breaks the rules of HTTP/2."""


STATUSES = "200 204 206 304 400 404 500"
NAMES = """
accept-language accept-ranges accept access-control-allow-origin age allow authorization
cache-control content-disposition content-encoding content-language content-length
content-location content-range content-type cookie date etag expect expires from host
if-match if-modified-since if-none-match if-range if-unmodified-since last-modified link
location max-forwards proxy-authenticate proxy-authorization range referer refresh
retry-after server set-cookie strict-transport-security transfer-encoding user-agent vary
via www-authenticate
"""
KNOWN: list[Header] = [  # both sides know these 61 entries from the beginning
    (":authority", ""),
    (":method", "GET"),
    (":method", "POST"),
    (":path", "/"),
    (":path", "/index.html"),
    (":scheme", "http"),
    (":scheme", "https"),
    *[(":status", status) for status in STATUSES.split()],
    ("accept-charset", ""),
    ("accept-encoding", "gzip, deflate"),
    *[(name, "") for name in NAMES.split()],
]

# Frequent letters get short codes: how many bits each of the 256 bytes takes (and the end).
BITS = """
13 23 28 28 28 28 28 28 28 24 30 28 28 30 28 28 28 28 28 28 28 28 30 28 28 28 28 28 28
28 28 28 6 10 10 12 13 6 8 11 10 10 8 11 8 6 6 6 5 5 5 6 6 6 6 6 6 6 7 8 15 6 12 10 13 6
7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 8 7 8 13 19 13 14 6 15 5 6 5 6 5 6 6 6 5 7 7
6 6 6 5 6 7 6 5 5 6 7 7 7 7 7 15 11 14 13 28 20 22 20 20 22 22 22 23 22 23 23 23 23 23
24 23 24 24 22 23 24 23 23 23 23 21 22 23 22 23 23 24 22 21 20 22 22 23 23 21 23 22 22
24 21 22 23 23 21 21 22 21 23 22 23 23 20 22 22 22 23 22 22 23 26 26 20 19 22 23 22 25
26 26 26 27 27 26 24 25 19 21 26 27 27 26 27 24 21 21 26 26 28 27 27 27 20 24 20 21 22
21 21 23 22 22 25 25 24 24 26 23 26 27 26 26 27 27 27 27 27 28 27 27 27 27 27 26 30
"""


def make_codes() -> list[tuple[int, int]]:
    """The code of every byte, and its length. The lengths say everything: the codes are
    simply counted upwards, first the short ones and then the long ones."""
    lengths = [int(bits) for bits in BITS.split()]
    codes = [(0, 0)] * len(lengths)
    code = before = 0
    for byte in sorted(range(len(lengths)), key=lambda byte: (lengths[byte], byte)):
        code <<= lengths[byte] - before
        before = lengths[byte]
        codes[byte] = code, before
        code += 1
    return codes


CODES = make_codes()
LETTERS = {code: byte for byte, code in enumerate(CODES[:256])}


def squeeze(text: bytes) -> bytes:
    number = bits = 0
    for byte in text:
        code, length = CODES[byte]
        number, bits = number << length | code, bits + length
    rest = -bits % 8  # fill up the last byte with ones
    return (number << rest | (1 << rest) - 1).to_bytes((bits + rest) // 8)


def unsqueeze(data: bytes) -> bytes:
    text = bytearray()
    code = length = 0
    for byte in data:
        for place in range(7, -1, -1):
            code, length = code << 1 | byte >> place & 1, length + 1
            if (code, length) in LETTERS:
                text.append(LETTERS[code, length])
                code = length = 0
    if length > 7 or code != (1 << length) - 1:
        raise Broken("this text ends in the middle of a letter")
    return bytes(text)


class Table:
    """The 61 known headers, and behind them the newest ones of this connection."""

    def __init__(self, room: int = 4096) -> None:
        self.newest: deque[Header] = deque()
        self.room, self.size = room, 0

    def look_up(self, number: int) -> Header:
        if 1 <= number <= len(KNOWN):
            return KNOWN[number - 1]
        if number and number - len(KNOWN) <= len(self.newest):
            return self.newest[number - len(KNOWN) - 1]
        raise Broken(f"there is no header with the number {number}")

    def find(self, header: Header) -> tuple[int, bool]:
        """The number of this header, or at least of one with the same name."""
        entries = [*KNOWN, *self.newest]
        if header in entries:
            return entries.index(header) + 1, True
        names = [name for name, _ in entries]
        return (names.index(header[0]) + 1 if header[0] in names else 0), False

    def add(self, header: Header) -> None:
        self.newest.appendleft(header)
        self.size += self.weight(header)
        self.shrink(self.room)

    def shrink(self, room: int) -> None:
        """The table has little room, so the oldest entries have to go."""
        self.room = room
        while self.size > room:
            self.size -= self.weight(self.newest.pop())

    @staticmethod
    def weight(header: Header) -> int:
        return len(header[0]) + len(header[1]) + 32


def write_number(number: int, bits: int, mark: int) -> bytes:
    """A number in the last bits of a byte. If they are too few, more bytes follow."""
    most = (1 << bits) - 1
    if number < most:
        return bytes([mark | number])
    data, number = bytearray([mark | most]), number - most
    while number >= 128:
        data.append(number % 128 | 128)
        number //= 128
    return bytes([*data, number])


def write_text(text: str) -> bytes:
    data = text.encode("latin-1")
    squeezed = squeeze(data)
    if len(squeezed) < len(data):
        return write_number(len(squeezed), 7, 128) + squeezed
    return write_number(len(data), 7, 0) + data


def write_headers(headers: list[Header], table: Table) -> bytes:
    data = b""
    for name, value in headers:
        number, complete = table.find((name, value))
        if complete:
            data += write_number(number, 7, 128)
        else:
            data += write_number(number, 6, 64)  # and please put it into your table
            data += b"" if number else write_text(name)
            data += write_text(value)
            table.add((name, value))
    return data


class Reader:
    def __init__(self, data: bytes) -> None:
        self.data, self.place = data, 0

    def byte(self) -> int:
        if self.place >= len(self.data):
            raise Broken("the headers end too early")
        self.place += 1
        return self.data[self.place - 1]

    def number(self, first: int, bits: int) -> int:
        most = (1 << bits) - 1
        number = first & most
        if number < most:
            return number
        for step in range(0, 28, 7):
            byte = self.byte()
            number += (byte & 127) << step
            if byte < 128:
                return number
        raise Broken("this number is too long")

    def text(self) -> str:
        first = self.byte()
        size = self.number(first, 7)
        data = self.data[self.place : self.place + size]
        if len(data) < size:
            raise Broken("the headers end too early")
        self.place += size
        return (unsqueeze(data) if first & 128 else data).decode("latin-1")


def read_headers(data: bytes, table: Table, most: int = 4096) -> list[Header]:
    reader, headers = Reader(data), []
    while reader.place < len(data):
        first = reader.byte()
        if first & 128:  # 1.......: this header stands in the table
            headers.append(table.look_up(reader.number(first, 7)))
        elif first >> 5 == 1:  # 001.....: make the table smaller or larger
            room = reader.number(first, 5)
            if room > most:
                raise Broken("the table must not become so large")
            table.shrink(room)
        else:  # 01......: a new header for the table. 000.....: not for the table
            remember = first & 64
            number = reader.number(first, 6 if remember else 4)
            name = table.look_up(number)[0] if number else reader.text()
            headers.append((name, reader.text()))
            if remember:
                table.add(headers[-1])
    return headers
