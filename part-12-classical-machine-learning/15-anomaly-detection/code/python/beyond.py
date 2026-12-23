"""One false alarm in 100,000, from 10,000 values? Thresholds beyond the largest value seen."""

import numpy as np
from scipy import stats

import data
from detectors import DETECTORS
from thresholds import beyond

SHAPES = {
    "normal": stats.norm(),
    "exponential": stats.expon(),
    "Student t, 4": stats.t(4),
    "lognormal": stats.lognorm(1),
    "gamma, 0.5": stats.gamma(0.5),
}
rng = np.random.default_rng(0)
print(
    "false alarms, as a multiple of the wanted number: median (5% to 95%) of 1,000 runs"
)
print(f"{'':28}{'mean + z sd':>22}{'largest value':>22}{'peaks over 95%':>22}")
for n, rate in ((10_000, 1e-4), (10_000, 1e-5)):
    print(f"{n:,} values, wanted {rate:g}")
    for name, shape in SHAPES.items():
        runs = []
        for _ in range(1000):
            x = shape.rvs(n, random_state=rng)
            bell = x.mean() + stats.norm.isf(rate) * x.std()
            runs.append(shape.sf([bell, x.max(), beyond(x, rate)]) / rate)
        middle, low, high = np.quantile(runs, [0.5, 0.05, 0.95], axis=0)
        cells = [f"{m:.1f} ({lo:.1f}-{hi:.1f})" for m, lo, hi in zip(middle, low, high)]
        print(f"  {name:26}" + "".join(f"{cell:>22}" for cell in cells))

table, _names, family = data.connections()
rows = table.to_numpy()
normal = rng.permutation(np.flatnonzero(family == "normal"))
known = rows[normal[:10_000]]
z, new = data.standardize(known), data.standardize(rows[normal[10_000:]], known)
print(
    f"\nscores of {len(new):,} real normal connections; thresholds from 1,000 of them,"
)
print(
    "tested on the others: false alarms as a multiple of the wanted number, mean of 300"
)
print(f"{'':28}{'mean + z sd':>22}{'largest or quantile':>22}{'peaks over 95%':>22}")
for name in ("isolation forest", "8 random rows", "tails"):
    s = DETECTORS[name](z, new)
    for rate in (1e-3, 1e-4):
        total = np.zeros(3)
        for _ in range(300):
            order = rng.permutation(len(s))
            a, b = s[order[:1000]], s[order[1000:]]
            bell = a.mean() + stats.norm.isf(rate) * a.std()
            seen = np.quantile(a, 1 - rate, method="higher")
            levels = np.array([bell, seen, beyond(a, rate)])
            total += (b[:, None] > levels).mean(0) / rate / 300
        print(f"  {name:18}{rate:8.4f}" + "".join(f"{value:22.1f}" for value in total))
