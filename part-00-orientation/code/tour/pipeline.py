"""What happens to a ride after the phone has its answer: events, receipts, the data
platform, a dashboard and a model. A file stands in for Kafka, and DuckDB for the
lakehouse, the warehouse and dbt."""

import json
import sqlite3
from pathlib import Path

import duckdb
import numpy as np
from sklearn.linear_model import LinearRegression

from service import Data


def relay(db: sqlite3.Connection, log: Path, crash: bool = False) -> int:
    """Copies new events from the outbox to the end of the log, then marks them as sent.
    After a crash in between it copies them again: at least once, not exactly once."""
    query = "SELECT event, body FROM outbox WHERE sent = 0 ORDER BY event"
    new = [(event, json.loads(body)) for event, body in db.execute(query)]
    with log.open("a") as end:
        for event, body in new:
            end.write(json.dumps({"event": event, **body}) + "\n")
    if not crash:
        done = [(event,) for event, _ in new]
        with db:
            db.executemany("UPDATE outbox SET sent = 1 WHERE event = ?", done)
    return len(new)


def receipts(log: Path) -> dict[int, str]:
    """A small service of its own. It reads the log, skips every event that it has seen,
    and writes a receipt for every finished ride."""
    seen: set[int] = set()
    fares: dict[int, float] = {}
    out: dict[int, str] = {}
    for line in log.open():
        event = json.loads(line)
        if event["event"] in seen:
            continue
        seen.add(event["event"])
        ride = event["ride"]
        if event["kind"] == "requested":
            fares[ride] = event["fare"]
        else:
            out[ride] = f"Ride {ride}: {fares[ride]:.2f} euros. Thank you!"
    return out


MODELS = """
CREATE OR REPLACE TABLE events AS       -- every event once
SELECT * FROM read_parquet('{lake}/*.parquet')
QUALIFY row_number() OVER (PARTITION BY event) = 1;

CREATE OR REPLACE TABLE dim_city AS     -- one row for every city
SELECT row_number() OVER (ORDER BY city) AS city_key, city
FROM (SELECT DISTINCT city FROM events WHERE kind = 'requested');

CREATE OR REPLACE TABLE fact_ride AS    -- one row for every finished ride
SELECT r.ride, c.city_key, r.km, r.fare, r.promised, f.minutes
FROM events r
JOIN events f ON f.ride = r.ride AND f.kind = 'finished'
JOIN dim_city c ON c.city = r.city
WHERE r.kind = 'requested';
"""
TESTS = {  # every query looks for bad rows, and should find none
    "twice": "SELECT ride FROM fact_ride GROUP BY ride HAVING count(*) > 1",
    "missing": "SELECT ride FROM fact_ride WHERE fare IS NULL OR minutes IS NULL",
    "impossible": "SELECT ride FROM fact_ride WHERE fare < 2.5 OR fare > 500",
}
DASHBOARD = """
SELECT city, count(*) AS rides, round(sum(fare), 2) AS euros,
       round(avg(minutes - promised), 1) AS minutes_late
FROM fact_ride JOIN dim_city USING (city_key)
GROUP BY city ORDER BY rides DESC
"""


def load(log: Path, lake: Path, warehouse: duckdb.DuckDBPyConnection) -> list[str]:
    """The job of every night: the log into the lake, the lake into tables, then the
    tests. It returns the names of the tests that fail."""
    lake.mkdir(exist_ok=True)
    warehouse.execute(f"COPY (FROM read_json('{log}')) TO '{lake}/events.parquet'")
    warehouse.execute(MODELS.format(lake=lake))
    return [name for name, bad in TESTS.items() if warehouse.execute(bad).fetchall()]


def train(warehouse: duckdb.DuckDBPyConnection) -> tuple[Data, Data]:
    """Learns from the first 80% of the rides how long a ride takes. The other 20% show
    how late the riders are with the old rule and with the new model."""
    query = "SELECT km, minutes, promised FROM fact_ride ORDER BY ride"
    km, minutes, promised = np.array(warehouse.execute(query).fetchall()).T
    old = len(km) * 4 // 5
    line = LinearRegression().fit(km[:old, None], minutes[:old])
    start, per_km = float(line.intercept_), float(line.coef_[0])
    late = {
        "30 km/h": minutes[old:] - promised[old:],
        "eta-1": minutes[old:] - (start + per_km * km[old:]),
    }
    return {"name": "eta-1", "start": start, "per_km": per_km}, late
