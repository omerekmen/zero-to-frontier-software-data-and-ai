"""What does one wish cost, since the shelf stands in another room?

We ask the old house of chapter 6.4, which has everything in memory, and the new one. Between the new
one and its database stands the tower, and counts the flights.

    uv run --frozen wish.py
"""

from collections.abc import Callable
from contextlib import ExitStack
from functools import partial
from http.client import HTTPConnection
from statistics import median
from time import perf_counter, sleep

from homes import House, houses, opened, shelves
from shelf import HERE
from stacks import talking

RING = {"ring": "Reception"}
ROUNDS = 200
OFTEN = 30


def quick(house: House, address: str) -> float:
    """The usual time of one answer in milliseconds, on a line that stays open."""
    phone = HTTPConnection("127.0.0.1", house.port)
    waits = []
    for _ in range(ROUNDS):
        begin = perf_counter()
        phone.request(
            "GET", address, headers={"Authorization": f"Bearer {houses.HOTEL}"}
        )
        phone.getresponse().read()
        waits.append(perf_counter() - begin)
    phone.close()
    return float(median(waits)) * 1000


def main() -> None:
    """The same questions at both doors."""
    with shelves() as new:
        shelf = new()
        folder = shelf.partition("host=")[2]
        tower = str(houses.build(HERE / "rides") / "tower")
        with ExitStack() as rooms:
            count = rooms.enter_context(talking([tower, folder, "0"]))
            name = shelf.rpartition("/")[2] if "?" not in shelf else shelf.split("?")[0]
            name = name.rpartition("/")[2]
            far = f"postgres://rides@127.0.0.1:{count('')}/{name}"
            house = rooms.enter_context(opened(far, 0))
            old = rooms.enter_context(houses.opened("rust", 0))

            def flights(do: Callable[[], object]) -> int:
                sleep(0.2)
                count("now")
                do()
                sleep(0.3)
                return int(count("now").split()[1])

            print(f"{'':40}{'old house':>11}{'new house':>11}{'flights':>9}")
            for about, address in [
                ("look at one thing", "/v1/things/5"),
                ("the first page of the hotel", "/v1/things"),
            ]:
                times = [quick(one, address) for one in (old, house)]
                seen = flights(partial(house.ask, f"GET {address}"))
                print(f"{about:40}{times[0]:8.2f} ms{times[1]:8.2f} ms{seen:9}")
            wish = "PUT /v1/things/{}/delivery"
            # Every line of the box has to learn our questions first. So we ask often enough.
            for _ in range(OFTEN):
                house.ask(wish.format(14), RING)
            for thing in range(6, 14):
                house.ask(wish.format(thing), RING)
            first = flights(lambda: house.ask(wish.format(5), RING))
            again = flights(lambda: house.ask(wish.format(5), RING))
            print(f"{'bring it home, for the first time':62}{first:9}")
            print(f"{'... and she taps once more':62}{again:9}")
            for _ in range(OFTEN):
                house.find(21, "pink umbrella")
            alone = flights(lambda: house.find(21, "pink umbrella"))
            print(f"{'somebody finds something':62}{alone:9}")
            news = house.ask("GET /v1/things?limit=100").json()["news"]
            for _ in range(100):
                line = rooms.enter_context(house.line(f"GET {news}"))
                assert line.status == 200
            for _ in range(OFTEN):
                house.find(7, "pink hat")
            heard = flights(lambda: house.find(7, "pink hat"))
            print(
                f"{'... and 100 guests are listening, but it is not theirs':62}{heard:9}"
            )


if __name__ == "__main__":
    main()
