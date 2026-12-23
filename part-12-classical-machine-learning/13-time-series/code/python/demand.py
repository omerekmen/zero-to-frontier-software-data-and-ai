"""Tomorrow's electricity in Victoria, every half hour: what a model may know at midnight,
and what happens if it knows more. Writes demand.csv for the chart."""

import csv

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from data import demand

type Array = np.ndarray


def at(values: Array, when: Array) -> Array:
    """The values at these positions; NaN before the first."""
    return np.where(when >= 0, values[np.maximum(when, 0)], np.nan)


def table() -> tuple[pd.DataFrame, Array]:
    """One row per half hour. `ago` columns are known at the midnight before."""
    load = demand()
    y, c = load["megawatts"].to_numpy(), load["celsius"].to_numpy()
    t = pd.DatetimeIndex(load.index)
    slot = t.hour * 2 + t.minute // 30
    x = pd.DataFrame(index=t)
    x["slot"], x["weekday"], x["day"] = slot, t.day_of_week, t.day_of_year
    holiday = load["holiday"].to_numpy()
    x["holiday"] = holiday
    x["day after"] = np.append(np.zeros(48, bool), holiday[:-48])
    now = np.arange(len(y))
    midnight = np.maximum.accumulate(np.where(slot == 0, now, 0))  # when this day began
    for d in (1, 2, 7, 14):  # never later than midnight, even when the clocks change
        x[f"{d} days ago"] = at(y, np.minimum(now - 48 * d, midnight - 1))
    x["last known"] = at(y, midnight - 1)
    x["heat yesterday"] = at(c, np.minimum(now - 48, midnight - 1))
    x["heat today"] = c
    past = np.stack([c[np.maximum(now - k, 0)] for k in range(0, 48, 2)])
    x["heat, last 24 h"] = past.mean(0)
    x["half an hour ago"] = np.append(np.nan, y[:-1])
    return x, y


def boost() -> XGBRegressor:
    return XGBRegressor(
        n_estimators=500,
        learning_rate=0.05,
        max_depth=7,
        min_child_weight=10,
        subsample=0.8,
        colsample_bytree=0.8,
        n_jobs=2,
    )


def linear(x: pd.DataFrame) -> Array:
    """The same facts for a linear model: a bend for the heat, one level per half hour,
    apart for working days, Saturdays and Sundays."""
    kind = np.select([x["weekday"] == 5, (x["weekday"] == 6) | x["holiday"]], [1, 2], 0)
    slots = np.eye(48 * 3)[x["slot"] + 48 * kind]
    angle = 2 * np.pi * x["day"].to_numpy() / 365.25
    waves = np.column_stack([f(k * angle) for k in (1, 2) for f in (np.sin, np.cos)])
    names = [str(name) for name in x]
    numbers = [n for n in names if "ago" in n or n == "last known"]
    parts = [slots, waves, x[numbers].to_numpy()]
    for name in (n for n in names if "heat" in n):
        c = x[name].to_numpy()[:, None]
        bends = np.maximum(c - np.array([-50, 18, 24, 30, 36]), 0)
        parts += [bends, bends * np.isin(x["slot"], range(20, 44))[:, None]]
    return np.column_stack(parts)


if __name__ == "__main__":
    x, y = table()
    ready = x.notna().all(axis=1).to_numpy()
    times = pd.DatetimeIndex(x.index)
    year = times.year.to_numpy()
    learn, test = ready & (year < 2014), year == 2014
    calendar = ["slot", "weekday", "day", "holiday", "day after"]
    before = ["1 days ago", "2 days ago", "7 days ago", "14 days ago", "last known"]
    columns = {
        "calendar and past demand": calendar + before,
        "... and yesterday's heat": calendar + before + ["heat yesterday"],
        "... and today's heat": calendar
        + before
        + ["heat yesterday", "heat today", "heat, last 24 h"],
        "... and half an hour ago": [*x.columns],
    }
    print(f"2014, {test.sum():,} half hours, learned from 2012 and 2013; mean error")
    kept = {"truth": y[test]}

    def report(name: str, f: Array) -> None:
        error = abs(y[test] - f)
        hot = error[y[test] > 7_500].mean()
        print(
            f"  {name:42s} {error.mean():5.0f} MW  {100 * np.mean(error / y[test]):5.2f}%"
            f"   above 7,500 MW: {hot:5.0f} MW"
        )
        kept[name] = f

    report("the same half hour yesterday", x["1 days ago"].to_numpy()[test])
    report("the same half hour a week ago", x["7 days ago"].to_numpy()[test])
    for name, cols in columns.items():
        part = x[cols]
        scale = StandardScaler().fit(linear(part)[learn])
        ridge = Ridge(1.0).fit(scale.transform(linear(part)[learn]), y[learn])
        report(f"{name}, linear", ridge.predict(scale.transform(linear(part)[test])))
        report(
            f"{name}, boosting", boost().fit(part[learn], y[learn]).predict(part[test])
        )

    top = int(np.argmax(np.where(test, y, 0)))
    print(
        f"\nThe peak: {times[top]:%Y-%m-%d %H:%M}, {y[top]:,.0f} MW at {x['heat today'].iloc[top]:.1f} degrees"
    )
    print(f"  the largest value before 2014: {y[learn].max():,.0f} MW")
    peak = top - int(np.argmax(test))
    for name in kept:
        print(f"  {name:42s} {kept[name][peak]:7,.0f} MW")

    print("\nThe same boosting model, judged on 2012 and 2013 in two ways")
    cols = columns["... and yesterday's heat"]
    xa, ya, ta = x[cols][learn], y[learn], times[learn]
    errors = []
    for a, b in KFold(5, shuffle=True, random_state=0).split(xa):
        f = boost().fit(xa.iloc[a], ya[a]).predict(xa.iloc[b])
        errors.append(abs(ya[b] - f).mean())
    print(f"  shuffled, 5 parts            {np.mean(errors):4.0f} MW")
    errors = []
    for m in (3, 6, 9, 12):
        cut = pd.Timestamp(2013, m, 1, tz=ta.tz)
        inside = (ta >= cut) & (ta < cut + pd.Timedelta(days=30))
        f = boost().fit(xa[ta < cut], ya[ta < cut]).predict(xa[inside])
        errors.append(abs(ya[inside] - f).mean())
    print(
        f"  learning only from the past  {np.mean(errors):4.0f} MW",
        [round(float(e)) for e in errors],
    )

    with open("demand.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        names = [
            "truth",
            "the same half hour a week ago",
            "... and yesterday's heat, boosting",
            "... and today's heat, boosting",
            "... and today's heat, linear",
        ]
        writer.writerow(
            ["time", "truth", "week_ago", "boosting", "with_weather", "linear"]
        )
        start = peak - 48 * 5
        start -= start % 48
        for i in range(start, start + 48 * 9):
            stamp = times[test][i]
            writer.writerow(
                [f"{stamp:%m-%d %H:%M}", *(f"{kept[n][i]:.0f}" for n in names)]
            )
