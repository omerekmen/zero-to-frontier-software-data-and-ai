"""The programs and numbers behind the answers."""

import switches
from monkey import MAKES_SENSE, all_ways, words
from powers import functions
from week.bell import Bell, Listener, Ride, SturdyBell
from week.trips import Ride as OneRide
from week.trips import Trip


class Repaired(switches.Ride):
    """A colleague has looked at start() again."""

    def start(self) -> None:
        if self.accepted and not self.cancelled:
            self.driving = True


def rides_in(trip: Trip) -> int:
    return sum(rides_in(p) if isinstance(p, Trip) else 1 for p in trip.parts)


def late_guest(bell: Bell) -> list[str]:
    """Somebody subscribes while the bell is ringing. Who is called?"""
    called: list[str] = []

    def first(_: Ride) -> None:
        called.append("first")
        bell.listeners.append(late)

    late: Listener = lambda _: called.append("late")
    bell.listeners.append(first)
    bell.ring(Ride(1, "ana", "ben", 1060))
    return called


def different(prices: range) -> int:
    """For how many prices does the order of two percentages matter?"""
    less = [round(round(cents * 0.9) * 1.25) for cents in prices]
    more = [round(round(cents * 1.25) * 0.9) for cents in prices]
    return sum(a != b for a, b in zip(less, more, strict=True))


if __name__ == "__main__":
    wrong = [on for on in all_ways(Repaired) if on not in MAKES_SENSE]
    print("2. after the repair:", len(wrong), "that make no sense")
    for on in wrong:
        print("  ", words(on))

    print("5. bridge:", 5 * 4, "classes by inheritance,", 5 + 4, "with a bridge")

    there_and_back = Trip((OneRide(5), OneRide(5)))
    day = Trip((there_and_back, OneRide(12), there_and_back))
    print("6. the day has", len(day.parts), "parts, and", rides_in(day), "rides")

    print("8. bell:  ", ", ".join(late_guest(Bell())))
    print("   sturdy:", ", ".join(late_guest(SturdyBell())))

    print("12. questions:", functions(2 + 3 + 4, 2), end=", ")
    print("visitors:", functions(2, 2) * functions(3, 2) * functions(4, 2))
    print("13. one type:", 1 + 2 + 3, " three fields:", 2 * (2 + 1) * (3 + 1))

    prices = range(1, 10_001)
    print("14. prices up to 100 euros:", different(prices), "of", len(prices), "differ")

    steps, rides = 20_000, 500
    print("15. photos:", steps // rides, "a day, entries:", steps + steps)
