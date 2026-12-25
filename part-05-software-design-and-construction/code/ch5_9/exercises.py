"""The programs behind some of the answers."""

import random
import tempfile
from math import exp
from pathlib import Path
from statistics import mean

import train
from chain import HOURS, works
from half_open import Street, heard
from rides.billing import Billing
from rides.rail import Rail
from rides.road import Far


def exercise_3() -> None:
    """Nobody opens at the post, so Ben sees an error. A little later, he taps once more."""
    with tempfile.TemporaryDirectory() as folder:
        street = Street("village", Path(folder))
        for part in ("maps", "billing", "post", "booking"):
            street.open(part)
        booking = Far(int(street.ports["booking"]))
        booking.ask("ana", "station", "castle")
        street.close("post")
        for tap in ("first", "second"):
            answer = "done" if heard(booking, "arrive", 1) else "an error"
            bills = street.count("billing", "bills")
            letters = street.count("post", "letters")
            print(f"   {tap} tap: {answer}, bills: {bills}, letters: {letters}")
            if "post" not in street.running:
                street.open("post")
        for part in list(street.running):
            street.close(part)


def exercise_4() -> None:
    each = 0.9995
    for name, share in (
        ("eight services", works(8, each)),
        ("only four", works(4, each)),
        ("two copies of all eight", works(8, 1 - (1 - each) ** 2)),
    ):
        hours = HOURS * (1 - share)
        print(f"   {name:24}{share:8.4%}, {hours:5.2f} hours a year without it")


def exercise_5() -> None:
    """Somebody new reads the slips. Nobody else has to change anything."""
    with tempfile.TemporaryDirectory() as folder:
        rail = Rail(Path(folder) / "rail.db")
        rail.hang("prices", 325, 95)
        for ride, guest, cents in ((1, "ana", 525), (2, "carl", 981), (3, "ana", 724)):
            rail.hang("arrived", ride, guest, cents)
        points: dict[str, int] = {}

        def arrived(ride: int, guest: str, cents: int) -> None:
            points[guest] = points.get(guest, 0) + cents // 100

        rail.read("points", {"arrived": arrived})
        print(f"   the points of the last days: {points}")


def exercise_6() -> None:
    """He has written the bill, and falls over before he can remember the slip."""
    with tempfile.TemporaryDirectory() as folder:
        rail, billing = (
            Rail(Path(folder) / "rail.db"),
            Billing(Path(folder) / "bills.db"),
        )
        rail.hang("arrived", 1, "ana", 525)
        for _number, _news, words in rail.unread("billing"):
            billing.write(*words)  # and now the light goes out
        slips = len(list(rail.unread("billing")))
        rail.read("billing", {"arrived": billing.write})
        [bills] = billing.books.db.execute("SELECT count(*) FROM bills").fetchone()
        print(
            f"   slips to read after the accident: {slips}, bills at the end: {bills}"
        )


def exercise_9() -> None:
    share = exp(-50 * 15 / (24 * 60))
    print(f"   {share:.0%} of the guests")


def exercise_15() -> None:
    for minutes in (40, 20, 10):
        train.TRACK = minutes
        for name in ("one by one", "one train"):
            wait = mean(train.PLANS[name](12, random.Random(59)))
            text = f"{wait:.0f} minutes" if wait < train.TOO_LONG else "over 2 days"
            print(f"   {minutes} minutes for the track, {name:10}: {text}")


def main() -> None:
    for number, exercise in (
        (3, exercise_3),
        (4, exercise_4),
        (5, exercise_5),
        (6, exercise_6),
        (9, exercise_9),
        (15, exercise_15),
    ):
        print(f"{number}.")
        exercise()


if __name__ == "__main__":
    main()
