"""The Rides service in miniature. It takes a request, names a price and a time, finds a
driver, and stores the ride together with its event. SQLite stands in for PostgreSQL,
and a dictionary for Redis."""

import json
import math
import random
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

type Data = dict[str, Any]

FARES = {  # euros at the start, and for every kilometre
    "Lisbon": (3.25, 0.95),
    "Porto": (3.00, 0.90),
    "Madrid": (3.50, 1.10),
    "Seville": (2.90, 0.85),
    "Valencia": (3.10, 0.92),
}
TABLES = """
CREATE TABLE rides (ride INTEGER PRIMARY KEY, key TEXT UNIQUE, city TEXT, km REAL,
                    fare REAL, driver INTEGER, promised REAL, minutes REAL);
CREATE TABLE outbox (event INTEGER PRIMARY KEY, body TEXT, sent INTEGER DEFAULT 0);
"""


class Service:
    def __init__(self, folder: Path) -> None:
        self.db = sqlite3.connect(folder / "rides.db", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(TABLES)
        self.lock = threading.Lock()
        self.model: Data = {"name": "30 km/h", "start": 0.0, "per_km": 2.0}
        self.log: list[Data] = []
        dice = random.Random(0)
        self.drivers = {  # where 20 drivers wait in each city, on a map of 12 by 12 km
            city: {
                20 * i + k: [dice.uniform(0, 12), dice.uniform(0, 12)]
                for k in range(20)
            }
            for i, city in enumerate(FARES)
        }

    def request(self, key: str, order: Data) -> tuple[int, Data]:
        """A rider wants to go somewhere. The phone made up the `key` for this one tap."""
        with self.lock, self.db:  # all of this is stored together, or nothing of it
            if ride := self.find(key):
                return 200, ride  # the phone has asked before
            if order["city"] not in FARES:
                return 422, {"error": "Rides does not drive in this city"}
            km = round(1.3 * math.dist(order["from"], order["to"]), 2)  # streets bend
            start, per_km = FARES[order["city"]]
            fare = round(start + per_km * km, 2)
            promised = round(self.model["start"] + self.model["per_km"] * km, 1)
            self.db.execute(
                "INSERT INTO rides (key, city, km, fare, driver, promised) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (key, order["city"], km, fare, self.nearest(order), promised),
            )
            ride = self.find(key)
            self.publish("requested", ride)
            return 201, ride

    def finish(self, ride: int, minutes: float) -> tuple[int, Data]:
        """The rider has arrived."""
        query = "UPDATE rides SET minutes = ? WHERE ride = ?"
        with self.lock, self.db:
            self.db.execute(query, (minutes, ride))
            self.publish("finished", {"ride": ride, "minutes": minutes})
            return 200, {"ride": ride}

    def publish(self, kind: str, body: Data) -> None:
        """Puts an event next to the data, in the same transaction: an outbox."""
        event = json.dumps({"kind": kind, **body})
        self.db.execute("INSERT INTO outbox (body) VALUES (?)", (event,))

    def find(self, key: str) -> Data:
        query = "SELECT ride, city, km, fare, driver, promised FROM rides WHERE key = ?"
        return dict(self.db.execute(query, (key,)).fetchone() or {})

    def nearest(self, order: Data) -> int:
        """Sends the nearest driver, who then waits where the ride ends."""
        places = self.drivers[order["city"]]
        driver = min(places, key=lambda d: math.dist(places[d], order["from"]))
        places[driver] = order["to"]
        return driver


def serve(service: Service, one_piece: bool = True) -> ThreadingHTTPServer:
    """Opens the service to the network, on a free port of this computer."""

    class Door(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        wbufsize = -1 if one_piece else 0  # waiting.py shows why

        def do_POST(self) -> None:
            clock = time.perf_counter()
            key = self.headers["Idempotency-Key"]
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            match self.path.split("/")[1:]:
                case ["rides"]:
                    status, answer = service.request(key, body)
                case ["rides", ride, "finish"]:
                    status, answer = service.finish(int(ride), body["minutes"])
                case _:
                    status, answer = 404, {"error": "There is nothing here"}
            data = json.dumps(answer).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            spent = 1000 * (time.perf_counter() - clock)
            service.log.append({"path": self.path, "status": status, "ms": spent})

        def log_message(self, *_: object) -> None:
            """Off, because the service keeps its own log."""

    server = ThreadingHTTPServer(("127.0.0.1", 0), Door)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
