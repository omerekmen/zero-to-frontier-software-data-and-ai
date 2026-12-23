"""Forecasts that add up. Overnight trips in Australia: 304 series at the bottom (region and
purpose), 425 with all their sums. Every series is forecast on its own, then all forecasts
are moved, as little as possible, until the parts add up to the wholes. Needs Python 3.14
(statsforecast); writes hierarchy.csv for the chart."""

import csv
import warnings

import numpy as np
from joblib import Parallel, delayed
from statsforecast.models import AutoETS

from data import Array, tourism

LEVELS = (
    ("Australia", ()),
    ("purpose", ("Purpose",)),
    ("state", ("State",)),
    ("state and purpose", ("State", "Purpose")),
    ("region", ("State", "Region")),
    ("region and purpose", ("State", "Region", "Purpose")),
)


def sums() -> tuple[Array, Array]:
    """The matrix that turns the bottom series into all series, and the level of every row."""
    labels, _ = tourism()
    rows, level = [], []
    for i, (_, by) in enumerate(LEVELS):
        keys = (
            labels[list(by)].agg("/".join, axis=1)
            if by
            else labels["State"].map(lambda _: "")
        )
        for key in keys.unique():
            rows.append(keys.to_numpy() == key)
            level.append(i)
    return np.array(rows, float), np.array(level)


def one(y: Array, horizon: int) -> tuple[Array, Array]:
    """The forecast of one series, and its one-step errors on the past."""
    warnings.simplefilter("ignore")
    f = AutoETS(season_length=4).forecast(y=y, h=horizon, fitted=True)
    return f["mean"], y - f["fitted"]


def shrunk(errors: Array) -> Array:
    """The covariance of the errors, its correlations pulled towards 0 by an amount that
    the data choose (Schaefer and Strimmer, 2005)."""
    e = errors - errors.mean(1, keepdims=True)
    n, sd = e.shape[1], e.std(1)
    z = e / sd[:, None]
    r = z @ z.T / n
    noise = ((z**2) @ (z**2).T / n - r**2) / n
    off = ~np.eye(len(r), dtype=bool)
    pull = min(1.0, noise[off].sum() / (r[off] ** 2).sum())
    return ((1 - pull) * r + pull * np.eye(len(r))) * np.outer(sd, sd)


def reconcile(s: Array, w: Array, f: Array) -> Array:
    """The nearest forecasts that add up, where W says how far each one may be moved
    (Wickramasuriya, Athanasopoulos and Hyndman, 2019)."""
    ws = np.linalg.solve(w, s)
    return s @ np.linalg.solve(s.T @ ws, ws.T @ f)


if __name__ == "__main__":
    s, level = sums()
    y = s @ tourism()[1]
    horizon, windows = 4, 24
    print(
        f"{s.shape[1]} series at the bottom, {len(s)} with their sums, {y.shape[1]} quarters"
    )
    errors: dict[str, list[Array]] = {}
    bias: dict[str, list[float]] = {}
    gaps, left = [], []
    for back in range(windows):
        stop = y.shape[1] - horizon - back
        done = Parallel(n_jobs=2)(delayed(one)(row[:stop], horizon) for row in y)
        f = np.array([d[0] for d in done])
        e = np.array([d[1] for d in done])
        truth = y[:, stop : stop + horizon]
        bottom = f[level == len(LEVELS) - 1]
        gaps.append(abs(s @ bottom - f)[0] / f[0])
        ways = {
            "each on its own": f,
            "only the bottom": s @ bottom,
            "all, weights by variance": reconcile(s, np.diag(e.var(1)), f),
            "all, with correlations": reconcile(s, shrunk(e), f),
        }
        for name, g in ways.items():
            errors.setdefault(name, []).append((g - truth) ** 2)
            bias.setdefault(name, []).append(float((g[0] / truth[0] - 1).mean()))
        for name in ("all, weights by variance", "all, with correlations"):
            g = ways[name]
            left.append(abs(s @ g[level == len(LEVELS) - 1] - g)[0] / g[0])
    print(
        f"The sum of the bottom forecasts misses the forecast of the whole by {np.mean(gaps):.1%}"
    )
    print(f"  after the correction by {np.max(left):.1%}")
    print(
        f"Root mean squared error, 1 to {horizon} quarters ahead, {windows} windows, in thousands"
    )
    print("  " + " " * 26 + "  ".join(f"{name:>18s}" for name, _ in LEVELS))
    table = {}
    for name, e2 in errors.items():
        rmse = np.sqrt(np.mean(e2, axis=(0, 2)))
        table[name] = [rmse[level == i].mean() for i in range(len(LEVELS))]
        print(f"  {name:26s}" + "  ".join(f"{v:18.1f}" for v in table[name]))
    base = np.array(table["each on its own"])
    print("  change against each on its own")
    for name, row in table.items():
        print(
            f"  {name:26s}" + "  ".join(f"{v:18.1%}" for v in np.array(row) / base - 1)
        )
    year = y[0].reshape(-1, 4).sum(1) / 1000
    print(
        f"Trips in Australia in the last year: {year[-1]:.1f} million, six years ",
        end="",
    )
    print(f"before {year[-7]:.1f}; the forecasts of the whole are too low by")
    for name, share in bias.items():
        print(f"  {name:26s}{-np.mean(share):.1%}")
    with open("hierarchy.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["level", "alone", "bottom", "variance", "correlations"])
        for i, (name, _) in enumerate(LEVELS):
            writer.writerow(
                [name, *(f"{table[n][i] / base[i] - 1:.4f}" for n in errors)]
            )
