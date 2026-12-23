"""What is left when the server stops in the middle of its work, and starts again?"""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen

RIDES = Path(__file__).with_name("rides.py")


def start(folder: str) -> subprocess.Popen[str]:
    """Starts the server as a program of its own, and waits until it is open."""
    program = subprocess.Popen(
        [sys.executable, "-u", str(RIDES)],
        cwd=folder,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    assert program.stdout and program.stdout.readline()
    return program


def tap(order: dict[str, Any] | None = None) -> str:
    """Asks for a ride, or for the list of rides."""
    data = json.dumps(order).encode() if order else None
    try:
        with urlopen("http://localhost:8000/rides", data) as answer:
            body = json.load(answer)
    except URLError as problem:
        return f"no answer: {problem.reason}"
    if order:
        return f"ride {body['ride']}"
    return f"rides stored: {len(body['rides'])}, requests answered: {body['answered']}"


with TemporaryDirectory() as folder:
    server = start(folder)
    print("The server starts:  ", tap())
    for km in (4.2, 7.5, 1.8):
        print("A tap:              ", tap({"city": "Lisbon", "km": km}))
    print("Before the crash:   ", tap())
    server.kill()  # like a power cut: the program cannot do anything any more
    server.wait()
    print("A tap in the dark:  ", tap({"city": "Lisbon", "km": 3.0}))
    server = start(folder)
    print("The server is back: ", tap())
    server.kill()
    server.wait()
