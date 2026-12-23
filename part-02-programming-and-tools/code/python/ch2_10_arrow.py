"""Chapter 2.10, layer 6: Arrow columns from Polars and PyArrow into Rust, without copying."""

import time
from collections.abc import Callable

import polars as pl
import pyarrow as pa  # type: ignore[import-untyped]
import ridekit

BASE = dict(zip(ridekit.CITIES, [3.25, 3.00, 3.50, 2.90, 3.10], strict=True))
PER_KM = dict(zip(ridekit.CITIES, [0.95, 0.90, 1.10, 0.85, 0.92], strict=True))


def best_ms(f: Callable[[], object], repeat: int = 5) -> float:
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        f()
        times.append((time.perf_counter() - t) * 1e3)
    return min(times)


rides = pl.read_parquet("data/rides.parquet")
city, km = rides["city"], rides["distance_km"]

# 1. Two Polars Series in, an Arrow column out, wrapped back into a Polars Series
result = ridekit.fare_arrow(city, km)
fares = pl.Series(result)
print(f"1. Polars exports the city column as Arrow type {pa.chunked_array(city).type}")
print(
    f"   fare_arrow returned {type(result).__name__}; as a Series: {fares.dtype}, {fares.len():,} values"
)
expected = rides.select(
    pl.col("city").replace_strict(BASE)
    + pl.col("city").replace_strict(PER_KM) * pl.col("distance_km")
).to_series()
print(
    f"   largest gap to the same fare as a Polars expression: {(fares - expected).abs().max()!r}"
)

# 2. No copy on the way in: Rust reads the numbers where Polars keeps them
print(
    f"2. address of the distances: Polars via NumPy view {km.to_numpy().ctypes.data:#x}"
)
print(
    f"                             seen by Rust          {ridekit.values_address(km):#x}"
)
pa_km = km.to_arrow()
print(
    f"   through PyArrow: buffer {pa_km.buffers()[1].address:#x}, seen by Rust {ridekit.values_address(pa_km):#x}"
)

# 3. Missing values travel as Arrow nulls; a bad value is an error
small = ridekit.fare_arrow(
    pl.Series(["Lisbon", None, "Porto"]), pl.Series([1.0, 2.0, None])
)
print(f"3. with nulls: {pl.Series(small).to_list()}")
try:
    ridekit.fare_arrow(pa.array(["Paris"]), pa.array([1.0]))
except ValueError as err:
    print(f"   PyArrow input with an unknown city: ValueError: {err}")

# 4. Speed for a million rides
print("4. best of 5:")
print(
    f"   Polars expression (replace_strict)   {best_ms(lambda: rides.select(pl.col('city').replace_strict(BASE) + pl.col('city').replace_strict(PER_KM) * pl.col('distance_km'))):6.1f} ms"
)
print(
    f"   Rust fare_arrow, back to a Series    {best_ms(lambda: pl.Series(ridekit.fare_arrow(city, km))):6.1f} ms"
)
