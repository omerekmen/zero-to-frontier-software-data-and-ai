"""Chapter 2.4: joins, the row counts they produce, and the duplicate-key trap."""

from typing import Literal

import pandas as pd
import polars as pl

rides = pl.read_parquet("data/rides.parquet")
cities = pl.read_csv("data/cities.csv")

# 1. Join types on a small example: one ride is in a city with no tariff
left = pl.DataFrame(
    {"ride_id": [1, 2, 3, 4], "city": ["Lisbon", "Madrid", "Faro", "Madrid"]}
)
right = cities.select("city", "base_fare_eur")
hows: list[Literal["inner", "left", "full", "semi", "anti"]] = [
    "inner",
    "left",
    "full",
    "semi",
    "anti",
]
for how in hows:
    out = left.join(right, on="city", how=how, coalesce=True if how == "full" else None)
    print(
        f"1. {how:<5} join: {out.height} rows, cities {sorted(out['city'].drop_nulls().to_list())}"
    )

# 2. Many rides to one city: attach tariffs and check the fares
joined = rides.join(cities, on="city", how="left", validate="m:1")
expected = pl.col("base_fare_eur") + pl.col("per_km_eur") * pl.col("distance_km")
residual = joined.select(pl.col("fare_eur") - expected).to_series().to_numpy()
print(f"2. joined {joined.height:,} rows x {joined.width} columns")
print(
    f"   fare minus tariff: mean {residual.mean():.3f}, std {residual.std(ddof=1):.3f} euros"
)

# 3. The trap: a duplicated key on the 'one' side multiplies rows silently
dup = pl.concat([cities, cities.filter(pl.col("city") == "Madrid")])
exploded = rides.join(dup, on="city", how="left")
print(
    f"3. with Madrid listed twice: {exploded.height:,} rows instead of {rides.height:,}"
)
try:
    rides.join(dup, on="city", how="left", validate="m:1")
except pl.exceptions.ComputeError as err:
    print("   Polars validate='m:1':", str(err).splitlines()[0])
try:
    rides.to_pandas().merge(
        dup.to_pandas(), on="city", how="left", validate="many_to_one"
    )
except pd.errors.MergeError as err:
    print("   pandas validate='many_to_one':", str(err).splitlines()[0])

# 4. Same join in pandas, with an indicator column for unmatched rows
m = left.to_pandas().merge(right.to_pandas(), on="city", how="left", indicator=True)
print("4. pandas left merge with indicator:")
print(m.to_string(index=False))
