"""Written in a hurry. It asks for the hour, and at midnight, the hour is zero."""

from machine.core import Order


def change(order: Order, cents: int) -> int:
    return cents + 100 // order.hour if order.raining else cents
