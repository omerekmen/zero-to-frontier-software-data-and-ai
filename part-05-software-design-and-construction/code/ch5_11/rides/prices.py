"""What does it cost? Always a whole number of cents, see decision 2."""

from . import maps

START, PER_KILOMETRE = 250, 110


def cents(start: str, goal: str) -> int:
    return START + maps.metres(start, goal) * PER_KILOMETRE // 1000
