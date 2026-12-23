"""Turning rides into the design matrix of the per-city fare model."""

import numpy as np
import polars as pl

from ridefare.data import CITIES


def design_matrix(city: pl.Series, distance_km: pl.Series) -> np.ndarray:
    """One column per city for its base fare and one per city for its price per km: row i has a
    1 in its city's base column and its distance in its city's per-km column, zeros elsewhere."""
    codes = city.cast(pl.Enum(CITIES)).to_physical().to_numpy()  # an unknown city raises
    n, k = len(codes), len(CITIES)
    x = np.zeros((n, 2 * k))
    rows = np.arange(n)
    x[rows, codes] = 1.0
    x[rows, k + codes] = distance_km.to_numpy()
    return x
