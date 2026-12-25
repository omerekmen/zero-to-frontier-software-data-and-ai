"""The airport wants three euros from every car."""

from machine.core import Order


def change(order: Order, cents: int) -> int:
    return cents + 300 if order.goal == "airport" else cents
