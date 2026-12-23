"""Segments without natural groups: the aircraft that flew from New York in 2013, described by
how they were used. Choose k by stability, name the segments, keep the numbers stable when the
model is fitted again, and assign new aircraft."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import HDBSCAN, KMeans
from sklearn.metrics import adjusted_rand_score, confusion_matrix, silhouette_score
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

from data import Array


def flights() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Completed flights and the aircraft register, from the package nycflights13 (CC0)."""
    spec = importlib.util.find_spec("nycflights13")
    if spec is None or not spec.submodule_search_locations:
        raise SystemExit("pip install nycflights13")
    folder = Path(spec.submodule_search_locations[0]) / "data"
    table = pd.read_csv(folder / "flights.csv.zip").dropna(
        subset=["air_time", "tailnum"]
    )
    table["weekend"] = (
        pd.to_datetime(table[["year", "month", "day"]]).dt.day_of_week >= 5
    )
    table["jfk"], table["lga"] = table["origin"] == "JFK", table["origin"] == "LGA"
    return table, pd.read_csv(folder / "planes.csv").set_index("tailnum")


def usage(table: pd.DataFrame, at_least: int) -> pd.DataFrame:
    """One row per aircraft: how often, how far, to how many places, when and from where."""
    out = table.groupby("tailnum").agg(
        flights=("flight", "size"),
        miles=("distance", "mean"),
        spread=("distance", "std"),
        places=("dest", "nunique"),
        hour=("hour", "mean"),
        jfk=("jfk", "mean"),
        lga=("lga", "mean"),
        weekend=("weekend", "mean"),
    )
    return out[out["flights"] >= at_least]


def features(u: pd.DataFrame) -> pd.DataFrame:
    """Counts and distances on a log scale: twice as much is one step, however large."""
    return u.assign(**{c: np.log(u[c]) for c in ("flights", "miles", "places")})


def fit(u: pd.DataFrame, k: int) -> Pipeline:
    model = make_pipeline(StandardScaler(), KMeans(k, n_init=20, random_state=0))
    return model.fit(features(u))


def matched(old: Array, new: Array) -> Array:
    """The new labels renumbered so that they agree with the old ones as often as possible
    (the assignment problem, solved by the Hungarian method)."""
    rows, columns = linear_sum_assignment(-confusion_matrix(old, new))
    number = np.empty(len(rows), dtype=int)
    number[columns] = rows
    return number[new]


if __name__ == "__main__":
    table, register = flights()
    u = usage(table, 20)
    x = StandardScaler().fit_transform(features(u))
    print(f"{len(u):,} aircraft with at least 20 flights, 8 features")

    first, second = (
        usage(table[table["month"] <= 6], 10),
        usage(table[table["month"] > 6], 10),
    )
    shared = first.index.intersection(second.index)
    print(
        f"{len(shared):,} aircraft with at least 10 flights in each half of the year\n"
    )
    print("1. How many segments? Halves: each half of the year clustered on its own")
    print(
        "   k   silhouette   halves: adjusted Rand index   same segment after matching"
    )
    for k in range(2, 10):
        a, b = (fit(half.loc[shared], k)[-1].labels_ for half in (first, second))
        labels = fit(u, k)[-1].labels_
        print(
            f"   {k}   {silhouette_score(x, labels):10.3f}   {adjusted_rand_score(a, b):27.3f}"
            f"   {np.mean(matched(a, b) == a):27.1%}"
        )
    labels = HDBSCAN(min_cluster_size=50, copy=True).fit_predict(x)
    print(
        f"   HDBSCAN: {labels.max() + 1} clusters, {np.mean(labels < 0):.0%} of the aircraft are noise"
    )

    k = 5
    model = fit(u, k)
    order = np.argsort(-np.bincount(model[-1].labels_))
    segment = np.argsort(order)[model[-1].labels_]
    print(f"\n2. The {k} segments, means of the features")
    profile = u.groupby(segment).mean()
    profile.insert(0, "aircraft", np.bincount(segment))
    print(profile.round(2).to_string())

    print("\n3. What the clustering did not see")
    carrier = (
        table.groupby("tailnum")["carrier"].agg(lambda s: s.mode()[0]).loc[u.index]
    )
    delay = table.groupby("tailnum")["arr_delay"].mean().loc[u.index]
    seats = register["seats"].reindex(u.index)
    for c in range(k):
        there = segment == c
        top = carrier[there].value_counts(normalize=True).head(3)
        names = ", ".join(f"{name} {share:.0%}" for name, share in top.items())
        print(
            f"   segment {c}: median seats {seats[there].median():.0f},"
            f" mean arrival delay {delay[there].mean():4.1f} min; {names}"
        )

    print("\n4. In use: a model fitted on January to June, applied to July to December")
    a, b = first.loc[shared], second.loc[shared]
    old = fit(a, k)
    before, after = old[-1].labels_, old.predict(features(b))
    fresh = fit(b, k)[-1].labels_
    print(
        f"   aircraft that move to another segment, same model:    {np.mean(before != after):.1%}"
    )
    print(
        f"   labels that change when the model is fitted again:    {np.mean(before != fresh):.1%}"
    )
    print(
        f"   the same after matching the numbers of the segments:  {np.mean(before != matched(before, fresh)):.1%}"
    )
