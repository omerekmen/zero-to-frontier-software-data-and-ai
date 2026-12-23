"""Chapter 3.5, layer 2: encoding categories, and building the interaction a linear model cannot find alone."""

import numpy as np
import polars as pl
from sklearn.linear_model import LinearRegression  # type: ignore[import-untyped]

rides = pl.read_parquet(
    "data/rides.parquet", columns=["city", "distance_km", "fare_eur"], n_rows=200_000
)
tariffs = pl.read_csv("data/cities.csv").sort("city")
CITIES = tariffs["city"].to_list()
rng = np.random.default_rng(0)
# A random 80/20 split into rows to fit and rows to test; chapter 3.6 is about doing this properly
train = rng.random(rides.height) < 0.8
km = rides["distance_km"].to_numpy()
fare = rides["fare_eur"].to_numpy()
city = rides["city"].cast(pl.Enum(CITIES))
# Codes in alphabetical order: Lisbon 0, Madrid 1, Porto 2, Seville 3, Valencia 4
codes = city.to_physical().to_numpy()
onehot = city.to_dummies().to_numpy()  # five columns of 0 and 1, one per city

designs = {
    "distance only": km[:, None],
    "distance + city code (0 to 4)": np.column_stack([km, codes]),
    # One city is left out: the intercept is its base fare, the others are differences from it
    "distance + one-hot city": np.column_stack([km, onehot[:, 1:]]),
    # Each city's own distance column lets each city have its own price per km
    "one-hot city + city x distance": np.column_stack(
        [onehot[:, 1:], onehot * km[:, None]]
    ),
}
print(
    f"1. fare from distance and city, {train.sum():,} rides to fit, {(~train).sum():,} to test:"
)
for name, X in designs.items():
    model = LinearRegression().fit(X[train], fare[train])
    err = model.predict(X[~train]) - fare[~train]
    print(
        f"   {name:<32} {X.shape[1]:>2} columns  test RMSE {np.sqrt(np.mean(err**2)):.3f} euros"
    )

# 2. The last model's coefficients are the tariffs
model = LinearRegression().fit(
    designs["one-hot city + city x distance"][train], fare[train]
)
base = model.intercept_ + np.concatenate([[0.0], model.coef_[:4]])
per_km = model.coef_[4:]
print("2. recovered tariff against cities.csv:")
for name, b, k, (tb, tk) in zip(
    CITIES,
    base,
    per_km,
    tariffs.select("base_fare_eur", "per_km_eur").iter_rows(),
    strict=True,
):
    print(
        f"   {name:<9} base {b:5.3f} (true {tb:.2f})   per km {k:5.3f} (true {tk:.2f})"
    )
