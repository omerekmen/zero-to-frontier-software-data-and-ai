"""Chapter 3.3, layer 3: the cleaning steps as one function that reports what it changed and can run twice."""

import json
from pathlib import Path

import polars as pl

CITY = {
    "lisbon": "Lisbon", "lisboa": "Lisbon", "madrid": "Madrid", "porto": "Porto", "oporto": "Porto",
    "seville": "Seville", "sevilla": "Seville", "valencia": "Valencia", "valència": "Valencia",
}  # fmt: skip
PAYMENT = {"card": "card", "credit card": "card", "cash": "cash"}
CITIES, PAYMENTS = pl.Enum(sorted(set(CITY.values()))), pl.Enum(["card", "cash"])
TARIFFS = pl.read_csv("data/cities.csv").with_columns(pl.col("city").cast(CITIES))
MAX_KM, MIN_KMH, MAX_KMH, FARE_UNKNOWN, MAX_FARE_GAP = 100, 1, 150, 999.99, 25


def clean_rides(raw: pl.DataFrame) -> tuple[pl.DataFrame, dict[str, int]]:
    """Clean raw rides. Never changes `raw`; returns the clean frame and a count of every change."""
    report = {"rows in": raw.height}
    df = raw.with_columns(
        pl.col("city")
        .cast(pl.String)
        .str.normalize("NFC")
        .str.strip_chars()
        .str.to_lowercase(),
        pl.col("payment").cast(pl.String).str.strip_chars().str.to_lowercase(),
    )
    unknown = sorted(set(df["city"].unique()) - set(CITY)) + sorted(
        set(df["payment"].unique()) - set(PAYMENT)
    )
    if unknown:  # a label nobody has mapped yet: stop, rather than guess
        raise ValueError(f"unmapped labels: {unknown}")
    for col, table in [("city", CITY), ("payment", PAYMENT)]:
        rewritten = raw[col].cast(pl.String) != df[col].replace_strict(table)
        report[f"{col} labels rewritten"] = int(rewritten.sum())
    df = df.with_columns(
        pl.col("city").replace_strict(CITY).cast(CITIES),
        pl.col("payment").replace_strict(PAYMENT).cast(PAYMENTS),
    )

    n = df.height
    df = df.unique(maintain_order=True)
    report["exact duplicates removed"] = n - df.height
    keys = ["city", "distance_km", "fare_eur", "payment"]
    gap = pl.col("start").diff().dt.total_seconds().over(keys, order_by="start")
    n = df.height
    df = df.sort("start").filter(gap.is_null() | (gap > 60))
    report["near duplicates removed"] = n - df.height

    gps = pl.col("distance_km") > MAX_KM
    report["distances in metres repaired"] = df.select(gps.sum()).item()
    df = df.with_columns(
        pl.when(gps).then(pl.col("distance_km") / 1000).otherwise(pl.col("distance_km"))
    )
    speed = pl.col("distance_km") / (pl.col("duration_min") / 60)
    report["durations in seconds repaired"] = df.select((speed < MIN_KMH).sum()).item()
    report["durations in hours repaired"] = df.select((speed > MAX_KMH).sum()).item()
    df = df.with_columns(
        pl.when(speed < MIN_KMH).then(pl.col("duration_min") / 60)
        .when(speed > MAX_KMH).then(pl.col("duration_min") * 60)
        .otherwise(pl.col("duration_min"))
    )  # fmt: skip
    tariff = pl.col("base_fare_eur") + pl.col("per_km_eur") * pl.col("distance_km")
    bad_fare = (pl.col("fare_eur") == FARE_UNKNOWN) | (
        (pl.col("fare_eur") - tariff).abs() > MAX_FARE_GAP
    )
    df = df.join(TARIFFS, on="city", how="left")
    report["fares set to missing"] = df.select(bad_fare.sum()).item()
    df = df.with_columns(
        pl.when(bad_fare).then(None).otherwise(pl.col("fare_eur")).alias("fare_eur")
    )
    # Keep the fact that a rating is missing: unhappy riders skip the rating more often
    df = df.drop("country", "base_fare_eur", "per_km_eur").with_columns(
        pl.col("rating").cast(pl.Int8), rating_missing=pl.col("rating").is_null()
    )
    report["rows out"] = df.height
    return df.sort("ride_id"), report


raw = pl.read_csv("data/dirty_rides.csv", try_parse_dates=True)
clean, report = clean_rides(raw)
print("1. cleaning report:")
for step, count in report.items():
    print(f"   {step:<30} {count:>8,}")
clean.write_parquet("data/clean_rides.parquet")
Path("data/clean_report.json").write_text(json.dumps(report, indent=2))

# 2. Running it again on its own output must change nothing
again, report2 = clean_rides(clean.drop("rating_missing"))
changes = {k: v for k, v in report2.items() if k not in ("rows in", "rows out") and v}
print(
    f"2. second run: changes {changes or 'none'}; output identical: {again.equals(clean)}"
)

# 3. Scored against the answer key
truth = pl.read_parquet("data/dirty_truth.parquet")
scored = clean.join(truth, on="ride_id", how="left")
print(
    f"3. {clean.height:,} rows for {truth.height:,} rides; ride_ids unique: {clean['ride_id'].is_unique().all()}"
)
for col in ["city", "payment"]:
    right = (scored[col].cast(pl.String) == scored[f"true_{col}"]).sum()
    print(f"   {col:<13} correct {right:,}")
for col in ["distance_km", "duration_min", "fare_eur"]:
    both = scored.select(pl.col(col), pl.col(f"true_{col}")).drop_nulls()
    off = ((both[col] - both[f"true_{col}"]).abs() > 0.1).sum()
    print(
        f"   {col:<13} missing {scored[col].null_count():>5,}; present and off by over 0.1: {off}"
    )
print(
    f"   rating        missing {scored['rating'].null_count():,}; the cleaning cannot recover these, only mark them"
)
