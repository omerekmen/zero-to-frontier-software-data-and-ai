# 3.5 Feature engineering

[Contents](../README.md) · [Part III](README.md) · [← 3.4 Exploratory data analysis](04-exploratory-data-analysis.md) · [3.6 Splitting and validation →](06-splitting-and-validation.md) · [Code](code/)

A model sees only the columns it is given, in the form it is given them. Feature engineering is the work of choosing and shaping those columns: putting measurements on comparable scales, turning categories, dates and text into numbers, building combinations a model cannot find on its own, and leaving out what only adds noise. Deep networks learn some of this for themselves from raw pixels or words; for the tables most companies work with, the choice of features often matters more than the choice of model, and it is where many of the leaks that make a model look better than it is come from.

The chapter takes one kind of column at a time and measures what each choice does. Scaling decides whether a nearest-neighbour classifier works at all. The right encoding of a city lets a linear model recover the true tariffs to within a cent. Months become points on a circle, and a pair of words catches the "not" in "not clean" that single words miss. The last two layers are about the columns to leave out and the columns with thousands of values, and they share a warning: anything computed from the target, whether a feature choice or an encoding, must be computed without the rows that will later judge the model.

## Level map

| Layer | Level | Read it if |
| --- | --- | --- |
| Scaling | L2 | You use a model that measures distances or penalizes large coefficients |
| Categories | L2 | Your data has labels such as a city or a payment method |
| Dates and cycles | L2 | Your data has timestamps, seasons or hours of the day |
| Text | L3 | You need numbers from free text such as comments or descriptions |
| Choosing features | L3 | You have more candidate columns than you need, or columns that may carry no signal |
| Thousands of categories | L4 | A column has thousands of values, or new values keep arriving |

An L2 reader can stop after the first three layers, the summary and the L2 exercises.

## Prerequisites

Chapters [3.3](03-cleaning-data.md) and [3.4](04-exploratory-data-analysis.md): this chapter starts from clean data that has been looked at. From Part I: vectors and the distance between them, logarithms, sine and cosine, and least squares. From Part II: Polars (chapter [2.4](../part-02-programming-and-tools/04-tabular-data-tools.md)). The models here are tools for measuring features, not the subject: scikit-learn's linear and logistic regression and a nearest-neighbour classifier, each scored on rows it did not see. How these models work is the subject of Part XII, and how to split data and score a model properly is chapter [3.6](06-splitting-and-validation.md). The Rust section assumes chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md).

The programs were run with Python 3.15.2, Polars 2.2.0, NumPy 2.5.5, SciPy 1.18.1 and scikit-learn 1.10.0, and Rust 1.100.1 with no external crates, on a Linux machine with 2 cores. Python programs run from the `python` folder after `make_rides.py` and `get_data.py`.

## [L2] Scaling

Many models compare rows by their distance. A nearest-neighbour classifier, for example, predicts a penguin's species from the penguins most similar to it, and "similar" means close in the space of the measurements: the square root of the summed squared differences, column by column. Because the differences are added up, a column measured in large units outweighs the others. Body mass in grams varies by hundreds, bill depth in millimetres by a few, and before scaling the distance between two penguins is almost entirely a difference in mass. The program measures how much, then tries three common ways of putting the columns on one scale.

```python
"""Chapter 3.5, layer 2: scaling: why the units of a column can decide what a model sees."""

import numpy as np
import polars as pl
from sklearn.model_selection import cross_val_score  # type: ignore[import-untyped]
from sklearn.neighbors import KNeighborsClassifier  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import (  # type: ignore[import-untyped]
    MinMaxScaler,
    RobustScaler,
    StandardScaler,
)

COLS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
penguins = pl.read_csv("data/penguins.csv").drop_nulls(COLS)
X, y = penguins.select(COLS).to_numpy(), penguins["species"].to_numpy()

# 1. The columns live on very different scales
print("1. spread of each column:")
for c, col in zip(COLS, X.T, strict=True):
    print(
        f"   {c:<18} range {col.min():7.1f} to {col.max():7.1f}   standard deviation {col.std():7.1f}"
    )

# 2. What a distance between two penguins is made of
a, b = X[0], X[200]  # an Adelie and a Chinstrap of similar mass
for i, row in [(0, a), (200, b)]:
    print(f"2. penguin {i}, {y[i]}: " + ", ".join(f"{v:g}" for v in row))
share = (a - b) ** 2 / ((a - b) ** 2).sum()
print(
    "   share of the squared distance from each column, raw:          "
    + "  ".join(f"{s:6.1%}" for s in share)
)
z = (X - X.mean(axis=0)) / X.std(axis=0)
share = (z[0] - z[200]) ** 2 / ((z[0] - z[200]) ** 2).sum()
print(
    "   share of the squared distance from each column, standardized: "
    + "  ".join(f"{s:6.1%}" for s in share)
)

# 3. A nearest-neighbour classifier with and without scaling
print("3. 5-nearest-neighbour accuracy for species, 5-fold cross-validation:")
for name, scaler in [
    ("no scaling", None),
    ("standardized (z-scores)", StandardScaler()),
    ("min-max to [0, 1]", MinMaxScaler()),
    ("robust (median and IQR)", RobustScaler()),
]:
    steps = (
        [scaler, KNeighborsClassifier(n_neighbors=5)]
        if scaler
        else [KNeighborsClassifier(n_neighbors=5)]
    )
    acc = cross_val_score(make_pipeline(*steps), X, y, cv=5)
    print(f"   {name:<25} {acc.mean():.3f}  (folds {acc.min():.3f} to {acc.max():.3f})")

# 4. Mass alone, and mass in kilograms instead of grams
for name, cols in [("body mass only", [3]), ("all four, mass in kg", None)]:
    Xv = X[:, cols] if cols else X * np.array([1, 1, 1, 0.001])
    acc = cross_val_score(KNeighborsClassifier(n_neighbors=5), Xv, y, cv=5)
    print(f"4. unscaled, {name:<22} {acc.mean():.3f}")
```

Output (`python3 ch3_5_scaling.py`):

```text
1. spread of each column:
   bill_length_mm     range    32.1 to    59.6   standard deviation     5.5
   bill_depth_mm      range    13.1 to    21.5   standard deviation     2.0
   flipper_length_mm  range   172.0 to   231.0   standard deviation    14.0
   body_mass_g        range  2700.0 to  6300.0   standard deviation   800.8
2. penguin 0, Adelie: 39.1, 18.7, 181, 3750
2. penguin 200, Chinstrap: 49.8, 17.3, 198, 3675
   share of the squared distance from each column, raw:            1.9%    0.0%    4.8%   93.3%
   share of the squared distance from each column, standardized:  66.1%    8.6%   25.1%    0.2%
3. 5-nearest-neighbour accuracy for species, 5-fold cross-validation:
   no scaling                0.790  (folds 0.721 to 0.912)
   standardized (z-scores)   0.988  (folds 0.985 to 1.000)
   min-max to [0, 1]         0.988  (folds 0.985 to 1.000)
   robust (median and IQR)   0.988  (folds 0.985 to 1.000)
4. unscaled, body mass only         0.708
4. unscaled, all four, mass in kg   0.962
```

![Before scaling, body mass makes up 93% of the distance between two penguins. ch3_5_scaling.py, item 2 · penguins 0 and 200 of the 342 measured Palmer penguins](images/05-1-before-scaling-body-mass-makes-up.png)

*ch3\_5\_scaling.py, item 2 · penguins 0 and 200 of the 342 measured Palmer penguins*

**Reading it.**

- **Unscaled, the model is a mass classifier.** Body mass has a standard deviation of 800.8 g against 2.0 mm for bill depth, a ratio of 400 to 1. Penguin 0, an Adelie, and penguin 200, a Chinstrap, weigh 3,750 g and 3,675 g, yet 93.3% of the squared distance between them still comes from mass, and 0.0% from bill depth. After standardizing, every column counts in its own standard deviations, and bill length, where these two penguins differ most (39.1 mm against 49.8 mm), supplies 66.1%.
- **Scaling moves accuracy from 0.790 to 0.988.** Unscaled, the folds range from 0.721 to 0.912; scaled, from 0.985 to 1.000. Mass alone scores 0.708, so most of the unscaled model's accuracy is what mass can do by itself. Changing grams to kilograms, which changes nothing about the penguins, lifts the unscaled score to 0.962: a distance-based model is only as meaningful as the units it is handed.
- **The three scalers tie here.** Standardizing subtracts the mean and divides by the standard deviation; min-max maps each column's range onto 0 to 1; the robust scaler subtracts the median and divides by the interquartile range, so that a few extreme values do not squeeze all the others together. The penguins have no extreme values, and all three give 0.988. On data with outliers (chapter [3.3](03-cleaning-data.md)) the robust scaler is the safer default, and min-max the most fragile, since one extreme value sets the whole range.
- **Which models care.** Anything built on distances (nearest neighbours, k-means clustering, support vector machines with the usual kernels), anything that penalizes large coefficients (ridge and lasso regression, used in the last two layers) and anything trained by gradient descent (neural networks) depends on the scale of its inputs. Decision trees, and the forests and boosted ensembles built from them, do not: a split at 4,000 g is the same split at 4 kg.
- **The scaler is part of the model.** Its means and spreads are learned from data, so `make_pipeline` puts it inside the cross-validation, and each fold is scaled with numbers from its own training rows. For a scaler, fitting on all rows first makes no measurable difference here (exercise L2.1). For steps that learn more from the data, such as choosing features, the difference is large, as the selection layer shows.

