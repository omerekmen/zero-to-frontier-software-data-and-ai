"""How often do the libraries of other languages fly? The tower counts it.

uv run --frozen stacks.py python dotnet java
"""

import os
import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from homes import houses
from shelf import HERE, House, filled

OUT = Path(os.environ.get("HOUSE_OUT", HERE / "out"))
STACKS = HERE / "stacks"


def python(port: str) -> list[str]:
    """psycopg and SQLAlchemy."""
    way = OUT / "python-stack"
    env = {**os.environ, "UV_PROJECT_ENVIRONMENT": str(way)}
    call = ["uv", "sync", "-q", "--frozen"]
    subprocess.run(call, cwd=STACKS / "python", env=env, check=True)
    return [str(way / "bin/python"), str(STACKS / "python/door.py"), port]


def dotnet(port: str) -> list[str]:
    """Dapper and Entity Framework Core."""
    out = str(OUT / "dotnet")
    call = ["dotnet", "build", str(STACKS / "dotnet/door"), "-c", "Release", "-v", "q"]
    call += ["--artifacts-path", out, "--nologo"]
    subprocess.run(call, check=True, stdout=sys.stderr)
    return ["dotnet", str(OUT / "dotnet/bin/door/release/door.dll"), port]


def java(port: str) -> list[str]:
    """JdbcClient and Spring Data JPA."""
    call = ["mvn", "-q", "-B", f"-Dout={OUT}/java", "package"]
    subprocess.run(call, cwd=STACKS / "java", check=True, stdout=sys.stderr)
    address = f"jdbc:postgresql://127.0.0.1:{port}/postgres"
    return [
        "java",
        "-jar",
        str(OUT / "java/door.jar"),
        f"--spring.datasource.url={address}",
    ]


WAYS: dict[str, Callable[[str], list[str]]] = {
    "python": python,
    "dotnet": dotnet,
    "java": java,
}


@contextmanager
def talking(call: list[str]) -> Iterator[Callable[[str], str]]:
    """A program that answers every line with a line."""
    with subprocess.Popen(
        call, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as process:
        assert process.stdin is not None
        assert process.stdout is not None
        keys, page = process.stdin, process.stdout

        def say(word: str) -> str:
            if word:
                keys.write(word + "\n")
                keys.flush()
            return page.readline().strip()

        yield say
        keys.close()


def look(here: House, stacks: list[str]) -> None:
    """Every program asks ten times, and we count what one time costs."""
    tower = str(houses.build(HERE / "rides") / "tower")
    with talking([tower, str(here.folder), "0"]) as count:
        port = count("")
        print(f"{'':44}{'flights':>8}{'there':>8}{'back':>8}{'found':>8}")
        for stack in stacks:
            with talking(WAYS[stack](port)) as program:
                while (row := program("")).startswith("ready "):
                    count("now")
                    found = program("go").removeprefix("done ")
                    _, *seen = map(int, count("now").split())
                    costs = "".join(f"{one / 10:8.0f}" for one in seen)
                    print(f"{row.removeprefix('ready '):44}{costs}{found:>8}")
                if row:
                    raise SystemExit(f"{stack}: {row}")


if __name__ == "__main__":
    with filled() as ours:
        look(ours, sys.argv[1:])
