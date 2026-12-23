"""Chapter 3.4, layer 2: relationships between columns: what a correlation says, and what it hides."""

import numpy as np
import polars as pl
from scipy import stats

pl.Config(tbl_hide_dataframe_shape=True, float_precision=3)

# 1. Anscombe's quartet: four datasets with the same summary numbers
quartet = pl.read_csv("data/anscombe.csv")
print("1. Anscombe's quartet:")
print(
    f"   {'set':<4} {'mean x':>7} {'mean y':>7} {'var x':>6} {'var y':>6} {'Pearson':>8} {'line':>17} {'Spearman':>9}"
)
for (name,), d in quartet.group_by("dataset", maintain_order=True):
    x, y = d["x"].to_numpy(), d["y"].to_numpy()
    slope, intercept = np.polyfit(x, y, 1)
    pearson, spearman = stats.pearsonr(x, y)[0], stats.spearmanr(x, y)[0]
    print(
        f"   {name:<4} {x.mean():7.2f} {y.mean():7.2f} {x.var(ddof=1):6.2f} {y.var(ddof=1):6.2f}"
        f" {pearson:8.3f}  y = {intercept:.2f} + {slope:.3f}x {spearman:9.3f}"
    )

# 2. Penguins: the correlation of bill length and depth, overall and within each species
penguins = pl.read_csv("data/penguins.csv").drop_nulls(
    ["bill_length_mm", "bill_depth_mm"]
)


def fit(d: pl.DataFrame) -> tuple[float, float, float]:
    x, y = d["bill_length_mm"].to_numpy(), d["bill_depth_mm"].to_numpy()
    slope, intercept = np.polyfit(x, y, 1)
    return float(np.corrcoef(x, y)[0, 1]), float(slope), float(intercept)


r, b, a = fit(penguins)
print(
    f"2. bill depth against bill length, all {penguins.height} penguins: r {r:+.3f}, depth = {a:.2f} {b:+.3f} x length"
)
for (species,), d in penguins.group_by("species", maintain_order=True):
    r, b, a = fit(d)
    print(
        f"   {species:<10} {d.height:>3} penguins: r {r:+.3f}, depth = {a:.2f} {b:+.3f} x length"
    )

# 3. Correlation matrices: every pair at once, overall and within one species
cols = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
short = ["bill_len", "bill_dep", "flipper", "mass"]
for label, d in [
    ("all penguins", penguins),
    ("Gentoo only", penguins.filter(pl.col("species") == "Gentoo")),
]:
    m = d.select(cols).drop_nulls().corr()
    print(f"3. correlations, {label}:")
    print(
        m.rename(dict(zip(cols, short, strict=True))).insert_column(
            0, pl.Series("", short)
        )
    )

# 4. Rides: a strong relationship, an absent one, and a curved one
rides = pl.read_parquet(
    "data/rides.parquet", columns=["distance_km", "duration_min", "fare_eur", "rating"]
)
km, fare = rides["distance_km"].to_numpy(), rides["fare_eur"].to_numpy()
rated = rides.drop_nulls("rating")
print(
    f"4. distance and fare: Pearson {np.corrcoef(km, fare)[0, 1]:.3f}, Spearman {stats.spearmanr(km, fare)[0]:.3f}"
)
print(
    f"   distance and rating: Pearson {np.corrcoef(rated['distance_km'], rated['rating'])[0, 1]:+.4f}"
)
x = np.linspace(-3, 3, 201)
print(
    f"   y = x squared on -3..3: Pearson {np.corrcoef(x, x**2)[0, 1]:+.3f}, though y is a function of x"
)
