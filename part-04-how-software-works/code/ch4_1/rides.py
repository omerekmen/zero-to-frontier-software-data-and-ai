"""The smallest Rides: one program that sends the page to the phone, answers its requests,
and keeps the rides in a file."""

import json
import socket
import sqlite3
import sys
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

type Data = dict[str, Any]

FARES = {"Lisbon": (325, 95), "Madrid": (350, 110), "Porto": (300, 90)}  # in cents
PAGE = Path(__file__).with_name("page.html")
FILE = Path("rides.db")
TABLE = """CREATE TABLE IF NOT EXISTS rides
           (ride INTEGER PRIMARY KEY, city TEXT, km REAL, cents INTEGER) STRICT"""


def ask(sql: str, *values: object) -> list[Data]:
    """Sends one order to the database, and returns the rows of its answer."""
    with closing(sqlite3.connect(FILE)) as database, database:
        database.row_factory = sqlite3.Row
        return [dict(row) for row in database.execute(sql, values)]


def new_ride(order: Data) -> tuple[int, Data]:
    """Checks what the phone wants, computes the price, and stores the ride."""
    match order:
        case {"city": str(city), "km": int(km) | float(km)}:
            if city in FARES and 0 < km <= 100:
                start, per_km = FARES[city]
                cents = round(start + per_km * km)
                sql = "INSERT INTO rides (city, km, cents) VALUES (?, ?, ?) RETURNING *"
                return 201, ask(sql, city, km, cents)[0]
    return 422, {"error": "Rides cannot offer this ride"}


class Door(BaseHTTPRequestHandler):
    """Everything that comes from outside passes here."""

    protocol_version = "HTTP/1.1"
    wbufsize = -1  # every answer leaves in one piece (chapter 0.10)
    answered = 0  # since the program started

    def do_GET(self) -> None:
        match self.path:
            case "/":
                self.answer(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            case "/rides":
                rides = ask("SELECT * FROM rides ORDER BY ride DESC LIMIT 5")
                self.answer(200, {"rides": rides, "answered": Door.answered + 1})
            case _:
                self.answer(404, {"error": "There is nothing here"})

    def do_POST(self) -> None:
        order = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        match self.path:
            case "/rides":
                self.answer(*new_ride(order))
            case _:
                self.answer(404, {"error": "There is nothing here"})

    def answer(
        self, status: int, body: Data | bytes, kind: str = "application/json"
    ) -> None:
        Door.answered += 1  # chapter 4.5 finds a mistake in this line
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def my_address() -> str:
    """The address of this computer in its own network."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect(("192.0.2.1", 9))  # this kind of connection sends nothing
        return str(probe.getsockname()[0])


if __name__ == "__main__":
    wifi = "wifi" in sys.argv  # also for the other devices in the same network?
    ask(TABLE)
    server = ThreadingHTTPServer(("" if wifi else "localhost", 8000), Door)
    print(f"Rides is open at http://{my_address() if wifi else 'localhost'}:8000")
    server.serve_forever()
