"""Chapter 3.2, layer 3: how storage layout decides what a query has to read."""

import shutil
import sqlite3
import time
from collections.abc import Callable
from pathlib import Path

import duckdb
import numpy as np
import polars as pl
import pyarrow.parquet as pq  # type: ignore[import-untyped]


def timed(f: Callable[[], object], runs: int = 4) -> str:
    """Fastest to slowest wall time of `runs` calls, in milliseconds."""
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        f()
        times.append((time.perf_counter() - t0) * 1000)
    return f"{min(times):7.1f} to {max(times):7.1f} ms"


rides = pl.read_parquet("data/rides.parquet")

# 1. Parquet splits a file into row groups and stores min and max of every column in each
layouts = {
    "as generated": rides,
    "sorted by city": rides.sort("city", "start"),
}
print(
    "1. row groups that might contain city = 'Seville', judged from their min and max:"
)
for name, df in layouts.items():
    path = f"data/rides_{name.replace(' ', '_')}.parquet"
    df.write_parquet(path, row_group_size=100_000, statistics=True)
    meta = pq.ParquetFile(path).metadata
    col = meta.schema.names.index("city")
    groups = [
        meta.row_group(i).column(col).statistics for i in range(meta.num_row_groups)
    ]
    needed = sum(1 for s in groups if s.min <= "Seville" <= s.max)
    print(
        f"   {name:<15} {meta.num_row_groups} row groups, {needed:>2} to read; first group spans {groups[0].min!r} to {groups[0].max!r}"
    )

con = duckdb.connect()
for name in layouts:
    sql = f"SELECT avg(fare_eur) FROM 'data/rides_{name.replace(' ', '_')}.parquet' WHERE city = 'Seville'"
    print(f"   DuckDB, {name:<15} {timed(lambda q=sql: con.sql(q).fetchall())}")  # type: ignore[misc]

# 2. Partitioning: one folder per value, so a filter on that column skips whole files
out = Path("data/rides_by_city")
shutil.rmtree(out, ignore_errors=True)
con.sql(
    f"COPY (SELECT * FROM 'data/rides.parquet') TO '{out}' (FORMAT parquet, PARTITION_BY (city))"
)
print("2. partitioned by city:")
for f in sorted(out.rglob("*.parquet")):
    print(f"   {f.relative_to(out)}  {f.stat().st_size / 1e6:.1f} MB")
part = f"read_parquet('{out}/*/*.parquet', hive_partitioning = true)"
seville = f"SELECT count(*), round(avg(fare_eur), 4) FROM {part} WHERE city = 'Seville'"
print(
    f"   Seville from the partitions: {con.sql(seville).fetchall()[0]}; city comes from the folder names"
)
print(f"   DuckDB, partitioned     {timed(lambda: con.sql(seville).fetchall())}")

# 3. Row store against column store: SQLite keeps each row together, DuckDB each column
db = Path("data/rides.sqlite")
db.unlink(missing_ok=True)
lite = sqlite3.connect(db)
lite.execute(
    "CREATE TABLE rides (ride_id INTEGER PRIMARY KEY, city TEXT, start TEXT, distance_km REAL,"
    " duration_min REAL, fare_eur REAL, payment TEXT, rating INTEGER)"
)
t0 = time.perf_counter()
lite.executemany(
    "INSERT INTO rides VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
    rides.with_columns(pl.col("start").cast(pl.String)).iter_rows(),
)
lite.commit()
print(
    f"3. loaded SQLite in {time.perf_counter() - t0:.1f} s, file {db.stat().st_size / 1e6:.1f} MB"
)
con.sql("CREATE TABLE rides AS SELECT * FROM 'data/rides.parquet'")
ids = np.random.default_rng(0).integers(0, 1_000_000, 1000).tolist()


def lookups_sqlite() -> None:
    for i in ids:
        lite.execute("SELECT fare_eur FROM rides WHERE ride_id = ?", (i,)).fetchone()


def lookups_duckdb() -> None:
    for i in ids:
        con.execute("SELECT fare_eur FROM rides WHERE ride_id = ?", [i]).fetchall()


agg = "SELECT city, avg(fare_eur), count(*) FROM rides GROUP BY city"
print(
    f"   1,000 lookups by id: SQLite {timed(lookups_sqlite)}   DuckDB {timed(lookups_duckdb)}"
)
print(
    f"   average fare by city: SQLite {timed(lambda: lite.execute(agg).fetchall())}   DuckDB {timed(lambda: con.sql(agg).fetchall())}"
)
a_lite, a_duck = sorted(lite.execute(agg).fetchall()), sorted(con.sql(agg).fetchall())
close = all(
    x[0] == y[0] and abs(x[1] - y[1]) < 1e-12 and x[2] == y[2]
    for x, y in zip(a_lite, a_duck, strict=True)
)
print(f"   both give the same answers: {close}")
lite.close()
