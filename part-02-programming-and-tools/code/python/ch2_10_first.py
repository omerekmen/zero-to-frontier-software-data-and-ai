"""Chapter 2.10, layer 2: the first Rust function called from Python."""

import inspect

import numpy as np
import polars as pl
import ridekit
from ridekit import _ridekit


def fare_py(city: str, distance_km: float) -> float:
    """The same tariff in Python, for comparison."""
    base, per_km = {
        "Lisbon": (3.25, 0.95),
        "Porto": (3.00, 0.90),
        "Madrid": (3.50, 1.10),
        "Seville": (2.90, 0.85),
        "Valencia": (3.10, 0.92),
    }[city]
    return base + per_km * distance_km


# 1. Where the module came from, and what Python sees of the Rust function
print(f"1. {_ridekit.__name__} loaded from {_ridekit.__file__.split('/')[-1]}")
print(
    f"   ridekit.fare is {type(ridekit.fare).__name__}; its doc: {ridekit.fare.__doc__!r}"
)
print(f"   signature from the compiled module: fare{inspect.signature(ridekit.fare)}")

# 2. Calling it, and what Rust errors become in Python
print(
    f"2. fare('Madrid', 10.0) = {ridekit.fare('Madrid', 10.0)}, Python: {fare_py('Madrid', 10.0)}"
)
for args in [
    ("Paris", 3.0),
    ("Porto", -1.0),
    ("Porto", float("nan")),
    ("Porto", "3 km"),
]:
    try:
        ridekit.fare(*args)  # type: ignore[arg-type]
    except (ValueError, TypeError) as err:
        print(f"   fare{args!r}: {type(err).__name__}: {err}")

# 3. The tariff against the generated fares, which add noise with a standard deviation of 0.5
rides = pl.read_csv("data/rides.csv", columns=["city", "distance_km", "fare_eur"])
expected = np.array(
    [
        ridekit.fare(c, d)
        for c, d in zip(rides["city"], rides["distance_km"], strict=True)
    ]
)
gap = rides["fare_eur"].to_numpy() - expected
print(
    f"3. 1,000,000 rides: mean gap {gap.mean():+.4f}, standard deviation {gap.std():.4f} euros"
)
