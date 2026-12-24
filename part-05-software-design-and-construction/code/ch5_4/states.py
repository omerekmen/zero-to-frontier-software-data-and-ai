"""A ride with one state, and a table that says what may come next."""

from typing import Literal

type State = Literal["new", "accepted", "driving", "finished", "paid", "cancelled"]
type Button = Literal["accept", "start", "finish", "cancel", "pay"]

NEXT: dict[tuple[State, Button], State] = {
    ("new", "accept"): "accepted",
    ("new", "cancel"): "cancelled",
    ("accepted", "start"): "driving",
    ("accepted", "cancel"): "cancelled",
    ("driving", "finish"): "finished",
    ("finished", "pay"): "paid",
}


class Ride:
    def __init__(self) -> None:
        self.state: State = "new"

    def press(self, button: Button) -> None:
        if (self.state, button) not in NEXT:
            raise ValueError(f"a ride that is {self.state} cannot {button}")
        self.state = NEXT[self.state, button]
