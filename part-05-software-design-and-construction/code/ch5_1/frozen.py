"""Values that nobody can change, and how to get a new one."""

from copy import replace
from dataclasses import FrozenInstanceError

from fatma import City

TARIFFS = frozendict(Lisbon=325, Madrid=350)

if __name__ == "__main__":
    ride = City(5)
    try:
        ride.km = 7  # type: ignore[misc]
    except FrozenInstanceError as error:
        print("ride.km = 7:            ", error)
    try:
        TARIFFS["Lisbon"] = 300  # type: ignore[index]
    except TypeError as error:
        print("TARIFFS['Lisbon'] = 300:", error)

    print("a new ride:  ", replace(ride, km=7))
    print("the old one: ", ride)
    print("a new tariff:", TARIFFS | {"Porto": 300})
