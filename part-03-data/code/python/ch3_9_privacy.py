"""Chapter 3.9, layer 4: a differencing attack, the Laplace mechanism, and a privacy budget."""

from datetime import date

import numpy as np
import polars as pl

rng = np.random.default_rng(6)
rides = pl.read_parquet("data/rides.parquet").drop_nulls("rating")

# 1. Two harmless-looking totals, with and without one rider, reveal that rider's rating
porto = (pl.col("city") == "Porto") & (pl.col("start").dt.date() == date(2026, 1, 3))
day = rides.filter(porto)
ana = day.row(0, named=True)  # the attacker knows Ana rode in Porto that day
rest = day.filter(pl.col("ride_id") != ana["ride_id"])
total, others = day["rating"].to_numpy().sum(), rest["rating"].to_numpy().sum()
print(f"1. sum of ratings in Porto on 3 January: {total}; without Ana's ride: {others}")
print(f"   so Ana gave {total - others} stars (she really gave {ana['rating']})")

# 2. Counts answered with Laplace noise; the attacker knows every rating but Ana's
ones = int((rest["rating"] == 1).sum())  # 1-star ratings of everyone but Ana
print("2. guessing whether Ana gave 1 star from one noisy count of 1-star ratings")
print("   epsilon   attacker right   best possible e^eps / (1 + e^eps)")
for eps in [0.1, 0.5, 1.0, 2.0, 5.0]:
    gave_one = rng.random(200_000) < 0.5
    answer = ones + gave_one + rng.laplace(0, 1 / eps, len(gave_one))
    right = np.mean((answer > ones + 0.5) == gave_one)
    print(f"   {eps:7.1f} {right:16.1%} {np.exp(eps) / (1 + np.exp(eps)):20.1%}")

# 3. The same noise is small next to large counts and large next to small ones
eps = 1.0
print(f"3. counts of 1-star ratings, epsilon {eps}: median error relative to the count")
one_star = rides.filter(pl.col("rating") == 1).with_columns(
    day=pl.col("start").dt.date(), hour=pl.col("start").dt.hour()
)
for name, keys in [
    ("per city", ["city"]),
    ("per city and day", ["city", "day"]),
    ("per city, day and hour", ["city", "day", "hour"]),
]:
    # sorted, so that each count gets the same noise draw in every run
    counts = one_star.group_by(keys).len().sort(keys)["len"].to_numpy()
    error = np.median(np.abs(rng.laplace(0, 1 / eps, len(counts))) / counts)
    size = f"{len(counts):,} counts of median {np.median(counts):,.0f}"
    print(f"   {name:<23} {size:<28} {error:7.2%}")

# 4. Asking the same question 1,000 times and averaging spends 1,000 times the budget
gave_one = rng.random(2_000) < 0.5
answers = ones + gave_one[:, None] + rng.laplace(0, 1 / eps, (2_000, 1_000))
right = np.mean((answers.mean(axis=1) > ones + 0.5) == gave_one)
print(f"4. 1,000 answers at epsilon {eps} each, averaged: attacker right {right:.1%}")
print(f"   total privacy loss: epsilon {1_000 * eps:.0f}")


class Budget:
    """Answers noisy counts until the privacy budget is spent, then refuses."""

    def __init__(self, epsilon: float) -> None:
        self.left = epsilon

    def count(self, true_count: int, epsilon: float) -> float:
        if epsilon > self.left + 1e-12:
            raise PermissionError(
                f"{self.left:.1f} of the budget left, {epsilon} asked"
            )
        self.left -= epsilon
        return true_count + rng.laplace(0, 1 / epsilon)


budget = Budget(epsilon=1.0)
print(f"   with a total budget of 1: first answer {budget.count(ones, 1.0):.1f}")
try:
    budget.count(ones, 1.0)
except PermissionError as err:
    print(f"   second answer refused: {err}")
