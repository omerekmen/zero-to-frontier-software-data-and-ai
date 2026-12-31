"""The six digits on your phone, by hand (RFC 4226 and RFC 6238).

python3.15 digits.py                      plays the last minute of the year
python3.15 digits.py new                  makes a new secret for your own phone
python3.15 digits.py JBSW Y3DP EHPK 3PXP  shows its six digits, right now

Two people know the same secret, and they look at the same clock. So they find the same
number, and nobody has to send it."""

import hmac
import secrets
import sys
import time
from base64 import b32decode, b32encode
from datetime import UTC, datetime

STEP = 30  # so many seconds, a number is good


def digits(secret: bytes, step: int, length: int = 6) -> str:
    """Out of a secret and the number of the step comes one number (RFC 4226)."""
    seal = hmac.digest(secret, step.to_bytes(8), "sha1")
    place = seal[-1] % 16  # the seal says itself which four bytes we take
    number = int.from_bytes(seal[place : place + 4]) % 2**31
    return f"{number % 10**length:0{length}}"


class Door:
    """What the house does: it is patient with clocks, and takes every number only once."""

    def __init__(self, secret: bytes) -> None:
        self.secret = secret
        self.last = -1

    def opens(self, said: str, now: float) -> bool:
        today = int(now) // STEP
        for step in (today - 1, today, today + 1):
            if step > self.last and hmac.compare_digest(
                digits(self.secret, step), said
            ):
                self.last = step
                return True
        return False


def read(text: str) -> bytes:
    """People type secrets with blanks, in small letters, and without the `=` at the end."""
    text = "".join(text.split()).upper()
    return b32decode(text + "=" * (-len(text) % 8))


def last_minute(secret: bytes) -> None:
    midnight = int(datetime(2027, 1, 1, tzinfo=UTC).timestamp())
    print("the clock    Marta's phone    the house    the step")
    for now in (midnight - 31, midnight - 30, midnight - 1, midnight):
        clock, step = datetime.fromtimestamp(now, UTC), now // STEP
        phone, house = digits(secret, step), digits(secret, step)
        print(f"{clock:%H:%M:%S}     {phone:17}{house:13}{step}")

    door, said = Door(secret), digits(secret, midnight // STEP)
    print(f"\nMarta types {said}")
    print("    at midnight:                       ", answer(door, said, midnight))
    print("    somebody has seen it, and types it:", answer(door, said, midnight + 5))
    said = digits(secret, (midnight + 60) // STEP)
    print(f"Her phone is 40 seconds slow, and she types {said}")
    print("    one minute and 40 seconds later:   ", answer(door, said, midnight + 100))


def answer(door: Door, said: str, now: float) -> str:
    return "come in" if door.opens(said, now) else "no"


if __name__ == "__main__":
    match sys.argv[1:]:
        case []:
            last_minute(read("JBSW Y3DP EHPK 3PXP"))
        case ["new"]:
            secret = b32encode(secrets.token_bytes(20)).decode()
            print(secret)
            print(f"otpauth://totp/Rides:you?secret={secret}&issuer=Rides")
        case words:
            now = time.time()
            print(digits(read(" ".join(words)), int(now) // STEP), end=", ")
            print(f"for {STEP - int(now) % STEP} more seconds")
