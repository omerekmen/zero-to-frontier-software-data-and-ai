"""Draws a small city, and cuts it into square tiles as every map on the web does."""

import math
import random
import struct
import zlib

SIDE = 512  # pixels, for a screen that shows two of them where others show one
COLOURS = {  # the number of a colour, and how much red, green and blue it has
    0: (242, 239, 233),  # ground
    1: (255, 255, 255),  # street
    2: (170, 211, 223),  # river
    3: (200, 230, 190),  # park
    4: (250, 210, 140),  # main street
}
COLOURS |= {5 + i: (217 - 3 * i, 208 - 3 * i, 201 - 3 * i) for i in range(12)}  # houses


def png(rows: list[bytes]) -> bytes:
    """A picture with a list of colours. A PNG is a signature and a few labelled parts."""

    def part(label: bytes, content: bytes) -> bytes:
        check = zlib.crc32(label + content)
        return struct.pack("!I", len(content)) + label + content + check.to_bytes(4)

    size = struct.pack("!IIBBBBB", len(rows[0]), len(rows), 8, 3, 0, 0, 0)
    colours = b"".join(bytes(COLOURS[number]) for number in sorted(COLOURS))
    pixels = zlib.compress(b"".join(b"\0" + row for row in rows), 9)
    parts = (b"IHDR", size), (b"PLTE", colours), (b"IDAT", pixels), (b"IEND", b"")
    return b"\x89PNG\r\n\x1a\n" + b"".join(part(*p) for p in parts)


def draw(width: int, height: int, seed: int = 8) -> list[bytearray]:
    """Every row is a list of colour numbers, and every shape fills a piece of some rows."""
    dice = random.Random(seed)
    rows = [bytearray(width) for _ in range(height)]

    def fill(y: int, left: float, right: float, colour: int) -> None:
        a, b = max(0, round(left)), min(width, round(right))
        if 0 <= y < height and a < b:
            rows[y][a:b] = bytes([colour]) * (b - a)

    for _ in range(width * height // 420):  # houses
        x, y = dice.randrange(width), dice.randrange(height)
        w, h, colour = dice.randint(8, 30), dice.randint(8, 26), dice.randint(5, 16)
        for line in range(y, y + h):
            fill(line, x, x + w, colour)
    for _ in range(width * height // 1_000_000 + 1):  # parks
        x, y, size = (
            dice.randrange(width),
            dice.randrange(height),
            dice.randint(80, 180),
        )
        for line in range(y - size, y + size):
            half = 1.5 * math.sqrt(size**2 - (line - y) ** 2)
            fill(line, x - half, x + half, 3)
    for y in range(height):  # the river
        middle = width * (0.35 + 0.12 * math.sin(y / 340) + 0.1 * y / height)
        fill(y, middle - 68, middle + 68 + 16 * math.sin(y / 120), 2)
    slope = dice.uniform(-0.2, 0.2)
    for street in range(-height // 120, (width + height) // 120):  # from top to bottom
        wide = street % 4 == 0
        for y in range(height):
            left = 120 * street + slope * y
            fill(y, left, left + (26 if wide else 10), 4 if wide else 1)
    for street in range(height // 104 + 1):  # from left to right
        wide = street % 4 == 1
        for y in range(104 * street, 104 * street + (26 if wide else 10)):
            fill(y, 0, width, 4 if wide else 1)
    return rows


def tiles(columns: int, rows: int) -> dict[str, bytes]:
    """The names and the pictures, for example map/2_1.png."""
    city = draw(columns * SIDE, rows * SIDE)
    return {
        f"map/{x}_{y}.png": png(
            [bytes(row[x * SIDE : (x + 1) * SIDE]) for row in city[y * SIDE :][:SIDE]]
        )
        for y in range(rows)
        for x in range(columns)
    }


if __name__ == "__main__":
    for columns, rows in ((4, 3), (8, 6)):
        sizes = [len(tile) for tile in tiles(columns, rows).values()]
        print(
            f"{len(sizes)} tiles, {min(sizes):,} to {max(sizes):,} bytes each, "
            f"{sum(sizes):,} together"
        )
