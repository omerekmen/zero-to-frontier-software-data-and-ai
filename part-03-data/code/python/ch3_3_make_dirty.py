"""Chapter 3.3: make a dirty copy of 200,000 rides, with every injected problem recorded.

Real dirty data comes without an answer key. This file has one, saved in dirty_truth.parquet, so that every
cleaning method in the chapter can be scored against what was really done to the data.
"""

import unicodedata

import numpy as np
import polars as pl

rng = np.random.default_rng(7)
N = 200_000
clean = pl.read_parquet("data/rides.parquet", n_rows=N)

# Every ride gets a true rating; the generator's own missing ratings are filled at random
true_rating = clean["rating"].to_numpy().astype(float)
gaps = np.isnan(true_rating)
true_rating[gaps] = rng.integers(1, 6, gaps.sum())
true_rating = true_rating.astype(int)

city = clean["city"].to_list()
payment = clean["payment"].to_list()
distance = clean["distance_km"].to_numpy().copy()
duration = clean["duration_min"].to_numpy().copy()
fare = clean["fare_eur"].to_numpy().copy()

# 1. Labels written in different ways
VARIANTS = {
    "Lisbon": ["Lisboa", "lisbon", "LISBON", " Lisbon", "Lisbon "],
    "Madrid": ["madrid", "MADRID", "Madrid "],
    "Porto": ["Oporto", "porto", "PORTO"],
    "Seville": ["Sevilla", "seville", "SEVILLE"],
    "Valencia": [
        "València",
        unicodedata.normalize("NFD", "València"),
        "valencia",
        "Valencia ",
    ],
}
label_city = rng.random(N) < 0.08
for i in np.flatnonzero(label_city):
    city[i] = rng.choice(VARIANTS[city[i]])
PAY_VARIANTS = {"card": ["Card", "CARD", "credit card"], "cash": ["Cash", "CASH"]}
label_payment = rng.random(N) < 0.05
for i in np.flatnonzero(label_payment):
    payment[i] = rng.choice(PAY_VARIANTS[payment[i]])

# 2. Values that are wrong: a unit error, a GPS glitch, a placeholder fare
unit_duration = rng.random(N) < 0.003  # recorded in seconds instead of minutes
duration[unit_duration] = np.round(duration[unit_duration] * 60)
gps_distance = rng.random(N) < 0.0005  # metres recorded as kilometres
distance[gps_distance] = np.round(distance[gps_distance] * 1000, 2)
sentinel_fare = rng.random(N) < 0.001  # "unknown" written as 999.99
fare[sentinel_fare] = 999.99
# Recorded in hours. A second generator, so that adding this error left every other random draw unchanged
hours_duration = (np.random.default_rng(8).random(N) < 0.002) & ~unit_duration
duration[hours_duration] = np.round(duration[hours_duration] / 60, 3)

# 3. Missing values, by three different mechanisms
miss_distance = rng.random(N) < 0.01  # completely at random
p_duration = np.where(np.array(clean["payment"].to_list()) == "cash", 0.06, 0.005)
miss_duration = rng.random(N) < p_duration  # depends on payment, which is observed
p_rating = np.array([0.0, 0.45, 0.30, 0.15, 0.08, 0.05])[true_rating]
miss_rating = rng.random(N) < p_rating  # depends on the rating itself, which is not
distance[miss_distance & ~gps_distance] = np.nan
duration[miss_duration & ~unit_duration & ~hours_duration] = np.nan
rating = np.where(miss_rating, np.nan, true_rating)

dirty = pl.DataFrame(
    {
        "ride_id": clean["ride_id"],
        "city": city,
        "start": clean["start"],
        "distance_km": distance,
        "duration_min": duration,
        "fare_eur": fare,
        "payment": payment,
        "rating": rating,
    }
).with_columns(pl.col("distance_km", "duration_min", "rating").fill_nan(None))
truth = pl.DataFrame(
    {
        "ride_id": clean["ride_id"],
        "true_city": clean["city"],
        "true_payment": clean["payment"],
        "true_distance_km": clean["distance_km"],
        "true_duration_min": clean["duration_min"],
        "true_fare_eur": clean["fare_eur"],
        "true_rating": true_rating,
        "label_city": label_city,
        "label_payment": label_payment,
        "unit_duration": unit_duration,
        "hours_duration": hours_duration,
        "gps_distance": gps_distance,
        "sentinel_fare": sentinel_fare,
    }
)

# 4. Duplicates: the same record sent twice, and the same ride booked twice a few seconds apart
exact_rows = np.flatnonzero(rng.random(N) < 0.01)
near_rows = np.flatnonzero(rng.random(N) < 0.005)
exact = dirty[exact_rows]
near = dirty[near_rows].with_columns(
    ride_id=pl.Series(np.arange(N, N + near_rows.size)),
    start=pl.col("start")
    + pl.duration(seconds=pl.lit(pl.Series(rng.integers(1, 31, near_rows.size)))),
)
dirty = pl.concat([dirty, exact, near]).with_columns(
    idx=pl.int_range(pl.len()),  # position in the concatenation: originals, then copies
    order=pl.Series(rng.permutation(N + exact_rows.size + near_rows.size)),
)
dirty = dirty.sort("order")  # shuffle, so that copies are not all at the end
kind = (
    ["original"] * N
    + ["exact duplicate"] * exact_rows.size
    + ["near duplicate"] * near_rows.size
)
copies = pl.DataFrame(
    {
        "source_ride_id": np.concatenate([np.arange(N), exact_rows, near_rows]),
        "copy_kind": kind,
    }
)
# For each written row: which ride it copies, and how
dirty_rows = copies[dirty["idx"].to_numpy()]
dirty.drop("idx", "order").write_csv("data/dirty_rides.csv")
truth.write_parquet("data/dirty_truth.parquet")
dirty_rows.write_parquet("data/dirty_copies.parquet")

print(f"dirty_rides.csv: {dirty.height:,} rows from {N:,} rides")
for name, mask in [
    ("city written differently", label_city),
    ("payment written differently", label_payment),
    ("duration in seconds", unit_duration),
    ("duration in hours", hours_duration),
    ("distance in metres", gps_distance),
    ("fare 999.99", sentinel_fare),
]:
    print(f"   {name:<29} {mask.sum():>6,}")
print(f"   distance missing (MCAR)       {(miss_distance & ~gps_distance).sum():>6,}")
print(
    f"   duration missing (MAR)        {(miss_duration & ~unit_duration & ~hours_duration).sum():>6,}"
)
print(f"   rating missing (MNAR)         {miss_rating.sum():>6,}")
print(f"   exact duplicates              {exact_rows.size:>6,}")
print(f"   near duplicates               {near_rows.size:>6,}")
print(
    f"   true mean rating {true_rating.mean():.4f}; mean of the ratings left {np.nanmean(rating):.4f}"
)
