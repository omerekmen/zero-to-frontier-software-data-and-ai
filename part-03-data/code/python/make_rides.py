"""Part III (copied from chapter 2.4): generate a synthetic ride-hailing dataset (1 million rides)."""

from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
out = Path("data")
out.mkdir(exist_ok=True)

cities = pd.DataFrame(
    {
        "city": ["Lisbon", "Porto", "Madrid", "Seville", "Valencia"],
        "country": ["Portugal", "Portugal", "Spain", "Spain", "Spain"],
        "base_fare_eur": [3.25, 3.00, 3.50, 2.90, 3.10],
        "per_km_eur": [0.95, 0.90, 1.10, 0.85, 0.92],
    }
)

n = 1_000_000
city = rng.choice(cities["city"].to_numpy(), size=n, p=[0.3, 0.15, 0.35, 0.1, 0.1])
start = pd.Timestamp("2026-01-01") + pd.to_timedelta(
    rng.integers(0, 90 * 86_400, n), unit="s"
)
distance = np.round(rng.lognormal(mean=1.0, sigma=0.6, size=n), 2)
duration = np.round(distance * rng.uniform(2.0, 4.0, n) + rng.uniform(2, 6, n), 1)
lookup = cities.set_index("city")
fare = (
    lookup.loc[city, "base_fare_eur"].to_numpy()
    + lookup.loc[city, "per_km_eur"].to_numpy() * distance
    + rng.normal(0, 0.5, n)
)
payment = rng.choice(["card", "cash"], size=n, p=[0.8, 0.2])
rating = pd.array(rng.integers(1, 6, n), dtype="Int64")
rating[rng.random(n) < 0.15] = pd.NA  # 15% of riders leave no rating

rides = pd.DataFrame(
    {
        "ride_id": np.arange(n),
        "city": city,
        "start": start,
        "distance_km": distance,
        "duration_min": duration,
        "fare_eur": np.round(np.maximum(fare, 2.5), 2),
        "payment": payment,
        "rating": rating,
    }
)

cities.to_csv(out / "cities.csv", index=False)
rides.to_csv(out / "rides.csv", index=False)
rides.to_parquet(out / "rides.parquet", index=False)
for p in sorted(out.iterdir()):
    print(f"{p.name:<14} {p.stat().st_size / 1e6:7.1f} MB")
print(rides.head(3).to_string())
