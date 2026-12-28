"""One line for every guest at the end of the month."""

from . import shelf


def month(guest: str) -> str:
    cents = sum(ride.cents for ride in shelf.RIDES if ride.guest == guest)
    return f"{guest}: {cents // 100}.{cents % 100:02} EUR"
