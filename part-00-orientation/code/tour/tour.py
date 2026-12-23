"""One ride through the whole stack: from a tap on a phone to a better promise for the
next rider. Run it with: uv run python tour.py"""

import http.client
import json
import random
import shutil
import time
from pathlib import Path

import duckdb
import numpy as np

import pipeline
from service import FARES, Data, Service, serve

RIDES = 1000
FOLDER = Path("data")
ORDER = {"city": "Lisbon", "from": [3.0, 4.0], "to": [5.0, 6.5]}


class App:
    """The phone of a rider. All that it knows about Rides is an address."""

    def __init__(self, port: int) -> None:
        self.line = http.client.HTTPConnection("127.0.0.1", port)
        self.waits: list[float] = []

    def send(self, path: str, body: Data, key: str = "") -> tuple[int, Data]:
        clock = time.perf_counter()
        headers = {"Content-Type": "application/json", "Idempotency-Key": key}
        self.line.request("POST", path, json.dumps(body), headers)
        answer = self.line.getresponse()
        data = json.loads(answer.read())
        self.waits.append(1000 * (time.perf_counter() - clock))
        return answer.status, data


def real_minutes(km: float, dice: random.Random) -> float:
    """How long a ride really takes. The same rule makes the rides of Parts II and III."""
    return round(km * dice.uniform(2, 4) + dice.uniform(2, 6), 1)


def other_riders(app: App, dice: random.Random) -> None:
    for i in range(RIDES - 1):
        city = dice.choices(list(FARES), [30, 15, 35, 10, 10])[0]
        ends = [[round(dice.uniform(0, 12), 1) for _ in range(2)] for _ in range(2)]
        order = {"city": city, "from": ends[0], "to": ends[1]}
        _, ride = app.send("/rides", order, f"other-{i}")
        minutes = real_minutes(ride["km"], dice)
        app.send(f"/rides/{ride['ride']}/finish", {"minutes": minutes})


def main() -> None:
    shutil.rmtree(FOLDER, ignore_errors=True)
    FOLDER.mkdir()
    dice = random.Random(42)
    service = Service(FOLDER)
    app = App(serve(service).server_port)
    log = FOLDER / "events.jsonl"
    warehouse = duckdb.connect(FOLDER / "warehouse.duckdb")

    print("1 APP. Ana taps, and her phone sends:")
    print("   ", json.dumps(ORDER))

    status, ride = app.send("/rides", ORDER, "ana-1")
    print(f"2 SERVICE. It answers with status {status}:")
    print("   ", json.dumps(ride))
    status, again = app.send("/rides", ORDER, "ana-1")
    print(f"    The phone asks again: status {status}, still ride {again['ride']}")
    status, refusal = app.send("/rides", {**ORDER, "city": "Paris"}, "ana-2")
    print(f"    A ride in Paris: status {status}, {refusal['error']}")
    minutes = real_minutes(ride["km"], dice)
    app.send(f"/rides/{ride['ride']}/finish", {"minutes": minutes})
    print(f"    Ana arrives after {minutes} minutes. Promised: {ride['promised']}")

    print("3 DATABASE. One row for the ride, and two events in the outbox:")
    print("   ", dict(service.db.execute("SELECT * FROM rides").fetchone()))

    other_riders(app, dice)
    sent = pipeline.relay(service.db, log, crash=True)
    print(f"4 EVENTS. After {RIDES} rides the relay sends {sent} events, and crashes")
    sent += pipeline.relay(service.db, log)
    print(f"    It starts again and repeats them: {sent} lines in the log. The first:")
    print("   ", log.open().readline().strip())
    papers = pipeline.receipts(log)
    print(f"    The receipt service writes {len(papers)} receipts. {papers[1]}")

    failed = pipeline.load(log, FOLDER / "lake", warehouse)
    events = warehouse.execute("SELECT count(*) FROM events").fetchall()[0][0]
    print(f"5 DATA PLATFORM. {sent} lines hold {events} events. Failed tests: {failed}")
    fact = "SELECT to_json(f) FROM fact_ride f WHERE ride = 1"
    print("   ", warehouse.execute(fact).fetchall()[0][0])

    print("6 ANALYTICS. The dashboard of the next morning:")
    print(warehouse.sql(pipeline.DASHBOARD))

    model, late = pipeline.train(warehouse)
    print("7 MODEL. How long does a ride take?")
    print(f"    Learned: {model['start']:.2f} minutes + {model['per_km']:.2f} per km")
    for name, gap in late.items():
        print(f"    {name:7} is off by {np.abs(gap).mean():.1f} minutes on average")

    service.model = model
    _, tomorrow = app.send("/rides", ORDER, "ana-3")
    print("8 BACK TO THE APP. Ana takes the same ride again:")
    print(f"    Promised: {tomorrow['promised']} minutes, not {ride['promised']}")

    own = [line["ms"] for line in service.log]
    refused = sum(line["status"] >= 400 for line in service.log)
    print(f"9 OPERATIONS. {len(own)} requests, {refused} refused")
    print(f"    The service needs {np.median(own):.2f} ms for a typical request")
    print(f"    The phone waits {np.median(app.waits):.2f} ms")


if __name__ == "__main__":
    clock = time.perf_counter()
    main()
    print(f"\nThe whole tour took {time.perf_counter() - clock:.1f} seconds")
