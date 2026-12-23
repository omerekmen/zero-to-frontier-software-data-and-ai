"""Chapter 3.4, layer 1: a first look at a dataset, before any chart or model."""

import polars as pl

penguins = pl.read_csv("data/penguins.csv")
pl.Config(tbl_hide_dataframe_shape=True, tbl_width_chars=110, float_precision=1)

# 1. Size, columns and a few rows
print(f"1. {penguins.height} rows, {penguins.width} columns")
print(penguins.head(4))

# 2. One line of numbers per statistic, for every column at once
print("2. describe():")
print(penguins.describe())

# 3. The same numbers, split by the most obvious grouping
print("3. by species:")
print(
    penguins.group_by("species")
    .agg(
        n=pl.len(),
        bill_length=pl.col("bill_length_mm").mean(),
        bill_depth=pl.col("bill_depth_mm").mean(),
        flipper=pl.col("flipper_length_mm").mean(),
        mass=pl.col("body_mass_g").mean(),
        mass_sd=pl.col("body_mass_g").std(),
    )
    .sort("species")
)

# 4. How the categories combine: which species lives on which island
print("4. penguins by island and species:")
print(
    penguins.pivot(
        on="species", index="island", values="species", aggregate_function="len"
    )
    .fill_null(0)
    .sort("island")
)
