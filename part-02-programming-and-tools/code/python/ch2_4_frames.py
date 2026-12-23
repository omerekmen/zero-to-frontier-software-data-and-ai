"""Chapter 2.4: the same table steps in pandas and in Polars."""

import pandas as pd
import polars as pl

pd.set_option("display.width", 120)
pl.Config.set_tbl_width_chars(120)

# Load the same file with both libraries
pdf = pd.read_parquet("data/rides.parquet")
plf = pl.read_parquet("data/rides.parquet")
print("1. shape:", pdf.shape, "|", plf.shape)
print("   pandas dtypes:", dict(pdf.dtypes.astype(str)))
print("   Polars schema:", dict(plf.schema))

# Select, filter, derive and sort: long Madrid rides, fastest first
print("2. pandas:")
fast_pd = (
    pdf.loc[
        (pdf["city"] == "Madrid") & (pdf["distance_km"] > 10),
        ["ride_id", "distance_km", "duration_min"],
    ]
    .assign(speed_kmh=lambda d: d["distance_km"] / (d["duration_min"] / 60))
    .sort_values("speed_kmh", ascending=False)
    .head(3)
)
print(fast_pd.to_string(index=False))

print("   Polars:")
fast_pl = (
    plf.filter((pl.col("city") == "Madrid") & (pl.col("distance_km") > 10))
    .select("ride_id", "distance_km", "duration_min")
    .with_columns(speed_kmh=pl.col("distance_km") / (pl.col("duration_min") / 60))
    .sort("speed_kmh", descending=True)
    .head(3)
)
print(fast_pl)

# Summary statistics
print("3. fare_eur, pandas describe():")
print(pdf["fare_eur"].describe().round(2).to_string())
print("   rides per city, Polars:")
print(plf["city"].value_counts().sort("city"))
