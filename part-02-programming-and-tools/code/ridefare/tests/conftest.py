"""Shared test data: small ride tables made in memory, so tests never need the real file."""

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from ridefare.data import CITIES, SCHEMA

TARIFF = {
    "Lisbon": (3.25, 0.95),
    "Porto": (3.00, 0.90),
    "Madrid": (3.50, 1.10),
    "Seville": (2.90, 0.85),
    "Valencia": (3.10, 0.92),
}


def make_rides(n: int, seed: int = 0, noise: float = 0.5) -> pl.DataFrame:
    """Rides drawn like chapter 2.4's, with the same tariff, in the file's schema."""
    rng = np.random.default_rng(seed)
    city = rng.choice(CITIES, n)
    km = np.round(rng.lognormal(1.0, 0.6, n), 2)
    base = np.array([TARIFF[c][0] for c in city])
    per_km = np.array([TARIFF[c][1] for c in city])
    fare = np.round(np.maximum(base + per_km * km + rng.normal(0, noise, n), 2.5), 2)
    start = [
        datetime(2026, 1, 1) + timedelta(seconds=int(s)) for s in rng.integers(0, 86400 * 90, n)
    ]
    rating = [None if r == 0 else int(r) for r in rng.integers(0, 6, n)]
    return pl.DataFrame(
        {
            "ride_id": np.arange(n),
            "city": city,
            "start": start,
            "distance_km": km,
            "duration_min": np.round(km * 3 + 4, 1),
            "fare_eur": fare,
            "payment": rng.choice(["card", "cash"], n),
            "rating": rating,
        },
        schema=SCHEMA,
    )


@pytest.fixture
def rides() -> pl.DataFrame:
    return make_rides(2000)


@pytest.fixture
def rides_csv(tmp_path: Path, rides: pl.DataFrame) -> Path:
    path = tmp_path / "rides.csv"
    rides.write_csv(path)
    return path
