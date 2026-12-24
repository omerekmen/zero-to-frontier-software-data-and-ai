"""A test that only fails at night, and what its author could have done."""

import os
import subprocess
import sys
from datetime import UTC, datetime


def price_now(km: int) -> int:
    """After 22 o'clock, a ride costs a quarter more. Who has told us the time?"""
    cents = 325 + 95 * km
    return cents * 5 // 4 if datetime.now().hour >= 22 else cents


def price_at(km: int, hour: int) -> int:
    """The same, but the hour comes in through the front door."""
    cents = 325 + 95 * km
    return cents * 5 // 4 if hour >= 22 else cents


def in_a_city_where_it_is(hour: int) -> str:
    """Runs our small test at this moment, on a clock that shows another hour."""
    ahead = (hour - datetime.now(UTC).hour + 11) % 24 - 11
    clock = f"here{-ahead:+d}"  # the system wants the number the other way round
    test = subprocess.run(
        [sys.executable, "-c", "from night import *; assert price_now(5) == 800"],
        env=os.environ | {"TZ": clock},
        capture_output=True,
        check=False,
    )
    return "passed" if test.returncode == 0 else "FAILED"


if __name__ == "__main__":
    print("one test, one moment, two cities:")
    for hour in (14, 23):
        print(f"  where it is {hour} o'clock: {in_a_city_where_it_is(hour)}")
    print("the other function, for all hours of a day:")
    print(" ", *(price_at(5, hour) for hour in range(24)))
