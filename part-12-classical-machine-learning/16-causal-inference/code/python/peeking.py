"""Looking at a test before it is over. The customers of the record shop enter a test one after
another, and somebody looks after every 1,000. First nothing is different between the groups,
then the treated spend more."""

import numpy as np
import pandas as pd
from scipy.stats import norm

import data

ROUNDS, STEP, LOOKS = 4000, 1000, 23
y = data.per_customer("1998-01-01", "1998-07-01")
rng = np.random.default_rng(0)
usual = float(norm.ppf(0.975))
people = STEP * np.arange(1, LOOKS + 1)
start = people[-1] / 8.2
anytime = np.sqrt((1 + start / people) * np.log((1 + people / start) / 0.05**2))


def scores(lift: float) -> np.ndarray:
    """Effect divided by its standard error, at every look of every test."""
    out = np.empty((ROUNDS, LOOKS))
    for r in range(ROUNDS):
        order = rng.permutation(len(y))[: people[-1]]
        treated = rng.random(len(order)) < 0.5
        v = y[order] * np.where(treated, 1 + lift, 1.0)
        sums = []
        for group in (treated, ~treated):
            n, s, q = (
                np.cumsum(c)[people - 1] for c in (group, v * group, v**2 * group)
            )
            sums.append((s / n, (q / n - (s / n) ** 2) / (n - 1)))
        (a, va), (b, vb) = sums
        out[r] = (a - b) / np.sqrt(va + vb)
    return out


z = np.abs(scores(0.0))
alarms = pd.DataFrame(
    {
        "people": people,
        "look": np.arange(1, LOOKS + 1),
        "usual": np.maximum.accumulate(z > usual, axis=1).mean(0),
        "anytime": np.maximum.accumulate(z > anytime, axis=1).mean(0),
    }
)
alarms.round(4).to_csv("peeking.csv", index=False)
print("no effect: share of tests with an alarm at any look so far")
print("   looks   usual limit 1.96   limit for any time")
for i in (0, 1, 4, 9, 22):
    row = alarms.iloc[i]
    print(f"  {i + 1:6}{row['usual']:18.1%}{row['anytime']:21.1%}")
print(f"the limit for any time falls from {anytime.max():.2f} to {anytime.min():.2f}")

print("\na real effect: share found, and customers needed on average")
print("  effect   one look at the end   any time   customers")
for lift in (0.1, 0.2, 0.3, 0.5):
    z = scores(lift)
    hit = z > anytime
    needed = np.where(hit.any(1), people[hit.argmax(1)], people[-1])
    print(
        f"  {lift:+6.0%}{(z[:, -1] > usual).mean():22.1%}{hit.any(1).mean():11.1%}{needed.mean():12,.0f}"
    )
