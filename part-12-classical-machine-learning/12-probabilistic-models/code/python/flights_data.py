"""Did the flight arrive 15 minutes late or more? 327,346 flights from New York in 2013
(the package nycflights13, CC0), with 26 features known before departure."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

type Array = np.ndarray


def load() -> tuple[Array, Array, Array]:
    """The features with a column of ones, whether the flight was late, and the month. The
    package's own loader needs pkg_resources, which setuptools has dropped."""
    spec = importlib.util.find_spec("nycflights13")
    if spec is None or not spec.submodule_search_locations:
        raise SystemExit("pip install nycflights13==0.0.3")
    folder = Path(spec.submodule_search_locations[0]) / "data"
    table = pd.read_csv(folder / "flights.csv.zip").dropna(subset=["arr_delay"])
    hour = table["sched_dep_time"].to_numpy() / 100
    numbers = np.stack([hour, hour**2, np.log(table["distance"].to_numpy())], axis=1)
    month, day = table["month"].to_numpy(), table["day"].to_numpy()
    first = np.datetime64("2013-01-01").astype(int) + 3  # Monday is 0
    start = np.cumsum([0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30])
    weekday = (first + start[month - 1] + day - 1) % 7
    parts = [np.ones(len(day)), *((numbers - numbers.mean(0)) / numbers.std(0)).T]
    parts += [weekday == d for d in range(1, 7)]
    for name in ("carrier", "origin"):
        labels = table[name].to_numpy()
        kinds, counts = np.unique(labels, return_counts=True)
        parts += [labels == kind for kind in kinds[np.argsort(-counts)][1:]]
    late = (table["arr_delay"].to_numpy() >= 15).astype(float)
    return np.column_stack(parts).astype(float), late, month


if __name__ == "__main__":
    x, late, month = load()
    print(f"{len(x):,} flights, {x.shape[1] - 1} features, {late.mean():.1%} late")
    share = [f"{late[month == m].mean():.0%}" for m in range(1, 13)]
    print("late by month:", *share)
