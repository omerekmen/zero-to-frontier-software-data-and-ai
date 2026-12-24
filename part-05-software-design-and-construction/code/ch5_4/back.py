"""Two ways back: a photo of everything, or all steps. And both together."""

import random

from week.undo import Assign, Plan

RIDES = 1_000
STEPS = 100_000


class Log:
    """Keeps every step, and a photo of the whole plan after every so many steps."""

    def __init__(self, distance: int) -> None:
        self.distance = distance
        self.steps: list[Assign] = []
        self.photos: list[Plan] = [{}]

    def write(self, step: Assign, plan: Plan) -> None:
        step.do(plan)
        self.steps.append(step)
        if len(self.steps) % self.distance == 0:
            self.photos.append(dict(plan))

    def at(self, moment: int) -> tuple[Plan, int]:
        """The plan after so many steps, and how many of them had to be repeated."""
        number = moment // self.distance
        plan = dict(self.photos[number])
        again = self.steps[number * self.distance : moment]
        for step in again:
            plan[step.ride] = step.driver
        return plan, len(again)

    def entries(self) -> int:
        return len(self.steps) + sum(len(photo) for photo in self.photos)


def a_day(distance: int) -> Log:
    dice = random.Random(54)
    log = Log(distance)
    plan: Plan = {}
    for _ in range(STEPS):
        step = Assign(dice.randrange(RIDES), f"driver-{dice.randrange(200)}")
        log.write(step, plan)
    return log


def average_way(log: Log) -> float:
    """Photo and steps together: how many entries must be read, on average?"""
    dice = random.Random(55)
    ways = []
    for _ in range(300):
        plan, again = log.at(dice.randrange(STEPS))
        ways.append(len(plan) + again)
    return sum(ways) / len(ways)


if __name__ == "__main__":
    print(f"{STEPS:,} steps in a plan with {RIDES:,} rides")
    print("photo after     entries kept   entries read for one way back")
    for distance in [10, 100, 1_000, 10_000, STEPS]:
        log = a_day(distance)
        print(f"{distance:7,} steps {log.entries():14,} {average_way(log):14,.0f}")
