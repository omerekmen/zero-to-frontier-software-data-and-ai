"""Chapter 2.9, layer 3: the Python Polars side of src/bin/polars.rs, on the same CSV."""

import time
from typing import Literal

import polars as pl

Engine = Literal["auto", "in-memory", "streaming"]

WANTED = (
    (pl.col("payment") == "card")
    & (pl.col("distance_km") > 5)
    & (pl.col("start").dt.month() == 3)
)


def question(frame: pl.LazyFrame, engine: Engine = "auto") -> pl.DataFrame:
    aggs = {"rides": pl.len(), "mean_fare": pl.col("fare_eur").mean()}
    query = frame.filter(WANTED).group_by("city").agg(**aggs).sort("city")
    return query.collect(engine=engine)


def scan() -> pl.LazyFrame:
    return pl.scan_csv("data/rides.csv", try_parse_dates=True)


def scan_with_format() -> pl.LazyFrame:
    start = pl.col("start").str.to_datetime("%Y-%m-%d %H:%M:%S")
    return pl.scan_csv("data/rides.csv").with_columns(start)


print(question(scan()))
engines: tuple[Engine, ...] = ("auto", "in-memory", "streaming")
for engine in engines:
    for name, frame in [
        ("dates guessed", scan),
        ("date format given", scan_with_format),
    ]:
        times = []
        for _ in range(5):
            t = time.perf_counter()
            question(frame(), engine)
            times.append((time.perf_counter() - t) * 1e3)
        print(f"best of 5, {engine} engine, {name}: {min(times):.0f} ms")
print(f"Polars {pl.__version__}, {pl.thread_pool_size()} threads")
