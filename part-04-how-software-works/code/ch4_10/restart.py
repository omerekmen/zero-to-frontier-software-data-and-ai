"""Four ways to replace a running program by a new one, while 100 people ask every second."""

import collections
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from socket import create_server

from client import Client

from front import Address, Front

PER_SECOND, SECONDS = 100, 5
DOOR = ("127.0.0.1", 8000)
APP = Path(__file__).with_name("app.py")

type App = subprocess.Popen[str]


def start(
    name: str, door: int | str, log: Path | str = "", files: tuple[int, ...] = ()
) -> App:
    words = [sys.executable, str(APP), name, str(door), str(log)]
    return subprocess.Popen(words, stdout=subprocess.PIPE, text=True, pass_fds=files)


def wait_until_ready(app: App) -> App:
    assert app.stdout and app.stdout.readline() == "ready\n"
    return app


def end(app: App) -> None:
    app.terminate()  # sends SIGTERM: please leave
    app.wait()


def pull_the_plug() -> Callable[[], list[App]]:
    old = wait_until_ready(start("old", 8000))

    def replace() -> list[App]:
        old.kill()
        old.wait()
        return [wait_until_ready(start("new", 8000))]

    return replace


def polite_end() -> Callable[[], list[App]]:
    old = wait_until_ready(start("old", 8000))

    def replace() -> list[App]:
        end(old)
        return [wait_until_ready(start("new", 8000))]

    return replace


def the_door_stays_open() -> Callable[[], list[App]]:
    door = create_server(DOOR, backlog=128)
    number = door.fileno()
    old = wait_until_ready(start("old", f"fd:{number}", files=(number,)))

    def replace() -> list[App]:
        new = wait_until_ready(start("new", f"fd:{number}", files=(number,)))
        end(old)
        door.close()  # the new app has its own copy
        return [new]

    return replace


def two_behind_a_front() -> Callable[[], list[App]]:
    houses: list[Address] = [("127.0.0.1", 8001), ("127.0.0.1", 8002)]
    old = [wait_until_ready(start("old", port)) for _, port in houses]
    front = Front({"localhost": houses}, DOOR)
    front.start()

    def replace() -> list[App]:
        new = []
        for app, (_, port) in zip(old, houses, strict=True):
            end(app)
            new.append(wait_until_ready(start("new", port)))
        return new

    fronts.append(front)
    return replace


def ask(results: list[tuple[str, float]]) -> None:
    begin = time.perf_counter()
    try:
        with Client(DOOR) as visitor:
            reply = visitor.ask("GET", "/price", {"Connection": "close"})
            result = reply.body.decode().split()[-1]
    except ConnectionRefusedError:
        result = "refused"
    except (OSError, EOFError):
        result = "cut"
    results.append((result, time.perf_counter() - begin))


def measure(way: Callable[[], Callable[[], list[App]]]) -> list[tuple[str, float]]:
    """All questions, with the app that has answered, and with the time it took."""
    replace = way()
    results: list[tuple[str, float]] = []
    apps: list[App] = []
    change = threading.Timer(1, lambda: apps.extend(replace()))
    change.start()
    visitors = []
    begin = time.perf_counter()
    for number in range(PER_SECOND * SECONDS):
        time.sleep(max(0, begin + number / PER_SECOND - time.perf_counter()))
        visitors.append(threading.Thread(target=ask, args=[results]))
        visitors[-1].start()
    for thread in (*visitors, change):
        thread.join()
    for app in apps:
        end(app)
    return results


fronts: list[Front] = []  # stay alive until the end

if __name__ == "__main__":
    heads = ("old", "new", "refused", "cut")
    print(" " * 22, *(f"{head:>8}" for head in heads), "  longest wait", sep="")
    for way in (pull_the_plug, polite_end, the_door_stays_open, two_behind_a_front):
        results = measure(way)
        counts = collections.Counter(result for result, _ in results)
        longest = max(seconds for _, seconds in results) * 1000
        numbers = "".join(f"{counts[head]:8}" for head in heads)
        print(f"{way.__name__.replace('_', ' '):22}{numbers}{longest:11.0f} ms")
