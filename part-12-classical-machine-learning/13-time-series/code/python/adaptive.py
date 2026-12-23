"""Intervals without a model: conformal intervals from past errors, and a version that adapts
its level when it misses (Gibbs and Candes, 2021). Writes adaptive.csv for the chart."""

import csv

import numpy as np
import pandas as pd

from demand import boost, table

type Array = np.ndarray


def adapt(score: Array, known: Array, level: float, step: float, group: Array) -> Array:
    """Whether each score lies inside. `score` is |error|, `known` the scores before. After
    every group (a day) the level moves up if too many scores were outside."""
    alpha, inside = level, np.empty(len(score), bool)
    past = np.sort(known)
    for g in np.unique(group):
        rows = group == g
        q = np.quantile(past, np.clip(1 - alpha, 0, 1)) if alpha > 0 else np.inf
        inside[rows] = score[rows] <= q
        alpha += step * (level - np.mean(~inside[rows]))
    return inside


if __name__ == "__main__":
    x, y = table()
    ready = x.notna().all(axis=1).to_numpy()
    cols = [
        "slot",
        "weekday",
        "day",
        "holiday",
        "day after",
        "1 days ago",
        "2 days ago",
        "7 days ago",
        "14 days ago",
        "last known",
        "heat yesterday",
    ]
    t = pd.DatetimeIndex(x.index)
    half = 2 * t.year + (t.month > 6)  # half years, counted
    first, check, test = ready & (half < 4027), half == 4027, t.year == 2014
    model = boost().fit(x[cols][first], y[first])
    known = abs(y[check] - model.predict(x[cols][check]))
    f = model.predict(x[cols][test])
    score, day = abs(y[test] - f), t[test].day_of_year.to_numpy()
    q = np.quantile(known, 0.9)
    fixed = score <= q
    print(
        f"90% intervals for 2014, from the errors of the second half of 2013: +-{q:.0f} MW"
    )
    ways = {"fixed": fixed}
    for step in (0.005, 0.02, 0.1):
        ways[f"adapted, step {step}"] = adapt(score, known, 0.1, step, day)
    month = t[test].month.to_numpy()
    print(
        "  inside, by month     "
        + "  ".join(f"{m:4d}" for m in range(1, 13))
        + "   year"
    )
    for name, inside in ways.items():
        parts = "  ".join(f"{inside[month == m].mean():4.0%}" for m in range(1, 13))
        print(f"  {name:20s} {parts}   {inside.mean():.1%}")
    worst = {
        n: np.mean([i[day == d].mean() < 0.5 for d in np.unique(day)])
        for n, i in ways.items()
    }
    print(
        "  days with less than half inside:",
        ", ".join(f"{n} {w:.0%}" for n, w in worst.items()),
    )
    with open("adaptive.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["day", "fixed", "adapted"])
        for d in np.unique(day):
            near = abs(day - d) <= 15
            row = ways["fixed"][near].mean(), ways["adapted, step 0.02"][near].mean()
            writer.writerow([d, *(f"{v:.4f}" for v in row)])
