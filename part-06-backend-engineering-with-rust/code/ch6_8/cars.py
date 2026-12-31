"""A thousand cars, and each of them says every four seconds where it is. Who has to know it, and how soon?

uv run --frozen cars.py
"""

import random
from collections import defaultdict
from collections.abc import Callable

from board import Line, Redis, at_work, board, house

CARS, PAUSE = 1_000, 4  # seconds between two signs of a car
HOME = (7, 20)  # car 7 goes home after second 20, and tells nobody
LISBON = (-9.14, 38.72)

type Sign = tuple[int, int, float, float]  # which car, when, and where?


def minute(dice: random.Random) -> list[Sign]:
    """Everything that a thousand cars say in one minute."""
    places = [
        (LISBON[0] + dice.gauss(0, 0.03), LISBON[1] + dice.gauss(0, 0.02))
        for _ in range(CARS)
    ]
    signs = []
    for now in range(0, 60, PAUSE):
        for car, (east, north) in enumerate(places):
            places[car] = (east + dice.gauss(0, 0.0005), north + dice.gauss(0, 0.0004))
            if car != HOME[0] or now <= HOME[1]:
                signs.append(
                    (car, now, round(places[car][0], 5), round(places[car][1], 5))
                )
    return signs


def at_once(line: Line, signs: list[Sign]) -> None:
    """Every sign goes to the shelf as soon as it comes, and is stored when we go on."""
    for sign in signs:
        line.execute("INSERT INTO signs VALUES (%s, %s, %s, %s)", sign, prepare=True)


def later(line: Line, signs: list[Sign]) -> None:
    """We keep the signs in our hand. Once a minute, every car gets one row with all of them."""
    hand = defaultdict[int, list[Sign]](list)
    for sign in signs:
        hand[sign[0]].append(sign)
    told = "INSERT INTO minutes VALUES (%s, %s, %s, %s)"
    with line.transaction(), line.cursor() as cursor:
        cursor.executemany(
            told,
            [
                (car, 0, [east for *_, east, _ in own], [north for *_, north in own])
                for car, own in hand.items()
            ],
        )


def only_the_last(redis: Redis, signs: list[Sign]) -> None:
    """The board knows where each car is now, and when it has said so. Nobody can ask for more."""
    for car, now, east, north in signs:
        redis.many(
            [
                ("GEOADD", "cars", str(east), str(north), f"car:{car}"),
                ("ZADD", "seen", str(now), f"car:{car}"),
            ]
        )


def trails() -> None:
    """What does a sign cost the shelf, and what is lost if our house falls?"""
    signs = minute(random.Random(68))
    print(f"{CARS:,} cars, and {len(signs):,} signs in a minute\n")
    print(
        f"{'for each sign':32}{'the server works':>18}{'bytes in the log':>18}{'lost at most':>14}"
    )
    ways: dict[str, tuple[Callable[[Line, list[Sign]], None], str]] = {
        "a row for every sign": (at_once, "nothing"),
        "a row for every car and minute": (later, "a minute"),
    }
    with house() as ours, ours.line() as line:
        line.execute("CREATE TABLE signs (car int, at int, east real, north real)")
        line.execute(
            "CREATE TABLE minutes (car int, at int, east real[], north real[])"
        )
        for name, (way, lost) in ways.items():
            way(line, signs)  # once to get warm
            line.execute("CHECKPOINT")
            log = "SELECT pg_current_wal_insert_lsn() - '0/0'"
            before, worked = (
                line.execute(log).fetchone(),
                at_work(line.info.backend_pid),
            )
            way(line, signs)
            worked = (at_work(line.info.backend_pid) - worked) / len(signs)
            after = line.execute(log).fetchone()
            assert before is not None
            assert after is not None
            size = (int(str(after[0])) - int(str(before[0]))) / len(signs)
            print(f"{name:32}{worked:>15.1f} µs{size:>18.0f}{lost:>14}")


def near() -> None:
    """Who is near the harbour now?"""
    with board() as here:
        redis, signs = here.line(), minute(random.Random(68))
        process = here.process()
        worked = at_work(process)
        only_the_last(redis, signs)
        worked = (at_work(process) - worked) / len(signs)
        print(
            f"{'only the last one, on the board':32}{worked:>15.1f} µs{'-':>18}{'the board':>14}"
        )
        near = ("GEOSEARCH", "cars", "FROMLONLAT", "-9.136", "38.707", "BYRADIUS")
        ask = (*near, "1", "km", "ASC", "COUNT", "3", "WITHDIST")
        worked = at_work(process)
        for _ in range(10_000):
            found = redis.ask(*ask)
        worked = (at_work(process) - worked) / 10_000
        print(f"\n{' '.join(ask)}")
        print(f"{found}\n{worked:.0f} µs of work for this question")
        quiet = redis.ask("ZRANGEBYSCORE", "seen", "-inf", "40")
        print(f"\nnothing heard since second 40: {quiet}")
        print(
            f"but the board still knows a place for {redis.ask('ZCARD', 'cars')} cars"
        )


if __name__ == "__main__":
    trails()
    near()
