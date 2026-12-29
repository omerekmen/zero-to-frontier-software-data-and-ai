"""Whoever has the number gets the coat: Redis, and PostgreSQL for the same work.

A guest wants to come in. We send her six digits, and they are good for five minutes, and only once.

    uv run --frozen cloakroom.py
"""

import socket
from collections.abc import Callable, Iterable, Sequence
from itertools import batched
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from others import box
from shelf import Line, house

VISITS = 100_000
type Answer = str | int | None | list["Answer"]


def command(words: tuple[str, ...]) -> bytes:
    """`*2` means that two parts come, and `$3` that the next one has three signs."""
    parts = [word.encode() for word in words]
    told = b"".join(b"$%d\r\n%b\r\n" % (len(part), part) for part in parts)
    return b"*%d\r\n" % len(parts) + told


class Redis:
    """A line to Redis by hand. In its language, every part says first how long it is."""

    def __init__(self, place: Path | tuple[str, int]) -> None:
        if isinstance(place, Path):  # a line that never leaves this computer
            self.line = socket.socket(socket.AF_UNIX)
            self.line.connect(str(place))
        else:
            self.line = socket.create_connection(place)
        self.answers = self.line.makefile("rb")

    def ask(self, *words: str) -> Answer:
        """One command, and its answer."""
        self.line.sendall(command(words))
        return self.answer()

    def many(self, commands: Iterable[tuple[str, ...]]) -> list[Answer]:
        """Many commands in one letter. Then all answers come together, too."""
        told = [command(words) for words in commands]
        self.line.sendall(b"".join(told))
        return [self.answer() for _ in told]

    def answer(self) -> Answer:
        """The first sign says what comes: a word, a number, no, a text, or a few of all this."""
        kind, rest = self.answers.read(1), self.answers.readline()[:-2]
        match kind:
            case b"+":
                return rest.decode()
            case b":":
                return int(rest)
            case b"$":
                long = int(rest)
                return self.answers.read(long + 2)[:-2].decode() if long >= 0 else None
            case b"*":
                return [self.answer() for _ in range(int(rest))]
        raise RuntimeError(rest.decode())


def at_work(process: int) -> float:
    """Microseconds that this process has really worked until now, without any waiting."""
    return int(Path(f"/proc/{process}/schedstat").read_text().split()[0]) / 1_000


def life_of_a_code(redis: Redis) -> None:
    """What happens to six digits in five minutes?"""
    for told in (
        ("SET", "code:471108", "guest 17", "EX", "300", "NX"),
        ("SET", "code:471108", "guest 18", "EX", "300", "NX"),
        ("TTL", "code:471108"),
        ("GETDEL", "code:471108"),
        ("GETDEL", "code:471108"),
    ):
        print(f"{' '.join(told):44} {redis.ask(*told)!r}")


def work(redis: Redis, process: int, line: Line) -> None:
    """How long do the two servers work for one question, and how long does the guest wait?"""
    for n in range(VISITS):
        redis.ask("SET", f"code:{n:06}", "guest 17", "EX", "300")
    line.execute("""
        CREATE TABLE codes (code text PRIMARY KEY, guest integer NOT NULL, until timestamptz NOT NULL)
    """)
    line.execute(
        """
        INSERT INTO codes
        SELECT to_char(n, 'FM000000'), 17, now() + '5 min' FROM generate_series(0, %s) AS n
        """,
        (VISITS - 1,),
    )
    line.execute("VACUUM ANALYZE codes")
    look = "SELECT guest FROM codes WHERE code = %s AND until > now()"
    keep = "INSERT INTO codes VALUES (%s, 17, now() + '5 min')"

    def hundred(codes: Sequence[int]) -> None:
        with line.pipeline(), line.cursor() as cursor:
            for n in codes:
                cursor.execute(look, (f"{n:06}",), prepare=True)

    def one_by_one(visit: Callable[[int], object]) -> Callable[[Sequence[int]], object]:
        return lambda codes: [visit(n) for n in codes]

    visits = {
        "look at a code": (
            one_by_one(lambda n: redis.ask("GET", f"code:{n:06}")),
            one_by_one(
                lambda n: line.execute(look, (f"{n:06}",), prepare=True).fetchone()
            ),
        ),
        "the same, a hundred in one letter": (
            lambda codes: redis.many(("GET", f"code:{n:06}") for n in codes),
            hundred,
        ),
        "keep a new one": (
            one_by_one(
                lambda n: redis.ask("SET", f"new:{n:06}", "guest 17", "EX", "300")
            ),
            one_by_one(lambda n: line.execute(keep, (f"new {n:06}",), prepare=True)),
        ),
    }
    print(
        f"\n{'microseconds for each code':36}{'the server works':^22}{'the guest waits':^22}"
    )
    print(f"{'':36}{'Redis':>10}{'PostgreSQL':>12}{'Redis':>10}{'PostgreSQL':>12}")
    for name, both in visits.items():
        worked, waited = [], []
        for server, visit in zip((process, line.info.backend_pid), both):
            before, begin = at_work(server), perf_counter()
            for codes in batched(range(VISITS), 100):
                visit(codes)
            waited.append((perf_counter() - begin) / VISITS * 1e6)
            worked.append((at_work(server) - before) / VISITS)
        print(
            f"{name:36}{worked[0]:>10.1f}{worked[1]:>12.1f}{waited[0]:>10.0f}{waited[1]:>12.0f}"
        )


def plug() -> None:
    """5,000 guests get a code. Then somebody pulls the plug. How many codes are still there?"""
    print("\nafter 5000 codes and a pulled plug")
    plans = {
        "as it comes out of its box": (),
        "with a log, written every second": ("redis-server", "--appendonly", "yes"),
    }
    for name, command in plans.items():
        with box("redis", command=command) as here:
            redis = Redis(here.address(6379))
            for n in range(5_000):
                redis.ask("SET", f"code:{n}", "guest 17", "EX", "300")
            here.fall()
            print(f"{'Redis, ' + name:44}{Redis(here.address(6379)).ask('DBSIZE'):>6}")
    with house() as ours:
        with ours.line() as line:
            line.execute("CREATE TABLE codes (code integer PRIMARY KEY)")
            for n in range(5_000):
                line.execute("INSERT INTO codes VALUES (%s)", (n,))
        ours.fall()
        ours.open()
        with ours.line() as line:
            row = line.execute("SELECT count(*) FROM codes").fetchone()
            print(
                f"{'PostgreSQL, as it comes out of its box':44}{row[0] if row else 0:>6}"
            )


if __name__ == "__main__":
    # Both servers get the same kind of line: a file in a folder, and no network at all.
    with TemporaryDirectory() as folder, house() as ours, ours.line() as line:
        door = Path(folder)
        door.chmod(0o777)  # the one in the box is another user
        told = (
            "redis-server",
            "--unixsocket",
            "/door/redis",
            "--unixsocketperm",
            "777",
        )
        with box(
            "redis", "--network", "none", "-v", f"{door}:/door", command=told
        ) as here:
            redis = Redis(door / "redis")
            life_of_a_code(redis)
            process = here.docker("inspect", "--format", "{{.State.Pid}}", here.id)
            work(redis, int(process), line)
            said = redis.ask("INFO", "memory")
            used = dict(
                row.split(":", 1) for row in str(said).splitlines() if ":" in row
            )
            print(
                f"\nRedis holds {redis.ask('DBSIZE')} codes in {int(used['used_memory']) / 1e6:.1f} MB of memory"
            )
    plug()
