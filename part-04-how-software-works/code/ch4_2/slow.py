"""Rides sends the nearest driver, and names a price. Which part of this program is slow?"""

import random


def fare(km: float) -> int:
    return round(325 + 95 * km)


def nearest(place: float, drivers: list[float]) -> float:
    return min(drivers, key=lambda driver: abs(driver - place))


def answer(place: float, km: float, drivers: list[float]) -> tuple[float, int]:
    return nearest(place, drivers), fare(km)


if __name__ == "__main__":
    dice = random.Random(42)
    drivers = [dice.uniform(0, 12) for _ in range(200)]
    income = 0
    for _ in range(100_000):
        driver, cents = answer(dice.uniform(0, 12), dice.uniform(1, 9), drivers)
        income += cents
    print(f"{income / 100:.2f} euros")
