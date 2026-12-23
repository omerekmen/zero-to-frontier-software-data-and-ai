"""Chapter 3.1, layer 2: what data costs in bytes, and how the storage type changes the cost."""

import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import polars as pl

MB = 1_000_000


def timed(f: Callable[[], object], runs: int = 4) -> tuple[float, float]:
    """Fastest and slowest wall time of `runs` calls, in seconds."""
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        f()
        times.append(time.perf_counter() - t0)
    return min(times), max(times)


# 1. The same million rides on disk and in memory
csv, parquet = Path("data/rides.csv"), Path("data/rides.parquet")
rides = pl.read_csv(csv, try_parse_dates=True)
print("1. one million rides:")
print(
    f"   CSV file      {csv.stat().st_size / MB:6.1f} MB   text, one character per digit"
)
print(
    f"   Parquet file  {parquet.stat().st_size / MB:6.1f} MB   binary columns, compressed"
)
print(
    f"   in memory     {rides.estimated_size() / MB:6.1f} MB   Polars, as read from the CSV"
)
lo, hi = timed(lambda: pl.read_csv(csv, try_parse_dates=True))
print(f"   read CSV      {lo * 1000:4.0f} to {hi * 1000:4.0f} ms (4 runs)")
lo, hi = timed(lambda: pl.read_parquet(parquet))
print(f"   read Parquet  {lo * 1000:4.0f} to {hi * 1000:4.0f} ms (4 runs)")

# 2. Where the memory goes, column by column, and a smaller type for each column
smaller = rides.with_columns(
    pl.col("ride_id").cast(pl.UInt32),  # ids up to 4.29 billion
    pl.col("city").cast(pl.Enum(sorted(rides["city"].unique()))),  # five known values
    pl.col("distance_km", "duration_min", "fare_eur").cast(pl.Float32),
    pl.col("payment").cast(pl.Enum(["card", "cash"])),
    pl.col("rating").cast(pl.Int8),  # 1 to 5, or missing
)
print("2. bytes per column, as read and after choosing a smaller type:")
print(f"   {'column':<13} {'as read':<10} {'MB':>6}   {'smaller':<10} {'MB':>6}")
for col in rides.columns:
    a, b = rides[col], smaller[col]
    print(
        f"   {col:<13} {type(a.dtype).__name__:<10} {a.estimated_size() / MB:6.1f}   "
        f"{type(b.dtype).__name__:<10} {b.estimated_size() / MB:6.1f}"
    )
print(
    f"   {'total':<13} {'':<10} {rides.estimated_size() / MB:6.1f}   {'':<10} {smaller.estimated_size() / MB:6.1f}"
)

# 3. What each smaller type costs in accuracy, or does not
fare64 = rides["fare_eur"].to_numpy()
fare32 = smaller["fare_eur"].to_numpy()
print("3. what the smaller types lose:")
print(
    f"   largest fare change from float64 to float32: {np.abs(fare64 - fare32.astype(np.float64)).max():.2e} euros"
)
same = (rides["city"] == smaller["city"].cast(pl.String)).all()
print(f"   city as Enum gives back the same strings: {same}")
print(f"   rating as Int8 keeps the {smaller['rating'].null_count():,} missing values")

# 4. Where a smaller type does break things
seconds = rides["start"].dt.epoch("s").to_numpy()
as32 = seconds.astype(np.float32)
print("4. where it breaks:")
print(f"   start as whole seconds: {np.unique(seconds).size:,} distinct values")
print(
    f"   the same seconds as float32: {np.unique(as32).size:,} distinct values, steps of {np.spacing(as32[0]):.0f} s"
)
small = np.array([100, 120], dtype=np.int8)
print(
    f"   int8 [100, 120] + [100, 120] = {(small + small).tolist()}, because int8 stops at 127"
)
