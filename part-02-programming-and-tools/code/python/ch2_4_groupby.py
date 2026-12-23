"""Chapter 2.4: group-by, window features, and target encoding without leakage."""

import numpy as np
import polars as pl

rides = pl.read_parquet("data/rides.parquet")
pdf = rides.to_pandas()

# 1. One summary row per city, in both libraries
summary_pl = (
    rides.group_by("city")
    .agg(
        rides=pl.len(),
        mean_fare=pl.col("fare_eur").mean().round(2),
        median_km=pl.col("distance_km").median(),
        cash_share=(pl.col("payment") == "cash").mean().round(3),
    )
    .sort("city")
)
summary_pd = (
    pdf.groupby("city")
    .agg(
        rides=("ride_id", "size"),
        mean_fare=("fare_eur", "mean"),
        median_km=("distance_km", "median"),
        cash_share=("payment", lambda p: (p == "cash").mean()),
    )
    .round({"mean_fare": 2, "cash_share": 3})
)
print("1. per-city summary (Polars):")
print(summary_pl)
same = np.allclose(
    summary_pl["mean_fare"].to_numpy(), summary_pd["mean_fare"].to_numpy()
)
print("   pandas gives the same means:", same)

# 2. Window features: compare each ride with its own city, without collapsing rows
with_rel = rides.with_columns(
    fare_vs_city=(pl.col("fare_eur") / pl.col("fare_eur").mean().over("city")).round(3),
    city_rank=pl.col("fare_eur").rank("ordinal", descending=True).over("city"),
)
print("2. first rows with window features:")
print(
    with_rel.select("ride_id", "city", "fare_eur", "fare_vs_city", "city_rank").head(3)
)

# 3. Time windows: weekly revenue per city
weekly = (
    rides.sort("start")
    .group_by_dynamic("start", every="1w", group_by="city")
    .agg(revenue=pl.col("fare_eur").sum().round(0))
    .filter(pl.col("city") == "Lisbon")
    .head(3)
)
print("3. weekly revenue, Lisbon:")
print(weekly)

# 4. Target encoding a high-cardinality key, with and without leakage
rng = np.random.default_rng(7)
data = rides.select("start", "fare_eur").with_columns(
    zone=pl.Series(rng.integers(0, 200_000, rides.height))  # random: no real effect
)
cutoff = pl.datetime(2026, 3, 1)  # train on January and February, test on March
train = data.filter(pl.col("start") < cutoff)
test = data.filter(pl.col("start") >= cutoff)


def r2(pred: np.ndarray, truth: np.ndarray) -> float:
    return float(1 - ((truth - pred) ** 2).sum() / ((truth - truth.mean()) ** 2).sum())


leaky = data.group_by("zone").agg(enc=pl.col("fare_eur").mean())
honest = train.group_by("zone").agg(enc=pl.col("fare_eur").mean())
g = float(train["fare_eur"].to_numpy().mean())
m = 20  # pull zones with few rides towards the global mean
smoothed = train.group_by("zone").agg(
    enc=(pl.col("fare_eur").sum() + m * g) / (pl.len() + m)
)
truth = test["fare_eur"].to_numpy()
for name, means in [
    ("leaky (all rows)", leaky),
    ("honest (train only)", honest),
    ("honest and smoothed", smoothed),
]:
    pred = test.join(means, on="zone", how="left")["enc"].fill_null(g).to_numpy()
    print(f"4. zone encoding, {name:<20} test R^2 = {r2(pred, truth):+.3f}")
print(f"   train rows {train.height:,}, test rows {test.height:,}, zones 200,000")
