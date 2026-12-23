"""The automatic methods of statsforecast 2.1.1 on 200 monthly series of the M3 competition,
one after the other on one core. Needs Python 3.14."""

import time
import warnings

import numpy as np
from statsforecast.models import AutoARIMA, AutoETS, AutoTheta, SeasonalNaive

from data import m3
from scores import mase

if __name__ == "__main__":
    warnings.simplefilter("ignore")
    series = m3("MONTHLY")[::7][:200]
    print(
        f"{len(series)} monthly series, {np.mean([len(s.past) for s in series]):.0f} months on average"
    )
    for name, model in (
        ("SeasonalNaive", SeasonalNaive(12)),
        ("AutoTheta", AutoTheta(12)),
        ("AutoETS", AutoETS(12)),
        ("AutoARIMA", AutoARIMA(season_length=12)),
    ):
        model.forecast(y=series[0].past, h=18)
        spent, errors = [], []
        for s in series:
            start = time.perf_counter()
            f = model.forecast(y=s.past, h=18)["mean"]
            spent.append(time.perf_counter() - start)
            errors.append(mase(s.future, np.broadcast_to(f, 18), s.past, 12))
        print(
            f"  {name:14s} {1000 * np.mean(spent):9.3f} ms per series, the slowest "
            f"{1000 * max(spent):9.1f} ms   MASE {np.mean(errors):.3f}"
        )
