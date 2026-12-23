"""Chapter 2.4: long and wide tables, in pandas and Polars."""

import polars as pl

rides = pl.read_parquet("data/rides.parquet")

# Long ("tidy") table: one row per day and city
long = (
    rides.filter(pl.col("city").is_in(["Lisbon", "Madrid", "Porto"]))
    .with_columns(day=pl.col("start").dt.date())
    .group_by("day", "city")
    .agg(revenue=pl.col("fare_eur").sum().round(0))
    .sort("day", "city")
)
print("1. long:", long.shape)
print(long.head(6))

# Wide table: one row per day, one column per city
wide = long.pivot(on="city", index="day", values="revenue").sort("day")
print("2. wide:", wide.shape)
print(wide.head(2))

# Back to long: unpivot (Polars) / melt (pandas)
back = wide.unpivot(index="day", variable_name="city", value_name="revenue").sort(
    "day", "city"
)
print("3. unpivot gives back the long table:", back.equals(long.select(back.columns)))

# The same pair of operations in pandas
long_pd = long.to_pandas()
wide_pd = long_pd.pivot(index="day", columns="city", values="revenue")
back_pd = wide_pd.reset_index().melt(
    id_vars="day", var_name="city", value_name="revenue"
)
print("4. pandas pivot shape", wide_pd.shape, "| melt shape", back_pd.shape)
print("   wide is handy for comparing cities day by day; correlation of daily revenue:")
print(wide_pd.corr().round(3).to_string())
print("5. pandas types after the round trip:", dict(back_pd.dtypes.astype(str)))
