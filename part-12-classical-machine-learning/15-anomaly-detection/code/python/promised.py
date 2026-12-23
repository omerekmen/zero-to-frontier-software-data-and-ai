"""A promise about false alarms: of all alarms, on average at most one in ten is false. How
many normal rows does that take? Network connections, isolation forest."""

import numpy as np

import data
from detectors import DETECTORS
from thresholds import alarms, p_values

SHARE, REPEATS, BATCH = 0.1, 1000, 1000
table, _names, family = data.connections()
x = table.to_numpy()
rng = np.random.default_rng(0)
normal = rng.permutation(np.flatnonzero(family == "normal"))
known = x[normal[:10_000]]
score = DETECTORS["isolation forest"]
rest = np.r_[normal[10_000:], np.flatnonzero(family != "normal")]
s = score(data.standardize(known), data.standardize(x[rest], known))
good, bad = np.split(s, [len(normal) - 10_000])
print(f"{len(good):,} scores of normal connections, {len(bad):,} of attacks")
print(
    f"batches of {BATCH:,} connections, wanted: at most {SHARE:.0%} of the alarms false\n"
)
print("attacks in   normal rows for   batches with     false share     attacks")
print("the batch    the p-values      an alarm         of the alarms   found")
for attacks in (0, 5, 50):
    for size in (100, 300, 1000, 3000, 10_000):
        false_share, found, any_alarm = [], [], []
        for _ in range(REPEATS):
            sample = rng.permutation(good)
            batch = np.r_[
                sample[size : size + BATCH - attacks], rng.choice(bad, attacks)
            ]
            chosen = alarms(p_values(sample[:size], batch), SHARE)
            wrong = chosen[: BATCH - attacks].sum()
            false_share.append(wrong / max(1, chosen.sum()))
            found.append(chosen[BATCH - attacks :].mean() if attacks else np.nan)
            any_alarm.append(chosen.any())
        hit = f"{np.mean(found):.1%}" if attacks else ""
        print(f"{attacks:6}{size:14,}{np.mean(any_alarm):17.1%}", end="")
        print(f"{np.mean(false_share):16.1%}{hit:>16}")
print("\nwith a fixed threshold at 1% false alarms")
level = np.quantile(good[:10_000], 0.99)
high, right = (good[10_000:] > level).mean(), (bad > level).mean()
for attacks in (5, 50):
    a, b = right * attacks, high * (BATCH - attacks)
    print(f"  {attacks:2} attacks: {a:.1f} right and {b:.1f} false alarms", end="")
    print(f", {b / (a + b):.0%} false")
