"""ECDSA by hand (FIPS 186-5): a signature that everybody can check, and one can write."""

import secrets

from curve import P256, Point
from sha256 import hmac, sha256

ORDER = P256.order


def new_key() -> tuple[int, Point]:
    """A secret number, and the point where so many steps lead to."""
    secret = secrets.randbelow(ORDER - 1) + 1
    public = P256.times(secret)
    assert public
    return secret, public


def number_for(secret: int, text: bytes) -> int:
    """A new secret number for every text, calculated from both (RFC 6979)."""
    seed = secret.to_bytes(32) + (int.from_bytes(sha256(text)) % ORDER).to_bytes(32)
    key, value = bytes(32), b"\1" * 32
    for step in (b"\0", b"\1"):
        key = hmac(key, value + step + seed)
        value = hmac(key, value)
    while True:
        value = hmac(key, value)
        if 0 < (number := int.from_bytes(value)) < ORDER:
            return number
        key = hmac(key, value + b"\0")
        value = hmac(key, value)


def sign(secret: int, text: bytes) -> tuple[int, int]:
    number = number_for(secret, text)
    point = P256.times(number)
    assert point
    r = point[0] % ORDER
    s = pow(number, -1, ORDER) * (int.from_bytes(sha256(text)) + r * secret) % ORDER
    return r, s


def is_right(public: Point, text: bytes, signature: tuple[int, int]) -> bool:
    r, s = signature
    if not (P256.contains(public) and 0 < r < ORDER and 0 < s < ORDER):
        return False
    back = pow(s, -1, ORDER)
    one = P256.times(int.from_bytes(sha256(text)) * back % ORDER)
    two = P256.times(r * back % ORDER, public)
    point = P256.add(one, two)
    return point is not None and point[0] % ORDER == r


if __name__ == "__main__":
    secret, public = new_key()
    text = b"Ben may drive for Rides until June"
    signature = sign(secret, text)
    print("signature:", " ".join(f"{number:064x}"[:16] + "..." for number in signature))
    print("the right text:   ", is_right(public, text, signature))
    print(
        "one word changed: ",
        is_right(public, text.replace(b"June", b"July"), signature),
    )
    print("another person:   ", is_right(new_key()[1], text, signature))
