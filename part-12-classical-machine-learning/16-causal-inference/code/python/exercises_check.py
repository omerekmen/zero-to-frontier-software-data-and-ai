"""The numbers in the answer sketches of the exercises."""

import itertools
import math

import numpy as np
from scipy.stats import norm

import data
from graph import Graph, fair_sets, separated
from natural import jump
from trial import compare, compare_ratio, group_size, without_past

print("4. a course: 40 of 50 with it and 60 of 150 without it pass the exam")
groups = {"diligent": ((40, 36), (30, 24)), "others": ((10, 4), (120, 36))}
for name, k in (("course", 0), ("no course", 1)):
    n, s = (sum(pair[k][i] for pair in groups.values()) for i in (0, 1))
    fair = sum((p[0][0] + p[1][0]) / 200 * p[k][1] / p[k][0] for p in groups.values())
    rates = ", ".join(f"{who} {p[k][1] / p[k][0]:.0%}" for who, p in groups.items())
    print(f"   {name}: {s}/{n} = {s / n:.0%} ({rates}), same mix {fair:.1%}")

print("\n5. from 4.0% to 4.4% buyers:", end="")
need = group_size(math.sqrt(0.04 * 0.96), 0.004)
print(
    f" 16 p (1 - p) / d² = {16 * 0.04 * 0.96 / 0.004**2:,.0f}, exact {need:,}", end=""
)
print(f", {math.ceil(2 * need / 5000)} days with 5,000 visitors a day")

effect = 120 / 1000 - 90 / 1000
print(f"\n6. the offer {effect:.3f}, taking it {effect / 0.3:.3f}")

graph: Graph = {
    "A": set(),
    "B": set(),
    "C": {"A", "B"},
    "T": {"A", "C"},
    "Y": {"T", "B", "C"},
}
print("\n7. fair sets:", [sorted(s) for s in fair_sets(graph, "T", "Y")])
cut = {node: causes - {"T"} for node, causes in graph.items()}
for size in range(4):
    for chosen in itertools.combinations("ABC", size):
        fine = separated(cut, "T", "Y", chosen)
        print(f"   {'+'.join(chosen) or 'nothing'}: {fine}", end="")
print()

before = data.per_customer("1997-01-01", "1998-01-01")
dollars = data.per_customer("1998-01-01", "1998-07-01")
number = data.per_customer("1998-01-01", "1998-07-01", None)
rng, n = np.random.default_rng(0), len(number)
print("\n8. the treatment brings 10% more orders; the past, and a column from the test")
kept: dict[str, list[float]] = {"plain": [], "1997": [], "orders in the test": []}
for _ in range(500):
    treated = rng.permutation(n) < n // 2
    more = 1 + 0.1 * treated
    y = dollars * more
    kept["plain"].append(compare(y, treated).value)
    kept["1997"].append(compare(without_past(y, before), treated).value)
    kept["orders in the test"].append(
        compare(without_past(y, number * more), treated).value
    )
for name, values in kept.items():
    print(f"   {name}: {np.mean(values):.2f}", end="")
print(f"   (true: {0.1 * dollars.mean():.2f})")

print("\n9. half of the treated buyers order once more, for 15 dollars")
per_order, per_customer = [], []
for _ in range(500):
    treated = rng.permutation(n) < n // 2
    again = treated & (number > 0) & (rng.random(n) < 0.5)
    y, orders = dollars + 15 * again, number + again
    per_order.append(compare_ratio(y, orders, treated).value)
    per_customer.append(compare(y, treated).value)
print(f"   dollars per order {np.mean(per_order):+.2f}", end="")
print(f", dollars per customer {np.mean(per_customer):+.2f}")

ratio = 10.7
print(
    f"\n10. E-value of a risk ratio of {ratio}: {ratio + math.sqrt(ratio * (ratio - 1)):.1f}"
)

print("\n11. looks at 25%, 50%, 75% and 100% of a test, 200,000 random tests")
steps = np.cumsum(rng.normal(size=(200_000, 4)), axis=1) / np.sqrt(np.arange(1, 5))
for limit in (norm.ppf(0.975), 2.2, 2.36, 2.5):
    alarms = (np.abs(steps) > limit).any(1).mean()
    print(f"   limit {limit:.2f}: {alarms:.1%}", end="")
print()

votes = data.elections()
share, now = votes["before"].to_numpy(), votes["now"].to_numpy()
print("\n12. the step at 50% of the votes with other widths")
for width in (0.02, 0.05, 0.1, 0.2, 0.4):
    e = jump(share, now, 0.5, width)
    print(f"   {width:.0%}: {e.value:+.1%} ± {1.96 * e.error:.1%}", end="")
print()

print("\n14. real and false winners a month, 20 ideas, a power of 80%")
for works in (0.1, 0.33):
    good, bad = 20 * works * 0.8, 20 * (1 - works) * 0.025
    print(f"   {works:.0%} work: {good:.1f} real, {bad:.2f} false", end="")
    print(f", {bad / (good + bad):.0%} false")

print("\n17. one idea in ten works, and a simulation is right in")
for right in (0.67, 0.83):
    works, not_so = 0.1 * right, 0.9 * (1 - right)
    print(f"   {right:.0%}: {works / (works + not_so):.0%} of its favourites work")

print("\n18. the pill: 40% take it and are well, 50% take it, 25% are well without it")
low, high = 0.4 - 0.75, 0.9 - 0.25
print(f"   effect between {low:+.0%} and {high:+.0%}, a width of {high - low:.0%}")
low, high = (0.4 + 0.25) - (0.4 + 0.25), (0.4 + 0.5) - (0.0 + 0.25)
print(f"   if the pill harms nobody: between {low:+.0%} and {high:+.0%}")
