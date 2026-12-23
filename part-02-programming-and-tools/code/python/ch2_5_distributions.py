"""Chapter 2.5: drawing distributions without being fooled by the bins."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

rides = pl.read_parquet("data/rides.parquet")
fare = rides["fare_eur"].to_numpy()
km = rides["distance_km"].to_numpy()

# 1. Rules for choosing the number of bins give very different answers
for rule in ["sturges", "fd", "auto"]:
    edges = np.histogram_bin_edges(fare, bins=rule)
    print(f"1. {rule:<7}: {len(edges) - 1:>4} bins of {edges[1] - edges[0]:.3f} euros")

# 2. Two equal groups 2.6 standard deviations apart: one peak or two?
rng = np.random.default_rng(0)
mixed = np.concatenate([rng.normal(0, 1, 5_000), rng.normal(2.6, 1, 5_000)])


def peaks(counts: np.ndarray) -> int:
    """Count bins higher than both neighbours."""
    return int(np.sum((counts[1:-1] > counts[:-2]) & (counts[1:-1] > counts[2:])))


for bins in [5, 10, 20, 40, 80]:
    counts, _ = np.histogram(mixed, bins=bins)
    print(f"2. {bins:>2} bins: {peaks(counts)} peak(s)")
print(
    f"   the 'fd' rule picks {len(np.histogram_bin_edges(mixed, bins='fd')) - 1} bins"
)

# 3. What a box plot draws, computed by hand for Madrid
madrid = rides.filter(pl.col("city") == "Madrid")["fare_eur"].to_numpy()
q1, med, q3 = np.percentile(madrid, [25, 50, 75])
iqr = q3 - q1
low, high = (
    madrid[madrid >= q1 - 1.5 * iqr].min(),
    madrid[madrid <= q3 + 1.5 * iqr].max(),
)
outliers = np.sum((madrid < low) | (madrid > high))
print(
    f"3. Madrid: box {q1:.2f} to {q3:.2f}, median {med:.2f}, whiskers {low:.2f} to {high:.2f}"
)
print(
    f"   points drawn as outliers: {outliers:,} of {len(madrid):,} ({outliers / len(madrid):.1%})"
)

# 4. An ECDF answers 'what share is below x?' directly
for limit in [2, 5, 10]:
    print(f"4. share of rides up to {limit:>2} km: {np.mean(km <= limit):.3f}")

# 5. The figure: bins, box plots, ECDF, and a log scale for the long tail
fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
a.hist(mixed, bins=5, density=True, histtype="step", linewidth=2, label="5 bins")
a.hist(mixed, bins=20, density=True, histtype="step", linewidth=1.5, label="20 bins")
a.set(title="Same data, different bins", xlabel="Value", ylabel="Density")
a.legend()

cities = sorted(rides["city"].unique().to_list())
groups = [rides.filter(pl.col("city") == c)["fare_eur"].to_numpy() for c in cities]
b.boxplot(groups, tick_labels=cities, flierprops={"markersize": 2, "alpha": 0.3})
b.set(title="Fare by city: box plots", ylabel="Fare (euros)")

for c_name, g in zip(cities, groups):
    c.ecdf(g, label=c_name)
c.set(
    title="Fare by city: ECDF", xlabel="Fare (euros)", ylabel="Share of rides up to x"
)
c.set_xlim(0, 20)
c.legend()

d.hist(km, bins=np.geomspace(km.min(), km.max(), 60))
d.set(xscale="log", yscale="log", title="Ride length on log scales")
d.set(xlabel="Distance (km, log scale)", ylabel="Rides (log scale)")
fig.savefig("figures/ch2_5_distributions.png", dpi=120)
plt.close(fig)
print("5. saved figures/ch2_5_distributions.png")
