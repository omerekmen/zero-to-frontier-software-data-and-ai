"""Tests of the compiled module, run with pytest against the installed wheel."""

import math

import numpy as np
import polars as pl
import pyarrow as pa  # type: ignore[import-untyped]
import pytest
import ridekit


def test_fare_follows_the_tariff() -> None:
    assert ridekit.fare("Madrid", 10.0) == pytest.approx(3.50 + 1.10 * 10.0)
    assert ridekit.fare("Lisbon", 0.0) == 3.25


@pytest.mark.parametrize(
    ("city", "km"), [("Paris", 1.0), ("Porto", -1.0), ("Porto", math.nan)]
)
def test_bad_input_raises_value_error(city: str, km: float) -> None:
    with pytest.raises(ValueError):
        ridekit.fare(city, km)


def test_vectorized_fares_match_one_at_a_time() -> None:
    rng = np.random.default_rng(0)
    codes = rng.integers(0, 5, 1000)
    km = rng.uniform(0, 30, 1000)
    one_by_one = [
        ridekit.fare(ridekit.CITIES[c], d) for c, d in zip(codes, km, strict=True)
    ]
    np.testing.assert_allclose(ridekit.fares(codes, km), one_by_one, rtol=0, atol=0)
    with pytest.raises(ValueError):
        ridekit.fares(np.array([5]), np.array([1.0]))


def test_ema_follows_the_recurrence() -> None:
    np.testing.assert_array_equal(
        ridekit.ema(np.array([10.0, 20.0, 20.0]), 0.5), [10.0, 15.0, 17.5]
    )
    assert ridekit.ema(np.array([]), 0.5).size == 0
    with pytest.raises(ValueError):
        ridekit.ema(np.array([1.0]), 1.5)


def test_running_stats_match_numpy_and_merge() -> None:
    x = np.random.default_rng(1).normal(5, 2, 10_001)
    a, b = ridekit.RunningStats(), ridekit.RunningStats()
    a.extend(x[:3000])
    b.extend(x[3000:])
    a.merge(b)
    assert a.count == x.size
    assert a.mean == pytest.approx(x.mean(), rel=1e-12)
    assert a.variance == pytest.approx(x.var(ddof=1), rel=1e-12)
    assert math.isnan(ridekit.RunningStats().mean)


def test_fare_arrow_accepts_polars_and_pyarrow_with_nulls() -> None:
    got = ridekit.fare_arrow(pl.Series(["Porto", None]), pl.Series([2.0, 1.0]))
    assert pl.Series(got).to_list() == [pytest.approx(4.8), None]
    got = ridekit.fare_arrow(pa.array(["Seville"]), pa.array([None], type=pa.float64()))
    assert pl.Series(got).to_list() == [None]


def test_arrow_input_is_not_copied() -> None:
    km = pl.Series([1.0, 2.0, 3.0])
    assert ridekit.values_address(km) == km.to_numpy().ctypes.data
