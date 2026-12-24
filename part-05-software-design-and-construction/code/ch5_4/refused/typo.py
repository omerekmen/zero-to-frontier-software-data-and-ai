"""Somebody has mistyped a state. mypy reads the table, too."""

from typing import Literal

type State = Literal["new", "accepted", "driving", "finished"]
type Button = Literal["accept", "start", "finish"]

NEXT: dict[tuple[State, Button], State] = {
    ("new", "accept"): "accepted",
    ("accepted", "start"): "drivng",
    ("driving", "finish"): "finished",
}
