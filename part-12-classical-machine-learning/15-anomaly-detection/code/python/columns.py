"""Useless columns drown an anomaly. 6 standard deviations in one column, or the same distance
spread evenly over all columns: what is still found at 1% false alarms?"""

import numpy as np
import pandas as pd
from scipy.stats import chi2, ncx2, norm

from detectors import DETECTORS

SIZE, ROWS = 6.0, 5000
rng = np.random.default_rng(0)


def largest(columns: int, shift: float, shifted: int) -> float:
    """How often the largest of all |z| is above its limit."""
    limit = norm.isf((1 - 0.99 ** (1 / columns)) / 2)
    quiet = norm.cdf(limit - shift) - norm.cdf(-limit - shift)
    return float(1 - quiet**shifted * 0.99 ** ((columns - shifted) / columns))


print(
    "found        by formula: sum of squares, largest value    isolation   20th       tails"
)
print(
    "columns      (either)    in one column    spread out      forest      neighbour       "
)
lines = []
for columns in (1, 3, 10, 30, 100, 300, 1000):
    total = ncx2.sf(chi2.isf(0.01, columns), columns, SIZE**2)
    one = largest(columns, SIZE, 1)
    spread = largest(columns, SIZE / np.sqrt(columns), columns)
    known, new = rng.normal(size=(ROWS, columns)), rng.normal(size=(2 * ROWS, columns))
    new[ROWS:, 0] += SIZE
    found = []
    for name in ("isolation forest", "20th neighbour", "tails"):
        s = DETECTORS[name](known, new)
        found.append(float((s[ROWS:] > np.quantile(s[:ROWS], 0.99)).mean()))
    print(f"{columns:7}{total:14.1%}{one:17.1%}{spread:14.1%}", end="")
    print("".join(f"{value:12.1%}" for value in found))
    lines.append((columns, total, one, spread, *found))
names = ["columns", "sum", "one", "spread", "forest", "neighbour", "tails"]
pd.DataFrame(lines, columns=names).round(4).to_csv("columns.csv", index=False)

length = np.sqrt(
    np.concatenate([(rng.normal(size=(10_000, 100)) ** 2).sum(1) for _ in range(10)])
)
print(f"\n100 columns, {len(length):,} rows: distance from the middle", end="")
print(f" {length.min():.1f} to {length.max():.1f}, mean {length.mean():.2f}")
print("the row with zeros everywhere has the highest density, and distance 0")
