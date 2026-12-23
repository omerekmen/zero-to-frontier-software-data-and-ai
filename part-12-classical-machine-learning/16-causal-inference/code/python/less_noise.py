"""CUPED on real customers: how much noise does the past take away? 23,570 customers of a
record shop, their spending in 1997, and a test in the first half of 1998."""

import numpy as np
import pandas as pd

import data
from trial import compare, without_past

ROUNDS, START, END = 4000, "1998-01-01", "1998-07-01"
y = data.per_customer(START, END)
print(
    f"spending in the test: mean {y.mean():.2f}, standard deviation {y.std(ddof=1):.2f}",
    end="",
)
print(f", {np.mean(y > 0):.0%} of the customers buy anything")

print("\nhow far to look back        correlation   variance left")
for name, since in (
    ("December", "1997-12-01"),
    ("three months", "1997-10-01"),
    ("all of 1997", "1997-01-01"),
):
    before = data.per_customer(since, START)
    left = without_past(y, before).var() / y.var()
    print(f"  {name:24}{np.corrcoef(before, y)[0, 1]:11.2f}{left:16.0%}")

before = data.per_customer("1997-01-01", START)
rng, n = np.random.default_rng(0), len(y)
values: dict[tuple[float, str], list[float]] = {}
found: dict[tuple[float, str], int] = {}
errors = {"plain": 0.0, "CUPED": 0.0}
for _ in range(ROUNDS):
    treated = rng.permutation(n) < n // 2
    for lift in (0.0, 0.1):
        seen = np.where(treated, y * (1 + lift), y)
        for way, clean in (("plain", seen), ("CUPED", without_past(seen, before))):
            effect = compare(clean, treated)
            values.setdefault((lift, way), []).append(effect.value)
            found[lift, way] = found.get((lift, way), 0) + (effect.p_value() < 0.05)
            errors[way] += effect.error / ROUNDS / 2
print(f"\n{ROUNDS:,} random splits     no effect   10% more spending   standard error")
for way in ("plain", "CUPED"):
    print(f"  {way:22}{found[0.0, way] / ROUNDS:11.1%}", end="")
    print(f"{found[0.1, way] / ROUNDS:20.1%}{errors[way]:17.2f}")
print(f"the true effect of 10%: {0.1 * y.mean():.2f} dollars")
print(
    f"customers for the same error without CUPED: {(errors['plain'] / errors['CUPED']) ** 2:.2f} times as many"
)

edges = np.arange(-3, 7.01, 0.25)
table = pd.DataFrame({"effect": edges[:-1] + 0.125})
for way in ("plain", "CUPED"):
    table[way] = np.histogram(values[0.1, way], edges)[0] / ROUNDS
table.round(4).to_csv("less_noise.csv", index=False)

squares = np.sort((y - y.mean()) ** 2)[::-1]
print(
    f"\nthe 24 customers who spent most make {squares[:24].sum() / squares.sum():.0%} of the variance"
)
print("nobody counts for more than   customers concerned   10% found   and with CUPED")
rng = np.random.default_rng(1)
for cap in (np.inf, 1000.0, 500.0, 200.0, 100.0):
    past, hits = np.minimum(before, cap), [0, 0]
    for _ in range(2000):
        treated = rng.permutation(n) < n // 2
        seen = np.minimum(np.where(treated, 1.1 * y, y), cap)
        hits[0] += compare(seen, treated).p_value() < 0.05
        hits[1] += compare(without_past(seen, past), treated).p_value() < 0.05
    name = f"${cap:,.0f}" if cap < np.inf else "no limit"
    print(
        f"  {name:20}{(y > cap).mean():25.1%}{hits[0] / 2000:14.0%}{hits[1] / 2000:16.0%}"
    )
