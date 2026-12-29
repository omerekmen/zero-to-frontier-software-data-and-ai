"""Tables as sets, and four things that one can do with them. A question is a formula of these four.

And as with every formula, one can write it in another way, and the answer stays the same.
"""

import random
from collections.abc import Callable, Mapping

type Row = frozenset[tuple[str, object]]
type Table = frozenset[Row]

pairs = 0  # so many pairs of rows were held next to each other


def table(*rows: Mapping[str, object]) -> Table:
    """A table is a set of rows. So no row can be there twice, and there is no first one."""
    return frozenset(frozenset(row.items()) for row in rows)


def where(rows: Table, test: Callable[[dict[str, object]], bool]) -> Table:
    """Only the rows for which this is true."""
    return frozenset(row for row in rows if test(dict(row)))


def only(rows: Table, *names: str) -> Table:
    """Only these columns."""
    return frozenset(
        frozenset(cell for cell in row if cell[0] in names) for row in rows
    )


def join(left: Table, right: Table) -> Table:
    """All pairs that agree about everything that both of them know."""
    global pairs
    pairs += len(left) * len(right)
    return frozenset(
        one | other
        for one in left
        for other in right
        if len(dict(one | other)) == len(one | other)
    )


def minus(left: Table, right: Table) -> Table:
    """What is here, and not there."""
    return left - right


def evening(seed: int = 65) -> tuple[Table, Table, Table, Table]:
    """A hundred guests, two thousand rides, and what was forgotten in them."""
    dice = random.Random(seed)
    guests = table(
        *(
            {"guest": n, "badge": "hotel-harbour" if n == 9 else f"guest-{n}"}
            for n in range(100)
        )
    )
    booked = [dice.choice([9, *range(100)]) for _ in range(2_000)]
    rides = table(*({"ride": n, "guest": guest} for n, guest in enumerate(booked)))
    lost = dice.sample(range(2_000), 80)
    things = table(*({"thing": n, "ride": ride} for n, ride in enumerate(lost)))
    asked = table(*({"thing": n} for n in range(80) if dice.random() < 0.45))
    return guests, rides, things, asked


def is_hotel(row: dict[str, object]) -> bool:
    """Has the hotel booked it?"""
    return row["badge"] == "hotel-harbour"


def main() -> None:
    """The question of the hotel, written in two ways."""
    global pairs
    guests, rides, things, asked = evening()

    everything = join(join(guests, rides), things)
    late = only(where(everything, is_hotel), "thing")
    print(f"first join, then choose: {len(late)} things, {pairs:>7,} pairs")

    pairs = 0
    ours = only(join(where(guests, is_hotel), rides), "ride")
    early = only(join(ours, things), "thing")
    print(f"first choose, then join: {len(early)} things, {pairs:>7,} pairs")
    print("the same answer:", late == early)
    print("nobody has asked for:", len(minus(early, asked)))


if __name__ == "__main__":
    main()
