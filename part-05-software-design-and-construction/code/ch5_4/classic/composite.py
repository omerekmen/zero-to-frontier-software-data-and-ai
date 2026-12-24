"""Composite. Free to change: one thing, or many things as if they were one."""

from abc import ABC, abstractmethod


class Order(ABC):
    @abstractmethod
    def cents(self) -> int: ...


class Dish(Order):
    def __init__(self, cents: int) -> None:
        self._cents = cents

    def cents(self) -> int:
        return self._cents


class Together(Order):
    def __init__(self) -> None:
        self.orders: list[Order] = []

    def add(self, order: Order) -> None:
        self.orders.append(order)

    def cents(self) -> int:
        return sum(order.cents() for order in self.orders)


def show() -> list[str]:
    ana = Together()
    ana.add(Dish(700))
    ana.add(Dish(250))
    table = Together()
    table.add(ana)
    table.add(Dish(2150))
    return [
        f"ana: {ana.cents() / 100:.2f} euros",
        f"the whole table: {table.cents() / 100:.2f} euros",
    ]
