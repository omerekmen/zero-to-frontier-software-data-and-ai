"""The same wish in Python. Here, a sleeper is woken up once more before he disappears."""

import asyncio
from dataclasses import dataclass, field

BANK, COURIERS = 0.10, 0.04  # seconds, there and back


@dataclass
class World:
    """What stands in the books of the bank, of the couriers, and in our own."""

    books: set[str] = field(default_factory=set)

    async def post(self, takes: float, what: str, take_back: bool = False) -> None:
        """A letter to a neighbour. Over there, nobody sees whether we still wait."""

        async def neighbour() -> None:
            await asyncio.sleep(takes / 2)
            (self.books.discard if take_back else self.books.add)(what)
            await asyncio.sleep(takes / 2)

        await asyncio.shield(asyncio.create_task(neighbour()))

    def verdict(self) -> str:
        """Either all of it has happened, or nothing."""
        if len(self.books) == 3:
            return "right, and he comes"
        if not self.books:
            return "right, and nothing has happened"
        return "WRONG: " + ", ".join(sorted(self.books))


async def ask_both(world: World) -> None:
    """Both neighbours are asked at the same time."""
    async with asyncio.TaskGroup() as both:
        both.create_task(world.post(BANK, "money held"))
        both.create_task(world.post(COURIERS, "courier booked"))


async def in_her_hands(world: World) -> None:
    """As in Rust: whoever stops here leaves everything as it is."""
    await ask_both(world)
    world.books.add("stored")


async def tidy(world: World) -> None:
    """Whoever is stopped has one more turn. He may write letters, and even wait for them."""
    try:
        await ask_both(world)
    except asyncio.CancelledError:
        await world.post(BANK, "money held", take_back=True)
        await world.post(COURIERS, "courier booked", take_back=True)
        raise
    world.books.add("stored")


async def main() -> None:
    """A coroutine does nothing by itself. Then both versions, and three places to stop."""
    world = World()
    wish = in_her_hands(world)
    await asyncio.sleep(0.2)
    print(f"nobody has looked at it: {world.verdict()}")
    wish.close()
    for work in (in_her_hands, tidy):
        print(work.__name__)
        for after in (0.01, 0.07, 1.0):
            world = World()
            task = asyncio.create_task(work(world))
            await asyncio.wait([task], timeout=after)
            says = "done" if task.done() else f"stops after {1000 * after:.0f} ms"
            task.cancel()
            await asyncio.wait([task])
            await asyncio.sleep(0.2)  # the world goes on
            print(f"  {says:19}{world.verdict()}")


if __name__ == "__main__":
    asyncio.run(main())
