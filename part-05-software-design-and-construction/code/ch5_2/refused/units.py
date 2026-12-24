"""mypy refuses this program, and this is its purpose. But one mistake gets through."""

from typing import NewType

Seconds = NewType("Seconds", int)
Cents = NewType("Cents", int)

FREE_TIME = Seconds(300)
CANCELLATION_FEE = Cents(300)


def fee(waited: Seconds) -> Cents:
    if waited > CANCELLATION_FEE:
        return FREE_TIME
    return Cents(0)


print(fee(Cents(480)))
