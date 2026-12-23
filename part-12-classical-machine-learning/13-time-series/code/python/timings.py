"""How long the methods of this chapter take, on one core unless it says otherwise."""

import time
import warnings
from collections.abc import Callable

import numpy as np
from statsmodels.tsa.exponential_smoothing.ets import ETSModel
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.statespace.structural import UnobservedComponents

import arima
import ets
from data import air, hourly, nile
from kalman import fit, local_level, run
from lags import boost, forecast, table
from series import acf, levinson


def clock(name: str, task: Callable[[], object], times: int = 1) -> None:
    task()
    best = np.inf
    for _ in range(3):
        start = time.perf_counter()
        for _ in range(times):
            task()
        best = min(best, (time.perf_counter() - start) / times)
    print(f"  {name:58s} {best:.6f} s", flush=True)


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    rng = np.random.default_rng(0)
    long = np.cumsum(rng.normal(size=100_000)) + 3 * rng.normal(size=100_000)
    level = local_level(np.log([9.0, 1.0]))
    print("Best of three")
    clock("kalman.py, a level, 100,000 values", lambda: run(level, long))
    theirs = UnobservedComponents(long, "llevel")
    clock("statsmodels, the same filter", lambda: theirs.filter([9.0, 1.0]))
    flow = nile()[1]
    clock(
        "kalman.py, fit to the Nile",
        lambda: fit(local_level, flow, np.log([3e4, 3e3]), 1),
    )
    clock(
        "statsmodels, fit to the Nile",
        lambda: UnobservedComponents(flow, "llevel", use_exact_diffuse=True).fit(
            disp=False
        ),
    )
    y = np.log(air())
    order = ((0, 1, 1), (0, 1, 1))
    clock("arima.py, the airline model", lambda: arima.fit(y, order, 12))
    clock(
        "statsmodels, the airline model",
        lambda: SARIMAX(
            y, order=order[0], seasonal_order=(*order[1], 12), simple_differencing=True
        ).fit(disp=False),
    )
    shape = ets.Shape(True, False, 12)
    clock("ets.py, one shape", lambda: ets.fit(y, shape))
    clock(
        "statsmodels, one shape",
        lambda: ETSModel(y, "add", "add", False, "add", 12).fit(
            disp=False, maxiter=2_000
        ),
    )
    r = acf(long[:20_000], 1_000)
    clock("series.py, levinson for 1,000 lags", lambda: levinson(r))
    whole = np.array([r[abs(np.arange(1_000) - i)] for i in range(1_000)])
    clock(
        "NumPy, the same equations solved directly",
        lambda: np.linalg.solve(whole, r[1:]),
    )

    series = hourly()
    x, target = table(series, 48, 1, 0)
    for rows in (len(x) // 16, len(x) // 4, len(x)):
        pick = rng.choice(len(x), rows, replace=False)
        model = boost(12)
        start = time.perf_counter()
        model.fit(x[pick], target[pick])
        print(
            f"  boosting, two cores, {rows:7,d} rows, once {time.perf_counter() - start:29.6f} s"
        )
    start = time.perf_counter()
    for s in series:
        forecast(model, s, 48)
    print(f"  its forecasts for 414 series, once {time.perf_counter() - start:37.6f} s")
