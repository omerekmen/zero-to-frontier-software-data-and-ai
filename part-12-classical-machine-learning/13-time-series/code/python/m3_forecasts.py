"""Forecasts for the 3,003 series of the M3 competition with statsforecast 2.1.1: for the
real future, and for the end of the past, as if it were not known yet. Needs Python 3.14;
writes m3_forecasts.npz (about half an hour on two cores)."""

import warnings

import numpy as np
from joblib import Parallel, delayed
from statsforecast.models import AutoARIMA, AutoETS, AutoTheta, SeasonalNaive

from data import Array, Series, m3

PERIODS = ("YEARLY", "QUARTERLY", "MONTHLY", "OTHER")


def forecasts(y: Array, season: int, horizon: int) -> Array:
    """Four methods x (mean, and the ends of the 80% and 95% intervals) x horizon."""
    warnings.simplefilter("ignore")
    out = []
    for model in (
        SeasonalNaive(season),
        AutoETS(season),
        AutoTheta(season),
        AutoARIMA(season_length=season),
    ):
        f = model.forecast(y=y, h=horizon, level=[80, 95])
        names = ("mean", "lo-80", "hi-80", "lo-95", "hi-95")
        out.append([np.broadcast_to(f[name], horizon) for name in names])
    return np.array(out)


def both(s: Series) -> tuple[Array, Array]:
    h = len(s.future)
    return forecasts(s.past, s.season, h), forecasts(s.past[:-h], s.season, h)


if __name__ == "__main__":
    result = {}
    for period in PERIODS:
        series = m3(period)
        done = Parallel(n_jobs=2)(delayed(both)(s) for s in series)
        result[period.lower()] = np.array([d[0] for d in done], np.float32)
        result[period.lower() + "_holdout"] = np.array([d[1] for d in done], np.float32)
        print(period.lower(), result[period.lower()].shape, flush=True)
    np.savez_compressed("m3_forecasts.npz", **result)  # type: ignore[arg-type]
