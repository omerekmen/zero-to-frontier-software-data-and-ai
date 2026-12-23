"""The numbers in the answers to the exercises."""

import numpy as np
import pandas as pd
from scipy.stats import chi2, ncx2, rankdata
from sklearn.metrics import roc_auc_score

import data
import few
import forest
from detectors import DETECTORS
from robust import mahalanobis, robust_z
from stream import LIMIT, WEEK, incidents, surprise

type Array = np.ndarray
type Slanted = int | tuple[Array, float, Slanted, Slanted]

thieves, honest = 0.99 * 100, 0.01 * 99_900
print(f"1: {thieves / (thieves + honest):.1%} of the alarms are right")
x = np.array([4, 5, 5, 6, 6, 7, 7, 40.0])
z = (x - x.mean()) / x.std(ddof=1)
print(f"4: mean {x.mean():.0f}, sd {x.std(ddof=1):.2f}, z {z[-1]:.3f}", end="")
print(f", limit {7 / np.sqrt(8):.3f}, robust z {robust_z(x)[-1]:.1f}")
points = np.array([[2.0, 2.0], [2.0, -2.0]])
print("5:", mahalanobis(points, np.zeros(2), np.array([[1, 0.6], [0.6, 1]])).round(2))
cuts = np.array([1 + 0.9, 1 + 1, 0.1 + 1])
print(f"6: cuts {cuts}, usual {forest.usual(3):.3f}", end="")
print(f", scores {(2 ** (-cuts / forest.usual(3))).round(3)}")


def grow(x: Array, room: int, rng: np.random.Generator) -> Slanted:
    """A cut in a random direction through a random point of the box around the rows."""
    if room == 0 or len(x) < 2 or (x == x[0]).all():
        return len(x)
    way: Array = rng.normal(size=(x.shape[1],))
    place = float(rng.uniform(x.min(0), x.max(0)) @ way)
    side = x @ way <= place
    return way, place, grow(x[side], room - 1, rng), grow(x[~side], room - 1, rng)


def depth(tree: Slanted, x: Array) -> Array:
    if isinstance(tree, int):
        return np.full(len(x), forest.usual(tree))
    way, place, left, right = tree
    side, cuts = x @ way <= place, np.ones(len(x))
    cuts[side] += depth(left, x[side])
    cuts[~side] += depth(right, x[~side])
    return cuts


def slanted(z: Array) -> Array:
    rng, rows = np.random.default_rng(0), min(256, len(z))
    room = int(np.ceil(np.log2(rows)))
    picks = [z[rng.choice(len(z), rows, replace=False)] for _ in range(100)]
    return -np.sum([depth(grow(some, room, rng), z) for some in picks], axis=0)


result = []
for name in data.names():
    rows, strange = data.table(name)
    z = data.standardize(rows)
    own = {
        "plain": forest.score(z, z),
        "slanted": slanted(z),
        "8 rows": few.score(z, z),
    }
    own["Mahalanobis"] = DETECTORS["Mahalanobis"](z, z)
    three = ("plain", "8 rows", "Mahalanobis")
    own["mean rank"] = np.sum([rankdata(own[key]) for key in three], axis=0)
    result.append({key: roc_auc_score(strange, score) for key, score in own.items()})
table = pd.DataFrame(result)
print("7 and 8: mean AUC", table.mean().round(3).to_dict())
print(
    f"   slanted better than plain on {(table['slanted'] > table['plain']).sum()} tables",
    end="",
)
better = table["mean rank"] > table[list(three)].max(axis=1)
print(f", mean rank better than all three on {better.sum()}")

rides = data.taxis()
x, day = rides["value"].to_numpy(float), rides["timestamp"].dt
for steps, limit in ((8, 3), (8, 4), (8, 6)):
    alarm = np.abs(surprise(x, steps)) > limit
    print(f"9: limit {limit}: {alarm.sum()} alarms, {len(incidents(alarm))} incidents")
holidays = ["2014-09-01", "2014-10-13", "2014-11-11", "2014-11-27", "2014-12-25"]
holidays += ["2015-01-01", "2015-01-19"]
off = day.strftime("%Y-%m-%d").isin(holidays).to_numpy()
sunday = 48 * ((day.day_of_week.to_numpy() + 1) % 7)  # so many half hours ago
place = np.arange(len(x)) - np.where(off, sunday - WEEK, 0)
past = np.array(
    [np.where(place >= k * WEEK, x[place - k * WEEK], np.nan) for k in range(1, 9)]
)
ratio = pd.Series(np.log(x / np.median(past, axis=0))).rolling(8).mean()
size = 1.4826 * ratio.abs().rolling(4 * WEEK, min_periods=WEEK).median().shift(1)
alarm = ((ratio / size).abs() > LIMIT).to_numpy()
print(
    f"   holidays as Sundays: {alarm.sum()} alarms, {len(incidents(alarm))} incidents"
)
for places in incidents(alarm):
    start, end = rides["timestamp"][places[0]], rides["timestamp"][places[-1]]
    print(f"   {start:%a %d %b %H:%M} to {end:%a %d %b %H:%M}, {len(places)} alarms")

print("10: rows set aside for one row in 1,000:", round(1000 / 0.1) - 1)
print("11:", {m: round(0.97**m, 4) for m in (8, 20, 64, 256)})
found = {d: ncx2.sf(chi2.isf(0.01, d), d, 36) for d in range(50, 200)}
half = max(d for d, share in found.items() if share > 0.5)
print(
    f"12: half are found up to {half} columns; rough formula {(36 / 2.326) ** 2 / 2:.0f}"
)
print(
    f"13: {1000 * 50 * 24 * 60:,} values a day, one in {72_000_000 / 10:,.0f}", end=""
)
print(f"; per machine and hour one in {1000 * 24 / 10:,.0f}")
odds = (0.05 / 0.95) / (0.001 / 0.999)
print(
    f"14: worth it from {10 / 200:.0%}, which is {odds:.1f} times more likely under fraud"
)
print(f"18: a distance below 7 has probability {chi2.cdf(49, 100):.1e}", end="")
print(f", median distance {np.sqrt(chi2.median(100)):.2f}")
