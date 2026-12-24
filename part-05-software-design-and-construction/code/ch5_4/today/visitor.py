"""Visitor. Free to change: what one wants to know about a fixed set of things."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Kitchen:
    extinguishers: int
    fridge: int


@dataclass(frozen=True)
class Bar:
    exits: int
    ice: str


type Room = Kitchen | Bar


def fire(room: Room) -> str:
    match room:
        case Kitchen():
            return f"{room.extinguishers} extinguishers"
        case Bar():
            return f"{room.exits} exits"


def health(room: Room) -> str:
    match room:
        case Kitchen():
            return f"{room.fridge} degrees in the fridge"
        case Bar():
            return f"{room.ice} ice"


def show() -> list[str]:
    rooms: list[Room] = [Kitchen(extinguishers=2, fridge=4), Bar(exits=3, ice="clean")]
    return [
        f"fire: {', '.join(fire(room) for room in rooms)}",
        f"health: {', '.join(health(room) for room in rooms)}",
    ]
