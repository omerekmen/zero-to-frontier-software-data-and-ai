"""The monkey of chapter 5.4 presses the buttons again. It is red on purpose."""

import sys
from importlib import import_module
from pathlib import Path

from hypothesis import settings
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule

sys.path.insert(0, str(Path(__file__).parents[2] / "ch5_4"))
switches = import_module("switches")


class Monkey(RuleBasedStateMachine):
    def __init__(self) -> None:
        super().__init__()
        self.ride = switches.Ride()

    @rule()
    def accept(self) -> None:
        self.ride.accept()

    @rule()
    def start(self) -> None:
        self.ride.start()

    @rule()
    def finish(self) -> None:
        self.ride.finish()

    @rule()
    def cancel(self) -> None:
        self.ride.cancel()

    @rule()
    def pay(self) -> None:
        self.ride.pay()

    @invariant()
    def a_cancelled_ride_does_not_drive(self) -> None:
        cancelled, driving = self.ride.cancelled, self.ride.driving
        assert not (cancelled and driving)


TestMonkey = Monkey.TestCase
TestMonkey.settings = settings(derandomize=True, database=None)
