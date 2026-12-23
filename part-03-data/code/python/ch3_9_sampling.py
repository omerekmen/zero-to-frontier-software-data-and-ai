"""Chapter 3.9, layer 1: who answers decides what the data says: sampling bias and reweighting."""

import numpy as np
import polars as pl

rng = np.random.default_rng(3)
rides = pl.read_parquet("data/rides.parquet", columns=["city", "distance_km"])

# Every rider's true satisfaction, 1 to 5 stars: it differs by city and falls on long rides
base = {"Lisbon": 3.6, "Madrid": 3.3, "Porto": 3.9, "Seville": 3.8, "Valencia": 3.7}
mood = (
    rides["city"].replace_strict(base).to_numpy()
    - 0.05 * rides["distance_km"].to_numpy()
)
stars = np.clip(np.round(mood + rng.normal(0, 1, len(rides))), 1, 5)
people = rides.with_columns(stars=stars)
truth = stars.mean()
city_share = people["city"].value_counts(normalize=True)


def reweighted(sample: pl.DataFrame) -> float:
    """Weight each city's answers so the cities count as often as in the whole population."""
    by_city = sample.group_by("city").agg(stars=pl.col("stars").mean())
    both = by_city.join(city_share, on="city")
    return float((both["stars"] * both["proportion"]).sum())


def show(name: str, sample: pl.DataFrame, reweight: bool = False) -> None:
    estimate = reweighted(sample) if reweight else sample["stars"].to_numpy().mean()
    print(f"   {name:<38} {len(sample):7,}   {estimate:8.3f} {estimate - truth:+8.3f}")


print(f"1. {len(people):,} rides; true average satisfaction {truth:.3f} stars")
print("2. estimating it                          answers   estimate    error")

# A simple random sample: every ride equally likely to be asked, everyone answers
random = people.sample(1_000, seed=1)
show("random sample", random)
estimates = [people.sample(1_000, seed=s)["stars"].mean() for s in range(500)]
spread = np.quantile(np.abs(np.array(estimates) - truth), 0.95)
print(f"   (95% of 500 random samples land within {spread:.3f} of the truth)")

# Madrid riders are five times as likely to be asked, through a partner in Madrid
weight = np.where(people["city"] == "Madrid", 5.0, 1.0)
asked = rng.choice(len(people), 1_000, replace=False, p=weight / weight.sum())
madrid_heavy = people[asked]
show("Madrid over-sampled", madrid_heavy)
show("  ... reweighted by city", madrid_heavy, reweight=True)

# Everyone is asked; whether they answer depends on how they feel
answer_rate = np.array([0.0, 0.50, 0.30, 0.10, 0.15, 0.30])  # indexed by stars, 1 to 5
answered = people.filter(rng.random(len(people)) < answer_rate[stars.astype(int)])
show("everyone asked, unhappy answer more", answered)
show("  ... reweighted by city", answered, reweight=True)
print("3. share who answered, by true stars:")
asked_count = people["stars"].value_counts().sort("stars")["count"].to_numpy()
answer_count = answered["stars"].value_counts().sort("stars")["count"].to_numpy()
shares = [
    f"{k:.0f}: {a / n:.0%}" for k, a, n in zip(range(1, 6), answer_count, asked_count)
]
print("   " + ",  ".join(shares))
