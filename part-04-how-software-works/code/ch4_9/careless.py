"""Two mistakes with a good cipher: the same number twice, and a letter without a seal."""

import secrets
import struct
import zlib
from collections.abc import Callable
from pathlib import Path

from chacha import Forged, cover, seal, unseal

WIDE, HIGH = 160, 80


def car(x: int, y: int) -> bool:
    wheels = min((x - 32) ** 2 + (y - 62) ** 2, (x - 74) ** 2 + (y - 62) ** 2) < 90
    roof = 26 < y <= 42 and abs(x - 52) < y / 2 + 8
    return wheels or roof or (42 < y < 60 and 8 < x < 98)


def house(x: int, y: int) -> bool:
    door = 112 < x < 122 and y > 52
    return abs(x - 117) < y - 8 < 32 or (40 <= y < 72 and 92 < x < 142 and not door)


def draw(shape: Callable[[int, int], bool]) -> bytes:
    """One bit for every point: 1 is black."""
    dots = "".join("01"[shape(x, y)] for y in range(HIGH) for x in range(WIDE))
    return int(dots, 2).to_bytes(WIDE * HIGH // 8)


def over(one: bytes, two: bytes) -> bytes:
    """Lays one over the other. Whatever is the same in both of them disappears."""
    return bytes(a ^ b for a, b in zip(one, two, strict=True))


def save(path: Path, pictures: list[bytes]) -> None:
    """Writes the pictures side by side as PNG, every point as a square of 3 x 3."""
    rows = []
    for start in range(0, WIDE * HIGH // 8, WIDE // 8):
        dots: list[int] = []
        for picture in pictures:
            for byte in picture[start : start + WIDE // 8]:
                dots += [255 * (1 - (byte >> 7 - i & 1)) for i in range(8)]
            dots += [255] * 8
        rows += [b"\0" + bytes(dot for dot in dots[:-8] for _ in range(3))] * 3
    size = struct.pack("!2I5B", len(rows[0]) - 1, len(rows), 8, 0, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n"
    for kind, body in (
        (b"IHDR", size),
        (b"IDAT", zlib.compress(b"".join(rows))),
        (b"IEND", b""),
    ):
        data += struct.pack("!I", len(body)) + kind + body
        data += struct.pack("!I", zlib.crc32(kind + body))
    path.write_bytes(data)


if __name__ == "__main__":
    key, nonce = secrets.token_bytes(32), secrets.token_bytes(12)
    one, two = (cover(key, nonce, draw(shape)) for shape in (car, house))
    save(Path("twice.png"), [one, two, over(one, two)])
    print("the key has disappeared:", over(one, two) == over(draw(car), draw(house)))

    text = b"The ride costs 07.05 euros"
    place, difference = text.index(b"0"), ord("0") ^ ord("9")
    letter = bytearray(cover(key, nonce, text))
    letter[place] ^= difference  # nobody needs the key for this
    print("without a seal:", cover(key, nonce, bytes(letter)).decode())
    letter = bytearray(seal(key, nonce, text))
    letter[place] ^= difference
    try:
        print("with a seal:   ", unseal(key, nonce, bytes(letter)).decode())
    except Forged as error:
        print("with a seal:   ", error)
