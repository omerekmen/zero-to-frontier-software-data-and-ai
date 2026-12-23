"""Chapter 2.10, layer 3: what crossing between Python and Rust costs."""

import time
from collections.abc import Callable

import numpy as np
import polars as pl
import ridekit

TARIFF = {
    "Lisbon": (3.25, 0.95),
    "Porto": (3.00, 0.90),
    "Madrid": (3.50, 1.10),
    "Seville": (2.90, 0.85),
    "Valencia": (3.10, 0.92),
}


def fare_py(city: str, distance_km: float) -> float:
    base, per_km = TARIFF[city]
    return base + per_km * distance_km


def best_ms(f: Callable[[], object], repeat: int = 5) -> float:
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        f()
        times.append((time.perf_counter() - t) * 1e3)
    return min(times)


rides = pl.read_csv("data/rides.csv", columns=["city", "distance_km"])
n = rides.height
cities, km_list = rides["city"].to_list(), rides["distance_km"].to_list()
km = rides["distance_km"].to_numpy()
code_of = {c: i for i, c in enumerate(ridekit.CITIES)}
codes = rides["city"].replace_strict(code_of, return_dtype=pl.Int64).to_numpy()
base = np.array([TARIFF[c][0] for c in ridekit.CITIES])
per_km = np.array([TARIFF[c][1] for c in ridekit.CITIES])


def report(label: str, ms: float) -> None:
    print(f"   {label:<34} {ms:7.1f} ms  {ms * 1e6 / n:6.1f} ns per ride")


# 1. One call per ride, from a Python loop
print(f"1. one call per ride, {n:,} rides, best of 5:")
pairs = list(zip(cities, km_list, strict=True))
report("loop doing nothing", best_ms(lambda: [None for c, d in pairs]))
report("Python function", best_ms(lambda: [fare_py(c, d) for c, d in pairs]))
report(
    "Rust function (ridekit.fare)",
    best_ms(lambda: [ridekit.fare(c, d) for c, d in pairs]),
)

# 2. One call for all rides
print("2. one call for all rides:")
report(
    "NumPy indexing and arithmetic",
    best_ms(lambda: base[codes] + per_km[codes] * km),
)
report("Rust (ridekit.fares)", best_ms(lambda: ridekit.fares(codes, km)))
gap = np.abs(ridekit.fares(codes, km) - (base[codes] + per_km[codes] * km)).max()
print(f"   largest difference between the two: {gap}")

# 3. Getting a million floats across: a Python list must be converted, a NumPy array is read in place
print("3. summing the distances:")
report("Python sum(list)", best_ms(lambda: sum(km_list)))
report("Rust total_list(list), copies", best_ms(lambda: ridekit.total_list(km_list)))
report("NumPy km.sum()", best_ms(lambda: km.sum()))
report("Rust total_numpy(array), no copy", best_ms(lambda: ridekit.total_numpy(km)))
print(
    f"   sums: {sum(km_list):.2f}, {ridekit.total_list(km_list):.2f}, {km.sum():.2f}, {ridekit.total_numpy(km):.2f}"
)
