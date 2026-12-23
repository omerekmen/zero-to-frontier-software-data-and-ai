"""Chapter 2.5: four questions about the rides, four chart types."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

rides = pl.read_parquet("data/rides.parquet")

# Comparison: which city has the highest mean fare? -> sorted horizontal bars
by_city = rides.group_by("city").agg(pl.col("fare_eur").mean()).sort("fare_eur")
# Trend: how do daily rides change over time? -> a line per city
daily = (
    rides.group_by(pl.col("start").dt.date().alias("day"), "city")
    .len()
    .sort("day")
    .filter(pl.col("city").is_in(["Lisbon", "Madrid"]))
)
# Distribution: how long are rides? -> histogram
km = rides["distance_km"]
# Relationship: how does the fare depend on distance? -> scatter of a sample
sample = rides.sample(2_000, seed=0)

fig, axes = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
(bar, line), (hist, scatter) = axes

bar.barh(by_city["city"], by_city["fare_eur"], color="C0")
bar.set(title="Comparison: mean fare by city", xlabel="Mean fare (euros)")

for city, part in daily.group_by("city", maintain_order=True):
    line.plot(part["day"], part["len"], label=city[0])
line.set(title="Trend: rides per day", ylabel="Rides")
line.legend()
line.tick_params(axis="x", labelrotation=30)

hist.hist(km, bins=60, color="C0")
hist.set(title="Distribution: ride length", xlabel="Distance (km)", ylabel="Rides")

scatter.scatter(sample["distance_km"], sample["fare_eur"], s=6, alpha=0.5)
scatter.set(
    title="Relationship: fare against distance",
    xlabel="Distance (km)",
    ylabel="Fare (euros)",
)
fig.savefig("figures/ch2_5_choose.png", dpi=120)
plt.close(fig)

print("1. mean fare by city:", dict(zip(by_city["city"], by_city["fare_eur"].round(2))))
days = daily["day"].unique().sort()
print(f"2. days plotted: {len(days)}, from {days[0]} to {days[-1]}")
median, p99, longest = np.percentile(km.to_numpy(), [50, 99, 100])
print(
    f"3. distance median {median:.2f} km, 99th percentile {p99:.2f}, max {longest:.2f}"
)
r = sample.select(pl.corr("distance_km", "fare_eur")).item()
print(f"4. correlation of fare and distance in the sample: {r:.3f}")
