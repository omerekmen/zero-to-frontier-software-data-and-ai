"""How does Redis forget? First, notes get too old. Then the room is full, and somebody has to go.

uv run --frozen forget.py
"""

from collections.abc import Iterable, Iterator
from itertools import batched
from time import perf_counter, sleep

from board import Answer, Redis, board

MONTH = str(30 * 24 * 60 * 60)
BADGES = 1_000


def many(redis: Redis, commands: Iterable[tuple[str, ...]]) -> Iterator[Answer]:
    """A thousand commands in each letter."""
    for some in batched(commands, 1_000):
        yield from redis.many(some)


def too_old() -> None:
    """200,000 notes are good for two seconds. When does their room come back?"""
    print("200,000 notes, and all of them get too old at the same moment\n")
    print(f"{'':28}{'notes in the room':>20}{'megabytes':>12}{'one note says':>16}")
    with board() as here:
        redis = here.line()

        def look(when: str) -> None:
            used = int(here.said("memory")["used_memory"]) / 1e6
            size, note = redis.ask("DBSIZE"), redis.ask("GET", "note:7")
            told = "nothing" if note is None else "its answer"
            print(f"{when:28}{size:>20,}{used:>12.1f}{told:>16}")

        look("before")
        at = str(int(str(redis.ask("TIME")[0])) + 5)  # type: ignore[index]
        text = "x" * 100
        told = (("SET", f"note:{n}", text, "EXAT", at) for n in range(200_000))
        assert set(many(redis, told)) == {"OK"}
        look("all of them are written")
        while redis.ask("GET", "note:7") is not None:
            sleep(0.001)
        begin = perf_counter()
        look("a moment after the time")
        for later in (0.2, 0.5, 1.0, 2.0):
            sleep(max(0.0, begin + later - perf_counter()))
            look(f"{later} seconds later")


def full() -> None:
    """A thousand guests are logged in, and then notes come until the room is full."""
    print(
        "\n1,000 badges for a month, and then 60,000 notes for a minute, in a room of 30 MB\n"
    )
    print(
        f"{'who has to go':20}{'badges that are left':>22}{'notes':>10}{'Redis said no':>16}"
    )
    for policy in (
        "noeviction",
        "allkeys-lru",
        "allkeys-lfu",
        "volatile-lru",
        "volatile-ttl",
    ):
        with board("--maxmemory", "30mb", "--maxmemory-policy", policy) as here:
            redis = here.line()
            badges = [f"badge:{n}" for n in range(BADGES)]
            told = (("SET", badge, "guest", "EX", MONTH) for badge in badges)
            assert set(many(redis, told)) == {"OK"}
            text, no = "x" * 1_000, 0
            for n in range(60_000):
                try:
                    redis.ask("SET", f"note:{n}", text, "EX", "60")
                except RuntimeError as why:
                    assert "OOM" in str(why)
                    no += 1
            left = redis.ask("EXISTS", *badges)
            notes = int(str(redis.ask("DBSIZE"))) - int(str(left))
            print(f"{policy:20}{left:>22,}{notes:>10,}{no:>16,}")


if __name__ == "__main__":
    too_old()
    full()
