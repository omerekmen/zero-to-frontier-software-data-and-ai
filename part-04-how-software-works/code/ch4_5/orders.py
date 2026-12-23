"""Tries every order in which several threads can take their steps."""

from collections import Counter
from collections.abc import Callable, Generator, Iterator
from types import SimpleNamespace as World

type May = Callable[[], bool] | None  # a condition for the next step, or none
type Thread = Generator[May]
type Program = Callable[[World], list[Thread]]


def every_order(program: Program) -> Iterator[tuple[World, str, bool]]:
    """Plays a program again and again, each time in another order.
    Yields the world at the end, the order, and whether the threads are stuck."""
    plan: list[int] = []  # whose turn it is
    while True:
        world = World()
        threads = dict(enumerate(program(world)))
        waits = {number: next(thread) for number, thread in threads.items()}
        order: list[int] = []
        others: list[list[int]] = []  # who else could have taken each step?
        while able := [n for n in threads if (may := waits[n]) is None or may()]:
            turn = plan[len(order)] if len(order) < len(plan) else able[0]
            order.append(turn)
            others.append([n for n in able if n > turn])
            try:
                waits[turn] = next(threads[turn])  # one step, up to the next yield
            except StopIteration:
                del threads[turn]  # this thread has finished
        yield world, "".join("ABC"[n] for n in order), bool(threads)
        while others and not others[-1]:
            others.pop()
        if not others:
            return
        plan = [*order[: len(others) - 1], others[-1][0]]


# In these small programs, yield means: wait for my turn.


def visitor(world: World, times: int = 1) -> Thread:
    for _ in range(times):
        yield None
        old = world.answered
        yield None
        world.answered = old + 1


def two_visitors(world: World) -> list[Thread]:
    world.answered = 0
    return [visitor(world), visitor(world)]


def three_visits_each(world: World) -> list[Thread]:
    world.answered = 0
    return [visitor(world, 3), visitor(world, 3)]


def with_a_sign(world: World) -> Thread:
    """Tries to build a lock from an ordinary variable."""
    yield lambda: not world.busy  # wait until the sign says "free"
    yield None
    world.busy = True  # turn the sign around
    yield from visitor(world)
    yield None
    world.busy = False


def with_a_lock(world: World) -> Thread:
    """A real lock looks and closes in one single step."""
    yield lambda: not world.busy
    world.busy = True
    yield from visitor(world)
    yield None
    world.busy = False


def signs(world: World) -> list[Thread]:
    world.answered, world.busy = 0, False
    return [with_a_sign(world), with_a_sign(world)]


def locks(world: World) -> list[Thread]:
    world.answered, world.busy = 0, False
    return [with_a_lock(world), with_a_lock(world)]


def swap(world: World, first: str, second: str) -> Thread:
    """Two drivers swap their rides. This needs the locks of both."""
    yield lambda: first not in world.locked
    world.locked.add(first)
    yield lambda: second not in world.locked
    world.locked.add(second)
    yield None
    world.swaps += 1
    world.locked -= {first, second}


def crosswise(world: World) -> list[Thread]:
    world.swaps, world.locked = 0, set()
    return [swap(world, "Ana", "Rui"), swap(world, "Rui", "Ana")]


def in_one_order(world: World) -> list[Thread]:
    world.swaps, world.locked = 0, set()
    return [swap(world, "Ana", "Rui"), swap(world, "Ana", "Rui")]


def raise_and_look(world: World, me: str, other: str) -> Thread:
    yield None
    world.raised.add(me)
    yield None
    world.seen += other in world.raised


def hands(world: World) -> list[Thread]:
    """Each raises a hand, and then looks at the other one. How many see a hand?"""
    world.raised, world.seen = set(), 0
    return [raise_and_look(world, "Ana", "Rui"), raise_and_look(world, "Rui", "Ana")]


def report(program: Program, result: str) -> None:
    ends: Counter[str] = Counter()
    example: dict[str, str] = {}
    for world, order, stuck in every_order(program):
        end = "stuck" if stuck else f"{result} {getattr(world, result)}"
        ends[end] += 1
        example.setdefault(end, order)
    print(f"{program.__name__}: {ends.total()} orders")
    for end, times in sorted(ends.items()):
        print(f"    {end:10} {times:4} times, for example {example[end]}")


if __name__ == "__main__":
    report(two_visitors, "answered")
    report(three_visits_each, "answered")
    report(signs, "answered")
    report(locks, "answered")
    report(crosswise, "swaps")
    report(in_one_order, "swaps")
    report(hands, "seen")
