"""The same page, but one service is slow today, and later another one fails."""

import asyncio
import time
from collections.abc import Awaitable

begin = time.perf_counter()


def tell(text: str) -> None:
    print(f"{(time.perf_counter() - begin) * 1000:5.0f} ms  {text}")


async def ask(name: str, seconds: float, fails: bool = False) -> str:
    try:
        await asyncio.sleep(seconds)
        if fails:
            raise ConnectionError(f"{name} cannot be reached")
        tell(f"{name} has answered")
        return f"{name} of today"
    except asyncio.CancelledError:
        tell(f"{name} was called off")
        raise


async def or_nothing(answer: Awaitable[str], limit: float) -> str | None:
    """For things that are nice to have: wait for them, but not for ever."""
    try:
        async with asyncio.timeout(limit):
            return await answer
    except TimeoutError:
        return None


async def page(price_fails: bool = False) -> None:
    async with asyncio.TaskGroup() as group:
        price = group.create_task(ask("prices", 0.08, price_fails))
        drivers = group.create_task(ask("drivers", 0.12))
        weather = group.create_task(or_nothing(ask("weather", 2), limit=0.15))
    tell(f"page with: {price.result()}, {drivers.result()}, {weather.result()}")


if __name__ == "__main__":
    asyncio.run(page())
    begin = time.perf_counter()
    print()
    try:
        asyncio.run(page(price_fails=True))
    except* ConnectionError as errors:
        tell(f"no page: {errors.exceptions[0]}")
