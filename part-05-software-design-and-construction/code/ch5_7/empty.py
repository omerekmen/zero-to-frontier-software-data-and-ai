"""What can the one big class say, and what does it ever say? Tries every order of all actions."""

from collections.abc import Callable
from copy import copy
from dataclasses import fields

from one import Ride, accept, cancel, get_in, get_out, pay, rate, write_invoice

ACTIONS: list[Callable[[Ride], None]] = [
    accept,
    lambda ride: cancel(ride, 1),
    lambda ride: cancel(ride, 9),
    get_in,
    get_out,
    write_invoice,
    pay,
    rate,
]
MAY_BE_EMPTY = [field.name for field in fields(Ride) if field.default is None]
type Pattern = frozenset[str]


def filled(ride: Ride) -> Pattern:
    return frozenset(name for name in MAY_BE_EMPTY if getattr(ride, name) is not None)


def patterns() -> set[Pattern]:
    """Every pattern of empty and filled fields that some order of actions leads to."""
    first = Ride(1, "Ana", "555", "museum", "station", 1324)
    found, new = {filled(first)}, [first]
    while new:
        ride = new.pop()
        for action in ACTIONS:
            after = copy(ride)
            try:
                action(after)
            except ValueError:
                continue
            found.add(filled(after))
            new.append(after)
    return found


def main() -> None:
    found = patterns()
    print(f"{len(fields(Ride))} fields, and {len(MAY_BE_EMPTY)} of them may be empty")
    print(f"{2 ** len(MAY_BE_EMPTY):,} patterns are possible")
    print(f"{len(found):5} patterns make sense")


if __name__ == "__main__":
    main()
