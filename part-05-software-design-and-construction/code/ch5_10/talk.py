"""Nuno's hotel talks to the door of Rides. Every line goes through a real connection."""

import json
import subprocess
import sys
import tempfile
from http import HTTPStatus
from http.client import HTTPConnection
from pathlib import Path

HERE = Path(__file__).parent
CASTLE = {"from": "station", "to": "castle"}


class Hotel:
    def __init__(self, port: int) -> None:
        self.line = HTTPConnection("127.0.0.1", port, timeout=5)
        self.last = ""

    def ask(
        self, method: str, address: str, words: object = None, key: str = ""
    ) -> None:
        body = json.dumps(words) if words else None
        print(f"{method} {address}")
        if key:
            print(f"Idempotency-Key: {key}")
        if body:
            print(body)
        self.line.request(
            method, address, body, {"Idempotency-Key": key} if key else {}
        )
        answer = self.line.getresponse()
        print(f"\n    {answer.status} {HTTPStatus(answer.status).phrase}")
        for name in ("Location", "Content-Type"):
            if value := answer.headers[name]:
                print(f"    {name}: {value}")
        text = json.dumps(json.load(answer), indent=2)
        same = text == self.last
        self.last = text
        for line in ["(the same words as before)"] if same else text.split("\n"):
            print(f"    {line}")
        print()


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        evening = "2026-12-18T22:52:00+00:00"
        command = [
            sys.executable,
            "-m",
            "door.rides",
            "0",
            f"{folder}/rides.db",
            evening,
        ]
        with subprocess.Popen(
            command, cwd=HERE, stdout=subprocess.PIPE, text=True
        ) as house:
            assert house.stdout
            hotel = Hotel(int(house.stdout.readline()))
            hotel.ask("POST", "/rides", CASTLE, key="room 12, friday, 1")
            hotel.ask("POST", "/rides", CASTLE, key="room 12, friday, 1")
            wrong = {"from": "castel", "to": "airprt"}
            hotel.ask("POST", "/rides", wrong, key="room 14, friday, 1")
            hotel.ask("GET", "/rides/17")
            hotel.ask("PUT", "/rides/1/cancellation")
            for number in range(2, 5):
                hotel.line.request(
                    "POST",
                    "/rides",
                    json.dumps(CASTLE),
                    {"Idempotency-Key": f"{number}"},
                )
                hotel.line.getresponse().read()
            hotel.ask("GET", "/rides?limit=1")
            house.kill()


if __name__ == "__main__":
    main()
