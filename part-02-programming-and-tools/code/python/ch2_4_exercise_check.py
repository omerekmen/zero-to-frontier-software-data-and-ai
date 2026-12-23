"""Chapter 2.4: checks for the answer sketches to the exercises."""

import time

import pandas as pd
import polars as pl

rides = pl.read_parquet("data/rides.parquet")
pdf = pd.read_parquet("data/rides.parquet")

# Exercise 1: the city with the most cash rides over 10 km, in both libraries
pl_answer = (
    rides.filter((pl.col("payment") == "cash") & (pl.col("distance_km") > 10))
    .group_by("city")
    .len()
    .sort("len", descending=True)
    .row(0)
)
long_cash = pdf[(pdf.payment == "cash") & (pdf.distance_km > 10)]
pd_answer = long_cash.groupby("city").size().sort_values(ascending=False)
print(
    "1. Polars:", pl_answer, "| pandas:", (pd_answer.index[0], int(pd_answer.iloc[0]))
)

# Exercise 2: share of missing ratings per city
missing = (
    rides.group_by("city")
    .agg(missing_share=pl.col("rating").is_null().mean().round(4))
    .sort("city")
)
print("2. missing rating share:", dict(missing.iter_rows()))

# Exercise 3: the assignment that does nothing, and the fix
small = pdf.head(6).copy()
small.loc[small["rating"] == 1, "fare_eur"] = 0.0
print("3. ratings", small["rating"].tolist(), "-> fares", small["fare_eur"].tolist())

# Exercise 4: a promotions table with two rows for Lisbon
promos = pl.DataFrame(
    {"city": ["Lisbon", "Lisbon", "Madrid"], "discount": [0.10, 0.15, 0.05]}
)
naive = rides.join(promos, on="city", how="left")
per_city = promos.group_by("city").agg(pl.col("discount").max())
fixed = rides.join(per_city, on="city", how="left", validate="m:1")
print(f"4. naive join {naive.height:,} rows | one row per city first: {fixed.height:,}")

# Exercise 5: the best Madrid day, from the wide daily-revenue table
daily = (
    rides.with_columns(day=pl.col("start").dt.date())
    .group_by("day", "city")
    .agg(revenue=pl.col("fare_eur").sum().round(0))
)
wide = daily.pivot(on="city", index="day", values="revenue").sort("day")
best = wide.sort("Madrid", descending=True).select("day", "Madrid").row(0)
back = wide.unpivot(index="day", variable_name="city", value_name="revenue")
same = back.sort("day", "city").equals(daily.sort("day", "city").select(back.columns))
print("5. best Madrid day:", best, "| unpivot round trip equal:", same)

# Exercise 6: a 7-day revenue feature that only uses earlier days
feature = (
    daily.sort("city", "day")
    .with_columns(
        prev_7d=pl.col("revenue").shift(1).rolling_mean(7).over("city").round(0)
    )
    .filter(pl.col("city") == "Lisbon")
)
row = feature.filter(pl.col("day") == pl.date(2026, 1, 10)).row(0, named=True)
week = feature.filter(
    pl.col("day").is_between(pl.date(2026, 1, 3), pl.date(2026, 1, 9))
)
manual = float(week["revenue"].to_numpy().mean())
print(
    f"6. Lisbon 2026-01-10 prev_7d {row['prev_7d']:.0f} | mean of 3-9 Jan {manual:.0f}"
)

# Exercise 7: weekend filter pushed into the scan
plan = (
    pl.scan_parquet("data/rides.parquet")
    .filter(pl.col("start").dt.weekday() >= 6)
    .group_by("city")
    .agg(pl.len())
    .explain()
)
print(
    "7. plan line:",
    next(line.strip() for line in plan.splitlines() if "SELECTION" in line),
)

# Exercise 8: memory against file size, and a read-time estimate
mem_mb = pdf.memory_usage(deep=True).sum() / 1e6
times = []
for _ in range(3):
    t0 = time.perf_counter()
    pd.read_csv("data/rides.csv")
    times.append(time.perf_counter() - t0)
csv_s = min(times)
rate = 55.5 / csv_s
print(f"8. pandas in memory {mem_mb:.0f} MB for a 55.5 MB CSV ({mem_mb / 55.5:.1f}x)")
print(f"   CSV read rate {rate:.0f} MB/s -> 50 GB in {50_000 / rate / 60:.0f} min")
