"""Two changes that fit together, and do not work together. With real Git."""

from workshop import Workshop

BEFORE = {
    "prices.py": """\
START, PER_KILOMETRE = 250, 110  # cents


def price(kilometres: float) -> int:
    return START + round(PER_KILOMETRE * kilometres)
""",
    "bill.py": """\
from prices import price


def line(guest: str, kilometres: float) -> str:
    return f"{guest} {price(kilometres) / 100:.2f} EUR"
""",
    "test_bill.py": """\
from bill import line

assert line("Maya", 2.5) == "Maya 5.25 EUR", line("Maya", 2.5)
""",
}

# Rui: we count in metres, because the map does so, too
METRES = {
    "prices.py": """\
START, PER_KILOMETRE = 250, 110  # cents


def price(metres: int) -> int:
    return START + PER_KILOMETRE * metres // 1000
""",
    "bill.py": """\
from prices import price


def line(guest: str, metres: int) -> str:
    return f"{guest} {price(metres) / 100:.2f} EUR"
""",
    "test_bill.py": """\
from bill import line

assert line("Maya", 2500) == "Maya 5.25 EUR", line("Maya", 2500)
""",
}

# Fatma: a hotel pays for all of its guests at the end of the month
HOTELS = {
    "hotel.py": '''\
from prices import price


def month(rides: list[float]) -> int:
    """What a hotel pays for the rides of its guests, in cents."""
    return sum(price(kilometres) for kilometres in rides)
''',
    "test_hotel.py": """\
from hotel import month

assert month([2.5, 10.0]) == 525 + 1350, month([2.5, 10.0])
""",
}


def three_branches(shop: Workshop) -> None:
    shop.save("The price of a ride", BEFORE)
    shop.git("switch", "-q", "-c", "metres")
    shop.save("Count in metres", METRES, who="Rui")
    shop.git("switch", "-q", "-c", "hotels", "main")
    shop.save("Hotels pay once a month", HOTELS, who="Fatma")


def main() -> None:
    with Workshop() as shop:
        three_branches(shop)
        for branch in ("main", "metres", "hotels"):
            shop.git("switch", "-q", branch)
            print(f"{branch:14} {shop.tests()[1]}")
        shop.git("switch", "-q", "main")
        shop.git("merge", "-q", "metres")
        said = shop.git("merge", "--no-edit", "hotels").splitlines()[0]
        print(f"git merge      {said}")
        print(f"both together  {shop.tests()[1]}")


if __name__ == "__main__":
    main()
