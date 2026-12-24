"""Do the two files in settings/ keep their promises? Asks a real nginx and a real Caddy.

Usage, as administrator: python fronts.py NGINX CADDY, two folders with the unpacked images.
In the files stands port 80, and here we use 8080."""

import collections
import contextlib
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from client import Client, Reply

from restart import App, start, wait_until_ready

FRONT, SETTINGS = ("127.0.0.1", 8080), Path(__file__).parent / "settings"


def nginx(root: Path, settings: str) -> list[str]:
    settings = settings.replace("listen 80;", "listen 8080;")
    (root / "etc/nginx/conf.d/default.conf").write_text(settings)
    return ["nginx", "-g", "daemon off;"]


def caddy(root: Path, settings: str) -> list[str]:
    settings = settings.replace("rides.example {", "http://rides.example:8080 {")
    (root / "etc/caddy/Caddyfile").write_text("{\n\tadmin off\n}\n" + settings)
    return ["caddy", "run", "--config", "/etc/caddy/Caddyfile"]


@contextlib.contextmanager
def running(root: Path, words: list[str], log: Path | str = "") -> Iterator[list[App]]:
    """A server in front, and behind it two copies of the app."""
    apps = [start(name, port, log) for name, port in (("one", 8001), ("two", 8002))]
    nothing = subprocess.DEVNULL
    front = subprocess.Popen(["chroot", root, *words], stdout=nothing, stderr=nothing)
    for app in apps:
        wait_until_ready(app)
    time.sleep(1)
    try:
        yield apps
    finally:
        programs: list[subprocess.Popen[Any]] = [front, *apps]
        for program in programs:
            program.terminate()  # nginx must have the time to stop its workers
            program.wait()


def ask(method: str, path: str, body: bytes = b"", **headers: str) -> Reply:
    lines = {name.replace("_", "-"): value for name, value in headers.items()}
    with Client(FRONT, "rides.example") as visitor:
        return visitor.ask(method, path, lines | {"Connection": "close"}, body)


def look(apps: list[App], log: Path) -> None:
    who = ask("GET", "/who", X_Forwarded_For="8.8.8.8", X_Forwarded_Proto="https")
    print("  the app sees:    ", ", ".join(who.body.decode().split("\n")[1:-1]))
    turns = [ask("GET", "/price").body.decode().split()[-1] for _ in range(6)]
    print("  who answers:     ", *turns)
    print("  a file:          ", ask("GET", "/files/hello.txt").body.decode().strip())
    print("  2 MB:            ", ask("POST", "/rides", bytes(2_000_000)).status)
    begin = time.perf_counter()
    status = ask("GET", "/slow").status
    print(f"  a slow question:  {status} after {time.perf_counter() - begin:.1f} s")
    print("  the app crashes: ", ask("POST", "/crash").status, end=", and ")
    print(log.read_text().strip())
    answers = collections.Counter(ask("GET", "/price").status for _ in range(50))
    print("  one app is left: ", *(f"{n} times {what}" for what, n in answers.items()))
    for app in apps:
        app.kill()
    print("  and now nobody:  ", ask("GET", "/price").status)


def main(*roots: Path) -> None:
    fronts = (("nginx", nginx, "rides.conf"), ("Caddy", caddy, "Caddyfile"))
    for (name, prepare, file), root in zip(fronts, roots, strict=True):
        files = root / "srv/rides/files"
        files.mkdir(parents=True, exist_ok=True)
        (files / "hello.txt").write_text(f"{name} has answered this itself\n")
        words = prepare(root, (SETTINGS / file).read_text())
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "log"
            with running(root, words, log) as apps:
                print(name)
                look(apps, log)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
