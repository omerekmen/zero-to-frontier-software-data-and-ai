"""The model recovers a known tariff, behaves sensibly, and survives saving."""

import math
from pathlib import Path

import numpy as np
import polars as pl
import pytest
from hypothesis import given
from hypothesis import strategies as st

from ridefare.data import CITIES
from ridefare.features import design_matrix
from ridefare.model import FareModel
from tests.conftest import TARIFF, make_rides


def fitted(rides: pl.DataFrame) -> FareModel:
    x = design_matrix(rides["city"], rides["distance_km"])
    return FareModel.fit(x, rides["fare_eur"].to_numpy())


def test_without_noise_the_fit_recovers_the_tariff_exactly() -> None:
    model = fitted(make_rides(500, noise=0.0).filter(pl.col("fare_eur") > 2.5))
    for city, (base, per_km) in TARIFF.items():
        assert model.base[city] == pytest.approx(base, abs=0.01)  # fares are rounded to cents
        assert model.per_km[city] == pytest.approx(per_km, abs=0.002)


MODEL = fitted(make_rides(2000))  # a model trained on noisy rides, as in real use


@given(st.sampled_from(CITIES), st.floats(0, 100), st.floats(0.01, 50))
def test_a_longer_ride_never_costs_less(city: str, km: float, extra: float) -> None:
    assert MODEL.predict_one(city, km + extra) > MODEL.predict_one(city, km)


@pytest.mark.parametrize(("city", "km"), [("Paris", 1.0), ("Porto", -1.0), ("Porto", math.nan)])
def test_bad_input_is_rejected(city: str, km: float) -> None:
    model = fitted(make_rides(200))
    with pytest.raises(ValueError, match=r"unknown city|zero or more"):
        model.predict_one(city, km)


def test_save_and_load_give_the_same_model(tmp_path: Path, rides: pl.DataFrame) -> None:
    model = fitted(rides)
    model.save(tmp_path / "m.json")
    again = FareModel.load(tmp_path / "m.json")
    assert again == model
    np.testing.assert_array_equal(again.coefficients(), model.coefficients())


def test_loading_another_file_format_fails(tmp_path: Path) -> None:
    (tmp_path / "m.json").write_text('{"weights": [1, 2]}')
    with pytest.raises(ValueError, match="not a ridefare-model/1 file"):
        FareModel.load(tmp_path / "m.json")
