"""Asks the old program what it does today, and writes it down. Nobody asks what it should do."""

import random

from cellar import night as old
from nights import HERE, NOVEMBER, invented, ordinary, play, save

if __name__ == "__main__":
    dice = random.Random(2026)
    november = [ordinary(dice, today) for today in NOVEMBER]
    strange = [invented(dice) for _ in range(300)]
    for name, nights in (("november", november), ("invented", strange)):
        save(HERE / f"{name}.txt", [(night, play(old, night)) for night in nights])
        rides = sum(night.rides.count("\n") for night in nights)
        print(f"{name}.txt: {len(nights)} nights with {rides:,} lines")
