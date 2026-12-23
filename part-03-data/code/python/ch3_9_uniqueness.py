"""Chapter 3.9, layer 2: how few ordinary facts single a person out, and what a join then reveals."""

from datetime import date

import numpy as np
import polars as pl

rng = np.random.default_rng(9)
N = 500_000  # riders living in one region

# 300 postcodes in 30 districts, of uneven size; birth dates of adults aged 18 to 85
codes = [
    f"{d:03d}{c:02d}"
    for d in range(280, 310)
    for c in rng.choice(100, 10, replace=False)
]
weight = rng.lognormal(0, 0.8, len(codes))
first, last = date(1941, 1, 1), date(2008, 1, 1)
days = (last - first).days
people = pl.DataFrame(
    {
        "person": np.arange(N),
        "postcode": rng.choice(codes, N, p=weight / weight.sum()),
        "birth_date": pl.date_range(first, last, eager=True)[rng.integers(0, days, N)],
        "sex": rng.choice(["F", "M"], N),
    }
).with_columns(
    district=pl.col("postcode").str.slice(0, 3),
    birth_year=pl.col("birth_date").dt.year(),
    age_band=(2026 - pl.col("birth_date").dt.year()) // 5 * 5,
)


def groups(cols: list[str]) -> tuple[float, float, int]:
    """Share of people alone in their group, share in groups under 5, smallest group."""
    size = people.group_by(cols).len()["len"].to_numpy()
    return (size == 1).sum() / N, size[size < 5].sum() / N, int(size.min())


print(f"1. {N:,} people; what each set of facts singles out")
print("   facts                               alone   in groups under 5   smallest")
for cols in [
    ["sex"],
    ["birth_year"],
    ["postcode"],
    ["birth_date"],
    ["postcode", "sex"],
    ["postcode", "birth_year", "sex"],
    ["postcode", "birth_date", "sex"],
    ["district", "age_band", "sex"],
]:
    alone, small, smallest = groups(cols)
    print(f"   {' + '.join(cols):<34} {alone:6.1%} {small:19.1%} {smallest:10,}")

# 2. Rides published without names, and a leaked customer file with names for 40%
rides = people.sample(50_000, seed=1).select("person", "postcode", "birth_date", "sex")
register = people.filter(pl.Series(rng.random(N) < 0.4))
keys = ["postcode", "birth_date", "sex"]
candidates = rides.join(register, on=keys, suffix="_named")
per_ride = candidates.group_by("person").agg(
    n=pl.len(), right=(pl.col("person") == pl.col("person_named")).any()
)
single = per_ride.filter(pl.col("n") == 1)
in_register = rides["person"].is_in(register["person"].implode()).to_numpy().mean()
right = single["right"].to_numpy()
wrong = (~right).sum() / len(rides)
print("2. joining 50,000 rides without names to a named file of 40% of people:")
print(f"   riders who are in the named file           {in_register:6.1%}")
print(f"   rides matched to exactly one named person  {len(single) / len(rides):6.1%}")
print(f"     ... to the right person                  {right.sum() / len(rides):6.1%}")
print(f"     ... to the wrong person                  {wrong:6.1%}")
