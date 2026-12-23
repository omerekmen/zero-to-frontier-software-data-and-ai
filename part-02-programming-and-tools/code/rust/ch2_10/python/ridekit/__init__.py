"""ridekit: ride-data functions written in Rust (chapter 2.10)."""

from ridekit._ridekit import (
    RunningStats,
    ema,
    fare,
    fare_arrow,
    fares,
    total_list,
    total_numpy,
    values_address,
)

CITIES = ("Lisbon", "Porto", "Madrid", "Seville", "Valencia")  # the order of the city codes

__all__ = [
    "CITIES",
    "RunningStats",
    "ema",
    "fare",
    "fare_arrow",
    "fares",
    "total_list",
    "total_numpy",
    "values_address",
]
