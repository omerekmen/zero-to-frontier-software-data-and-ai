"""Chapter 2.4: missing values and types in pandas 3 and Polars."""

import numpy as np
import pandas as pd
import polars as pl

# 1. Three kinds of "missing" in pandas, one in Polars
s_float = pd.Series([4.0, np.nan, 5.0])
s_int = pd.Series([4, None, 5], dtype="Int64")
s_str = pd.Series(["card", None, "cash"])
print(
    "1. float:",
    s_float.tolist(),
    s_float.dtype,
    "| Int64:",
    s_int.tolist(),
    s_int.dtype,
)
print(
    "   str:",
    s_str.tolist(),
    s_str.dtype,
    "| object-free strings:",
    s_str.dtype != object,
)
p = pl.Series([4, None, 5])
print("   Polars:", p.to_list(), p.dtype, "| null count", p.null_count())

# 2. Missing values propagate, and many reductions skip them
print(
    "2. pandas mean skips NA:",
    s_int.mean(),
    "| sum:",
    s_int.sum(),
    "| NA + 1 ->",
    (s_int + 1).tolist(),
)
print("   NaN == NaN:", np.nan == np.nan, "| use isna():", s_float.isna().tolist())  # noqa: PLW0177

# 3. On the real data: count, then decide
rides = pd.read_parquet("data/rides.parquet")
missing = rides["rating"].isna()
print(f"3. ratings missing: {missing.sum():,} of {len(rides):,} ({missing.mean():.1%})")
print("   mean rating, missing skipped:", round(rides["rating"].mean(), 4))
print(
    "   missing share by payment:",
    rides.groupby("payment")["rating"]
    .agg(lambda r: round(r.isna().mean(), 4))
    .to_dict(),
)
filled = rides["rating"].fillna(rides["rating"].median())
flag = missing.astype("int8")
print(
    "   after median fill: missing",
    int(filled.isna().sum()),
    "| flag column keeps the information:",
    int(flag.sum()),
)

# 4. Types: memory, and a category for repeated strings
city_str = rides["city"]
city_cat = city_str.astype("category")
print(
    f"4. city as str: {city_str.memory_usage(deep=True) / 1e6:.1f} MB | as category: {city_cat.memory_usage(deep=True) / 1e6:.1f} MB"
)
print(
    "   int64 ids:",
    rides["ride_id"].memory_usage() // 1_000_000,
    "MB | downcast to int32:",
    rides["ride_id"].astype("int32").memory_usage() // 1_000_000,
    "MB",
)

# 5. Copy-on-Write: chained assignment no longer writes through
small = rides.head(5).copy()
small[small["city"] == "Madrid"]["fare_eur"] = 0.0  # modifies a temporary copy only
print("5. after chained assignment:", small["fare_eur"].tolist())
small.loc[small["city"] == "Madrid", "fare_eur"] = 0.0  # the correct form
print("   after .loc assignment:     ", small["fare_eur"].tolist())
