"""An A/B test from the plan to the result: 64,000 customers, two e-mails, and nothing for a
third of them."""

import numpy as np

import data
from trial import compare, group_size, lottery_check

rows = data.emails()
none = rows[rows["mail"] == "none"]

print("before the test: customers per group to find an effect with 80% probability")
for name, size in (("visit", 0.01), ("conversion", 0.001), ("spend", 0.10)):
    spread = float(none[name].std())
    print(f"  {name:12} now {none[name].mean():8.4f}, effect {size:6.3f}:", end="")
    print(f" {group_size(spread, size):9,}")

counts = rows["mail"].value_counts()[["none", "men", "women"]]
print(
    f"\nthe lottery: {counts.to_dict()}, p = {lottery_check(counts.to_numpy(float), np.ones(3)):.2f}"
)
known = data.email_columns(rows)
means = known.groupby(rows["mail"].to_numpy()).mean()
gap = ((means.max() - means.min()) / known.std()).max()
print(
    f"largest gap between two groups in {known.shape[1]} columns: {gap:.3f} standard deviations"
)

print("\nafter two weeks")
for name in ("visit", "conversion", "spend"):
    print(f"  {name:12} none {none[name].mean():.4f}", end="")
    for mail in ("men", "women"):
        part = rows[rows["mail"].isin([mail, "none"])]
        effect = compare(part[name].to_numpy(float), (part["mail"] == mail).to_numpy())
        low, high = effect.interval()
        print(f" | {mail}: {effect.value:+.4f} ({low:.4f} to {high:.4f})", end="")
    print()

lucky = rows["spend"].nlargest(5)
print(
    f"\nthe five largest orders: {lucky.tolist()}, {lucky.sum() / rows['spend'].sum():.1%} of the revenue"
)
buyers = rows[rows["conversion"] == 1].groupby("mail")["spend"].mean()
print("spending per buyer:", buyers.round(2).to_dict())
