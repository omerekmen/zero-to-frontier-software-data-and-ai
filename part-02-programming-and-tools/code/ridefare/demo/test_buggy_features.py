"""Chapter 2.11: the property test of test_features.py, run against a plausible but wrong version.

Not part of the test suite: run it with `uv run pytest demo/` to watch Hypothesis find the bug.
"""

import numpy as np
import polars as pl
from hypothesis import given
from hypothesis import strategies as st

from ridefare.data import CITIES


def design_matrix_buggy(city: pl.Series, distance_km: pl.Series) -> np.ndarray:
    # The bug: Categorical numbers cities in the order they first appear, not in CITIES order.
    codes = city.cast(pl.Categorical).to_physical().to_numpy()
    n, k = len(codes), len(CITIES)
    x = np.zeros((n, 2 * k))
    x[np.arange(n), codes] = 1.0
    x[np.arange(n), k + codes] = distance_km.to_numpy()
    return x


@given(st.lists(st.sampled_from(CITIES), min_size=1, max_size=50))
def test_each_row_marks_its_own_city(names: list[str]) -> None:
    x = design_matrix_buggy(pl.Series(names), pl.Series([1.0] * len(names)))
    np.testing.assert_array_equal(
        x[:, : len(CITIES)].argmax(axis=1), [CITIES.index(c) for c in names]
    )
