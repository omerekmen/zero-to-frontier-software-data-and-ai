"""Chapter 2.4: CSV against Parquet, in pandas and in Polars."""

import time
from collections.abc import Callable
from pathlib import Path

import pandas as pd
import polars as pl


def best_s(work: Callable[[], object], repeats: int = 3) -> float:
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        work()
        best = min(best, time.perf_counter() - start)
    return best


csv, parquet = Path("data/rides.csv"), Path("data/rides.parquet")
print(
    f"1. size on disk: CSV {csv.stat().st_size / 1e6:.1f} MB, Parquet {parquet.stat().st_size / 1e6:.1f} MB"
)

print("2. read all 8 columns of 1,000,000 rows (best of 3):")
for name, work in [
    ("pandas read_csv", lambda: pd.read_csv(csv)),
    ("pandas read_parquet", lambda: pd.read_parquet(parquet)),
    ("Polars read_csv", lambda: pl.read_csv(csv)),
    ("Polars read_parquet", lambda: pl.read_parquet(parquet)),
]:
    print(f"   {name:<22} {best_s(work) * 1000:7.0f} ms")

print("3. read 2 columns only:")
cols = ["city", "fare_eur"]
print(
    f"   pandas read_parquet    {best_s(lambda: pd.read_parquet(parquet, columns=cols)) * 1000:7.0f} ms"
)
print(
    f"   Polars read_parquet    {best_s(lambda: pl.read_parquet(parquet, columns=cols)) * 1000:7.0f} ms"
)
print(
    f"   pandas read_csv        {best_s(lambda: pd.read_csv(csv, usecols=cols)) * 1000:7.0f} ms"
)

print("4. what each format remembers about types (pandas):")
from_csv = pd.read_csv(csv, nrows=1000)
from_parquet = pd.read_parquet(parquet)
for col in ["start", "rating"]:
    print(
        f"   {col:<7} CSV -> {from_csv[col].dtype!s:<8} Parquet -> {from_parquet[col].dtype}"
    )
