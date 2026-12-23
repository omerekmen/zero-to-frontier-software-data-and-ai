"""The design matrix has the structure the model assumes, for any input."""

import numpy as np
import polars as pl
import pytest
from hypothesis import given
from hypothesis import strategies as st

from ridefare.data import CITIES
from ridefare.features import design_matrix

cities = st.lists(st.sampled_from(CITIES), min_size=1, max_size=50)


@given(cities, st.data())
def test_each_row_has_one_city_and_its_distance(names: list[str], data: st.DataObject) -> None:
    km = data.draw(st.lists(st.floats(0, 200), min_size=len(names), max_size=len(names)))
    x = design_matrix(pl.Series(names), pl.Series(km, dtype=pl.Float64))
    k = len(CITIES)
    assert x.shape == (len(names), 2 * k)
    np.testing.assert_array_equal(x[:, :k].sum(axis=1), 1.0)  # exactly one base column per row
    np.testing.assert_array_equal(x[:, k:].sum(axis=1), km)  # the distance, once, per row
    np.testing.assert_array_equal(x[:, :k].argmax(axis=1), [CITIES.index(c) for c in names])


def test_an_unknown_city_is_an_error() -> None:
    with pytest.raises(pl.exceptions.InvalidOperationError):
        design_matrix(pl.Series(["Lisbon", "Paris"]), pl.Series([1.0, 2.0]))
