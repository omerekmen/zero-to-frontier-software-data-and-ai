"""Chapter 2.11: a copy of the rides with known faults, for the data validation layer."""

import polars as pl

rides = pl.read_csv("data/rides.csv", try_parse_dates=True)
row = pl.int_range(pl.len())
bad = rides.with_columns(
    pl.when(row < 3)
    .then(-pl.col("distance_km"))
    .otherwise("distance_km")
    .alias("distance_km"),
    pl.when(row.is_between(10, 11))
    .then(pl.lit("Lisbn"))
    .otherwise("city")
    .alias("city"),
    pl.when(row == 20).then(pl.lit(21)).otherwise("ride_id").alias("ride_id"),
    pl.when(row.is_between(30, 33)).then(pl.lit(7)).otherwise("rating").alias("rating"),
    pl.when(row == 40)
    .then(pl.datetime(2025, 12, 31, 23, 59))
    .otherwise("start")
    .alias("start"),
)
bad.write_csv("data/rides_corrupt.csv")
print("planted: 3 negative distances, 2 unknown cities, 1 duplicated id (2 rows),")
print("         4 ratings of 7, 1 start before 2026")
