"""Chapter 3.1, layer 1: what kind of thing each column holds, and why the kind matters."""

import numpy as np
import polars as pl

rides = pl.read_csv("data/rides.csv", try_parse_dates=True)
penguins = pl.read_csv("data/penguins.csv")

# The kind of each column is a judgement about what the values mean; the file does not record it.
KIND = {
    "ride_id": "identifier",
    "city": "categorical, nominal",
    "start": "date and time (interval)",
    "distance_km": "numeric, continuous (ratio)",
    "duration_min": "numeric, continuous (ratio)",
    "fare_eur": "numeric, continuous (ratio)",
    "payment": "categorical, nominal (two values)",
    "rating": "categorical, ordinal",
    "species": "categorical, nominal",
    "island": "categorical, nominal",
    "bill_length_mm": "numeric, continuous (ratio)",
    "bill_depth_mm": "numeric, continuous (ratio)",
    "flipper_length_mm": "numeric, continuous (ratio)",
    "body_mass_g": "numeric, continuous (ratio)",
    "sex": "categorical, nominal (two values)",
}


def describe(name: str, df: pl.DataFrame) -> None:
    print(f"{name}: {df.height:,} rows, {df.width} columns")
    print(f"   {'column':<18} {'stored as':<14} {'distinct':>9} {'missing':>8}  kind")
    for col in df.columns:
        s = df[col]
        stored = type(s.dtype).__name__  # Datetime rather than its full parameters
        distinct = s.drop_nulls().n_unique()
        print(
            f"   {col:<18} {stored:<14} {distinct:>9,} {s.null_count():>8,}  {KIND[col]}"
        )


describe("1. rides", rides)
describe("2. penguins", penguins)

# 3. What each kind allows
print("3. operations that do and do not make sense:")
print(
    f"   mean ride_id = {np.mean(rides['ride_id'].to_numpy())}: computable, meaningless"
)
r = rides["rating"].drop_nulls().to_numpy()
counts = np.bincount(r)[1:].tolist()
print(
    f"   rating: mean {r.mean():.4f}, median {np.median(r)}; counts of 1 to 5: {counts}"
)
gap = rides["start"].max() - rides["start"].min()  # type: ignore[operator]
print(f"   start: a difference is a duration ({gap}); 'twice as late' has no meaning")
km = rides["distance_km"].to_numpy()
p90, p50 = np.quantile(km, [0.9, 0.5])
print(
    f"   distance_km: ratios mean something: the 90th percentile ({p90:.2f} km) is {p90 / p50:.2f} times the median ({p50:.2f} km)"
)
islands = penguins["island"].unique(maintain_order=True).to_list()
codes = {name: i for i, name in enumerate(islands)}  # what a categorical type stores
print(f"   island as codes in order of first appearance: {codes}")
print("   a model reading the codes as numbers would treat Dream as 'twice' Biscoe")
MEASUREMENTS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
no_measurements = penguins.filter(pl.all_horizontal(pl.col(MEASUREMENTS).is_null()))
only_sex = penguins.filter(
    pl.col("sex").is_null() & pl.all_horizontal(pl.col(MEASUREMENTS).is_not_null())
)
print(
    f"4. penguins with a missing value: {penguins.height - penguins.drop_nulls().height}"
)
print(
    f"   every measurement missing: {no_measurements.height}; only sex missing: {only_sex.height}"
)
