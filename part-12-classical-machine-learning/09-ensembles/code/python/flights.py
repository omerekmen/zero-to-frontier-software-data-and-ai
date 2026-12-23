"""The flights data of the In practice section: every 2013 departure from New York's three
airports (nycflights13, CC0), with the weather at departure and the aircraft's record.

The question, asked before the aircraft leaves the gate: will the flight arrive 15 minutes or
more after its scheduled time?
"""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

NUMERIC = [
    "weekday", "sched_dep", "sched_arr", "distance", "temp", "dewp", "humid", "wind_dir",
    "wind_speed", "wind_gust", "precip", "pressure", "visib", "built", "seats",
]  # fmt: skip
CATEGORICAL = ["carrier", "origin", "dest"]
FEATURES = NUMERIC + CATEGORICAL

type Array = np.ndarray
type Masks = tuple[Array, Array, Array]  # training, validation and test flights


def load() -> pd.DataFrame:
    """One row per flight that arrived, in time order. The package's own loader needs
    pkg_resources, which setuptools has dropped, so read its files directly."""
    spec = importlib.util.find_spec("nycflights13")
    if spec is None or not spec.submodule_search_locations:
        raise SystemExit("pip install nycflights13==0.0.3")
    folder = Path(spec.submodule_search_locations[0]) / "data"
    flights = pd.read_csv(folder / "flights.csv.zip")
    weather = pd.read_csv(folder / "weather.csv")
    planes = pd.read_csv(folder / "planes.csv")
    flights = flights[flights["arr_delay"].notna()]
    flights = flights.merge(
        weather.drop(columns=["year", "month", "day", "hour"]),
        on=["origin", "time_hour"],
        how="left",
    ).merge(
        planes[["tailnum", "year", "seats"]].rename(columns={"year": "built"}),
        on="tailnum",
        how="left",
    )
    date = pd.to_datetime(flights[["year", "month", "day"]])
    flights["weekday"] = date.dt.day_of_week
    flights["day"] = date.dt.day_of_year
    for name in ("sched_dep", "sched_arr"):
        clock = flights[f"{name}_time"]
        flights[name] = clock // 100 * 60 + clock % 100
    for name in CATEGORICAL:
        flights[name] = flights[name].astype("category")
    flights["late"] = (flights["arr_delay"] >= 15).astype(int)
    return flights.sort_values(
        ["time_hour", "origin"], kind="stable", ignore_index=True
    )


def by_random_rows(flights: pd.DataFrame, seed: int = 0) -> Masks:
    """60% of the flights for training, 20% for validation, 20% for testing."""
    u = np.random.default_rng(seed).random(len(flights))
    return u < 0.6, (u >= 0.6) & (u < 0.8), u >= 0.8


def by_time(flights: pd.DataFrame) -> Masks:
    """Train on January to August, validate on September and October, test on the rest."""
    month = flights["month"].to_numpy()
    return month <= 8, (month == 9) | (month == 10), month >= 11


def by_day(flights: pd.DataFrame, seed: int = 0) -> list[Masks]:
    """Five folds of whole days: each fold tests once, validates once, trains three times."""
    fold = np.random.default_rng(seed).permutation(np.arange(367) % 5)[flights["day"]]
    masks = []
    for k in range(5):
        test, valid = fold == k, fold == (k + 1) % 5
        masks.append((~test & ~valid, valid, test))
    return masks


def daily_loss(flights: pd.DataFrame, p: Array) -> Array:
    """The log loss of the predictions p, summed over the flights of each day."""
    y = flights["late"].to_numpy()
    loss = -np.where(y == 1, np.log(p), np.log1p(-p))
    return np.bincount(flights["day"], loss, minlength=367)


def mean_and_error(totals: Array, counts: Array) -> tuple[float, float]:
    """The mean per flight of daily totals, and its standard error with days, not flights,
    as the independent units."""
    n = counts.sum()
    mean = totals.sum() / n
    return float(mean), float(np.sqrt(np.sum((totals - counts * mean) ** 2)) / n)
