"""Chapter 3.3, layer 2: outliers: generic statistical rules against rules from knowing what the data means."""

import numpy as np
import polars as pl

copies = pl.read_parquet("data/dirty_copies.parquet")
truth = pl.read_parquet("data/dirty_truth.parquet")
cities = pl.read_csv("data/cities.csv")
canonical = (
    pl.col("city").str.normalize("NFC").str.strip_chars().str.to_lowercase()
    .replace({"lisboa": "lisbon", "oporto": "porto", "sevilla": "seville", "valència": "valencia"})
    .str.to_titlecase()
)  # fmt: skip
df = (
    pl.concat(
        [pl.read_csv("data/dirty_rides.csv", try_parse_dates=True), copies],
        how="horizontal",
    )
    .filter(pl.col("copy_kind") == "original")  # duplicates were the previous layer
    .with_columns(canonical)  # and so were the labels
    .join(truth, on="ride_id", how="left")
    .join(cities, on="city", how="left")
)

# 1. A first look: the largest values give the problems away
print("1. distribution of three columns:")
for col in ["distance_km", "duration_min", "fare_eur"]:
    x = df[col].drop_nulls().to_numpy()
    q = np.quantile(x, [0.5, 0.99, 0.999])
    print(
        f"   {col:<13} median {q[0]:7.2f}  99% {q[1]:7.2f}  99.9% {q[2]:8.2f}  max {x.max():9.2f}"
    )

# What is really wrong, from the answer key: the target every rule is scored against
bad = {
    "distance_km": df["gps_distance"],
    "duration_min": df["unit_duration"] | df["hours_duration"],
    "fare_eur": df["sentinel_fare"],
}


def score(name: str, flags: dict[str, pl.Series]) -> None:
    """Precision and recall of each column's flags against the injected errors."""
    for col, f in flags.items():
        f = f.fill_null(False)
        hit, n = int((f & bad[col]).sum()), int(f.sum())
        precision, recall = hit / max(n, 1), hit / int(bad[col].sum())
        print(
            f"   {name:<16} {col:<13} flagged {n:>6,}  right {hit:>4}  precision {precision:.3f}  recall {recall:.3f}"
        )


# 2. Generic rules: z-score, interquartile range, median absolute deviation
def zscore(s: pl.Series) -> pl.Series:
    return ((s - s.mean()) / s.std()).abs() > 3  # type: ignore[operator]


def iqr(s: pl.Series) -> pl.Series:
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    return (s < q1 - 1.5 * (q3 - q1)) | (s > q3 + 1.5 * (q3 - q1))  # type: ignore[operator]


def mad(s: pl.Series) -> pl.Series:
    med = s.median()
    spread = 1.4826 * (s - med).abs().median()  # type: ignore[operator]
    return ((s - med).abs() / spread) > 3.5  # type: ignore[operator]


print("2. generic rules, scored against the answer key:")
for name, rule in [
    ("z-score > 3", zscore),
    ("1.5 x IQR", iqr),
    ("MAD score > 3.5", mad),
]:
    score(name, {col: rule(df[col]) for col in bad})

# 3. Rules from what the columns mean, applied in order: distance, then duration, then fare
bad_distance = df["distance_km"] > 100  # the longest real ride in the data is 45 km
fixed_km = df.select(
    pl.when(bad_distance)
    .then(pl.col("distance_km") / 1000)
    .otherwise(pl.col("distance_km"))
).to_series()
speed = fixed_km / (df["duration_min"] / 60)  # km/h, using the repaired distance
seconds = speed < 1  # slower than 1 km/h for a whole trip: duration in seconds
hours = speed > 150  # faster than 150 km/h for a whole trip: duration in hours
tariff = df["base_fare_eur"] + df["per_km_eur"] * fixed_km
tariff_raw = df["base_fare_eur"] + df["per_km_eur"] * df["distance_km"]
sentinel = df["fare_eur"] == 999.99  # the source system's way of writing "unknown"
bad_fare = sentinel | ((df["fare_eur"] - tariff).abs() > 25)
print("3. rules from what the columns mean:")
score(
    "domain rules",
    {
        "distance_km": bad_distance,
        "duration_min": seconds | hours,
        "fare_eur": bad_fare,
    },
)
score("tariff, raw km", {"fare_eur": (df["fare_eur"] - tariff_raw).abs() > 25})
blind = bad["duration_min"] & df["distance_km"].is_null()
print(
    f"   duration errors on rides with no distance, so no speed to judge them by: {blind.sum()}"
)

legit_long = df["true_distance_km"] > 20
iqr_long = (iqr(df["distance_km"]).fill_null(False) & legit_long).sum()
rule_long = (bad_distance.fill_null(False) & legit_long).sum()
print(
    f"4. genuine rides over 20 km: {legit_long.sum()}; flagged by 1.5 x IQR {iqr_long}, by distance > 100 km {rule_long}"
)

# 5. Repair what can be repaired, and check the repair against the truth
repaired = df.with_columns(
    distance_km=fixed_km,
    duration_min=pl.when(seconds).then(pl.col("duration_min") / 60)
    .when(hours).then(pl.col("duration_min") * 60)
    .otherwise(pl.col("duration_min")),
    fare_eur=pl.when(bad_fare).then(None).otherwise(pl.col("fare_eur")),
)  # fmt: skip
for col in ["distance_km", "duration_min", "fare_eur"]:
    both = repaired.select(pl.col(col), pl.col(f"true_{col}")).drop_nulls()
    diff = (both[col] - both[f"true_{col}"]).abs()
    small = float(diff.filter(diff <= 0.1).to_numpy().max())
    print(
        f"5. {col:<13} repaired: {(diff > 0.1).sum()} of {both.height:,} still off by over 0.1; others within {small:.3f}"
    )

# 6. Implied speed before any repair, in bands, for the chart
raw_speed = (df["distance_km"] / (df["duration_min"] / 60)).drop_nulls().to_numpy()
bands = [0, 1, 3, 10, 20, 30, 150, 1000, np.inf]
counts = np.histogram(raw_speed, bins=bands)[0]
print("6. rides by implied speed before repair (km/h):")
print(
    "   "
    + ", ".join(
        f"{bands[i]:g}-{bands[i + 1]:g}: {int(c):,}" for i, c in enumerate(counts)
    )
)
