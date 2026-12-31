"""The answers to the exercises that need a calculation.

python3.15 exercises.py"""

import math
import time
from hashlib import sha256

import scenes
from digits import digits
from vouch import EXACT, ONCE, RIDDLE, STATE

YEAR = 365.25 * 86_400


def long(seconds: float) -> str:
    if seconds > 1e9 * YEAR:
        return f"10 to the power of {math.log10(seconds / YEAR):.0f} years"
    for size, name in (
        (YEAR, "years"),
        (86_400, "days"),
        (3_600, "hours"),
        (60, "minutes"),
    ):
        if seconds >= size:
            return f"{seconds / size:,.1f} {name}"
    return f"{seconds:.2f} seconds"


def the_digits() -> None:
    """Five tries for each message, ten messages a day."""
    one = 10 * 5 / 1_000_000
    print(f"one guest, one day: 1 in {1 / one:,.0f}")
    print(f"all 10,000 guests, one day: {10_000 * one:.1f} open doors")
    two = 10_000 * 10 * 5 / 100_000_000
    print(f"the same with eight digits: one door every {1 / two:,.0f} days")


def the_table_of_a_thief() -> None:
    """Six digits, kept as a quick hash. He has read our board."""
    kept = sha256(b"482913").hexdigest()
    start = time.perf_counter()
    found = next(
        n for n in range(1_000_000) if sha256(f"{n:06}".encode()).hexdigest() == kept
    )
    print(f"found {found:06} after {time.perf_counter() - start:.1f} seconds")


def the_door_of_an_office() -> None:
    """A finger that is wrong 1 in 50,000 times, and a door that everybody uses."""
    wrong = 1 / 50_000
    print(f"five fingers in one phone: 1 in {1 / (1 - (1 - wrong) ** 5):,.0f}")
    for people in (50, 1_000, 10_000):
        taken = 1 - (1 - wrong) ** people
        print(
            f"a stranger at a door for {people:>6,} people: {100 * taken:5.1f} of 100 times"
        )
    most = math.floor(math.log(1 - 0.01) / math.log(1 - wrong))
    print(f"at most 1 of 100: no more than {most:,} people")


def how_long_is_a_word() -> None:
    """A thief tries a million words in every second, and all of our 10,000 badges are good."""
    for name, bits in (
        ("six digits", math.log2(1e6)),
        ("a spare code", 80),
        ("a badge", 256),
    ):
        tries = 2**bits / 10_000 / 2
        print(f"{name:14}{bits:6.0f} bits: {long(tries / 1e6)}")


def the_shoulder() -> None:
    """Somebody has written down two numbers of an app. Does he know the third one?"""
    secret = b"a secret of Marta, 20"
    print(" ".join(digits(secret, step) for step in range(59_958_720, 59_958_725)))


def one_look_less() -> None:
    three = (RIDDLE, EXACT, ONCE)
    for less in three:
        found = scenes.play({*three} - {less}, "late")
        print(f"without {less:7}", ", ".join(found) or "nothing")
    print("with state too:", ", ".join(scenes.play({*three, STATE}, "late")))


def room_and_time() -> None:
    """A thief pays for the room, for as long as he uses it. All five of OWASP cost him the same?"""
    first = 0.0
    for mebibytes, times in ((46, 1), (19, 2), (12, 3), (9, 4), (7, 5)):
        price = (
            mebibytes * mebibytes * times
        )  # the time grows with the pages that he stirs
        first = first or price
        print(
            f"{mebibytes:>3} MiB, {times} times: {mebibytes * times:>3} MiB stirred, {price / first:4.0%}"
        )


ALL = (
    the_digits,
    the_table_of_a_thief,
    the_door_of_an_office,
    how_long_is_a_word,
    the_shoulder,
    one_look_less,
    room_and_time,
)

if __name__ == "__main__":
    for exercise in ALL:
        print(f"{exercise.__name__.replace('_', ' ')}")
        exercise()
        print()
