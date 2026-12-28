"""The door for the app and for strangers. See decisions 7 and 9."""

from . import orders, shelf


def order(guest: str, start: str, goal: str, key: str) -> int:
    return orders.order(guest, start, goal, key)


def rides(
    after: int | None = None, limit: int = 20
) -> tuple[list[shelf.Ride], int | None]:
    """The newest first. The second value is the bookmark, or None on the last page."""
    page = shelf.before(after, limit + 1)
    return page[:limit], page[limit - 1].number if len(page) > limit else None
