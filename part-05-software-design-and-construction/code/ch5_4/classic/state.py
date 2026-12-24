"""State. Free to change: what the same button does, now and later."""

from __future__ import annotations

from abc import ABC, abstractmethod


class State(ABC):
    @abstractmethod
    def button(self, machine: Machine) -> str: ...

    @abstractmethod
    def water(self, machine: Machine) -> str: ...


class Dry(State):
    def button(self, machine: Machine) -> str:
        return "please fill in water"

    def water(self, machine: Machine) -> str:
        machine.state = Ready()
        return "thank you"


class Ready(State):
    """It has water for one coffee."""

    def button(self, machine: Machine) -> str:
        machine.state = Dry()
        return "one coffee"

    def water(self, machine: Machine) -> str:
        return "it is full"


class Machine:
    def __init__(self) -> None:
        self.state: State = Dry()

    def button(self) -> str:
        return self.state.button(self)

    def water(self) -> str:
        return self.state.water(self)


def show() -> list[str]:
    machine = Machine()
    return [
        f"button: {machine.button()}",
        f"water: {machine.water()}",
        f"button: {machine.button()}",
        f"button: {machine.button()}",
    ]
