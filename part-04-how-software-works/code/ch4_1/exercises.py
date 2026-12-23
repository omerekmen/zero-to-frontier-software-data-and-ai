"""What the answers to exercises 6, 7 and 8 say: three ways to surprise the server."""

import json
import subprocess
import sys
from http.client import HTTPConnection, RemoteDisconnected
from pathlib import Path
from tempfile import TemporaryDirectory

RIDES = Path(__file__).with_name("rides.py")
COMMAND = [sys.executable, "-u", str(RIDES)]


def send(body: str) -> str:
    phone = HTTPConnection("localhost", 8000)
    phone.request("POST", "/rides", body)
    try:
        answer = phone.getresponse()
        return f"{answer.status} {answer.read().decode()}"
    except RemoteDisconnected as problem:
        return f"no answer: {problem}"


with TemporaryDirectory() as folder:
    log = Path(folder) / "log.txt"
    with log.open("w") as errors:
        server = subprocess.Popen(
            COMMAND, cwd=folder, stdout=subprocess.PIPE, stderr=errors, text=True
        )
        assert server.stdout and server.stdout.readline()
        print("6. hello:     ", send("hello"))
        print("   the server:", log.read_text().strip().splitlines()[-2])
        print("   afterwards:", send(json.dumps({"city": "Porto", "km": 1})))
        print("7. km = true: ", send('{"city": "Lisbon", "km": true}'))
        second = subprocess.run(
            COMMAND, cwd=folder, capture_output=True, text=True, check=False
        )
        print("8. again:     ", second.stderr.strip().splitlines()[-1])
        server.kill()
        server.wait()
