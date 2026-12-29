"""The same house in other languages: how is each of them built, and how is it opened?

Everything that is built lands in the folder `out`, or in `$HOUSE_OUT`.
"""

import os
import shutil
import subprocess
from collections.abc import Callable
from contextlib import AbstractContextManager
from functools import cache
from pathlib import Path

from doors import HERE, RUST, Door, build, opened

PLACE = HERE / "stacks"
OUT = Path(os.environ.get("HOUSE_OUT", HERE / "out")).resolve()


def tool(name: str) -> str:
    """Where does this tool live?"""
    found = shutil.which(name)
    if found is None:
        raise RuntimeError(f"{name} is not here; chapter 6.3 says how to get it")
    return found


def quietly(call: list[str], place: Path, **more: str) -> None:
    """Build something. Only if it does not work, we want to read what the tool says."""
    env = {**os.environ, **more}
    done = subprocess.run(
        call, cwd=place, env=env, capture_output=True, text=True, check=False
    )
    if done.returncode:
        raise RuntimeError(done.stdout + done.stderr)


@cache
def fastapi() -> list[str]:
    """uv puts exactly the packages of the lock file into a folder of their own."""
    call = [tool("uv"), "sync", "-q", "--locked"]
    quietly(call, PLACE / "python", UV_PROJECT_ENVIRONMENT=str(OUT / "python"))
    return [str(OUT / "python" / "bin" / "python"), str(PLACE / "python" / "house.py")]


@cache
def aspnet() -> list[str]:
    """The .NET SDK builds, and `dotnet` starts what has come out."""
    call = [
        tool("dotnet"),
        "build",
        "house",
        "-c",
        "Release",
        "-v",
        "quiet",
        "--nologo",
    ]
    call += ["--artifacts-path", str(OUT / "dotnet"), "--disable-build-servers"]
    quietly(call, PLACE / "dotnet")
    return [
        tool("dotnet"),
        str(OUT / "dotnet" / "bin" / "house" / "release" / "house.dll"),
    ]


@cache
def spring() -> list[str]:
    """Maven puts everything into one file, and `java` starts it."""
    call = [tool("mvn"), "-q", "-B", "-DskipTests", f"-Dout={OUT / 'java'}", "package"]
    quietly(call, PLACE / "java")
    return [tool("java"), "-jar", str(OUT / "java" / "house.jar")]


STACKS: dict[str, Callable[[], list[str]]] = {
    "fastapi": fastapi,
    "aspnet": aspnet,
    "spring": spring,
}


def way_to(name: str) -> list[str]:
    """What has to be called for this door?"""
    return [str(build(HERE / "rides") / name)] if name in RUST else STACKS[name]()


def open_door(name: str, folder: Path, bank: int = 250) -> AbstractContextManager[Door]:
    """Open this door, in whatever language it is written."""
    return opened(way_to(name), folder, bank)
