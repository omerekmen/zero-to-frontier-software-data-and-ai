"""Loading the rides and checking them before any model sees them."""

import hashlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import polars as pl

CITIES = ("Lisbon", "Porto", "Madrid", "Seville", "Valencia")
SCHEMA: dict[str, pl.DataType | type[pl.DataType]] = {
    "ride_id": pl.Int64,
    "city": pl.String,
    "start": pl.Datetime("us"),
    "distance_km": pl.Float64,
    "duration_min": pl.Float64,
    "fare_eur": pl.Float64,
    "payment": pl.String,
    "rating": pl.Int64,
}


def load_rides(path: Path) -> pl.DataFrame:
    """Read the CSV with an explicit schema, so a changed file fails here, not later."""
    return pl.read_csv(path, schema=SCHEMA)


def sha256_of(path: Path) -> str:
    """The checksum that identifies exactly which data a run used."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


@dataclass(frozen=True)
class Problem:
    rule: str
    rows: int


def validate(df: pl.DataFrame) -> list[Problem]:
    """Check every rule on every row; return the rules that some rows break, with counts."""
    rules = {
        "ride_id is unique": pl.col("ride_id").is_duplicated().not_(),
        "city is one of the five": pl.col("city").is_in(CITIES),
        "start is in the first quarter of 2026": pl.col("start").is_between(
            datetime(2026, 1, 1), datetime(2026, 4, 1), closed="left"
        ),
        "distance_km is between 0 and 200": pl.col("distance_km").is_between(0, 200, "right"),
        "duration_min is positive": pl.col("duration_min") > 0,
        "fare_eur is at least the minimum of 2.50": pl.col("fare_eur") >= 2.5,
        "payment is card or cash": pl.col("payment").is_in(["card", "cash"]),
        "rating is empty or 1 to 5": pl.col("rating").is_null() | pl.col("rating").is_between(1, 5),
    }
    # A null in a checked column fails its rule, except where the rule allows nulls.
    passed = df.select([rule.fill_null(False).alias(name) for name, rule in rules.items()])
    failing = passed.select(pl.all().not_().sum()).row(0, named=True)
    return [Problem(rule, n) for rule, n in failing.items() if n > 0]
