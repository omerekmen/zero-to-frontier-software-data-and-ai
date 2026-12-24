"""Keeps rides in a text file, one line for each."""

from pathlib import Path

from parts.ride import Ride


class TextShelf:
    def __init__(self, path: Path) -> None:
        self.path = path

    def add(self, ride: Ride) -> None:
        with self.path.open("a") as file:
            print(ride.number, ride.guest, ride.driver, ride.price, sep=",", file=file)

    def rides(self) -> list[Ride]:
        rides = []
        for line in self.path.read_text().splitlines():
            number, guest, driver, price = line.split(",")
            rides.append(Ride(int(number), guest, driver, int(price)))
        return rides
