"""Chapter 3.3, layer 2: duplicates: the same record twice, and the same ride recorded twice."""

import polars as pl

copies = pl.read_parquet("data/dirty_copies.parquet")
raw = pl.concat(
    [pl.read_csv("data/dirty_rides.csv", try_parse_dates=True), copies], how="horizontal"
).with_columns(  # labels cleaned as in the previous layer
    pl.col("city").str.normalize("NFC").str.strip_chars().str.to_lowercase()
    .replace({"lisboa": "lisbon", "oporto": "porto", "sevilla": "seville", "valència": "valencia"}),
    pl.col("payment").str.strip_chars().str.to_lowercase().replace({"credit card": "card"}),
)  # fmt: skip
RECORD = [
    "ride_id",
    "city",
    "start",
    "distance_km",
    "duration_min",
    "fare_eur",
    "payment",
    "rating",
]

# 1. Exact duplicates: every column equal
dup = raw.select(RECORD).is_duplicated()
print(f"1. rows that have an identical twin: {dup.sum():,}")
dedup = raw.unique(subset=RECORD, keep="first", maintain_order=True)
repeated = dedup["ride_id"].is_duplicated().sum()
print(
    f"   unique() removed {raw.height - dedup.height:,} rows; ride_ids still repeated: {repeated}"
)
kept_copy = (dedup["copy_kind"] == "exact duplicate").sum()
print(
    f"   pairs where the copy came first and was kept instead of the original: {kept_copy:,}"
)


# 2. Near duplicates: different ids, same ride booked again seconds later
def flag_near(df: pl.DataFrame, keys: list[str], window_s: int) -> pl.Series:
    """True for a row whose previous row with the same keys started at most window_s seconds earlier."""
    gap = df.sort("start").with_columns(
        gap_s=pl.col("start").diff().dt.total_seconds().over(keys, order_by="start")
    )
    flags = gap.select("ride_id", "start", near=pl.col("gap_s") <= window_s)
    joined = df.join(flags, on=["ride_id", "start"], how="left", maintain_order="left")
    return joined["near"].fill_null(False)


actual = dedup["copy_kind"] == "near duplicate"
print(f"2. near duplicates hidden among {dedup.height:,} rows: {actual.sum():,}")
print(
    f"   {'match on':<38} {'window':>6} {'flagged':>8} {'right':>6} {'precision':>9} {'recall':>7}"
)
for keys, window in [
    (["city", "distance_km", "fare_eur", "payment"], 60),
    (["city", "distance_km", "fare_eur", "payment"], 10),
    (["city", "distance_km"], 60),
    (["city"], 60),
]:
    flagged = flag_near(dedup, keys, window)
    n_flagged, right = int(flagged.sum()), int((flagged & actual).sum())
    precision, recall = right / max(n_flagged, 1), right / int(actual.sum())
    print(
        f"   {', '.join(keys):<38} {window:>5}s {n_flagged:>8,} {right:>6,} {precision:>9.3f} {recall:>7.3f}"
    )

# 3. Remove the later booking of each pair and check what is left
clean = dedup.filter(
    ~flag_near(dedup, ["city", "distance_km", "fare_eur", "payment"], 60)
)
rides = clean["source_ride_id"].n_unique()
print(f"3. after both steps: {clean.height:,} rows from {rides:,} distinct rides")
print(f"   near-duplicate rows left: {(clean['copy_kind'] == 'near duplicate').sum()}")
