"""Revenue per order: the lottery draws customers, but the ratio counts orders. 2,000 tests of
nothing at all show what happens if one treats every order as a separate observation."""

import numpy as np

import data
from trial import compare, compare_ratio

ROUNDS = 2000
rows = data.orders()
who = rows["customer"].to_numpy() - 1
n = who.max() + 1
number = np.bincount(who).astype(float)
ratios = {
    "dollars per order": rows["dollars"].to_numpy(),
    "records per order": rows["cds"].to_numpy(float),
    "share of orders above $50": (rows["dollars"] > 50).to_numpy(float),
}
print(
    f"{len(rows):,} orders of {n:,} customers; the busiest one ordered {number.max():.0f} times"
)
rng = np.random.default_rng(0)
false = {name: [0, 0] for name in ratios}
for _ in range(ROUNDS):
    treated = rng.permutation(n) < n // 2
    for name, value in ratios.items():
        total = np.bincount(who, value)
        false[name][0] += compare(value, treated[who]).p_value() < 0.05
        false[name][1] += compare_ratio(total, number, treated).p_value() < 0.05
print("\nfalse alarms at 5%             orders as rows   customers as rows")
for name, (orders, customers) in false.items():
    print(f"  {name:28}{orders / ROUNDS:14.1%}{customers / ROUNDS:20.1%}")
