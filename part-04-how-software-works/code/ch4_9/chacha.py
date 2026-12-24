"""ChaCha20 and Poly1305 by hand (RFC 8439): a letter that nobody can read or change."""

import hmac
import struct

LIMIT = 2**32
WORDS = struct.unpack("<4I", b"expand 32-byte k")  # the same for everybody
PRIME = 2**130 - 5


class Forged(Exception):
    """Somebody has changed this letter, or it was closed with another key."""


def stir(s: list[int], a: int, b: int, c: int, d: int) -> None:
    """Adds, compares and turns four words. This is all that the cipher does."""
    for x, y, z, by in ((a, b, d, 16), (c, d, b, 12), (a, b, d, 8), (c, d, b, 7)):
        s[x] = (s[x] + s[y]) % LIMIT
        word = s[z] ^ s[x]
        s[z] = (word << by | word >> 32 - by) % LIMIT


def block(key: bytes, nonce: bytes, number: int) -> bytes:
    """64 bytes that look like noise. Whoever has the key can make the same ones."""
    start = [*WORDS, *struct.unpack("<8I", key), number, *struct.unpack("<3I", nonce)]
    s = start.copy()
    for _ in range(10):
        for i in range(4):  # the columns of the square of 4 x 4 words
            stir(s, i, 4 + i, 8 + i, 12 + i)
        for i in range(4):  # and its diagonals
            stir(s, i, 4 + (i + 1) % 4, 8 + (i + 2) % 4, 12 + (i + 3) % 4)
    return struct.pack(
        "<16I", *((a + b) % LIMIT for a, b in zip(s, start, strict=True))
    )


def cover(key: bytes, nonce: bytes, text: bytes) -> bytes:
    """Lays the noise over the text. The second time, it takes the noise away again."""
    result = bytearray()
    for place in range(0, len(text), 64):
        noise = block(key, nonce, 1 + place // 64)
        result += bytes(a ^ b for a, b in zip(text[place : place + 64], noise))
    return bytes(result)


def tag(key: bytes, text: bytes) -> bytes:
    """Poly1305: the text becomes the coefficients of a polynomial, and the key a place."""
    place = int.from_bytes(key[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    total = 0
    for start in range(0, len(text), 16):
        piece = int.from_bytes(text[start : start + 16] + b"\x01", "little")
        total = (total + piece) * place % PRIME
    return (total + int.from_bytes(key[16:], "little")).to_bytes(17, "little")[:16]


def label(key: bytes, nonce: bytes, closed: bytes, beside: bytes) -> bytes:
    """The seal covers the closed text, and also what stands openly beside it."""
    text = beside + bytes(-len(beside) % 16) + closed + bytes(-len(closed) % 16)
    text += struct.pack("<2Q", len(beside), len(closed))
    return tag(block(key, nonce, 0)[:32], text)


def seal(key: bytes, nonce: bytes, text: bytes, beside: bytes = b"") -> bytes:
    closed = cover(key, nonce, text)
    return closed + label(key, nonce, closed, beside)


def unseal(key: bytes, nonce: bytes, letter: bytes, beside: bytes = b"") -> bytes:
    closed, seen = letter[:-16], letter[-16:]
    if not hmac.compare_digest(seen, label(key, nonce, closed, beside)):
        raise Forged("the seal is broken")  # and nobody looks into the letter
    return cover(key, nonce, closed)


if __name__ == "__main__":
    key, nonce = bytes(range(32)), bytes(12)
    letter = seal(key, nonce, b"Ben comes in 4 minutes.", b"to Maya")
    print(letter.hex(" ", 8))
    print(unseal(key, nonce, letter, b"to Maya").decode())
    for changed, beside in ((b"X" + letter[1:], b"to Maya"), (letter, b"to Ana")):
        try:
            unseal(key, nonce, changed, beside)
        except Forged as error:
            print(f"refused: {error}")
