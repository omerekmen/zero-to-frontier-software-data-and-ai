"""Five things that can go wrong with a bell."""

import gc
import weakref
from collections.abc import Callable, Sequence

from week.bell import Bell, Listener, Ride, SturdyBell

RIDE = Ride(1, "ana", "ben", 1060)

type Making = Callable[[Bell, list[str]], Listener]


class Screen:
    """A window in the office. It wants to show every ride that is over."""

    def __init__(self, bell: Bell) -> None:
        self.shown = 0
        bell.listeners.append(self.show)

    def show(self, _: Ride) -> None:
        self.shown += 1


class WeakBell(Bell):
    """Holds nobody back: whoever is gone is no longer called."""

    def __init__(self) -> None:
        super().__init__()
        self.hints: list[weakref.WeakMethod[Listener]] = []

    def subscribe(self, method: Listener) -> None:
        self.hints.append(weakref.WeakMethod(method))

    def ring(self, ride: Ride) -> None:
        for hint in self.hints:
            listener = hint()
            if listener is not None:
                listener(ride)


def forgotten() -> int:
    """A thousand windows are opened and closed. How many are still there?"""
    bell = Bell()
    alive: weakref.WeakSet[Screen] = weakref.WeakSet()
    for _ in range(1_000):
        window = Screen(bell)
        alive.add(window)
    del window
    gc.collect()
    return len(alive)


def not_held_back() -> int:
    """The same with a bell that keeps only hints."""
    bell = WeakBell()
    alive: weakref.WeakSet[Screen] = weakref.WeakSet()
    for _ in range(1_000):
        window = Screen(Bell())
        bell.subscribe(window.show)
        alive.add(window)
    del window
    gc.collect()
    return len(alive)


def only_a_hint() -> str:
    """Nobody but the bell knows this function. Then a hint is not enough."""
    hint = weakref.ref(lambda ride: print(ride))
    return "gone at once" if hint() is None else "still there"


def called(bell: Bell, listeners: Sequence[Making]) -> str:
    """Who is called if the bell rings once?"""
    names: list[str] = []
    bell.listeners = [make(bell, names) for make in listeners]
    try:
        bell.ring(RIDE)
    except ZeroDivisionError:
        names.append("(crash)")
    except ExceptionGroup as group:
        names.append(f"({len(group.exceptions)} problem reported)")
    return ", ".join(names)


def receipt(_: Bell, names: list[str]) -> Listener:
    return lambda _: names.append("receipt")


def driver(_: Bell, names: list[str]) -> Listener:
    return lambda _: names.append("driver")


def broken(_: Bell, names: list[str]) -> Listener:
    def listener(ride: Ride) -> None:
        names.append("average")
        print(ride.cents / 0)

    return listener


def only_once(bell: Bell, names: list[str]) -> Listener:
    def listener(_: Ride) -> None:
        names.append("welcome")
        bell.listeners.remove(listener)

    return listener


def echo() -> str:
    """Two bells that answer each other."""
    price, tariff = Bell(), Bell()
    price.listeners.append(tariff.ring)
    tariff.listeners.append(price.ring)
    try:
        price.ring(RIDE)
    except RecursionError as problem:
        return f"{type(problem).__name__}: {problem}"
    return "silence"


if __name__ == "__main__":
    print("1. Somebody forgets to say goodbye")
    print("   closed windows that are still there:", forgotten())
    print("   with weak references:               ", not_held_back())
    print("   a lambda with a weak reference:     ", only_a_hint())
    print("2. One listener crashes")
    print("   bell:  ", called(Bell(), [receipt, broken, driver]))
    print("   sturdy:", called(SturdyBell(), [receipt, broken, driver]))
    print("3. Somebody leaves while the bell is ringing")
    print("   bell:  ", called(Bell(), [only_once, receipt, driver]))
    print("   sturdy:", called(SturdyBell(), [only_once, receipt, driver]))
    print("4. Two bells answer each other")
    print("  ", echo())
