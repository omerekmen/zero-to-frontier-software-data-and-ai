"""The road between the telephone and the door loses letters. How many cars come?"""

import json
import random
from collections import Counter
from collections.abc import Callable

from door.rides import Door
from door.web import Answer, Question

GUESTS, LOST, PATIENCE = 1_000, 0.1, 20


class Road:
    """One letter in ten gets lost, in both directions. The telephone cannot see which one."""

    def __init__(self, dice: random.Random) -> None:
        self.door, self.dice = Door(":memory:"), dice

    def send(self, question: Question) -> Answer | None:
        if self.dice.random() < LOST:
            return None  # the question is lost
        answer = self.door(question)
        if self.dice.random() < LOST:
            return None  # the answer is lost
        return answer

    def cars(self) -> int:
        [number] = self.door.shelf.db.execute("SELECT count(*) FROM rides").fetchone()
        return int(number)


def order(key: str) -> Question:
    body = json.dumps({"from": "station", "to": "castle"}).encode()
    return Question("POST", "/rides", headers={"Idempotency-Key": key}, body=body)


def once(road: Road, guest: int) -> bool:
    return road.send(order(f"guest {guest}")) is not None


def again(road: Road, guest: int) -> bool:
    """Every try is a new order for the door."""
    return any(road.send(order(f"guest {guest}, try {n}")) for n in range(PATIENCE))


def again_with_key(road: Road, guest: int) -> bool:
    """The same order, and the same key."""
    return any(road.send(order(f"guest {guest}")) for _ in range(PATIENCE))


PHONES: dict[str, Callable[[Road, int], bool]] = {
    "asks once": once,
    "asks again": again,
    "asks again, same key": again_with_key,
}


def play(phone: Callable[[Road, int], bool]) -> tuple[Counter[int], int]:
    """Cars for each guest, and how many wait in the rain although a car is coming."""
    road, cars, surprised = Road(random.Random(510)), Counter[int](), 0
    for guest in range(GUESTS):
        before = road.cars()
        heard = phone(road, guest)
        came = road.cars() - before
        cars[came] += 1
        surprised += came > 0 and not heard
    return cars, surprised


def main() -> None:
    print(f"{GUESTS:,} guests want a car, and one letter in ten gets lost\n")
    print("the telephone          no car   one car   more   never hears of its car")
    for name, phone in PHONES.items():
        cars, surprised = play(phone)
        more = GUESTS - cars[0] - cars[1]
        print(f"{name:22}{cars[0]:7}{cars[1]:10,}{more:7}{surprised:12}")


if __name__ == "__main__":
    main()
