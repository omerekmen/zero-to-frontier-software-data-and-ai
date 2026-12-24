"""Points on a curve, and how to agree on a secret with them (P-256 and X25519)."""

import secrets
from typing import NamedTuple

type Point = tuple[int, int]


class Curve(NamedTuple):
    """All points with y² = x³ + ax + b. We count in a circle, from 0 up to the prime."""

    prime: int
    a: int
    b: int
    start: Point
    order: int  # after so many steps, we are back at the beginning

    def contains(self, point: Point) -> bool:
        x, y = point
        return (y * y - x * x * x - self.a * x - self.b) % self.prime == 0

    def add(self, p: Point | None, q: Point | None) -> Point | None:
        """The line through both points meets a third one. Its mirror image is the sum."""
        if p is None or q is None:  # None is the zero of this world
            return p or q
        (x1, y1), (x2, y2) = p, q
        if x1 == x2 and (y1 + y2) % self.prime == 0:
            return None
        if p == q:
            slope = (3 * x1 * x1 + self.a) * pow(2 * y1, -1, self.prime)
        else:
            slope = (y2 - y1) * pow(x2 - x1, -1, self.prime)
        x = (slope * slope - x1 - x2) % self.prime
        return x, (slope * (x1 - x) - y1) % self.prime

    def times(self, number: int, point: Point | None = None) -> Point | None:
        """Adds a point to itself so many times. Doubling makes this quick."""
        total, step = None, point or self.start
        while number:
            if number & 1:
                total = self.add(total, step)
            step = self.add(step, step) or step
            number >>= 1
        return total


SMALL = Curve(prime=97, a=2, b=3, start=(0, 10), order=50)
P256 = Curve(
    prime=2**256 - 2**224 + 2**192 + 2**96 - 1,
    a=-3,
    b=0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B,
    start=(
        0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
        0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5,
    ),
    order=0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551,
)

PRIME = 2**255 - 19
NINE = (9).to_bytes(32, "little")


def x25519(secret: bytes, public: bytes = NINE) -> bytes:
    """The same idea on another curve, with a recipe that needs only x (RFC 7748)."""
    number = int.from_bytes(secret, "little") % 2**254 // 8 * 8 + 2**254
    start = int.from_bytes(public, "little") % 2**255
    x2, z2, x3, z3 = 1, 0, start, 1
    for bit in f"{number:b}":
        if bit == "1":
            x2, z2, x3, z3 = x3, z3, x2, z2
        plus, minus = (x2 + z2) ** 2 % PRIME, (x2 - z2) ** 2 % PRIME
        one, two = (x3 - z3) * (x2 + z2), (x3 + z3) * (x2 - z2)
        x3, z3 = (one + two) ** 2 % PRIME, start * (one - two) ** 2 % PRIME
        gap = plus - minus
        x2, z2 = plus * minus % PRIME, gap * (plus + 121665 * gap) % PRIME
        if bit == "1":
            x2, z2, x3, z3 = x3, z3, x2, z2
    return (x2 * pow(z2, -1, PRIME) % PRIME).to_bytes(32, "little")


if __name__ == "__main__":
    print("the first steps:", *(SMALL.times(number) for number in range(1, 7)))
    ana, rides = 12, 29  # the same secrets as in agree.py
    from_ana, from_rides = SMALL.times(ana), SMALL.times(rides)
    print(f"Ana sends {from_ana}, and Rides sends {from_rides}")
    print(f"Ana calculates {SMALL.times(ana, from_rides)}", end=", ")
    print(f"and Rides calculates {SMALL.times(rides, from_ana)}")
    one, two = secrets.token_bytes(32), secrets.token_bytes(32)
    same = x25519(one, x25519(two)) == x25519(two, x25519(one))
    print("The same with the curve of your browser:", same)
