"""Chapter 3.4: computes the answers that the exercise sketches quote, and checks the Rust summaries."""

import numpy as np
import polars as pl
from scipy import stats

pl.Config(tbl_hide_dataframe_shape=True, float_precision=1)
penguins = pl.read_csv("data/penguins.csv").drop_nulls("body_mass_g")

# L1.1 Chinstrap body mass, and mass by species and sex
mass = penguins.filter(pl.col("species") == "Chinstrap")["body_mass_g"].to_numpy()
q1, q3 = np.quantile(mass, [0.25, 0.75])
print(
    f"L1.1 Chinstrap mass: mean {mass.mean():.1f}, median {np.median(mass):.1f}, sd {mass.std(ddof=1):.1f}, IQR {q3 - q1:.1f} g"
)
print(
    penguins.drop_nulls("sex")
    .pivot(on="sex", index="species", values="body_mass_g", aggregate_function="mean")
    .sort("species")
)

# L1.2 The heaviest island, and the same comparison within one species
by_island = (
    penguins.group_by("island")
    .agg(mass=pl.col("body_mass_g").mean(), n=pl.len())
    .sort("island")
)
adelie = (
    penguins.filter(pl.col("species") == "Adelie")
    .group_by("island")
    .agg(adelie_mass=pl.col("body_mass_g").mean(), adelie_n=pl.len())
)
print("L1.2")
print(by_island.join(adelie, on="island", how="left").sort("island"))

# L2.3 Flipper length and body mass: Pearson and Spearman, overall and by species
groups = [
    ("all", penguins),
    *((s, d) for (s,), d in penguins.group_by("species", maintain_order=True)),
]
for name, d in groups:
    x, y = d["flipper_length_mm"].to_numpy(), d["body_mass_g"].to_numpy()
    print(
        f"L2.3 {name:<10} Pearson {stats.pearsonr(x, y)[0]:.3f}  Spearman {stats.spearmanr(x, y)[0]:.3f}"
    )

# L2.4 Anscombe: the single point that moves the fitted slope most when removed
quartet = pl.read_csv("data/anscombe.csv")
for (name,), d in quartet.group_by("dataset", maintain_order=True):
    x, y = d["x"].to_numpy(), d["y"].to_numpy()
    slope = np.polyfit(x, y, 1)[0]
    resid = y - np.polyval(np.polyfit(x, y, 1), x)
    line = f"L2.4 {name:<3} largest residual {np.abs(resid).max():.2f}; "
    lone = [i for i in range(x.size) if np.ptp(np.delete(x, i)) == 0]
    if lone:  # without this point every x is the same, so no line can be fitted
        i = lone[0]
        print(
            line
            + f"removing point ({x[i]:.0f}, {y[i]:.2f}) leaves every x equal: no slope at all"
        )
        continue
    without = np.array(
        [np.polyfit(np.delete(x, i), np.delete(y, i), 1)[0] for i in range(x.size)]
    )
    i = int(np.argmax(np.abs(without - slope)))
    print(
        line
        + f"removing point ({x[i]:.0f}, {y[i]:.2f}) moves the slope from {slope:.3f} to {without[i]:.3f}"
    )

# L3.5 A thousand segments drawn at random: how many look significant?
rng = np.random.default_rng(5)
ratings = (
    pl.read_parquet("data/rides.parquet", columns=["rating"])
    .drop_nulls()["rating"]
    .to_numpy()
    .astype(float)
)
sample = ratings[:100_000]
labels = rng.integers(0, 2, size=(1000, sample.size)).astype(bool)
p = np.array(
    [stats.ttest_ind(sample[m], sample[~m], equal_var=False).pvalue for m in labels]
)
print(
    f"L3.5 1,000 random splits: p < 0.05 in {(p < 0.05).sum()}, p < 0.01 in {(p < 0.01).sum()}, p < 0.00005 in {(p < 0.00005).sum()}"
)
print(
    f"     share of p-values in each tenth of [0, 1]: {np.histogram(p, bins=10, range=(0, 1))[0].tolist()}"
)

# Rust summaries against NumPy and SciPy
rides = pl.read_parquet("data/rides.parquet", columns=["city", "distance_km"])
rust = pl.read_csv("data/stats_rust.csv")
worst = 0.0
for row in rust.iter_rows(named=True):
    x = (
        rides if row["city"] == "all" else rides.filter(pl.col("city") == row["city"])
    )["distance_km"].to_numpy()
    ref = {
        "mean": x.mean(),
        "variance": x.var(ddof=1),
        "skewness": stats.skew(x),
        "kurtosis": stats.kurtosis(x),
    }
    worst = max(worst, *(abs(row[k] / v - 1) for k, v in ref.items()))
print(
    f"Rust vs NumPy/SciPy: {rust.height} rows, largest relative difference {worst:.1e}"
)
