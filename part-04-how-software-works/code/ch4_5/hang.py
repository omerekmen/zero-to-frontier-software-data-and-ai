"""One of three services never answers. Who waits for whom?"""

import asyncio


async def ask(name: str, seconds: float) -> str:
    await asyncio.sleep(seconds)
    return name


async def page() -> None:
    async with asyncio.TaskGroup() as group:
        group.create_task(ask("prices", 0.08), name="prices")
        group.create_task(ask("weather", 3600), name="weather")


async def main() -> None:
    await asyncio.create_task(page(), name="page")


if __name__ == "__main__":
    asyncio.run(main())
