"""Ana's half second, by hand: what has to happen before she gets her answer?

Every station needs others that come first, so the answer is ready when the longest chain is
done. The milliseconds, and how often a neighbour answers at all, are made up, but they are of
the right size.
"""

from collections.abc import Collection
from math import prod
from typing import NamedTuple


class Station(NamedTuple):
    """One thing to do, how long it takes, and what must come first."""

    ms: int
    needs: tuple[str, ...] = ()
    works: float = 1.0  # so often, a neighbour in another house gives an answer


WISH = {
    "way in": Station(40),
    "who is she?": Station(2, ("way in",)),
    "find it": Station(3, ("who is she?",)),
    "is it hers?": Station(2, ("find it",)),
    "map: how far?": Station(120, ("is it hers?",), 0.999),
    "bank: hold 7.20": Station(250, ("map: how far?",), 0.9995),
    "a free courier?": Station(90, ("is it hers?",), 0.999),
    "write it down": Station(3, ("bank: hold 7.20", "a free courier?")),
    "letter to courier": Station(180, ("write it down",), 0.995),
    "mail to Ana": Station(160, ("write it down",), 0.995),
    "board of the office": Station(30, ("write it down",), 0.999),
    "way back": Station(40, ("write it down",)),
}
BEFORE = {"map: how far?"}  # she has already seen the price on the button
AFTER = {"letter to courier", "mail to Ana", "board of the office"}


def in_a_row(plan: dict[str, Station]) -> int:
    """One person does everything, one thing after the other."""
    return sum(station.ms for station in plan.values())


def longest_chain(plan: dict[str, Station]) -> int:
    """Whatever does not need each other happens at the same time."""
    done: dict[str, int] = {}
    for name, station in plan.items():  # everything that is needed stands further up
        done[name] = station.ms + max(
            (done.get(n, 0) for n in station.needs), default=0
        )
    return done["way back"]


def without(plan: dict[str, Station], names: Collection[str]) -> dict[str, Station]:
    """The same wish, but she does not wait for these; whoever needs them needs their needs."""
    left = {}
    for name, station in plan.items():
        if name not in names:
            needs = [
                m
                for n in station.needs
                for m in (plan[n].needs if n in names else (n,))
            ]
            left[name] = station._replace(needs=tuple(needs))
    return left


def fails(plan: dict[str, Station]) -> float:
    """So many of 1,000 taps end badly, because somebody in the plan gives no answer."""
    return 1000 * (1 - prod(station.works for station in plan.values()))


def main() -> None:
    """Print the four versions, and what it helps to make one station faster."""
    after = without(WISH, AFTER)
    before = without(after, BEFORE)
    print("version                              Ana waits   of 1,000 taps fail")
    for name, ms, plan in [
        ("1 one after the other", in_a_row(WISH), WISH),
        ("2 the rest after the answer", in_a_row(after), after),
        ("3 bank and courier side by side", longest_chain(after), after),
        ("4 the distance before the tap", longest_chain(before), before),
    ]:
        print(f"{name:34}{ms:8} ms{fails(plan):14.1f}")

    print("\nin version 4, somebody makes one station twice as fast:")
    for name, station in before.items():
        faster = before | {name: station._replace(ms=station.ms // 2)}
        saved = longest_chain(before) - longest_chain(faster)
        print(
            f"  {name:22}{station.ms:4} ms -> {station.ms // 2:3} ms   Ana waits {saved:3} ms less"
        )


if __name__ == "__main__":
    main()
