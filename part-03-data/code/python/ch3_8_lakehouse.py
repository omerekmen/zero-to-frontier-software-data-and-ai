"""Chapter 3.8, layer 3: a star schema, and a table with versions, time travel and safe commits."""

import shutil
import time
from datetime import date
from pathlib import Path

import duckdb
import polars as pl

from ch3_8_table import Conflict, Table

LAKE = Path("data/lake")
shutil.rmtree(LAKE, ignore_errors=True)
LAKE.mkdir(parents=True)
con = duckdb.connect()
rides = pl.read_parquet("data/rides.parquet")
cities = pl.read_csv("data/cities.csv")


def best_of(runs: int, query: str) -> float:
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        con.execute(query).fetchall()
        times.append(time.perf_counter() - t0)
    return min(times)


# 1. A star schema: one fact table of events, small dimension tables describing them
day = pl.col("start").dt.date()
dim_city = cities.with_row_index("city_key")
dim_date = (
    pl.DataFrame(
        {"date": pl.date_range(date(2026, 1, 1), date(2026, 3, 31), eager=True)}
    )
    .with_columns(date_key=pl.col("date").dt.strftime("%Y%m%d").cast(pl.Int32))
    .with_columns(
        weekday=pl.col("date").dt.strftime("%A"), month=pl.col("date").dt.month()
    )
)
fact = rides.join(dim_city.select("city", "city_key"), on="city").select(
    "ride_id",
    date_key=day.dt.strftime("%Y%m%d").cast(pl.Int32),
    city_key="city_key",
    start="start",
    distance_km="distance_km",
    duration_min="duration_min",
    fare_eur="fare_eur",
    payment="payment",
    rating="rating",
)
wide = rides.join(cities, on="city").join(
    dim_date, left_on=day, right_on="date", how="left"
)
for name, df in [("fact", fact), ("dim_city", dim_city), ("dim_date", dim_date)]:
    df.write_parquet(LAKE / f"{name}.parquet")
wide.write_parquet(LAKE / "wide.parquet")
star_mb = sum(
    (LAKE / f"{n}.parquet").stat().st_size for n in ["fact", "dim_city", "dim_date"]
)
wide_mb = (LAKE / "wide.parquet").stat().st_size
STAR = f"""
SELECT c.country, d.weekday, round(sum(f.fare_eur)) AS revenue
FROM '{LAKE}/fact.parquet' f
JOIN '{LAKE}/dim_city.parquet' c USING (city_key)
JOIN '{LAKE}/dim_date.parquet' d USING (date_key)
GROUP BY ALL ORDER BY ALL"""
WIDE = f"""
SELECT country, weekday, round(sum(fare_eur)) AS revenue
FROM '{LAKE}/wide.parquet' GROUP BY ALL ORDER BY ALL"""
rows = con.execute(STAR).fetchall()
same = rows == con.execute(WIDE).fetchall()
revenue = {(country, weekday): eur for country, weekday, eur in rows}
print("1. revenue by country and weekday, star schema and one wide table:")
print(f"   star schema  {star_mb / 1e6:5.1f} MB  {1000 * best_of(5, STAR):5.1f} ms")
print(f"   wide table   {wide_mb / 1e6:5.1f} MB  {1000 * best_of(5, WIDE):5.1f} ms")
print(f"   same answer: {same}; Spain on Mondays {revenue['Spain', 'Monday']:,.0f} EUR")

# 2. A table that remembers: every change is a new version in the log
table = Table(LAKE / "rides")
month = pl.col("start").dt.month()
for m in [1, 2, 3]:
    table.append(rides.filter(month == m))
table.delete((pl.col("city") == "Seville") & (day == date(2026, 3, 15)))
table.compact()
print("2. version  operation  files  rows")
for v in range(table.version() + 1):
    op, live = table.entry(v)["op"], table.files(v)
    print(f"   {v:7d}  {op:<9} {len(live):6d} {table.read(v).height:9,}")

# 3. Two jobs append the first week of April at the same time
april = rides.filter(day <= date(2026, 1, 7)).with_columns(
    pl.col("start") + pl.duration(days=90), ride_id=pl.col("ride_id") + 1_000_000
)
base = table.version()
card = table.write_file(april.filter(pl.col("payment") == "card"))
cash = table.write_file(april.filter(pl.col("payment") == "cash"))
table.commit(base, [card], [], "append")
print(f"3. job A (card) commits version {base + 1}")
try:
    table.commit(base, [cash], [], "append")
except Conflict as err:
    print(f"   job B (cash) fails: {err}")
    retry = table.commit(table.version(), [cash], [], "append")
    print(f"   job B retries on top of version {retry - 1} and commits version {retry}")
now, then = table.read().height, table.read(base).height
print(f"   rows now {now:,}; rows at version {base}: {then:,}")

# 4. A job writes its file and crashes before committing; then old files are cleaned up
table.write_file(rides.head(1000))
on_disk = len(list(table.root.glob("*.parquet")))
print(f"4. after a crash: version {table.version()}, {table.read().height:,} rows")
print(f"   files on disk {on_disk}, used by the latest version {len(table.files())}")
removed = table.vacuum(keep_from=table.version())
print(f"   vacuum keeping only the latest version removes {removed} files")
try:
    table.read(0)
except FileNotFoundError:
    print("   reading version 0 now fails: its files are gone")

# 5. Ninety small daily appends against one compacted file
daily = Table(LAKE / "daily")
for d in pl.date_range(date(2026, 1, 1), date(2026, 3, 31), eager=True):
    daily.append(rides.filter(day == d))
print("5. reading the whole table and summing fares by city:")
for label in ["90 daily files", "after compaction"]:
    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        daily.read().group_by("city").agg(pl.col("fare_eur").sum())
        times.append(time.perf_counter() - t0)
    print(f"   {label:<17} {len(daily.files()):3d} files  {1000 * min(times):5.1f} ms")
    daily.compact()
