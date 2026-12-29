"""What do the two languages cost?

    python measure.py PART ...

The counted signs are the same everywhere, if the versions are the same. The times belong to this
computer.
"""

import gzip
import random
import statistics
import subprocess
import sys
from pathlib import Path
from time import perf_counter, sleep

from frames import Line
from houses import HERE, House, build, cores, opened
from phone import badge, phone
from promise import lost_pb2 as say

LANGUAGES = {
    "json1": "JSON on an old line",
    "json2": "JSON on a new line",
    "grpc": "gRPC",
}
MANY = "".join(f"found {n} 2{n % 4 + 1} 12 blue scarf\n" for n in range(15, 120))
ROUNDS = 21


def hotel(*words: object, core: int | None = None) -> list[str]:
    """How does one start the program of the hotels?"""
    program = build(HERE / "rides") / "hotel"
    return [*cores(*([] if core is None else [core])), str(program), *map(str, words)]


def ask(
    house: House, language: str, count: int, limit: int, *after: str, core: int = 0
) -> list[float]:
    """Signs there, signs back, and microseconds, all of them for one question."""
    call = hotel("ask", language, house.port, count, limit, *after, core=core)
    out = subprocess.run(call, check=True, stdout=subprocess.PIPE, text=True).stdout
    return [float(word) for word in out.split()]


def busy(house: House) -> float:
    """How many microseconds has the house worked until now?"""
    threads = Path(f"/proc/{house.process.pid}/task").iterdir()
    return sum(int((one / "schedstat").read_text().split()[0]) for one in threads) / 1e3


def memory(house: House) -> float:
    """How many kilobytes does the house need at the moment?"""
    status = Path(f"/proc/{house.process.pid}/status").read_text()
    return int(status.partition("VmRSS:")[2].split()[0])


def guests(workspace: str, crate: str) -> set[str]:
    """All packages of others that cargo needs for this crate."""
    call = [
        "cargo",
        "tree",
        "-q",
        "-e",
        "normal,build",
        "--prefix",
        "none",
        "--no-dedupe",
    ]
    out = subprocess.run(
        [*call, "--locked", "-p", crate],
        cwd=HERE / workspace,
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    ).stdout
    return {row.split(" (")[0] for row in out.splitlines() if "(/" not in row}


def packages() -> None:
    """How many packages of others does each part bring along?"""
    parts = {
        "the counter": ("rides", "counter"),
        "the REST door and its paper": ("rides", "rest"),
        "the same with utoipa": ("others", "with_utoipa"),
        "one gRPC function by hand": ("rides", "by_hand"),
        "the gRPC door with tonic": ("rides", "rpc"),
        "both doors, one house": ("rides", "house"),
        "the scribe": ("rides", "scribe"),
    }
    for about, (workspace, crate) in parts.items():
        print(f"{about:32}{len(guests(workspace, crate)):>4}")


def signs() -> None:
    """How many signs go over the line for one question? The first one does not count."""
    print(
        f"{'signs, there and back':22}"
        + "".join(f"{f'{n} thing{"s" * (n > 1)}':>16}" for n in (1, 20, 100))
    )
    with opened("rust", more=MANY) as house:
        for language, name in LANGUAGES.items():
            cells = [ask(house, language, 200, limit) for limit in (1, 20, 100)]
            print(
                f"{name:22}"
                + "".join(f"{f'{a:.0f} + {b:,.0f}':>16}" for a, b, _ in cells)
            )


def packed() -> None:
    """A page of a hundred different things, as it is, and packed with gzip."""
    colours = [
        "black",
        "blue",
        "brown",
        "green",
        "grey",
        "pink",
        "red",
        "striped",
        "white",
        "yellow",
    ]
    things = [
        "umbrella",
        "wallet",
        "phone",
        "keys",
        "hat",
        "scarf",
        "glove",
        "jacket",
        "book",
        "camera",
    ]
    dice = random.Random(4)
    many = "".join(
        f"found {n} 2{n % 4 + 1} {dice.randint(1, 12)} {dice.choice(colours)} {dice.choice(things)}\n"
        for n in range(15, 120)
    )
    with opened("rust", more=many) as house, phone(house) as lost:
        names = house.ask("GET /v1/things?limit=100").letter
        page = lost.ListThings(say.ListThingsRequest(limit=100), metadata=badge())
    print(f"{'a page of 100 things':22}{'as it is':>10}{'packed':>10}")
    for name, letter in (("JSON", names), ("protobuf", page.SerializeToString())):
        print(f"{name:22}{len(letter):>10,}{len(gzip.compress(letter)):>10,}")


