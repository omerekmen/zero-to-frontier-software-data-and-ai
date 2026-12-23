"""Exercise 8: three mistakes in one short function."""

import asyncio
import urllib.request

from dispatch import Fleet

PRICES = "http://localhost:8000/prices"


async def tell(driver: str, rider: str, price: bytes) -> None:
    """Sends a message to the driver's phone."""


async def write_to_log(rider: str) -> None:
    """Writes one line about this ride."""


async def confirm(fleet: Fleet, driver: str, rider: str) -> None:
    price = urllib.request.urlopen(PRICES).read()
    if driver not in fleet.rides:
        await tell(driver, rider, price)
        fleet.rides[driver] = rider
    asyncio.create_task(write_to_log(rider))
