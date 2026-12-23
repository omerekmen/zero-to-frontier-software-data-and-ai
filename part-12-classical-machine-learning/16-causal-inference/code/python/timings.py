"""What the parts of this chapter cost in Python, for comparison with the Rust programs."""

import hashlib
import time

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression

import data
from for_rust import random_graph
from graph import fair_sets
from trial import compare, without_past
from uplift import crossed, two_models


def group(test: str, customer: str) -> int:
    """The lottery with a hash from the standard library."""
    digest = hashlib.blake2b(f"{test}/{customer}".encode(), digest_size=8).digest()
    return int.from_bytes(digest) >> 63


names = [f"customer-{i}" for i in range(1_000_000)]
start = time.perf_counter()
ones = sum(group("button", name) == 0 for name in names)
each = (time.perf_counter() - start) * 1e9 / len(names)
print(
    f"lottery: {ones:,} of {len(names):,} customers in the first group, {each:.0f} ns each"
)

before = data.per_customer("1997-01-01", "1998-01-01")
after = data.per_customer("1998-01-01", "1998-07-01")
rng, n = np.random.default_rng(0), len(after)
start = time.perf_counter()
for _ in range(500):
    np.cov(before, after)
each = (time.perf_counter() - start) * 1e9 / n / 500
print(f"means, variances and covariance: {each:.1f} ns for each customer")

start = time.perf_counter()
for _ in range(4000):
    treated = rng.permutation(n) < n // 2
    compare(after, treated)
    compare(without_past(after, before), treated)
print(f"4,000 lotteries with nothing to find: {time.perf_counter() - start:.1f} s")

graph = random_graph(16, 5)[0]
start = time.perf_counter()
sets = fair_sets(graph, "14", "15")
print(
    f"{len(sets)} smallest fair sets of a graph with 16 nodes: {(time.perf_counter() - start) * 1e3:.0f} ms"
)

rows = data.emails()
rows = rows[rows["mail"].isin(["women", "none"])]
x, y = data.email_columns(rows).to_numpy(), rows["visit"].to_numpy(float)
treated = (rows["mail"] == "women").to_numpy()
half = rng.permutation(len(y)) < len(y) // 2
trees = HistGradientBoostingRegressor(
    max_iter=60,
    learning_rate=0.05,
    max_leaf_nodes=8,
    min_samples_leaf=100,
    random_state=0,
)
print(f"\nuplift models, {half.sum():,} customers      learning   predicting")
for name, learner, model in (
    ("two linear models", two_models, LinearRegression()),
    ("two boosted models", two_models, trees),
    ("crossed (X-learner)", crossed, trees),
):
    learner(x[half], treated[half], y[half], model)
    start = time.perf_counter()
    score = learner(x[half], treated[half], y[half], model)
    learning = time.perf_counter() - start
    start = time.perf_counter()
    score(x[~half])
    predicting = time.perf_counter() - start
    print(f"  {name:32}{1e3 * learning:8.0f} ms{1e3 * predicting:10.0f} ms")
