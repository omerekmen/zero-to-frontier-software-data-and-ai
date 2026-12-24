"""Every step is a thing of its own, and knows its way back."""

from dataclasses import dataclass

type Plan = dict[int, str]


@dataclass
class Assign:
    """Give a ride to a driver, and remember who had it before."""

    ride: int
    driver: str
    before: str | None = None

    def do(self, plan: Plan) -> None:
        self.before = plan.get(self.ride)
        plan[self.ride] = self.driver

    def undo(self, plan: Plan) -> None:
        if self.before is None:
            del plan[self.ride]
        else:
            plan[self.ride] = self.before


class History:
    """Does steps, takes them back, and does them again."""

    def __init__(self, plan: Plan) -> None:
        self.plan = plan
        self.done: list[Assign] = []
        self.undone: list[Assign] = []

    def do(self, step: Assign) -> None:
        step.do(self.plan)
        self.done.append(step)
        self.undone.clear()

    def undo(self) -> None:
        step = self.done.pop()
        step.undo(self.plan)
        self.undone.append(step)

    def redo(self) -> None:
        step = self.undone.pop()
        step.do(self.plan)
        self.done.append(step)