def work() -> None:
    """How long does the house work for one question? The other side sits on the same core."""
    print(f"one line, one question after the other, one core, {ROUNDS} rounds")
    print(
        f"{'µs for one question':22}{'1 thing':>12}{'(calm half)':>18}{'100 things':>12}{'(calm half)':>18}"
    )
    got: dict[tuple[str, int], list[float]] = {}
    with opened("rust", more=MANY, core="0") as house:
        for _ in range(ROUNDS):
            for language in LANGUAGES:
                for limit, count in ((1, 4_000), (100, 1_000)):
                    before = busy(house)
                    ask(house, language, count, limit)
                    got.setdefault((language, limit), []).append(
                        (busy(house) - before) / count
                    )
    for language, name in LANGUAGES.items():
        cells = ""
        for limit in (1, 100):
            low, middle, high = statistics.quantiles(got[language, limit], n=4)
            cells += f"{middle:>12.1f}{f'{low:.1f} - {high:.1f}':>18}"
        print(f"{name:22}{cells}")


def listeners() -> None:
    """A thousand programs want to know what is new. They can ask every second, or listen."""
    people, news = 1_000, 11
    print(f"{people:,} programs wait for news")
    with opened("rust", core="0") as house:
        newest = house.ask("GET /v1/things").json()["news"].partition("after=")[2]
        before = busy(house)
        there, back, _ = ask(house, "json1", people, 20, newest, core=1)
        each = (busy(house) - before) / people
        print(
            f"ask every second: {there + back:.0f} signs and {each:.0f} µs of work for *nothing new*"
        )
    for language, name in LANGUAGES.items():
        with opened("rust", core="0") as house:
            empty = memory(house)
            call = hotel("listen", language, house.port, people, news, core=1)
            with subprocess.Popen(call, stdout=subprocess.PIPE, text=True) as crowd:
                assert crowd.stdout is not None
                assert crowd.stdout.readline() == "ready\n"
                each = (memory(house) - empty) / people
                before, times, size = busy(house), [], ""
                for _ in range(news):
                    sleep(0.1)
                    begin = perf_counter()
                    house.find(21, "blue scarf")
                    size = crowd.stdout.readline().strip()
                    times.append(perf_counter() - begin)
                worked = (busy(house) - before) / people / news
            print(
                f"{name:22}{each:6.1f} KB for one listener, "
                f"{size:>4} signs and {worked:5.1f} µs for one piece of news; "
                f"all have heard it after {statistics.median(times) * 1e3:.0f} ms"
            )


def asleep() -> None:
    """Fifty programs listen, but they never read. In the meantime, 20,000 things are found."""
    with opened("rust") as house:
        lines = []
        for _ in range(50):
            line = Line(house).__enter__()
            line.ask(1, "WatchThings", say.WatchThingsRequest().SerializeToString())
            lines.append(line)
        sleep(1)
        before = memory(house)
        for n in range(20_000):
            house.find(21, f"blue scarf {n}")
        while f"this is number {14 + 20_000}:" not in house.says():
            sleep(0.1)
        after = memory(house)
        for line in lines:
            line.line.close()
    shelf = 20_000 * 100 / 1024
    print(f"the house has grown by {(after - before) / 1024:.1f} MB")
    print(f"a queue for every listener would need at least {50 * shelf / 1024:.0f} MB")


def main() -> None:
    every = (packages, signs, packed, work, listeners, asleep)
    parts = {part.__name__: part for part in every}
    for name in sys.argv[1:] or parts:
        parts[name]()


if __name__ == "__main__":
    main()
