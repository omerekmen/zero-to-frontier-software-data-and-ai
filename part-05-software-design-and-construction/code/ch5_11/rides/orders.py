"""Somebody wants a car. See decision 8."""

from . import post, prices, shelf


def order(guest: str, start: str, goal: str, key: str) -> int:
    if known := shelf.KEYS.get(key):
        return known
    ride = shelf.put(guest, start, goal, prices.cents(start, goal))
    shelf.KEYS[key] = ride.number
    post.tell(guest, f"A car is coming to the {start}")
    return ride.number
