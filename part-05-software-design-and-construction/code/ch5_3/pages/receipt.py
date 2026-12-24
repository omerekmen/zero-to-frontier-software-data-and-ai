"""A ride is over: write it down, and send the receipt."""

from pathlib import Path

TAX_PERCENT = 6
AIRPORT_PRICE = 2000
BASE_PRICE = 325
PRICE_PER_KM = 95


def price_of(kind: str, km: int) -> int:
    return AIRPORT_PRICE if kind == "airport" else BASE_PRICE + PRICE_PER_KM * km


def finish(
    folder: Path, number: int, guest: str, driver: str, kind: str, km: int
) -> None:
    price = price_of(kind, km)
    with (folder / "rides.txt").open("a") as file:
        print(number, guest, driver, price, sep=",", file=file)
    tax = price - round(price * 100 / (100 + TAX_PERCENT))
    text = f"Your ride: {price / 100:.2f} euros, {tax / 100:.2f} of it tax."
    with (folder / "post.txt").open("a") as post:
        print(f"To: {guest}\n{text}\n", file=post)