## [L2] Categories

A model needs numbers, and a city is a word. The tempting shortcut is to number the cities, Lisbon 0 to Valencia 4, but the numbers claim an order and equal steps that do not exist: a linear model given the code has to make Valencia's effect exactly four times Madrid's, whatever the data says. One-hot encoding gives each city its own column of zeros and ones instead, so each city gets its own coefficient. Numeric codes suit only categories that do have an order, such as small, medium and large or a rating from one to five, and even then equal steps are an assumption (chapter [3.1](01-what-data-is.md)'s levels of measurement).

The rides make the comparison exact, because their fares were generated from a known tariff: each city has a base fare and a price per kilometre, stored in `cities.csv`, and `make_rides.py` added random noise with a standard deviation of 0.5 euros. A good encoding should let a linear model find the tariff again. In the program, `pl.Enum` fixes the list of cities and their order, `to_physical` gives the codes and `to_dummies` the 0/1 columns.

```python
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
```

Output (`python3 ch3_5_encoding.py`):

```text
1. fare from distance and city, 160,399 rides to fit, 39,601 to test:
   distance only                     1 columns  test RMSE 0.737 euros
   distance + city code (0 to 4)     2 columns  test RMSE 0.698 euros
   distance + one-hot city           5 columns  test RMSE 0.535 euros
   one-hot city + city x distance    9 columns  test RMSE 0.499 euros
2. recovered tariff against cities.csv:
   Lisbon    base 3.253 (true 3.25)   per km 0.950 (true 0.95)
   Madrid    base 3.492 (true 3.50)   per km 1.102 (true 1.10)
   Porto     base 3.002 (true 3.00)   per km 0.899 (true 0.90)
   Seville   base 2.902 (true 2.90)   per km 0.849 (true 0.85)
   Valencia  base 3.101 (true 3.10)   per km 0.920 (true 0.92)
```

**Reading it.**

- **The code helps a little, by accident.** Numbering the cities alphabetically forces one slope across them, as if Porto lay halfway between Madrid and Seville. The error falls from 0.737 to 0.698 euros only because, after Madrid, the codes happen to run roughly from dearer cities to cheaper ones. Another numbering would give another result, which is the sign that the column means nothing in itself.
- **One-hot is the right shape for a category without order.** Four 0/1 columns (one city is left out, as explained below) let each city have its own base fare, and the error falls to 0.535 euros.
- **An interaction gives each city its own price per kilometre.** Multiplying each city's 0/1 column by the distance gives five distance columns, each zero outside its own city, so the model fits a separate slope per city. The error falls to 0.499 euros, the size of the noise the generator added: what is left cannot be predicted by any model. A linear model cannot invent the product of two columns; it can only weight the columns it is given. An interaction it needs has to be built for it, or a model that finds interactions by itself, such as a decision tree (Part XII), has to be used instead.
- **The coefficients are the tariffs.** In the last model the intercept is Lisbon's base fare, the four city coefficients are the other cities' differences from it, and the five distance coefficients are the prices per kilometre. All ten numbers come back within a cent of `cities.csv`, from noisy fares rounded to the cent. Features chosen to match how the data came about give a model whose coefficients can be checked against what is known.
- **Why one city is left out.** With all five 0/1 columns and an intercept, the five columns always add up to 1, exactly like the intercept's column of ones. Infinitely many sets of coefficients then fit equally well: the dummy variable trap (exercise L2.2). Leaving out one category, the reference, removes it. Regularized models (ridge, lasso) and trees can keep all the columns. In the interaction model all five distance columns stay, because there is no plain distance column for them to repeat.
- **New categories at prediction time.** A city that was not in the training data has no column. scikit-learn's `OneHotEncoder` remembers the categories it was fitted on, and with `handle_unknown="ignore"` it encodes an unseen one as all zeros instead of raising an error; the model then treats it as the reference city. When new values keep arriving, the last layer's methods fit better.

## [L2] Dates and cycles

A timestamp is not a useful feature as it stands: to a model it is one large number that grows by a second at a time. What matters is what the timestamp stands for: the time since some start (the trend), the hour of the day, the day of the week, the month, whether the day is a holiday. Each of these is a feature to be built. Hours and months add a difficulty of their own, because they go round in a cycle. As numbers, December (12) is as far from January (1) as two months can be, although they are neighbours, and 23:00 and 00:00 are 23 apart and an hour apart.

The airline passengers of 1949 to 1960 have the two patterns most business series have, a trend and a yearly season. The program fits a linear model to the first ten years and forecasts the last two, which is how a forecast is used, describing the month in four ways. The target is the logarithm of passengers: the series grows by a roughly constant percentage each year, and a logarithm turns growth by a percentage into growth by a constant amount, which a straight line can follow. Each prediction is turned back into passengers with the exponential before it is scored. MAPE, the mean absolute percentage error, is the average miss as a share of the actual number; bias is the average signed miss, and spread is the standard deviation of the misses around that average.

```python
"""Chapter 3.5, layer 2: features from dates: trend, month as a number, as categories, and as a circle."""

import numpy as np
import polars as pl
from sklearn.linear_model import LinearRegression  # type: ignore[import-untyped]

flights = pl.read_csv("data/flights.csv").with_columns(
    t=pl.int_range(pl.len()), m=pl.int_range(pl.len()) % 12 + 1
)
t, m = flights["t"].to_numpy().astype(float), flights["m"].to_numpy()
y = flights["passengers"].to_numpy().astype(float)
# 1949 to 1958 to fit; 1959 and 1960 to test, the way a forecast would be used
train = t < 120
# 11 columns, February to December; January is the reference
onehot = (m[:, None] == np.arange(2, 13)).astype(float)
angle = 2 * np.pi * (m - 1) / 12
circle = np.column_stack(
    [np.sin(angle), np.cos(angle), np.sin(2 * angle), np.cos(2 * angle)]
)

designs = {
    "trend only": t[:, None],
    "trend + month as 1..12": np.column_stack([t, m]),
    "trend + sine and cosine (2 waves)": np.column_stack([t, circle]),
    "trend + one-hot month": np.column_stack([t, onehot]),
}
print("1. log(passengers) from date features; fit 1949-1958, test 1959-1960:")
predictions = {}
for name, X in designs.items():
    model = LinearRegression().fit(X[train], np.log(y[train]))
    pred = np.exp(model.predict(X[~train]))
    predictions[name] = pred
    err = pred - y[~train]
    mape = np.mean(np.abs(err) / y[~train])
    print(
        f"   {name:<34} {X.shape[1]:>2} columns  RMSE {np.sqrt(np.mean(err**2)):5.1f}"
        f"  MAPE {mape:5.1%}  bias {err.mean():+5.1f}  spread {err.std():4.1f}"
    )

# 2. The same best features on the raw counts instead of their logarithm
X = designs["trend + one-hot month"]
raw = LinearRegression().fit(X[train], y[train]).predict(X[~train])
err = raw - y[~train]
print(
    f"2. trend + one-hot month on raw passengers:  RMSE {np.sqrt(np.mean(err**2)):5.1f}"
    f"  MAPE {np.mean(np.abs(err) / y[~train]):5.1%}  bias {err.mean():+5.1f}  spread {err.std():4.1f}"
)

swing = {
    "actual": y[~train],
    "log model": predictions["trend + one-hot month"],
    "raw model": raw,
}
print(
    "   highest minus lowest month, 1959 and 1960: "
    + ", ".join(
        f"{k} {v[:12].max() - v[:12].min():.0f} and {v[12:].max() - v[12:].min():.0f}"
        for k, v in swing.items()
    )
)

# 3. Month numbers put December far from January; the circle puts them next to each other
dec, jan, jun = circle[11, :2], circle[12, :2], circle[5, :2]
print(
    f"3. distance December-January: as numbers {abs(12 - 1)}, on the circle {np.linalg.norm(dec - jan):.3f}"
)
print(
    f"   distance December-June:    as numbers {abs(12 - 6)}, on the circle {np.linalg.norm(dec - jun):.3f}"
)

# 4. Test months for the chart: actual, and two of the forecasts
best, naive = (
    predictions["trend + one-hot month"],
    predictions["trend + month as 1..12"],
)
print(
    "4. test months (actual/one-hot forecast/month-number forecast), January to December:"
)
triples = [
    f"{a:.0f}/{b:.0f}/{c:.0f}" for a, b, c in zip(y[~train], best, naive, strict=True)
]
print("   1959: " + " ".join(triples[:12]))
print("   1960: " + " ".join(triples[12:]))
```

Output (`python3 ch3_5_dates.py`):

```text
1. log(passengers) from date features; fit 1949-1958, test 1959-1960:
   trend only                          1 columns  RMSE  79.2  MAPE 16.3%  bias +37.9  spread 69.5
   trend + month as 1..12              2 columns  RMSE  79.9  MAPE 16.6%  bias +39.2  spread 69.6
   trend + sine and cosine (2 waves)   5 columns  RMSE  48.6  MAPE 10.2%  bias +43.3  spread 22.2
   trend + one-hot month              12 columns  RMSE  46.9  MAPE  9.9%  bias +43.0  spread 18.7
2. trend + one-hot month on raw passengers:  RMSE  47.9  MAPE  6.9%  bias -26.1  spread 40.2
   highest minus lowest month, 1959 and 1960: actual 217 and 232, log model 183 and 208, raw model 101 and 101
3. distance December-January: as numbers 11, on the circle 0.518
   distance December-June:    as numbers 6, on the circle 2.000
4. test months (actual/one-hot forecast/month-number forecast), January to December:
   1959: 360/400/444 342/399/447 406/460/450 396/446/453 420/446/456 472/510/459 548/568/462 559/569/465 463/502/468 407/440/471 362/386/474 405/438/477
   1960: 417/454/504 391/453/508 419/523/511 461/506/514 472/507/518 535/580/521 622/645/524 606/646/528 508/570/531 461/500/535 390/438/538 432/498/541
```

![Month as a category follows the seasons; month as a number misses them. ch3_5_dates.py, item 4 · data/flights.csv, the 24 test months January 1959 to December 1960](images/05-2-month-as-a-category-follows-the.png)

*ch3\_5\_dates.py, item 4 · data/flights.csv, the 24 test months January 1959 to December 1960*

**Reading it.**

- **Month as a number adds nothing.** With one coefficient for the month, the model can only move each month a fixed step from the one before, from January to December, and jump back each January. The fitted step comes out small, so the forecast is the trend with a jump every January, while the real series climbs to a summer peak and falls. Its MAPE, 16.6%, is no better than ignoring the month altogether (16.3%).
- **Twelve categories, or two waves.** One-hot month (11 columns, with January as the reference) gives every month its own level and cuts the MAPE to 9.9%. Sine and cosine of the month's angle put it on a circle, two columns per wave; with two waves, four columns, the MAPE is 10.2%. One wave is too smooth for the sharp summer peak, and more waves come closer to the one-hot result (exercise L2.3). For the hour of the day or the day of the year, where one-hot would need 24 or 365 columns with few rows each, the waves are the economical choice.
- **On the circle, December is next to January.** As numbers, December is 11 from January and 6 from June; as points on the circle the two distances are 0.518 and 2.000, the right way round. For a distance-based model (the scaling layer) this decides whether 31 December and 1 January count as alike.
- **The shape is right; the level is not.** Every log model forecasts about 40 thousand passengers a month too many (bias +43.0 for the one-hot model), because the growth rate of the 1950s did not continue into 1959 and 1960, and no feature of the date can know that. With the bias set aside, the one-hot log model's misses spread by only 18.7: it has the seasonal pattern almost exactly. The same features on raw passengers have a lower MAPE (6.9%) but a spread of 40.2, because in raw numbers the gap between the busiest and quietest month is a fixed 101 thousand, while in the data it grows with the series, to 217 and then 232 thousand. Seasons that scale with the level are called multiplicative, and the logarithm is what turns them into the additive kind a linear model can fit; the log model's gaps are 183 and 208. One RMSE hides this; bias and spread separate a wrong level from a wrong shape.
- **A date feature must be known at prediction time.** The trend and the month are known in advance for any date. Passengers in the same month a year earlier is a fine feature too, but the average over the whole series, or anything computed from months after the one being predicted, uses the future. Chapter [3.6](06-splitting-and-validation.md) covers time-based splits, which catch this.

## [L3] Text

The simplest way to turn free text, such as a rider's comment, into numbers is to count words. Each distinct word in the collection becomes a column and each comment a row of counts. This is the bag of words, so called because it keeps which words occur and how often, and throws their order away. TF-IDF reweights the counts: a word's count in a comment (term frequency) is multiplied by a weight that is large for words found in few comments and small for words found in most (inverse document frequency, a smoothed form of log(n / df) for n comments of which df contain the word), so that "the" counts for little. The weighting comes from Karen Spärck Jones's 1972 paper on term specificity, written for document retrieval. scikit-learn's version also scales each row to length 1, so long and short comments are comparable.

To know in advance what a good feature should find, the program writes the comments itself, from each ride's rating: a few filler words, then one or two words of praise or complaint, chosen by how happy the rider was. In four cases out of ten the rider writes a negation instead, "not late" if happy and "not clean" if not. The task is to pick out the comments of rides rated 1 or 2. It is scored with ROC AUC: the probability that a randomly chosen low-rated comment gets a higher score from the model than a randomly chosen other one, 0.5 for guessing and 1 for a perfect ranking.

```python
"""Chapter 3.5, layers 2 and 3: text as features: word counts, TF-IDF, and word pairs that catch "not"."""

import numpy as np
import polars as pl
from sklearn.feature_extraction.text import (  # type: ignore[import-untyped]
    CountVectorizer,
    TfidfVectorizer,
)
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.model_selection import cross_val_score  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]

# Comments generated from each ride's rating, so the words that matter are known in advance
rng = np.random.default_rng(11)
ratings = (
    pl.read_parquet("data/rides.parquet", columns=["rating"], n_rows=40_000)
    .drop_nulls()["rating"]
    .to_numpy()
)
GOOD = ["great", "friendly", "clean", "smooth", "quick", "polite"]
BAD = ["late", "rude", "dirty", "detour", "slow", "loud"]
FILLER = ["the", "driver", "car", "ride", "was", "trip", "very", "and", "a", "to"]
FILLER += ["airport", "centre", "music"]


def comment(rating: int) -> str:
    """Filler words, then one or two words of praise or complaint; "not" turns one into the other."""
    words = list(rng.choice(FILLER, size=rng.integers(3, 7)))
    p_good = (rating - 1) / 4  # 0 for one star, 1 for five
    for _ in range(rng.integers(1, 3)):
        happy = rng.random() < p_good
        # In 4 cases out of 10 the rider negates: "not late" if happy, "not clean" if not
        if rng.random() < 0.4:
            words += ["not", rng.choice(BAD if happy else GOOD)]
        else:
            words.append(rng.choice(GOOD if happy else BAD))
    return " ".join(words)


texts = [comment(int(r)) for r in ratings]
low = ratings <= 2
print(
    f"1. {len(texts):,} comments, {low.mean():.1%} from rides rated 1 or 2; examples:"
)
for i in range(3):
    print(f"   {int(ratings[i])} stars: {texts[i]!r}")

# 2. Three ways to turn the comments into columns, each with the same classifier
print(
    "2. predicting a rating of 1 or 2 from the comment, 5-fold cross-validated ROC AUC:"
)
vectorizers = {
    "word counts": CountVectorizer(),
    "TF-IDF": TfidfVectorizer(),
    "TF-IDF, words and word pairs": TfidfVectorizer(ngram_range=(1, 2)),
}
for name, vec in vectorizers.items():
    pipe = make_pipeline(vec, LogisticRegression(max_iter=2000))
    auc = cross_val_score(pipe, texts, low, cv=5, scoring="roc_auc")
    n_cols = vec.fit(texts).transform(texts[:1]).shape[1]
    print(f"   {name:<30} {n_cols:>4} columns  AUC {auc.mean():.4f}")

# 3. What the models learned about "clean"
for name in ["word counts", "TF-IDF, words and word pairs"]:
    pipe = make_pipeline(vectorizers[name], LogisticRegression(max_iter=2000)).fit(
        texts, low
    )
    vocab = pipe[0].vocabulary_
    coef = pipe[1].coef_[0]
    shown = {
        w: coef[vocab[w]]
        for w in ["clean", "not clean", "late", "not late", "not", "the"]
        if w in vocab
    }
    print(
        f"3. {name}: weights towards a low rating: "
        + ", ".join(f"{w!r} {c:+.2f}" for w, c in shown.items())
    )
```

Output (`python3 ch3_5_text.py`):

```text
1. 33,987 comments, 40.0% from rides rated 1 or 2; examples:
   4 stars: 'driver airport very not detour not smooth'
   4 stars: 'to music music clean not detour'
   5 stars: 'airport ride a trip polite polite'
2. predicting a rating of 1 or 2 from the comment, 5-fold cross-validated ROC AUC:
   word counts                      25 columns  AUC 0.5905
   TF-IDF                           25 columns  AUC 0.5975
   TF-IDF, words and word pairs    493 columns  AUC 0.8704
3. word counts: weights towards a low rating: 'clean' -0.25, 'late' +0.26, 'not' +0.01, 'the' +0.02
3. TF-IDF, words and word pairs: weights towards a low rating: 'clean' -4.05, 'not clean' +7.02, 'late' +3.20, 'not late' -6.66, 'not' -0.06, 'the' +0.19
```

**Reading it.**

- **Single words are nearly blind here.** Counts and TF-IDF both reach an AUC of only 0.59 to 0.60, little better than guessing, although every comment says plainly how the ride went. The weights show why: "clean" pulls towards a good rating by only 0.25 and "late" towards a bad one by 0.26, because each word turns up on both sides, plain ("clean") or negated ("not clean"), and a bag of single words cannot tell which. The first example shows the problem: a 4-star comment containing "detour" and "smooth".
- **Word pairs bring the meaning back.** With pairs of adjacent words (bigrams) as extra columns, "not clean" is a feature of its own, weighted +7.02 towards a low rating against −4.05 for "clean" alone, and "not late" gets −6.66. The AUC rises to 0.8704. The price is the number of columns, from 25 to 493; with real text, where the vocabulary runs to tens of thousands of words, pairs multiply it many times over, which is one reason the hashing of the last layer exists. (There are 25 columns and not 26 because the default tokenizer skips one-letter words such as "a".)
- **TF-IDF hardly differs from counts here.** Its advantage shows on longer documents of varied length, where frequent words swamp raw counts. These comments are short, and the logistic regression gives the filler words small weights anyway ("the": +0.02 in the count model).
- **The weights can be read.** A linear model on words is one of the few text models whose every decision can be explained by listing words and weights. The twelve strongest signs of a low rating in the pair model are exactly the twelve planted ones (exercise L3.4). On real text such a list is the first check that a model learned the subject and not an accident of the data, such as an email signature or a template phrase that only one group of documents contains.
- **Where this sits today.** Counting words ignores that "late" and "delayed" mean nearly the same thing. Word embeddings and the language models of later parts represent text as dense vectors learned from very large collections, in which similar meanings lie close together. For short text in one domain, and as a fast baseline that can be explained, a bag of words with pairs remains a strong, cheap first model.

## [L3] Choosing features, and the selection leak

More columns are not always better. Columns with no signal give a model chances to fit noise, above all when rows are few. Redundant columns, which repeat what another column already says, make coefficients unstable and hard to read. And every column has to be collected, stored, checked and available whenever the model runs. Feature selection chooses a subset, and its methods fall into three families. Filters score each column on its own against the target, by correlation or by mutual information, a measure of dependence that also catches curved relationships (scikit-learn estimates it from nearest-neighbour distances). Wrappers fit a model on different subsets: recursive feature elimination (RFE), introduced by Isabelle Guyon and colleagues in 2002 to select genes for cancer classification, fits a model, drops the column with the smallest weight and repeats. Embedded methods select while fitting: the lasso (Robert Tibshirani, 1996) limits the sum of the absolute values of the coefficients, which sets the weights of unhelpful columns to exactly zero.

The program builds a case where the answer is known: 5,000 rides with distance and city, which determine the fare; duration, which follows distance closely but adds nothing once distance is known; and 20 columns of random noise. The lasso and RFE get standardized columns, so that their weights can be compared (the scaling layer). The last part of the program shows the most common mistake in feature selection.

```python
"""Chapter 3.5, layers 3 and 4: choosing features, and the leak of choosing them before cross-validation."""

import numpy as np
import polars as pl
from sklearn.feature_selection import (  # type: ignore[import-untyped]
    RFE,
    SelectKBest,
    f_classif,
    mutual_info_regression,
)
from sklearn.linear_model import (  # type: ignore[import-untyped]
    Lasso,
    LassoCV,
    LinearRegression,
    LogisticRegression,
)
from sklearn.model_selection import cross_val_score  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]

# 1. Fare data with 3 kinds of column: the real causes, a redundant proxy, and pure noise
rng = np.random.default_rng(5)
rides = pl.read_parquet(
    "data/rides.parquet",
    columns=["city", "distance_km", "duration_min", "fare_eur"],
    n_rows=5000,
)
cities = rides["city"].to_dummies().drop("city_Lisbon")
names = ["distance_km", "duration_min", *cities.columns] + [
    f"noise_{i:02d}" for i in range(20)
]
X = np.column_stack(
    [
        rides["distance_km"],
        rides["duration_min"],
        cities.to_numpy(),
        rng.normal(size=(rides.height, 20)),
    ]
)
y = rides["fare_eur"].to_numpy()
r = np.corrcoef(X[:, 0], X[:, 1])[0, 1]
print(
    f"1. {X.shape[0]:,} rides, {X.shape[1]} candidate columns; distance and duration correlate at r = {r:.2f}"
)

# 2. Three selectors
Xs = StandardScaler().fit_transform(X)
lasso = LassoCV(cv=5, random_state=0).fit(Xs, y)
coef = dict(zip(names, lasso.coef_, strict=True))
kept = [n for n, c in coef.items() if abs(c) > 1e-6]
biggest_noise = max(abs(c) for n, c in coef.items() if n.startswith("noise"))
print(
    f"2. Lasso, alpha {lasso.alpha_:.4f} chosen by CV, keeps {len(kept)} of {len(names)}, {sum(n.startswith('noise') for n in kept)} of them noise"
)
print(
    f"   coefficients: distance {coef['distance_km']:.3f}, duration {coef['duration_min']:.3f}, largest noise {biggest_noise:.3f}"
)
for alpha in [0.02, 0.05]:
    strong = Lasso(alpha=alpha).fit(Xs, y)
    print(
        f"   alpha {alpha}: keeps {', '.join(n for n, c in zip(names, strong.coef_, strict=True) if abs(c) > 1e-6)}"
    )
mi = mutual_info_regression(X, y, random_state=0)
order = np.argsort(-mi)
print(
    "   mutual information, top 8: "
    + ", ".join(f"{names[i]} {mi[i]:.2f}" for i in order[:8])
)
rfe = RFE(LinearRegression(), n_features_to_select=5).fit(Xs, y)
print(
    f"   RFE down to 5: {', '.join(n for n, s in zip(names, rfe.support_, strict=True) if s)}"
)

# 3. Does dropping columns cost anything? 5-fold cross-validated RMSE
subsets = {
    "all 26 columns": names,
    "the 5 RFE kept": [n for n, s in zip(names, rfe.support_, strict=True) if s],
    "distance only": ["distance_km"],
    "duration only": ["duration_min"],
}
for label, cols in subsets.items():
    idx = [names.index(c) for c in cols]
    rmse = -cross_val_score(
        LinearRegression(), X[:, idx], y, cv=5, scoring="neg_root_mean_squared_error"
    )
    print(f"3. {label:<16} RMSE {rmse.mean():.3f}")

# 4. The leak: choose the "best" columns on all the data, then cross-validate on the same data
n, p = 200, 5000
noise = rng.normal(size=(n, p))
coin = rng.integers(0, 2, size=n)  # a target with nothing to find
chosen = SelectKBest(f_classif, k=20).fit(noise, coin).get_support()
leaky = cross_val_score(LogisticRegression(max_iter=2000), noise[:, chosen], coin, cv=5)
honest = cross_val_score(
    make_pipeline(SelectKBest(f_classif, k=20), LogisticRegression(max_iter=2000)),
    noise,
    coin,
    cv=5,
)
print(f"4. {n} rows, {p:,} columns of pure noise, a coin-flip target:")
print(
    f"   select 20 on all rows, then 5-fold CV: accuracy {leaky.mean():.3f} (folds {leaky.min():.2f}-{leaky.max():.2f})"
)
print(
    f"   select inside each fold (pipeline):    accuracy {honest.mean():.3f} (folds {honest.min():.2f}-{honest.max():.2f})"
)
```

Output (`python3 ch3_5_selection.py`):

```text
1. 5,000 rides, 26 candidate columns; distance and duration correlate at r = 0.93
2. Lasso, alpha 0.0051 chosen by CV, keeps 16 of 26, 10 of them noise
   coefficients: distance 2.051, duration 0.022, largest noise 0.017
   alpha 0.02: keeps distance_km, duration_min, city_Madrid, city_Porto, city_Seville, city_Valencia, noise_13
   alpha 0.05: keeps distance_km, city_Madrid, city_Porto, city_Seville, city_Valencia
   mutual information, top 8: distance_km 0.99, duration_min 0.66, city_Madrid 0.03, noise_13 0.02, city_Porto 0.02, noise_04 0.02, noise_06 0.02, city_Seville 0.01
   RFE down to 5: distance_km, city_Madrid, city_Porto, city_Seville, city_Valencia
3. all 26 columns   RMSE 0.527
3. the 5 RFE kept   RMSE 0.527
3. distance only    RMSE 0.728
3. duration only    RMSE 1.049
4. 200 rows, 5,000 columns of pure noise, a coin-flip target:
   select 20 on all rows, then 5-fold CV: accuracy 0.815 (folds 0.75-0.93)
   select inside each fold (pipeline):    accuracy 0.520 (folds 0.42-0.57)
```

**Reading it.**

- **The lasso tuned for prediction keeps too much.** With its penalty chosen for the best cross-validated prediction (alpha 0.0051), the lasso keeps 16 of the 26 columns, 10 of them noise. Their weights are tiny (at most 0.017, and 0.022 for duration, against 2.051 for distance, all per standard deviation), so prediction does not suffer, but as a list of selected features the result is wrong. A stronger penalty, alpha 0.05, keeps exactly distance and the four city columns. The penalty that predicts best is usually smaller than the one that picks out the true columns. To select, look at which coefficients survive as the penalty grows, or use the largest penalty whose cross-validated error is within one standard error of the best, a common rule of thumb.
- **Mutual information ranks columns one at a time.** It puts distance first (0.99) and duration second (0.66). Duration does tell a lot about the fare, but only what distance already tells, and a filter that looks at one column at a time cannot see that. The city columns, whose effect is small next to distance's, score 0.01 to 0.03, no higher than several noise columns (noise\_13 at 0.02). Filters are fast, and good for discarding the plainly useless from thousands of columns; they should not have the last word.
- **RFE finds the true five.** Fitted on all the columns together, a linear model gives duration almost no weight once distance is present, so elimination removes it along with the noise. Wrappers judge columns in combination, at the cost of fitting the model many times.
- **Dropping columns costs nothing here.** The five columns RFE kept predict as well as all 26 (RMSE 0.527 for both): with 5,000 rows, 20 useless columns barely hurt a linear model. Duration alone, the proxy, gives 1.049 against 0.728 for distance alone. Here selection buys a model that is simpler to run and to explain; with few rows and many columns it buys accuracy as well.
- **Choosing columns on all the rows leaks.** The last case has nothing to find: 200 rows, 5,000 columns of noise and a coin flip as the target. Choosing the 20 columns most associated with the target on all 200 rows, then cross-validating a model on them, reports an accuracy of 0.815. Making the same choice inside each training fold reports 0.520, the truth for a coin flip. The 20 columns were chosen because they happened to match the coin on these rows, including the rows each fold later tests on, so the test is no longer a test. Christophe Ambroise and Geoffrey McLachlan showed the effect in 2002 on two published gene-expression datasets: with the selection redone inside the cross-validation, error rates reported as zero for a handful of genes were no longer zero. *The Elements of Statistical Learning* calls it the wrong way to do cross-validation (section 7.10.2). The rule: every step that looks at the target, whether selection, encoding (next layer) or tuning, belongs inside the cross-validation, which is what `make_pipeline` arranges. The more columns are searched, the larger the leak (exercise L3.5).

## [L4] Thousands of categories

Five cities fit comfortably into five columns. Pick-up zones, postcodes, product codes, user IDs and browser versions do not: they have thousands or millions of values, most of them rare, and new ones appear every day. Three approaches are common. One-hot encoding with a penalized model keeps a column per value and relies on the penalty to tame the rare ones. Feature hashing sends each value to one of a fixed number of columns, chosen by a hash of its name, so no list of values is stored at all. Target encoding replaces each value with a single number, the mean of the target for that value, which is compact and informative and, done carelessly, the most dangerous feature in this chapter.

The program generates tips from 2,000 zones whose ride counts follow a long tail, each zone adding its own amount to the tip, and compares the encodings on 10,000 test rides. Part 4 then repeats the target encodings on tips the zone has no effect on at all.

```python
"""Chapter 3.5, layer 4: a column with 2,000 values: one-hot, hashing, and target encoding done wrong and right."""

from typing import Any

import numpy as np
import scipy.sparse as sp  # type: ignore[import-untyped]
from sklearn.feature_extraction import FeatureHasher  # type: ignore[import-untyped]
from sklearn.linear_model import LinearRegression, Ridge  # type: ignore[import-untyped]
from sklearn.model_selection import KFold  # type: ignore[import-untyped]
from sklearn.preprocessing import (  # type: ignore[import-untyped]
    OneHotEncoder,
    TargetEncoder,
)

# Tips from 2,000 pick-up zones: a few busy zones, a long tail of rare ones (Zipf-like counts)
rng = np.random.default_rng(3)
N_ZONES, N_TRAIN, N_TEST = 2000, 30_000, 10_000
weights = 1 / np.arange(1, N_ZONES + 1) ** 1.1
zone_effect = rng.normal(0, 0.5, N_ZONES)  # what each zone adds to the tip, in euros
zone = rng.choice(N_ZONES, size=N_TRAIN + N_TEST, p=weights / weights.sum())
km = rng.lognormal(1.0, 0.6, N_TRAIN + N_TEST)
tip = 0.5 + 0.1 * km + zone_effect[zone] + rng.normal(0, 1.0, N_TRAIN + N_TEST)
names = np.array([f"Z{z:04d}" for z in zone])
tr, te = slice(0, N_TRAIN), slice(N_TRAIN, None)
counts = np.bincount(zone[tr], minlength=N_ZONES)
unseen = (~np.isin(zone[te], zone[tr])).mean()
print(
    f"1. {N_TRAIN:,} training rides over {(counts > 0).sum():,} zones; {(counts == 1).sum()} zones seen once;"
)
print(
    f"   busiest zone {counts.max():,} rides; {unseen:.1%} of test rides are in zones never seen in training"
)
best = np.sqrt(np.mean((tip[te] - (0.5 + 0.1 * km[te] + zone_effect[zone[te]])) ** 2))
print(f"   best possible test RMSE (only the noise left): {best:.3f}")


def score(label: str, x_train: Any, x_test: Any, model: Any, y: np.ndarray) -> None:
    model.fit(x_train, y[tr])
    rmse = [
        np.sqrt(np.mean((model.predict(x) - y[s]) ** 2))
        for x, s in [(x_train, tr), (x_test, te)]
    ]
    print(f"   {label:<40} train RMSE {rmse[0]:.3f}  test RMSE {rmse[1]:.3f}")


def zone_means(z: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Mean target per zone; zones with no rows get the overall mean."""
    s, c = (
        np.bincount(z, weights=y, minlength=N_ZONES),
        np.bincount(z, minlength=N_ZONES),
    )
    return np.where(c > 0, s / np.maximum(c, 1), y.mean())


def out_of_fold(z: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Each row is encoded with zone means from the other four folds, never from itself."""
    out = np.empty(len(y))
    for fit_idx, enc_idx in KFold(5, shuffle=True, random_state=0).split(out):
        out[enc_idx] = zone_means(z[fit_idx], y[fit_idx])[z[enc_idx]]
    return out


def with_km(cols: Any, s: slice) -> Any:
    return sp.hstack([cols, sp.csr_matrix(km[s, None])]).tocsr()


print("2. tip from distance and zone:")
score("distance only", km[tr, None], km[te, None], LinearRegression(), tip)

# One-hot: a sparse column per zone seen in training; ridge shrinks rare zones towards the average
enc = OneHotEncoder(handle_unknown="ignore").fit(names[tr, None])
oh_tr, oh_te = (
    with_km(enc.transform(names[tr, None]), tr),
    with_km(enc.transform(names[te, None]), te),
)
score(
    f"one-hot ({len(enc.categories_[0]):,} columns), ridge",
    oh_tr,
    oh_te,
    Ridge(1.0),
    tip,
)

# Hashing: no list of zones to keep; collisions grow as the table shrinks
for bits in [6, 8, 12]:
    hasher = FeatureHasher(n_features=2**bits, input_type="string")
    h_tr, h_te = (
        with_km(hasher.transform([[n] for n in names[s]]), s) for s in (tr, te)
    )
    score(f"hashed into {2**bits:,} columns, ridge", h_tr, h_te, Ridge(1.0), tip)

# Target encoding: each zone becomes a number, its mean tip.
# Naive: the means come from all training rows, including the row being encoded
naive = zone_means(zone[tr], tip[tr])
test_x = np.column_stack([km[te], naive[zone[te]]])
score(
    "target mean, naive",
    np.column_stack([km[tr], naive[zone[tr]]]),
    test_x,
    LinearRegression(),
    tip,
)
oof = out_of_fold(zone[tr], tip[tr])
score(
    "target mean, out of fold",
    np.column_stack([km[tr], oof]),
    test_x,
    LinearRegression(),
    tip,
)
te_enc = TargetEncoder(
    target_type="continuous", cv=KFold(5, shuffle=True, random_state=0)
)
t_tr, t_te = (
    te_enc.fit_transform(names[tr, None], tip[tr]),
    te_enc.transform(names[te, None]),
)
score(
    "TargetEncoder (out of fold + shrinkage)",
    np.column_stack([km[tr], t_tr]),
    np.column_stack([km[te], t_te]),
    LinearRegression(),
    tip,
)

# 3. Why the naive version fails: for a zone seen once, its "encoding" is that ride's own tip
once = np.isin(zone[tr], np.flatnonzero(counts == 1))
r_naive = np.corrcoef(naive[zone[tr]][once], tip[tr][once])[0, 1]
r_oof = np.corrcoef(oof[once], tip[tr][once])[0, 1]
print(
    f"3. rides in zones seen once: correlation of the encoding with the ride's own tip, naive {r_naive:.2f}, out of fold {r_oof:.2f}"
)

# 4. The same encoders when the zone means nothing at all
fake = 0.5 + 0.1 * km + rng.normal(0, 1.0, N_TRAIN + N_TEST)
print("4. tips that do not depend on the zone (best possible test RMSE about 1.0):")
score("distance only", km[tr, None], km[te, None], LinearRegression(), fake)
naive_f = zone_means(zone[tr], fake[tr])
test_f = np.column_stack([km[te], naive_f[zone[te]]])
score(
    "target mean, naive",
    np.column_stack([km[tr], naive_f[zone[tr]]]),
    test_f,
    LinearRegression(),
    fake,
)
score(
    "target mean, out of fold",
    np.column_stack([km[tr], out_of_fold(zone[tr], fake[tr])]),
    test_f,
    LinearRegression(),
    fake,
)
```

Output (`python3 ch3_5_many_categories.py`):

```text
1. 30,000 training rides over 1,800 zones; 392 zones seen once;
   busiest zone 5,097 rides; 1.1% of test rides are in zones never seen in training
   best possible test RMSE (only the noise left): 1.005
2. tip from distance and zone:
   distance only                            train RMSE 1.221  test RMSE 1.222
   one-hot (1,800 columns), ridge           train RMSE 0.971  test RMSE 1.020
   hashed into 64 columns, ridge            train RMSE 1.079  test RMSE 1.086
   hashed into 256 columns, ridge           train RMSE 1.032  test RMSE 1.044
   hashed into 4,096 columns, ridge         train RMSE 0.984  test RMSE 1.026
   target mean, naive                       train RMSE 0.968  test RMSE 1.035
   target mean, out of fold                 train RMSE 1.031  test RMSE 1.031
   TargetEncoder (out of fold + shrinkage)  train RMSE 1.028  test RMSE 1.029
3. rides in zones seen once: correlation of the encoding with the ride's own tip, naive 1.00, out of fold -0.02
4. tips that do not depend on the zone (best possible test RMSE about 1.0):
   distance only                            train RMSE 1.006  test RMSE 0.987
   target mean, naive                       train RMSE 0.978  test RMSE 1.019
   target mean, out of fold                 train RMSE 1.006  test RMSE 0.987
```

**Reading it.**

- **A long tail.** 1,800 of the 2,000 zones appear among the 30,000 training rides; the busiest has 5,097 rides and 392 have exactly one. 1.1% of test rides are in zones the training data never saw. This is the usual shape of IDs and codes: most one-hot columns would be nearly empty, and the list of values is never complete.
- **One-hot with ridge is the benchmark.** One sparse column per zone, with ridge regression's penalty pulling the weights of rare zones towards zero, gives a test RMSE of 1.020 against a floor of 1.005, the noise that no model can predict. Sparse storage keeps 1,800 columns cheap, since each row stores only its own zone's 1. The cost is operational: the encoder must keep the list of zones, and a new zone is encoded as all zeros.
- **Hashing needs no list.** Feature hashing, analysed by Kilian Weinberger and colleagues in 2009, sends each value to the column given by a hash of its name, so nothing is stored and a new zone simply lands in some column. Different zones can land in the same column and must then share one weight. With 64 columns the collisions cost a lot (1.086); with 4,096 the result, 1.026, is close to one-hot. scikit-learn's `FeatureHasher` also gives each value a sign taken from its hash, so that colliding values tend to cancel rather than pile up.
- **Naive target encoding leaks.** Replacing each zone with its mean tip gives one dense, informative column. Computed on the rows the model trains on, though, each zone's mean includes the ride being predicted, and for the 392 zones seen once the encoding is the ride's own tip: correlation 1.00. The model learns to trust the encoding too much, the training error looks good (0.968) and the test error (1.035) is worse than one-hot's. When the zone means nothing at all (part 4), the naive encoding still lowers the training error, from 1.006 to 0.978, and makes the test error worse than ignoring the zone, 1.019 against 0.987: it manufactures a signal out of noise. It is the selection leak of the previous layer in another form: the target was used to build a feature on rows that are then used to judge it.
- **Out of fold, the leak closes.** Encoding each training row with means computed on the other four folds gives each row an encoding it did not contribute to: correlation −0.02 for the single-ride zones, equal training and test error (1.031), and no harm when the zone means nothing (0.987, the same as distance alone). scikit-learn's `TargetEncoder` does this cross fitting inside `fit_transform`, and also shrinks the means of rare zones towards the overall mean, by an amount estimated from the data (an empirical Bayes estimate), which helps a little more: 1.029. Its `fit(X, y).transform(X)` on the training rows does not cross-fit, and leaks like the naive version (exercise L4.7). The method goes back to Daniele Micci-Barreca's 2001 paper on high-cardinality categorical attributes, which blends each category's mean with the overall one, trusting the category more the more rows it has.

A hashing encoder is often written twice. The service that scores a model in production may be in a different language from the notebook that trained it, and every value must land in the same column in both, or the model reads the wrong columns without raising any error. The crate `rust/ch3_5` implements MurmurHash3 in its 32-bit x86 form, the hash scikit-learn uses, written by Austin Appleby and placed in the public domain. It then applies scikit-learn's rule for turning a hash into a column and a sign, read from the source of `FeatureHasher`: the hash is read as a signed 32-bit integer, the column is its absolute value modulo the number of columns, and the sign is minus for negative hashes. The tests check five reference values computed with scikit-learn's `murmurhash3_32`. The program writes the columns of the 2,000 zone names for the exercise check to compare, then times a million names.

```rust
//! Feature hashing, chapter 3.5: MurmurHash3 (x86, 32-bit) and scikit-learn's FeatureHasher rule.

/// MurmurHash3, x86 32-bit variant, by Austin Appleby (public domain).
pub fn murmur3_32(key: &[u8], seed: u32) -> u32 {
    const C1: u32 = 0xcc9e_2d51;
    const C2: u32 = 0x1b87_3593;
    let mut h = seed;
    let (blocks, tail) = key.as_chunks::<4>(); // whole 4-byte blocks, then 0 to 3 bytes
    for &block in blocks {
        let mut k = u32::from_le_bytes(block);
        k = k.wrapping_mul(C1).rotate_left(15).wrapping_mul(C2);
        h ^= k;
        h = h.rotate_left(13).wrapping_mul(5).wrapping_add(0xe654_6b64);
    }
    let mut k: u32 = 0;
    for (i, &byte) in tail.iter().enumerate() {
        k ^= u32::from(byte) << (8 * i);
    }
    if !tail.is_empty() {
        h ^= k.wrapping_mul(C1).rotate_left(15).wrapping_mul(C2);
    }
    h ^= key.len() as u32; // the length mixed in modulo 2^32, as in the reference code
    h ^= h >> 16;
    h = h.wrapping_mul(0x85eb_ca6b);
    h ^= h >> 13;
    h = h.wrapping_mul(0xc2b2_ae35);
    h ^ (h >> 16)
}

/// Column and sign for one feature name, following scikit-learn's FeatureHasher:
/// the hash read as a signed 32-bit number h, column |h| mod n, sign + when h >= 0.
pub fn hashed_column(name: &str, n_features: u32) -> (u32, i8) {
    let h = murmur3_32(name.as_bytes(), 0) as i32;
    let column = match h.checked_abs() {
        Some(a) => a as u32 % n_features,
        None => (i32::MAX as u32 - (n_features - 1)) % n_features, // h = -2^31 has no absolute value in i32
    };
    (column, if h >= 0 { 1 } else { -1 })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn matches_reference_values() {
        // values from sklearn.utils.murmurhash3_32(..., positive=True)
        assert_eq!(murmur3_32(b"", 0), 0);
        assert_eq!(murmur3_32(b"", 1), 0x514e_28b7);
        assert_eq!(murmur3_32(b"hello", 0), 0x248b_fa47);
        assert_eq!(
            murmur3_32(b"The quick brown fox jumps over the lazy dog", 0),
            0x2e4f_f723
        );
        assert_eq!(murmur3_32(b"aaaa", 0x9747_b28c), 0x5a97_808a);
    }

    #[test]
    fn columns_stay_in_range() {
        for i in 0..10_000 {
            let (column, sign) = hashed_column(&format!("Z{i:04}"), 256);
            assert!(column < 256 && (sign == 1 || sign == -1));
        }
    }
}
```

```rust
//! Hash the 2,000 zone names into 256 and 4,096 columns and write them out for the Python cross-check.

use std::fs::File;
use std::io::{BufWriter, Write};
use std::time::Instant;

use ch3_5::hashed_column;

fn main() -> std::io::Result<()> {
    let start = Instant::now();
    let mut out = BufWriter::new(File::create("../../python/data/hash_rust.csv")?);
    writeln!(out, "zone,col_256,col_4096,sign")?;
    let mut used = std::collections::HashSet::new();
    for i in 0..2000 {
        let name = format!("Z{i:04}");
        let (c256, sign) = hashed_column(&name, 256);
        let (c4096, _) = hashed_column(&name, 4096);
        used.insert(c4096);
        writeln!(out, "{name},{c256},{c4096},{sign}")?;
    }
    out.flush()?;
    println!(
        "2,000 zones into 4,096 columns: {} columns used, {} zones landed in a column already taken",
        used.len(),
        2000 - used.len()
    );
    // Speed: build and hash a million names, as a feature pipeline would
    let t = Instant::now();
    let mut checksum: u64 = 0;
    for i in 0..1_000_000 {
        checksum += u64::from(hashed_column(&format!("zone={i}"), 1 << 20).0);
    }
    println!(
        "1,000,000 names hashed in {:.1} ms (checksum {checksum})",
        t.elapsed().as_secs_f64() * 1e3
    );
    println!("total {:.1} ms", start.elapsed().as_secs_f64() * 1e3);
    Ok(())
}
```

Output (`cargo run --release` in `rust/ch3_5`, the fourth of four runs), then `cargo test --release`:

```text
2,000 zones into 4,096 columns: 1573 columns used, 427 zones landed in a column already taken
1,000,000 names hashed in 50.9 ms (checksum 524187185930)
total 51.4 ms

running 2 tests
..
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

**Reading it.**

- **The same columns as scikit-learn.** The exercise check compares the Rust column and sign of all 2,000 names, for both table sizes, with `FeatureHasher`'s output: 0 mismatches. The one special case is the hash −2³¹, whose absolute value does not fit in a signed 32-bit integer; scikit-learn defines its column with a separate formula, and `checked_abs` sends the Rust code down the same path instead of overflowing.
- **Collisions are predictable.** The 2,000 names use 1,573 of 4,096 columns, so 427 land in a column already taken. For n values spread at random over m columns, the expected number of columns used is m(1 − (1 − 1/m)ⁿ), here 1,583 (exercise L4.6). Even with twice as many columns as values, about a fifth of the values share a column, which is why hashed tables are made much larger than the number of values expected.
- **Hashing is cheap and needs no table.** Building and hashing a million names took 50.9 to 69.0 ms over four runs, against 228 to 263 ms for `FeatureHasher` on a million names already built (exercise check). Speed is not the main point, since hashing is cheap in any language: what matters is that it needs no lookup table, so it can encode an endless stream of new values with fixed memory.

## Summary

- A model sees columns, not the world. Scale matters to anything built on distances, coefficient penalties or gradient descent: unscaled, a nearest-neighbour model of the penguins scored 0.790 and was in effect a body-mass classifier; standardized, min-max or robust scaling gave 0.988. Trees ignore scale. Fit the scaler inside the cross-validation, as part of the model.
- Encode a category without order as one 0/1 column per value, leaving one out when the model has an intercept; numeric codes impose an order and equal steps that rarely exist. Build the interactions a linear model needs: city × distance recovered all ten tariff numbers within a cent and brought the error down to the generator's noise.
- Turn timestamps into what they stand for: trend, month, weekday, hour, holidays. Cycles need categories or sine and cosine: a month number did no better than no month at all (MAPE 16.6% against 16.3%), one-hot months reached 9.9%. A logarithm turns seasons that grow with the level into additive ones. Every date feature must be known at the time of prediction.
- Text becomes columns of word counts or TF-IDF weights. Single words missed negation (AUC 0.60); adding pairs of words caught "not clean" (0.87). A linear model on words can be read weight by weight.
- Filters judge columns one at a time and cannot see redundancy; RFE and a strongly penalized lasso found the five true columns, while a lasso tuned for prediction kept noise with tiny weights. Choosing columns on all the rows before cross-validating turned a coin flip into a reported accuracy of 0.815; inside the folds it was 0.520.
- For thousands of categories, use one-hot with a penalty, hashing into a fixed number of columns (4,096 hashed columns came within 0.006 of one-hot), or target encoding computed out of fold. Naive target encoding gave each single-ride zone its own tip and made a meaningless zone look predictive. A feature transform written twice, like the Rust hasher, must be tested against the original until the two agree exactly.

## Cheat sheet

| Task | Code |
| --- | --- |
| Scale inside cross-validation | `make_pipeline(StandardScaler(), model)` |
| Scaling robust to outliers | `RobustScaler()` (median and IQR) |
| Fixed category order, codes | `s.cast(pl.Enum(levels)).to_physical()` |
| One-hot in Polars | `s.to_dummies()`, then drop one column if the model has an intercept |
| One-hot that survives new values | `OneHotEncoder(handle_unknown="ignore")` |
| Interaction of a category and a number | `onehot * x[:, None]` (one column of x per category) |
| Month on a circle | `a = 2 * np.pi * (m - 1) / 12`, then `np.sin(a)`, `np.cos(a)` (and `2 * a` for a second wave) |
| Model a log target | fit on `np.log(y)`, predict with `np.exp(model.predict(X))` |
| Words and word pairs | `TfidfVectorizer(ngram_range=(1, 2))` |
| Lasso as a selector | `Lasso(alpha=a).fit(StandardScaler().fit_transform(X), y)`, keep columns with non-zero `coef_` |
| Recursive elimination | `RFE(LinearRegression(), n_features_to_select=k)` |
| Selection inside cross-validation | `make_pipeline(SelectKBest(f_classif, k=20), model)` |
| Hashing | `FeatureHasher(n_features=2**20, input_type="string")` |
| Target encoding without the leak | `TargetEncoder(cv=KFold(5, shuffle=True, random_state=0)).fit_transform(X, y)` |
| Feature hash (Rust) | `let (column, sign) = hashed_column(name, n_features);` |

## Exercises

**L2.1.** Scale the 342 penguins with a scaler fitted on all of them, then cross-validate the nearest-neighbour model, and compare with scaling inside each fold. Does it matter here? Why is choosing features different?

**L2.2.** Fit the fare with distance, all five city columns and an intercept. What happens to the predictions and to the coefficients, compared with leaving one city out?

**L2.3.** Forecast the passengers of 1959 and 1960 with one, two and three waves of sine and cosine. How do the MAPE and the spread change?

**L3.4.** List the twelve strongest signs of a low rating in the model with words and word pairs. How many are the planted ones?

**L3.5.** Repeat the selection leak with 50, 500, 5,000 and 50,000 noise columns. How does the reported accuracy change, and why?

**L4.6.** Check that the Rust hasher gives the same columns and signs as `FeatureHasher` for the 2,000 zone names, and compare the number of columns used with the number expected if values were placed at random.

**L4.7.** Encode the meaningless zones of part 4 with `TargetEncoder`, once with `fit_transform` and once with `fit` followed by `transform` on the same training rows. What weight does a linear model give the encoding each time, and what is the test error?

**Answer sketches.** The numbers come from `ch3_5_exercise_check.py`, whose output is saved as `ch3_5_exercise_check.out`.

- **L2.1.** 0.9883 both ways, with five shuffled folds. The scaler learns only a mean and a standard deviation per column, which hardly change when one fold is added, and it never looks at the species. Choosing features looks at the target and searches many columns, so it can fit chance patterns in the rows that will test it: 0.815 against 0.520 in the selection layer.
- **L2.2.** The seven columns (intercept, distance, five cities) have rank 6: one of them is a combination of the others. The predictions agree to within 1.1 × 10⁻¹³, but the coefficients do not. With all five cities the intercept is 3.024 and the city coefficients +0.125, +0.855, −0.292, −0.561 and −0.127; with Lisbon left out, 3.149, then 0, +0.730, −0.417, −0.686 and −0.252. Each city's total is the same both ways (3.149 for Lisbon, 3.879 for Madrid). Of the infinitely many solutions, scikit-learn's least-squares solver returned the one whose city coefficients add up to zero; another library may return another, or stop with an error.
- **L2.3.** One wave (2 columns): MAPE 11.2%, spread 36.8. Two waves (4 columns): 10.2% and 22.2. Three waves (6 columns): 10.0% and 19.9, close to the one-hot model's 9.9% and 18.7 with 11 columns. Each wave adds detail to the yearly shape; the sharp summer peak needs at least two.
- **L3.4.** not clean, not smooth, not friendly, not polite, not quick, not great, rude, dirty, detour, late, slow, loud: all twelve planted signals, the six negated words of praise and the six complaints, and not one filler word.
- **L3.5.** 0.555, 0.700, 0.780 and 0.830 for 50, 500, 5,000 and 50,000 columns, always with a coin flip as the target. The more columns are searched, the more of them match the coin by chance on 200 rows, and the better the chosen 20 seem to predict it, in the test folds too. Done inside the folds, the estimate stays where a coin flip belongs (0.520 for 5,000 columns in the selection layer).
- **L4.6.** 0 mismatches over 2,000 names and two table sizes. 1,573 of 4,096 columns are used, against 1,583 expected: the chance that a given column receives none of the n values is (1 − 1/m)ⁿ, so m(1 − (1 − 1/m)ⁿ) columns are expected to receive at least one. `FeatureHasher` took 228 to 263 ms over four runs for a million names.
- **L4.7.** With `fit_transform`: weight −0.00 and test RMSE 0.999. With `fit` then `transform`: weight +1.04 and test RMSE 1.030. Without cross fitting, each training row's encoding contains its own tip, and the model trusts the encoding fully although the zones mean nothing: the leak of the naive mean, inside a tool built to prevent it. scikit-learn's documentation of `TargetEncoder` warns that `fit(X, y).transform(X)` does not equal `fit_transform(X, y)`.

## Interview questions

**L2. Which models need their features scaled, and which do not?** Models built on distances (k-nearest neighbours, k-means, support vector machines with a radial kernel), models that penalize the size of coefficients (ridge, lasso, regularized logistic regression) and models trained by gradient descent (neural networks). Decision trees and their ensembles split on one column at a time and are unaffected. The scaler is fitted on the training data only, inside the pipeline. On the penguins, an unscaled nearest-neighbour model scored 0.790 and a scaled one 0.988.

**L2. How would you encode a categorical column with five values? And one with five million?** Five values: one-hot, leaving one out for a model with an intercept, or keeping all with regularization or trees; numeric codes only if the categories have an order. Five million: hashing into a fixed number of columns, target encoding computed out of fold with shrinkage, or learned embeddings, often after grouping rare values into "other". In both cases, decide what happens to a value never seen in training.

**L2. What is the dummy variable trap?** With an intercept and a 0/1 column for every category, the category columns add up to the intercept's column of ones, so the columns are linearly dependent and the coefficients are not unique. Predictions are unaffected, but the coefficients mean nothing, and some solvers fail. Leave one category out as the reference, or use a penalized model.

**L2. How would you encode the hour of the day?** As a cycle: the sine and cosine of 2π · hour / 24, with a second wave for sharper patterns, or as 24 categories if there is plenty of data. Not as a plain number from 0 to 23, which puts 23:00 and 00:00 at opposite ends. And only from information available at the moment of prediction.

**L3. Why can a bag of words fail at sentiment, and what is a cheap fix?** It throws word order away, so "clean" in "not clean" counts the same as "clean" alone, and negations and phrases are lost. Adding word pairs (bigrams) makes "not clean" a feature of its own: in this chapter's example the AUC rose from 0.60 to 0.87. Larger fixes are word embeddings and language models.

**L3. What are filter, wrapper and embedded feature selection?** Filters score each feature on its own against the target (correlation, mutual information, chi-squared): fast, but blind to redundancy and interactions. Wrappers search subsets by fitting the model (recursive feature elimination, forward selection): they see combinations, at a high cost and with a risk of overfitting the search. Embedded methods select while fitting (the lasso, tree importances): one fit, tied to that kind of model. All of them belong inside the cross-validation.

**L4. A colleague chose 50 of 20,000 gene features using all the samples, then cross-validated the model and reports 95% accuracy. What do you tell them?** The estimate is biased: the selection saw the rows that later tested the model, and among 20,000 candidates many features match the labels by chance. Redo the selection inside each training fold, with a pipeline, or use nested cross-validation if the number of features is also tuned, and expect the accuracy to fall, possibly to chance. On a coin-flip target, this chapter measured 0.815 with the selection outside the folds and 0.520 inside.

**L4. What is target encoding, how does it leak, and how do you prevent it?** Each category is replaced by the mean of the target for that category. Computed on the training rows, every row's own target is part of its encoding, worst of all for rare categories (a category with one row encodes its target exactly), so the model trusts the encoding too much. Prevent it with out-of-fold encoding of the training rows and with shrinkage of rare categories towards the overall mean; new data is encoded with means from all the training rows.

**L4. What are the trade-offs of the hashing trick?** For: fixed memory, no vocabulary to store or keep in sync, values never seen before handled automatically, fast enough for streams. Against: collisions force unrelated values to share a weight, more often as the table shrinks; columns cannot be traced back to names, which makes the model harder to explain; and every system that computes the features must use exactly the same hash, seed and sign rule. Make the table much larger than the number of values, and prefer a signed hash, which keeps inner products unbiased.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | Max Kuhn and Kjell Johnson, *Feature Engineering and Selection: A Practical Approach for Predictive Models* (CRC Press, 2019), free online at bookdown.org/max/FES | Every topic of this chapter in depth, on real datasets |
| L2 | scikit-learn User Guide, "Preprocessing data" and "Feature extraction" | The reference for the scalers, encoders and vectorizers used here, with all their options |
| L3 | Karen Spärck Jones, "A statistical interpretation of term specificity and its application in retrieval", *Journal of Documentation* 28(1), 11–21 (1972) | The origin of inverse document frequency, short and readable |
| L3 | Robert Tibshirani, "Regression shrinkage and selection via the lasso", *Journal of the Royal Statistical Society, Series B* 58(1), 267–288 (1996) | The paper that introduced the lasso |
| L3 | Trevor Hastie, Robert Tibshirani and Jerome Friedman, *The Elements of Statistical Learning*, 2nd edition (Springer, 2009), section 7.10.2 and chapter 3 | The selection leak in one small simulation; the lasso and ridge regression in context |
| L4 | Christophe Ambroise and Geoffrey McLachlan, "Selection bias in gene extraction on the basis of microarray gene-expression data", *PNAS* 99(10), 6562–6566 (2002) | How the selection leak produced zero-error results on published data |
| L4 | Kilian Weinberger, Anirban Dasgupta, John Langford, Alex Smola and Josh Attenberg, "Feature hashing for large scale multitask learning", ICML 2009 | The analysis of the hashing trick, including the signed hash |
| L4 | Daniele Micci-Barreca, "A preprocessing scheme for high-cardinality categorical attributes in classification and prediction problems", *SIGKDD Explorations* 3(1), 27–32 (2001) | The origin of target encoding with shrinkage |

---

[Contents](../README.md) · [Part III](README.md) · [← 3.4 Exploratory data analysis](04-exploratory-data-analysis.md) · [3.6 Splitting and validation →](06-splitting-and-validation.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
