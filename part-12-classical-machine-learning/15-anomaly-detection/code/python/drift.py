"""The world moves on. The threshold for 1% false alarms was set on one file of network
connections. What happens on a second file, and does a new threshold help?"""

import numpy as np

import data
from detectors import DETECTORS

OLD = 125_973  # the first file has so many rows
table, _names, family = data.connections()
x = table.to_numpy()
rng = np.random.default_rng(0)
normal = np.flatnonzero(family == "normal")
early, late = (
    rng.permutation(normal[normal < OLD]),
    rng.permutation(normal[normal >= OLD]),
)
attacks = np.flatnonzero((family != "normal") & (np.arange(len(x)) >= OLD))
known, calibrate, rest = np.split(early, [30_000, 50_000])
print(
    f"{len(rest):,} normal connections of the first file, {len(late):,} of the second,"
)
print(f"and its {len(attacks):,} attacks")
print("                    false alarms                          attacks found")
print(
    "                    1st file   2nd file   new threshold   old      new threshold"
)
z = np.clip(data.standardize(x[known]), -10, 10)
new = np.clip(data.standardize(x, x[known]), -10, 10)
for name in ("isolation forest", "5th neighbour", "8 random rows"):
    rows = np.r_[calibrate, rest, late, attacks]
    parts = np.cumsum([len(calibrate), len(rest), len(late)])
    a, b, c, d = np.split(DETECTORS[name](z, new[rows]), parts)
    level, fresh = np.quantile(a, 0.99), np.quantile(c[:1000], 0.99)
    print(f"{name:20}{(b > level).mean():8.1%}{(c > level).mean():11.1%}", end="")
    print(f"{(c[1000:] > fresh).mean():16.1%}", end="")
    print(f"{(d > level).mean():11.1%}{(d > fresh).mean():11.1%}")
