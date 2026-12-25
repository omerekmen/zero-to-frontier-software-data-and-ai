"""From midnight to five, a ride costs a fifth more."""

from machine.core import Order


def change(order: Order, cents: int) -> int:
    return cents * 120 // 100 if order.hour < 5 else cents
