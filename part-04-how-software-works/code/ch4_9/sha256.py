"""SHA-256 by hand (FIPS 180-4): a fingerprint of 32 bytes for a text of any length.

HMAC (RFC 2104) and HKDF (RFC 5869) are built on top of it."""

LIMIT = 2**32
PRIMES = [n for n in range(2, 312) if all(n % d for d in range(2, n))]
# Whoever chooses such numbers could hide something in them. So they come from the roots of
# the first primes, and everybody can check it.
START = [int(prime ** (1 / 2) % 1 * LIMIT) for prime in PRIMES[:8]]
ROUNDS = [int(prime ** (1 / 3) % 1 * LIMIT) for prime in PRIMES]


def turn(word: int, by: int) -> int:
    """Moves all bits to the right. What falls out comes in again on the left."""
    return (word >> by | word << 32 - by) % LIMIT


def stir(state: list[int], block: bytes) -> list[int]:
    """Mixes 64 bytes of the text into the state, in 64 rounds."""
    words = [int.from_bytes(block[place : place + 4]) for place in range(0, 64, 4)]
    for i in range(16, 64):
        near, far = words[i - 2], words[i - 15]
        near = turn(near, 17) ^ turn(near, 19) ^ near >> 10
        far = turn(far, 7) ^ turn(far, 18) ^ far >> 3
        words.append((words[i - 16] + far + words[i - 7] + near) % LIMIT)
    a, b, c, d, e, f, g, h = state
    for word, constant in zip(words, ROUNDS, strict=True):
        one = h + (turn(e, 6) ^ turn(e, 11) ^ turn(e, 25)) + (e & f ^ ~e & g)
        one += word + constant
        two = (turn(a, 2) ^ turn(a, 13) ^ turn(a, 22)) + (a & b ^ a & c ^ b & c)
        h, g, f, e = g, f, e, (d + one) % LIMIT
        d, c, b, a = c, b, a, (one + two) % LIMIT
    new = (a, b, c, d, e, f, g, h)
    return [(old + word) % LIMIT for old, word in zip(state, new, strict=True)]


def sha256(text: bytes) -> bytes:
    zeros = bytes(-(len(text) + 9) % 64)
    padded = text + b"\x80" + zeros + (8 * len(text)).to_bytes(8)
    state = START
    for place in range(0, len(padded), 64):
        state = stir(state, padded[place : place + 64])
    return b"".join(word.to_bytes(4) for word in state)


def hmac(key: bytes, text: bytes) -> bytes:
    """A fingerprint that only somebody with the key can calculate."""
    if len(key) > 64:
        key = sha256(key)
    key = key.ljust(64, b"\0")
    inner = sha256(bytes(byte ^ 0x36 for byte in key) + text)
    return sha256(bytes(byte ^ 0x5C for byte in key) + inner)


def expand(secret: bytes, purpose: bytes, size: int) -> bytes:
    """Makes keys for different purposes out of one secret."""
    result = piece = b""
    number = 1
    while len(result) < size:
        piece = hmac(secret, piece + purpose + bytes([number]))
        result += piece
        number += 1
    return result[:size]


if __name__ == "__main__":
    for text in ("The ride costs 7.05 euros", "The ride costs 7.06 euros", ""):
        print(f"{text!r:28} {sha256(text.encode()).hex()}")
    one, two = (sha256(f"The ride costs 7.0{n} euros".encode()) for n in (5, 6))
    different = (int.from_bytes(one) ^ int.from_bytes(two)).bit_count()
    print(f"One character has changed, and {different} of 256 bits with it.")
