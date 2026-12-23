"""A flood hides itself. 10,000 connections for training, nobody has cleaned them, and a
growing share is one and the same attack. How much of that attack is still found?"""

import numpy as np
import pandas as pd

import data
import few
from detectors import DETECTORS, neighbour

type Array = np.ndarray

table, attack, _ = data.connections()
x = table.to_numpy()
rng = np.random.default_rng(0)
normal = rng.permutation(np.flatnonzero(attack == "normal"))
flood = rng.permutation(np.flatnonzero(attack == "neptune"))
test = np.r_[normal[20_000:30_000], flood[20_000:22_000]]
detectors = {
    "1st neighbour": neighbour(1),
    "20th neighbour": neighbour(20),
    "8 random rows": few.score,
    "64 random rows": lambda known, new: few.score(known, new, rows=64),
    "isolation forest": DETECTORS["isolation forest"],
    "tails": DETECTORS["tails"],
}
print("share of the attack found at 1% false alarms, by its share among the known rows")
print(f"{'':7}" + "".join(f"{name:>18}" for name in detectors))
lines = []
for share in (0, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3):
    count = round(share * 10_000)
    known = x[np.r_[normal[: 10_000 - count], flood[:count]]]
    z = np.clip(data.standardize(known), -10, 10)
    new = np.clip(data.standardize(x[test], known), -10, 10)
    line = [share]
    for score in detectors.values():
        s = score(z, new)
        line.append(float((s[10_000:] > np.quantile(s[:10_000], 0.99)).mean()))
    print(f"{share:7.1%}" + "".join(f"{value:18.1%}" for value in line[1:]), flush=True)
    lines.append(line)
result = pd.DataFrame(lines, columns=["share", *detectors])
result.round(4).to_csv("flood.csv", index=False)
