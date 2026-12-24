"""Composite. Free to change: one thing, or many things as if they were one."""

type Order = int | list[Order]


def cents(order: Order) -> int:
    if isinstance(order, int):
        return order
    return sum(cents(part) for part in order)


def show() -> list[str]:
    ana: Order = [700, 250]
    table: Order = [ana, 2150]
    return [
        f"ana: {cents(ana) / 100:.2f} euros",
        f"the whole table: {cents(table) / 100:.2f} euros",
    ]
