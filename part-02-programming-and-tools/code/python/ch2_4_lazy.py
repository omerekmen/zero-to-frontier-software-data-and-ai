"""Chapter 2.4: lazy queries, the plan Polars builds, and how long each approach takes."""

import csv
import time
from collections.abc import Callable

import pandas as pd
import polars as pl

PARQUET = "data/rides.parquet"
CSV = "data/rides.csv"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
COLUMNS = ["city", "start", "distance_km", "fare_eur", "payment"]

# The question: ride count and mean fare per city, card rides over 5 km in March
WANTED = (
    (pl.col("payment") == "card")
    & (pl.col("distance_km") > 5)
    & (pl.col("start").dt.month() == 3)
)
AGGS = {"rides": pl.len(), "mean_fare": pl.col("fare_eur").mean().round(2)}


def pandas_query(df: pd.DataFrame) -> pd.DataFrame:
    q = df[(df.payment == "card") & (df.distance_km > 5) & (df.start.dt.month == 3)]
    return q.groupby("city").agg(
        rides=("fare_eur", "size"), mean_fare=("fare_eur", "mean")
    )


def polars_lazy(frame: pl.LazyFrame) -> pl.DataFrame:
    return frame.filter(WANTED).group_by("city").agg(**AGGS).sort("city").collect()


def polars_eager(df: pl.DataFrame) -> pl.DataFrame:
    return df.filter(WANTED).group_by("city").agg(**AGGS).sort("city")


# 1. Nothing runs until collect(): first look at the plan the optimizer made
query = pl.scan_parquet(PARQUET).filter(WANTED).group_by("city").agg(**AGGS)
print("1. optimized plan:")
print(query.explain())
print("2. result:")
print(query.sort("city").collect())

# 3. The same question, seven ways
cases: list[tuple[str, Callable[[], pd.DataFrame | pl.DataFrame]]] = [
    ("pandas, CSV", lambda: pandas_query(pd.read_csv(CSV, parse_dates=["start"]))),
    (
        "pandas, CSV, pyarrow engine",
        lambda: pandas_query(pd.read_csv(CSV, parse_dates=["start"], engine="pyarrow")),
    ),
    ("pandas, Parquet", lambda: pandas_query(pd.read_parquet(PARQUET))),
    (
        "pandas, Parquet, 5 columns",
        lambda: pandas_query(pd.read_parquet(PARQUET, columns=COLUMNS)),
    ),
    ("Polars eager, Parquet", lambda: polars_eager(pl.read_parquet(PARQUET))),
    (
        "Polars lazy, CSV, date format",
        lambda: polars_lazy(
            pl.scan_csv(CSV).with_columns(pl.col("start").str.to_datetime(DATE_FORMAT))
        ),
    ),
    ("Polars lazy, Parquet", lambda: polars_lazy(pl.scan_parquet(PARQUET))),
]
counts = {int(fn()["rides"].sum()) for _, fn in cases}
print("3. every approach counts the same rides:", counts)


def best_ms(fn: Callable[[], object], repeat: int = 5) -> float:
    times = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return 1000 * min(times)


print("4. best of 5 runs, ms:")
rows = []
for name, fn in cases:
    ms = best_ms(fn)
    rows.append((name, round(ms, 1)))
    print(f"   {name:<30} {ms:8.1f}")
with open("ch2_4_lazy.csv", "w", newline="") as f:
    csv.writer(f).writerows([("approach", "ms"), *rows])

# 5. Date parsing dominates CSV reads when the format must be guessed
guess = best_ms(lambda: pl.read_csv(CSV, try_parse_dates=True))
given = best_ms(
    lambda: pl.read_csv(CSV).with_columns(pl.col("start").str.to_datetime(DATE_FORMAT))
)
print(f"5. Polars CSV read, date format guessed {guess:.0f} ms, given {given:.0f} ms")
