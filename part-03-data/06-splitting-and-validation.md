# 3.6 Splitting and validation

[Contents](../README.md) · [Part III](README.md) · [← 3.5 Feature engineering](05-feature-engineering.md) · [3.7 Labeling and annotation →](07-labeling-and-annotation.md) · [Code](code/)

A model is only as good as the evidence that it works on data it has not seen. This chapter is about producing that evidence honestly: which rows a model may learn from, which rows judge it, and how the two are kept apart. The idea is simple and the failures are subtle. A score computed on the training rows measures memory, not skill. A single held-out split can be lucky or unlucky by several points. Rows from the same rider or the same month carry information across a split that looks random. Duplicates, features recorded after the outcome, and settings tuned on the same folds that report the score all produce numbers better than the model.

Each layer measures one of these mistakes on data where the truth is known, so that its size can be read off rather than guessed. The leaks of chapter [3.5](05-feature-engineering.md) were all versions of one rule, which this chapter states in general: nothing that judges a model may take part in building it.

## Level map

| Layer | Level | Read it if |
| --- | --- | --- |
| Training, validation and test | L2 | You fit a model and want to know how well it works |
| Cross-validation | L2 | Your data is small, or one split's score seems too good or too bad |
| Time and groups | L3 | Your rows have dates, or several rows come from the same person, place or thing |
| Leakage | L3 | A model scores better than seems possible, or worse in use than in testing |
| Tuning without fooling yourself | L4 | You choose hyperparameters and report a score |
| Splits that stay put | L4 | Your data grows, and the test set must not change under you |

An L2 reader can stop after the first two layers, the summary and the L2 exercises.

## Prerequisites

Chapter [3.5](05-feature-engineering.md), whose pipelines and leaks this chapter generalizes, and chapter [3.3](03-cleaning-data.md) for duplicates. From Part I: means, standard deviations and the idea that an estimate varies from sample to sample (chapters [1.7](../part-01-mathematical-foundations/07-probability.md) and [1.8](../part-01-mathematical-foundations/08-statistics-and-inference.md)). The models are tools here again: scikit-learn's decision trees, linear and logistic regression, nearest neighbours and a random forest, used without explaining how they work, which is the subject of Part XII. The Rust section reuses the MurmurHash3 crate of chapter [3.5](05-feature-engineering.md) and assumes chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md).

The programs were run with Python 3.15.2, Polars 2.2.0, NumPy 2.5.5 and scikit-learn 1.10.0, and Rust 1.100.1 with no external crates, on a Linux machine with 2 cores. Python programs run from the `python` folder after `make_rides.py` and `get_data.py`.

## [L2] Training, validation and test

The error a model makes on the rows it was fitted to does not show how well it works: a flexible enough model can bring it to zero by memorizing them. What matters is the error on new rows from the same source, rows that played no part in fitting. So the data is split before anything else happens. The training set is what the model learns from. The validation set is used to make choices: which model, which features, and which values of the settings that fitting does not learn by itself, called hyperparameters. The test set is used once, at the end, to report how well the final choice works; since nothing was chosen with it, its error is an honest estimate. With plenty of data, common proportions are 60/20/20 or 80/10/10. Here the training and validation sets are kept small on purpose, to make the effects visible, and the test set large, to measure them precisely.

The program grows decision trees on 300 rides to predict the fare from distance, duration and city. A tree's maximum depth is a hyperparameter: a deeper tree makes finer distinctions, and with enough depth it reproduces every training fare exactly.

```python
"""Chapter 3.6, layer 1: training, validation and test sets, and why each exists."""

import numpy as np
import polars as pl
from sklearn.linear_model import LinearRegression  # type: ignore[import-untyped]
from sklearn.tree import DecisionTreeRegressor  # type: ignore[import-untyped]

rides = pl.read_parquet(
    "data/rides.parquet",
    columns=["city", "distance_km", "duration_min", "fare_eur"],
    n_rows=100_000,
)
city = rides["city"].to_dummies().to_numpy()
km = rides["distance_km"].to_numpy()
X = np.column_stack([km, rides["duration_min"].to_numpy(), city])
y = rides["fare_eur"].to_numpy()

# 1. Shuffle once, then cut: 300 rows to train, 300 to validate, 20,000 to test
rng = np.random.default_rng(1)
order = rng.permutation(rides.height)
train, valid, test = order[:300], order[300:600], order[600:20_600]
print(f"1. {len(train)} rows to train, {len(valid)} to validate, {len(test):,} to test")


def rmse(model: DecisionTreeRegressor | LinearRegression, rows: np.ndarray) -> float:
    return float(np.sqrt(np.mean((model.predict(X[rows]) - y[rows]) ** 2)))


# 2. A decision tree grown to different depths: the depth is a hyperparameter
print("2. fare from distance, duration and city, decision tree; RMSE in euros:")
print("   depth  train  valid   test")
results = []
for depth in [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20]:
    tree = DecisionTreeRegressor(max_depth=depth, random_state=0).fit(
        X[train], y[train]
    )
    row = (depth, rmse(tree, train), rmse(tree, valid), rmse(tree, test))
    results.append(row)
    print(f"   {row[0]:>5}  {row[1]:.3f}  {row[2]:.3f}  {row[3]:.3f}")

# 3. Choosing the depth: by training error, or by validation error
by_train = min(results, key=lambda r: r[1])
by_valid = min(results, key=lambda r: r[2])
print(f"3. lowest training error:   depth {by_train[0]}, test RMSE {by_train[3]:.3f}")
print(f"   lowest validation error: depth {by_valid[0]}, test RMSE {by_valid[3]:.3f}")

# 4. The same 300 rows with the features of chapter 3.5: city, and city x distance
Z = np.column_stack([city[:, 1:], city * km[:, None]])
linear = LinearRegression().fit(Z[train], y[train])
err = linear.predict(Z[test]) - y[test]
print(f"4. linear model with city x distance: test RMSE {np.sqrt(np.mean(err**2)):.3f}")
```

Output (`python3 ch3_6_holdout.py`):

```text
1. 300 rows to train, 300 to validate, 20,000 to test
2. fare from distance, duration and city, decision tree; RMSE in euros:
   depth  train  valid   test
       1  1.410  1.723  1.513
       2  0.909  1.208  1.104
       3  0.665  0.929  0.864
       4  0.571  0.821  0.780
       5  0.502  0.860  0.741
       6  0.421  0.769  0.713
       8  0.280  0.809  0.768
      10  0.163  0.844  0.806
      12  0.105  0.899  0.819
      15  0.025  0.846  0.810
      20  0.000  0.926  0.833
3. lowest training error:   depth 20, test RMSE 0.833
   lowest validation error: depth 6, test RMSE 0.713
4. linear model with city x distance: test RMSE 0.510
```

![Training error keeps falling with depth; validation error is lowest at depth 6. ch3_6_holdout.py, item 2 · 300 training, 300 validation and 20,000 test rides from data/rides.parquet](images/06-1-training-error-keeps-falling-with-depth.png)

*ch3\_6\_holdout.py, item 2 · 300 training, 300 validation and 20,000 test rides from data/rides.parquet*

**Reading it.**

- **The training error only goes down.** From 1.410 euros at depth 1 to 0.000 at depth 20, where the tree reproduces every training fare. A perfect training score here means that the tree has memorized 300 fares, noise included.
- **The validation error falls, then rises.** Shallow trees are too coarse to follow the tariff, which is called underfitting; deep trees follow the noise of the 300 training rides, which is overfitting. The validation error is lowest at depth 6 (0.769), and the depth-6 tree's test error is 0.713. Choosing by training error would have picked depth 20, with a test error of 0.833.
- **A small validation set is noisy.** Its curve wobbles (0.821 at depth 4, 0.860 at depth 5, 0.769 at depth 6), and every validation error is higher than the matching test error measured on 20,000 rides: 300 rows give only a rough estimate. Exercise L2.1 repeats the split 20 times, and the chosen depth moves between 4 and 6 while the chosen tree's test error ranges from 0.659 to 0.968. The next layer is about reducing this luck.
- **The test number is reported once.** If the test set is used to choose between depths or between models, it becomes a second validation set and its number is no longer an honest estimate; the last two layers measure how optimistic that makes it. In practice the test set is set aside first, kept out of every exploration and opened once.
- **Better features beat a better depth.** The linear model of chapter [3.5](05-feature-engineering.md), with city and city × distance, reaches 0.510 euros from the same 300 training rides, against 0.713 for the best tree. The tariff is a straight line per city, which a linear model represents exactly and a tree only approximates in steps. Validation chooses among the options it is given; it cannot supply better ones.

## [L2] Cross-validation

A single split gives a single number, and with small data that number depends a lot on which rows happened to land in the test set. K-fold cross-validation uses every row for testing exactly once: the rows are divided into k parts called folds, the model is fitted k times, each time on k − 1 folds, and scored on the fold it did not see, and the k scores are averaged. Cross-validation goes back to Mervyn Stone in 1974, and Ron Kohavi's 1995 study of over half a million runs concluded that stratified ten-fold cross-validation was the best way to choose between models on real datasets like his. The price is k fits instead of one.

The program predicts a penguin's sex from its measurements and species with logistic regression, a harder task than the species, and asks how much the estimated accuracy depends on the luck of the split.

```python
"""Chapter 3.6, layer 2: how much one split can mislead, and what cross-validation buys."""

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.model_selection import (  # type: ignore[import-untyped]
    KFold,
    LeaveOneOut,
    StratifiedKFold,
    cross_val_score,
    train_test_split,
)
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]

# Predict a penguin's sex from its measurements and species: harder than species
penguins = pl.read_csv("data/penguins.csv").drop_nulls()
COLS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
X = np.column_stack(
    [
        penguins.select(COLS).to_numpy(),
        penguins["species"].to_dummies().to_numpy()[:, 1:],
    ]
)
y = (penguins["sex"] == "MALE").to_numpy()
model = make_pipeline(StandardScaler(), LogisticRegression())
print(f"1. {len(y)} penguins, {y.mean():.1%} male")

# 2. The same model scored on 200 different random 80/20 splits
holdout = []
for seed in range(200):
    a, b, c, d = train_test_split(X, y, test_size=0.2, random_state=seed)
    holdout.append(model.fit(a, c).score(b, d))
h = np.array(holdout)
print(
    f"2. 200 single 80/20 splits: accuracy {h.min():.3f} to {h.max():.3f},"
    f" mean {h.mean():.3f}, standard deviation {h.std():.3f}"
)

# 3. 5-fold cross-validation, also repeated with 200 different shuffles
cv5 = np.array(
    [
        cross_val_score(model, X, y, cv=KFold(5, shuffle=True, random_state=s)).mean()
        for s in range(200)
    ]
)
print(
    f"3. 200 runs of 5-fold CV:   accuracy {cv5.min():.3f} to {cv5.max():.3f},"
    f" mean {cv5.mean():.3f}, standard deviation {cv5.std():.3f}"
)

# 4. Leave-one-out: n folds of one penguin each, so n fits instead of 5
loo = cross_val_score(model, X, y, cv=LeaveOneOut())
print(f"4. leave-one-out: {len(loo)} fits, accuracy {loo.mean():.3f}")

# 5. Folds and a rare class: Chinstrap penguins are a fifth of the data
chin = (penguins["species"] == "Chinstrap").to_numpy()
print(f"5. Chinstrap share overall {chin.mean():.1%}; share in each test fold:")
for name, cv in [
    ("plain", KFold(5, shuffle=True, random_state=3)),
    ("stratified", StratifiedKFold(5, shuffle=True, random_state=3)),
]:
    shares = [chin[test].mean() for _, test in cv.split(X, chin)]
    print(f"   {name:<10} " + "  ".join(f"{s:.1%}" for s in shares))

# 6. For the chart: the 200 holdout accuracies and 200 CV means, in bins of 0.02
edges = np.arange(0.80, 1.0001, 0.02)
for label, values in [("holdout", h), ("5-fold", cv5)]:
    counts = np.histogram(values, bins=edges)[0]
    print(f"6. {label:<8} " + " ".join(str(c) for c in counts))
```

Output (`python3 ch3_6_cv.py`):

```text
1. 333 penguins, 50.5% male
2. 200 single 80/20 splits: accuracy 0.821 to 1.000, mean 0.911, standard deviation 0.032
3. 200 runs of 5-fold CV:   accuracy 0.895 to 0.925, mean 0.912, standard deviation 0.006
4. leave-one-out: 333 fits, accuracy 0.913
5. Chinstrap share overall 20.4%; share in each test fold:
   plain      17.9%  16.4%  23.9%  16.7%  27.3%
   stratified 20.9%  20.9%  20.9%  19.7%  19.7%
6. holdout  0 3 7 12 57 34 37 41 7 2
6. 5-fold   0 0 0 0 7 178 15 0 0 0
```

![One 80/20 split reports anything from 0.82 to 1.00; 5-fold cross-validation, 0.895 to 0.925. ch3_6_cv.py, items 2, 3 and 6 · the 333 Palmer penguins with every value recorded](images/06-2-one-80-20-split-reports-anything.png)

*ch3\_6\_cv.py, items 2, 3 and 6 · the 333 Palmer penguins with every value recorded*

**Reading it.**

- **One split is a lottery.** 200 random 80/20 splits of the same 333 penguins, with the same model, report accuracies from 0.821 to 1.000, with a standard deviation of 0.032. With 67 test penguins, each one is worth 1.5 points of accuracy, so a few hard cases landing in the test set move the result by several points. Two models compared on one split of this size can differ by that much from luck alone.
- **Averaging over folds shrinks the luck.** The mean of 5-fold cross-validation, repeated with 200 shuffles, stays between 0.895 and 0.925 (standard deviation 0.006), around the same mean of 0.912. Every penguin is tested once, so the luck of which penguins are in the test set largely cancels. Repeating cross-validation with several shuffles and averaging, called repeated k-fold, reduces what is left.
- **Leave-one-out is the limit.** With as many folds as penguins, 333 fits, the accuracy is 0.913. Each fit uses almost all the data, but the cost is one fit per row, and Kohavi's study found ten folds better for choosing between models. Five or ten folds are the usual choice.
- **Stratify by class.** Chinstraps are 20.4% of the penguins. Plain random folds put between 16.4% and 27.3% of them in a test fold, stratified folds between 19.7% and 20.9%. With a rare class, an unstratified fold can end up with almost none of it, and its score then means little. Given a number of folds and a classifier, scikit-learn's `cross_val_score` stratifies automatically, but it does not shuffle: rows stored in order, by date or by class, come out in contiguous blocks unless a shuffled splitter is passed, as here.
- **Cross-validation scores a procedure, not a model.** The k fitted models are thrown away; the number describes how well this kind of model, fitted on about four fifths of this data, works. The model put into use is then fitted on all the training rows, and a test set kept aside still gives the final, single check.

## [L3] Time and groups

Random splitting assumes the rows are exchangeable: any row could as well have been in the test set as in the training set, and rows tell nothing about one another beyond what the model learns. Two common kinds of data break that assumption. In a time series, the model will be used on the future, and a random split lets it learn from months that come after the ones it is tested on. When several rows come from one rider, patient, store or device, a random split puts some of each group's rows on both sides, and a model that recognizes the group does well on rows it has in effect already seen.

The remedy is to split the way the model will be used. For time, every validation fold comes after its training data: scikit-learn's `TimeSeriesSplit` trains on everything up to a point and tests on the period that follows, then moves the point forward, which forecasters call evaluation on a rolling forecasting origin. For groups, `GroupKFold` keeps all the rows of a group in one fold, so every fold tests on groups the model has never seen. The program applies both, to the flights model of chapter [3.5](05-feature-engineering.md) and to tips from 400 generated riders, each with a personal tipping habit and a home address that identifies them.

```python
"""Chapter 3.6, layer 3: splits that respect time and groups."""

import numpy as np
import polars as pl
from sklearn.ensemble import RandomForestRegressor  # type: ignore[import-untyped]
from sklearn.linear_model import LinearRegression  # type: ignore[import-untyped]
from sklearn.model_selection import (  # type: ignore[import-untyped]
    GroupKFold,
    KFold,
    TimeSeriesSplit,
    cross_val_score,
)

# 1. Time: the flights model of chapter 3.5 (log passengers, trend + one-hot month)
flights = pl.read_csv("data/flights.csv")
y = flights["passengers"].to_numpy().astype(float)
t = np.arange(len(y), dtype=float)
month = np.arange(len(y)) % 12 + 1
X = np.column_stack([t, (month[:, None] == np.arange(2, 13)).astype(float)])
fit = t < 120  # 1949 to 1958; 1959 and 1960 stay unseen until the end


def mape(splitter: KFold | TimeSeriesSplit) -> list[tuple[str, float]]:
    """Mean absolute percentage error of each test fold within 1949 to 1958, with its years."""
    out = []
    Xf, yf = X[fit], y[fit]
    for a, b in splitter.split(Xf):
        pred = np.exp(LinearRegression().fit(Xf[a], np.log(yf[a])).predict(Xf[b]))
        first, last = 1949 + b.min() // 12, 1949 + b.max() // 12
        span = str(first) if first == last else f"{first}-{last}"
        years = "mixed" if isinstance(splitter, KFold) else span
        out.append((years, float(np.mean(np.abs(pred - yf[b]) / yf[b]))))
    return out


print(
    "1. flights, estimated forecast error (MAPE) by how the validation folds are cut:"
)
for name, splitter in [
    ("random 5-fold", KFold(5, shuffle=True, random_state=0)),
    ("time order, 1 year ahead", TimeSeriesSplit(5, test_size=12)),
    ("time order, 2 years ahead", TimeSeriesSplit(4, test_size=24)),
]:
    folds = mape(splitter)
    mean = np.mean([f for _, f in folds])
    detail = ", ".join(
        f"{f:.1%}" if yr == "mixed" else f"{yr} {f:.1%}" for yr, f in folds
    )
    print(f"   {name:<26} {mean:5.1%}  ({detail})")
model = LinearRegression().fit(X[fit], np.log(y[fit]))
real = np.mean(np.abs(np.exp(model.predict(X[~fit])) - y[~fit]) / y[~fit])
print(f"   the real forecast of 1959-1960:  {real:5.1%}")

# 2. Groups: 400 riders with 25 rides each; each rider tips by a personal habit
rng = np.random.default_rng(4)
RIDERS, RIDES = 400, 25
home = rng.uniform(0, 10, (RIDERS, 2))  # where each rider lives, in km on a map
habit = rng.normal(0, 1, RIDERS)  # euros each rider adds to every tip
rider = np.repeat(np.arange(RIDERS), RIDES)
km = rng.lognormal(1.0, 0.6, RIDERS * RIDES)
tip = 0.3 * km + habit[rider] + rng.normal(0, 0.5, RIDERS * RIDES)
features = {
    "distance only, linear": (km[:, None], LinearRegression()),
    "distance + home, forest": (
        np.column_stack([km, home[rider]]),
        RandomForestRegressor(100, min_samples_leaf=5, random_state=0, n_jobs=-1),
    ),
}
print(
    f"2. tips of {RIDERS} riders x {RIDES} rides; R-squared by how the folds are cut:"
)
for name, (Xg, est) in features.items():
    random_cv = cross_val_score(
        est, Xg, tip, cv=KFold(5, shuffle=True, random_state=0), scoring="r2"
    )
    group_cv = cross_val_score(
        est, Xg, tip, cv=GroupKFold(5), groups=rider, scoring="r2"
    )
    print(
        f"   {name:<24} random folds {random_cv.mean():.3f}   folds by rider {group_cv.mean():.3f}"
    )
```

Output (`python3 ch3_6_time_groups.py`):

```text
1. flights, estimated forecast error (MAPE) by how the validation folds are cut:
   random 5-fold               4.8%  (5.7%, 5.3%, 4.1%, 4.4%, 4.6%)
   time order, 1 year ahead    6.3%  (1954 10.4%, 1955 3.1%, 1956 2.4%, 1957 3.4%, 1958 12.0%)
   time order, 2 years ahead   7.8%  (1951-1952 12.2%, 1953-1954 7.9%, 1955-1956 2.9%, 1957-1958 8.1%)
   the real forecast of 1959-1960:   9.9%
2. tips of 400 riders x 25 rides; R-squared by how the folds are cut:
   distance only, linear    random folds 0.221   folds by rider 0.213
   distance + home, forest  random folds 0.593   folds by rider 0.021
```

**Reading it.**

- **Random folds flatter a forecast.** With random folds inside 1949 to 1958 the error is 4.8%: each test month sits between training months on both sides, so the model only has to interpolate. Testing each year with a model trained on the years before it gives 6.3%, and two years ahead 7.8%. The real forecast of 1959 and 1960, made once from 1949 to 1958, misses by 9.9%. Time-ordered folds come closer because they ask the question the forecast will face.
- **The folds show where the model breaks.** The one-year-ahead errors range from 2.4% (1956) to 10.4% (1954) and 12.0% (1958), the years in which the series departed from its earlier trend. A single average would hide that the model fails exactly when the trend changes, which is when a forecast matters most.
- **Random folds pick the wrong model for new riders.** A forest that knows each rider's home scores R² 0.593 with random folds, against 0.221 for a straight line on distance. With folds by rider the order reverses: 0.021 for the forest, 0.213 for the line. The home coordinates identify the rider, and with random folds about 20 of each rider's 25 rides are in training, so the forest learns each rider's habit and applies it to the same rider's test rides. For a new rider that knowledge is worth nothing, and the extra columns only add noise.
- **The right split depends on the question.** If the model will only ever score riders it already knows, random folds ask the right question and the forest's 0.593 is real. If it will score new riders, only folds by rider do. Deciding which question the model must answer comes before choosing the splitter, and the same goes for patients, stores, devices, and documents by the same author.

## [L3] Leakage

Leakage is information in the training data that will not be available, in the same form, when the model is used. Shachar Kaufman, Saharon Rosset and Claudia Perlich, who called it one of the top ten data mining mistakes, proposed a cure they called learn-predict separation: everything a model learns from must be something that would have existed at the moment of prediction. Leaks come in two families. Row leaks share information between training and test rows: duplicates, and the groups and time order of the previous layer. Feature leaks put information about the target into a feature: a value recorded after the outcome, or an encoding computed with the target, as in chapter [3.5](05-feature-engineering.md).

The program measures one of each. First, 1,000 copies of rides are mixed into 4,000 rides, as a double submission or a repeated import would do (chapter [3.3](03-cleaning-data.md)), and a tree that memorizes its training rows is tested. Second, a model predicts low ratings from how late the car was, and from whether the rider opened a complaint ticket, which happens after the rating.

```python
"""Chapter 3.6, layer 3: two leaks that make a model look better than it is."""

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]
from sklearn.model_selection import (  # type: ignore[import-untyped]
    cross_val_score,
    train_test_split,
)
from sklearn.tree import DecisionTreeRegressor  # type: ignore[import-untyped]

# 1. Duplicates across the split: 4,000 rides plus 1,000 copies, as a double submit would make
rides = pl.read_parquet(
    "data/rides.parquet",
    columns=["ride_id", "city", "distance_km", "duration_min", "fare_eur"],
    n_rows=4000,
)
copies = rides.sample(1000, seed=6)
data = pl.concat([rides, copies]).sample(fraction=1.0, shuffle=True, seed=6)
X = np.column_stack(
    [
        data["distance_km"].to_numpy(),
        data["duration_min"].to_numpy(),
        data["city"].to_dummies().to_numpy(),
    ]
)
y, ids = data["fare_eur"].to_numpy(), data["ride_id"].to_numpy()
# A tree grown until every leaf is pure: it memorizes its training rows
tree = DecisionTreeRegressor(min_samples_leaf=1, random_state=0)
a, b = train_test_split(np.arange(len(y)), test_size=0.2, random_state=0)
tree.fit(X[a], y[a])
twin = np.isin(ids[b], ids[a])  # test rows whose copy sits in the training rows
err = tree.predict(X[b]) - y[b]
print(
    f"1. {len(y):,} rows, {data['ride_id'].n_unique():,} distinct rides; test rows: {len(b)}"
)
print(f"   test RMSE, all test rows:            {np.sqrt(np.mean(err**2)):.3f}")
print(
    f"   test rows with a twin in training:   {np.sqrt(np.mean(err[twin] ** 2)):.3f}  ({twin.sum()} rows)"
)
print(
    f"   test rows without:                   {np.sqrt(np.mean(err[~twin] ** 2)):.3f}"
)
dedup = data.unique("ride_id", keep="first", maintain_order=True)
Xd = np.column_stack(
    [
        dedup["distance_km"].to_numpy(),
        dedup["duration_min"].to_numpy(),
        dedup["city"].to_dummies().to_numpy(),
    ]
)
cv_dup = -cross_val_score(
    tree, X, y, cv=5, scoring="neg_root_mean_squared_error"
).mean()
cv_dedup = -cross_val_score(
    tree, Xd, dedup["fare_eur"].to_numpy(), cv=5, scoring="neg_root_mean_squared_error"
).mean()
print(
    f"   5-fold CV RMSE with the copies {cv_dup:.3f}, after removing them {cv_dedup:.3f}"
)

# 2. A feature recorded after the outcome: a complaint ticket opened after a bad rating
rng = np.random.default_rng(6)
n = 20_000
delay = rng.exponential(3.0, n)  # minutes the car was late; known before the rating
p_low = 1 / (1 + np.exp(-(-2.0 + 0.25 * delay)))
low = rng.random(n) < p_low
# The ticket is opened after the rating, by 60% of unhappy riders and 3% of the others
ticket = rng.random(n) < np.where(low, 0.6, 0.03)
print(f"2. {n:,} rides, {low.mean():.1%} rated 1 or 2; tickets on {ticket.mean():.1%}")
tr, te = np.arange(n) < 15_000, np.arange(n) >= 15_000
honest = LogisticRegression().fit(delay[tr, None], low[tr])
leaky = LogisticRegression().fit(np.column_stack([delay, ticket])[tr], low[tr])
at_test = np.column_stack([delay, ticket])[te]
# When the model is used, the ride has just ended and no ticket exists yet
at_prediction = np.column_stack([delay, np.zeros(n)])[te]
rows = [
    ("delay only", honest.predict_proba(delay[te, None])[:, 1]),
    ("delay + ticket, scored on test data", leaky.predict_proba(at_test)[:, 1]),
    ("delay + ticket, at prediction time", leaky.predict_proba(at_prediction)[:, 1]),
]
for name, prob in rows:
    print(
        f"   {name:<36} AUC {roc_auc_score(low[te], prob):.3f}"
        f"  predicted share low {prob.mean():.1%} (actual {low[te].mean():.1%})"
    )
```

Output (`python3 ch3_6_leakage.py`):

```text
1. 5,000 rows, 4,000 distinct rides; test rows: 1000
   test RMSE, all test rows:            0.611
   test rows with a twin in training:   0.052  (328 rows)
   test rows without:                   0.744
   5-fold CV RMSE with the copies 0.587, after removing them 0.724
2. 20,000 rides, 24.2% rated 1 or 2; tickets on 16.7%
   delay only                           AUC 0.685  predicted share low 24.3% (actual 24.3%)
   delay + ticket, scored on test data  AUC 0.867  predicted share low 24.1% (actual 24.3%)
   delay + ticket, at prediction time   AUC 0.685  predicted share low 12.8% (actual 24.3%)
```

**Reading it.**

- **Copies across the split are answered from memory.** 328 of the 1,000 test rows have a twin among the training rows, and on them the tree is almost exact, RMSE 0.052, against 0.744 on the others; together, the test error looks like 0.611. Cross-validation is fooled the same way: 0.587 with the copies, against 0.724 once they are removed, which is the number that will hold for new rides. Exercise L3.3 shows the effect growing with the share of copies. Remove duplicates before splitting, on a key that identifies the real-world event (chapter [3.3](03-cleaning-data.md)), and treat near-duplicates, such as the same ride logged by two systems, as one group.
- **A feature from the future looks like a great feature.** The complaint ticket lifts the AUC from 0.685 to 0.867 on test data, because test rows collected after the fact carry their tickets. When the model is used, the ride has just ended and no ticket exists: with the ticket column at zero, the AUC falls back to 0.685, and the predicted share of low ratings to 12.8% against an actual 24.3%, because the model learned that no ticket means a ride was probably fine. The leaky model ranks rides no better than the honest one, and its probabilities are wrong by nearly a factor of two.
- **How to catch it.** The first sign is a single feature that is almost too good: on its own, the ticket separates low ratings better than the delay does (exercise L3.4). The second is a timeline: for each column, when is it recorded, relative to the moment of prediction? Anything recorded later is a leak, including fields that are updated afterwards, such as a status or a running total. The third is a backtest: score the model on data exactly as it looked at prediction time, which requires keeping the history of how the data changed, not just its latest state (chapter [3.8](08-data-at-scale.md)).

## [L4] Tuning without fooling yourself

Choosing hyperparameters by cross-validation is itself a kind of fitting. Among many settings, the search keeps the one with the best score, and part of what makes that score the best is luck: the particular folds happened to suit that setting. The best score is therefore an optimistic estimate of how the chosen setting will do on new data, by an amount that grows with the number of settings tried and shrinks with the amount of data. Gavin Cawley and Nicola Talbot showed in 2010 that this over-fitting of the selection is often as large as the differences between learning algorithms that comparisons report.

Nested cross-validation measures the whole procedure honestly. An outer loop splits the data into folds; for each one, the entire search, with its own inner cross-validation, runs on the outer training part only, and the setting it picks is scored once on the outer test fold. The outer scores estimate how well "tune, then fit" works. The setting actually used comes from one last search on all the data.

```python
"""Chapter 3.6, layer 4: tuning and judging on the same folds, and nested cross-validation."""

import numpy as np
import polars as pl
from sklearn.model_selection import (  # type: ignore[import-untyped]
    GridSearchCV,
    KFold,
    cross_val_score,
)
from sklearn.neighbors import KNeighborsClassifier  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]

GRID = {
    "kneighborsclassifier__n_neighbors": list(range(1, 51)),
    "kneighborsclassifier__weights": ["uniform", "distance"],
    "kneighborsclassifier__p": [1, 2],
}  # 200 combinations of three hyperparameters


def compare(name: str, X: np.ndarray, y: np.ndarray) -> None:
    pipe = make_pipeline(StandardScaler(), KNeighborsClassifier())
    inner = KFold(5, shuffle=True, random_state=0)
    outer = KFold(5, shuffle=True, random_state=1)
    search = GridSearchCV(pipe, GRID, cv=inner).fit(X, y)
    nested = cross_val_score(GridSearchCV(pipe, GRID, cv=inner), X, y, cv=outer)
    print(f"   {name}")
    best = {k.split("__")[1]: v for k, v in search.best_params_.items()}
    print(
        f"     best of 200 settings {best}, its own CV score: {search.best_score_:.3f}"
    )
    print(
        f"     nested CV (tuning redone inside each outer fold): {nested.mean():.3f}"
        f" (folds {nested.min():.3f} to {nested.max():.3f})"
    )


# 1. Real signal: a penguin's sex from its measurements and species
penguins = pl.read_csv("data/penguins.csv").drop_nulls()
COLS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
Xp = np.column_stack(
    [
        penguins.select(COLS).to_numpy(),
        penguins["species"].to_dummies().to_numpy()[:, 1:],
    ]
)
yp = (penguins["sex"] == "MALE").to_numpy()
print("1. k-nearest neighbours tuned over 200 settings:")
compare(f"penguin sex, {len(yp)} rows", Xp, yp)

# 2. No signal: 150 rows of noise and a coin flip
rng = np.random.default_rng(7)
Xn, yn = rng.normal(size=(150, 10)), rng.integers(0, 2, 150)
compare("coin flip, 150 rows of noise", Xn, yn)
```

Output (`python3 ch3_6_nested.py`):

```text
1. k-nearest neighbours tuned over 200 settings:
   penguin sex, 333 rows
     best of 200 settings {'n_neighbors': 27, 'p': 1, 'weights': 'distance'}, its own CV score: 0.922
     nested CV (tuning redone inside each outer fold): 0.910 (folds 0.851 to 0.985)
   coin flip, 150 rows of noise
     best of 200 settings {'n_neighbors': 1, 'p': 2, 'weights': 'uniform'}, its own CV score: 0.560
     nested CV (tuning redone inside each outer fold): 0.433 (folds 0.300 to 0.533)
```

**Reading it.**

- **With real signal, a small optimism.** For the penguins' sex, the best of 200 settings of a nearest-neighbour classifier (27 neighbours, Manhattan distance, closer neighbours weighted more) scores 0.922 in its own search, and nested cross-validation estimates 0.910. The gap of about one point is the luck the search used up. With 333 rows and a modest grid it is small, but it is as large as many reported differences between models.
- **With no signal, all of the optimism shows.** On a coin flip, the best setting scores 0.560, comfortably above chance. Nested cross-validation gives 0.433, which is chance plus the noise of 150 rows; its folds range from 0.300 to 0.533. The best score was found, not earned: exercise L4.5 shows it rising from 0.420 with one setting to 0.560 once five are tried.
- **The rule of chapter [3.5](05-feature-engineering.md), once more.** Choosing features, encoding with the target and choosing hyperparameters all look at data to make a decision, and the rows that judge the decision must not have taken part in it. In practice that means a final test set opened once; nested cross-validation when the data is too small to spare a test set; and, in reports, the number of settings and models tried, not only the winner.
- **The price.** The nested estimate fits the model outer folds × inner folds × settings times, here 5 × 5 × 200 = 5,000 fits, on top of the 1,000 of the plain search. Randomized search (`RandomizedSearchCV`), which tries a fixed number of random settings, and successive halving, which drops poor settings early (`HalvingGridSearchCV`, still experimental in scikit-learn 1.10.0), cut the cost; neither removes the need to judge the chosen setting on rows it was not chosen with.

## [L4] Splits that stay put

A random split is made once, from a seed and the rows present at that moment. When new data arrives and the split is redone, rows change sides: test rows that the team has already looked at move into training, and the test set is no longer the one earlier numbers were measured on. A common remedy in production systems is to decide each row's side from a hash of a stable key, such as the ride's ID. The same key always gives the same hash, so a row's side never depends on what else is in the data. Hashing a group key instead, such as the rider's ID, keeps whole groups on one side: the grouped split of the time-and-groups layer, made permanent.

```python
"""Chapter 3.6, layer 4: a split that stays put as the data grows, by hashing a key."""

import numpy as np
from sklearn.model_selection import train_test_split  # type: ignore[import-untyped]
from sklearn.utils import murmurhash3_32  # type: ignore[import-untyped]

SEED, TEST_PER_10000 = 36, 2000  # 20% of keys go to the test set


def in_test(key: str) -> bool:
    """The same key always lands on the same side, whatever else is in the data."""
    return murmurhash3_32(key, seed=SEED, positive=True) % 10_000 < TEST_PER_10000


# 1. A random split, redone after 10% more rows arrive
old = np.arange(1_000_000)
new = np.arange(1_100_000)
_, test_old = train_test_split(old, test_size=0.2, random_state=0)
_, test_new = train_test_split(new, test_size=0.2, random_state=0)
was, now = np.isin(old, test_old), np.isin(old, test_new)
moved = (was != now).mean()
print(
    f"1. random split, 1,000,000 rows then 1,100,000: {moved:.1%} of the old rows changed side"
)
print(f"   old test rows now in training: {(was & ~now).sum():,}")

# 2. A hash split of the same keys, computed before and after the new rows arrive
before = np.array([in_test(str(k)) for k in old])
flags = np.array([in_test(str(k)) for k in new])
print(f"2. hash split: test share {before.mean():.2%} of the first million keys,")
print(
    f"   {flags.mean():.2%} of all 1,100,000; old rows that changed side:"
    f" {(before != flags[:1_000_000]).sum()}"
)

# 3. Hashing the group key keeps each group on one side
rider = new // 25  # 25 rides per rider, as in layer 3
by_ride = flags.reshape(-1, 25)
by_rider = np.array([in_test(f"rider-{r}") for r in np.unique(rider)])
split_riders = (by_ride.any(axis=1) & ~by_ride.all(axis=1)).mean()
print(f"3. hashing ride ids: {split_riders:.1%} of riders have rides on both sides")
print(f"   hashing rider ids: 0% by construction; riders in test {by_rider.mean():.1%}")

# 4. The first keys, for the cross-check against the Rust crate
first = [k for k in range(20) if in_test(str(k))]
print(f"4. test keys among 0-19: {first}")
```

Output (`python3 ch3_6_hash_split.py`):

```text
1. random split, 1,000,000 rows then 1,100,000: 22.9% of the old rows changed side
   old test rows now in training: 114,619
2. hash split: test share 20.07% of the first million keys,
   20.06% of all 1,100,000; old rows that changed side: 0
3. hashing ride ids: 99.6% of riders have rides on both sides
   hashing rider ids: 0% by construction; riders in test 19.8%
4. test keys among 0-19: [7, 14, 16]
```

The rule is one line in any language, which is its strength: a pipeline written in another language, or a SQL query, can compute the same split and agree row by row. The crate `rust/ch3_6` reuses the MurmurHash3 function of chapter [3.5](05-feature-engineering.md) through a path dependency on that crate, hashes each ID as its decimal text, and writes the first 10,000 keys for the exercise check to compare.

```rust
//! Hash-based train/test split, chapter 3.6: the side a key lands on depends on the key alone.

use ch3_5::murmur3_32;

/// True if `key` belongs to the test set. `test_per_10000` is the test share in hundredths of
/// a percent (2000 = 20%). Same rule as the Python version: murmur3(key, seed) mod 10,000.
pub fn in_test(key: &str, seed: u32, test_per_10000: u32) -> bool {
    murmur3_32(key.as_bytes(), seed) % 10_000 < test_per_10000
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn share_is_close_to_the_target() {
        let n = 100_000;
        let test = (0..n).filter(|k| in_test(&k.to_string(), 36, 2000)).count();
        let share = test as f64 / n as f64;
        assert!((share - 0.2).abs() < 0.005, "share {share}");
    }

    #[test]
    fn a_key_keeps_its_side_and_the_seed_reshuffles() {
        let a: Vec<bool> = (0..1000)
            .map(|k| in_test(&k.to_string(), 36, 2000))
            .collect();
        let b: Vec<bool> = (0..1000)
            .map(|k| in_test(&k.to_string(), 36, 2000))
            .collect();
        let c: Vec<bool> = (0..1000)
            .map(|k| in_test(&k.to_string(), 37, 2000))
            .collect();
        assert_eq!(a, b);
        assert_ne!(a, c);
    }
}
```

```rust
//! Split 1,100,000 ride ids by hash, write the first 10,000 for the Python cross-check, and time it.

use std::fs::File;
use std::io::{BufWriter, Write};
use std::time::Instant;

use ch3_6::in_test;

const SEED: u32 = 36;
const TEST_PER_10000: u32 = 2000;

fn main() -> std::io::Result<()> {
    let mut out = BufWriter::new(File::create("../../python/data/split_rust.csv")?);
    writeln!(out, "key,test")?;
    for k in 0..10_000 {
        writeln!(
            out,
            "{k},{}",
            u8::from(in_test(&k.to_string(), SEED, TEST_PER_10000))
        )?;
    }
    out.flush()?;
    let start = Instant::now();
    let mut first_million = 0;
    let mut all = 0;
    for k in 0..1_100_000u32 {
        if in_test(&k.to_string(), SEED, TEST_PER_10000) {
            all += 1;
            if k < 1_000_000 {
                first_million += 1;
            }
        }
    }
    let ms = start.elapsed().as_secs_f64() * 1e3;
    println!("test keys among the first 1,000,000: {first_million}");
    println!("test keys among all 1,100,000: {all}");
    println!("1,100,000 keys split in {ms:.1} ms");
    Ok(())
}
```

Output (`cargo run --release` in `rust/ch3_6`, the fourth of four runs), then `cargo test --release`:

```text
test keys among the first 1,000,000: 200686
test keys among all 1,100,000: 220658
1,100,000 keys split in 29.0 ms

running 2 tests
..
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

**Reading it.**

- **A redone random split moves almost a quarter of the rows.** Adding 10% more rows and splitting again with the same seed puts 22.9% of the old rows on the other side, among them 114,619 old test rows that are now trained on. Models compared before and after the change are compared on different test sets.
- **A hash split moves none.** The test share is 20.07% of the first million keys and 20.06% of all 1,100,000, and no old row changes side. New rows join each side in proportion as they arrive. The counts printed by Rust, 200,686 and 220,658, are the same shares.
- **Hash the key the question needs.** Hashing ride IDs leaves 99.6% of riders with rides on both sides, the group leak of the time-and-groups layer; hashing rider IDs keeps every rider whole, with 19.8% of riders in test. For time, a hash split is not enough on its own: a forecast still needs its test period after its training period.
- **The same split everywhere.** The Rust crate and the Python rule agree on all 10,000 keys compared (exercise L4.6). Rust splits 1,100,000 keys in 28.9 to 36.0 ms over four runs, against 0.15 to 0.18 s for the Python loop. The seed is part of the definition of the split, since changing it reshuffles everything, as the second test checks; it is chosen once and recorded with the data.

## Summary

- Split before anything else: a training set to fit, a validation set to choose, a test set opened once to report. Training error measures memory: a depth-20 tree scored 0.000 on its training fares and 0.833 euros on new ones, while the depth chosen on validation, 6, scored 0.713.
- One split of a small dataset is a lottery: 200 random 80/20 splits of 333 penguins reported accuracies from 0.821 to 1.000. The mean of 5-fold cross-validation stayed between 0.895 and 0.925. Use 5 or 10 folds, stratified for classes and shuffled unless the order matters.
- Split the way the model will be used. Random folds put a forecast's error at 4.8%, time-ordered folds at 6.3% and 7.8%, and the real forecast missed by 9.9%. A forest scored R² 0.593 with random folds and 0.021 on new riders, where a straight line on distance kept 0.213.
- Leaks make a model look better than it is: copies across the split (cross-validated error 0.587 with them, 0.724 without), and features recorded after the outcome (AUC 0.867 on test data, 0.685 in use, with predicted rates half the real one). Remove duplicates before splitting, and ask of every column when it becomes known.
- Tuning is fitting. The best of 200 settings scored 0.560 on a coin flip; nested cross-validation gave 0.433. Keep a final test set, report how many settings and models were tried, and use nested cross-validation when data is scarce.
- A split decided by a hash of a stable key does not move as the data grows (no rows against 22.9% for a redone random split), can keep groups together, and gives the same answer in any language.

## Cheat sheet

| Task | Code |
| --- | --- |
| Three-way split | one `rng.permutation(n)`, cut into training, validation and test indices |
| Shuffled k-fold | `cross_val_score(model, X, y, cv=KFold(5, shuffle=True, random_state=0))` |
| Stratified folds | `StratifiedKFold(5, shuffle=True, random_state=0)` |
| Repeated k-fold | `RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=0)` |
| Leave-one-out | `cross_val_score(model, X, y, cv=LeaveOneOut())` |
| Folds by group | `cross_val_score(model, X, y, cv=GroupKFold(5), groups=g)` |
| Time-ordered folds | `TimeSeriesSplit(n_splits=5, test_size=12)` |
| Hyperparameter search | `GridSearchCV(pipe, grid, cv=inner).fit(X, y)`, then `best_params_`, `best_score_` |
| Nested cross-validation | `cross_val_score(GridSearchCV(pipe, grid, cv=inner), X, y, cv=outer)` |
| Remove copies before splitting | `df.unique("ride_id", keep="first", maintain_order=True)` |
| Hash split (Python) | `murmurhash3_32(key, seed=s, positive=True) % 10_000 < 2000` |
| Hash split (Rust) | `in_test(key, seed, 2000)` |

## Exercises

**L2.1.** Repeat the training, validation and test experiment with 20 different random splits. Which depths are chosen, and how much does the test error of the chosen tree vary?

**L2.2.** Compare 5-fold and 10-fold cross-validation for the penguins' sex, each repeated with 200 shuffles. Which is steadier, and at what cost?

**L3.3.** Add 0, 100, 250, 500, 1,000 and 2,000 copies of rides to the 4,000 rides and cross-validate the memorizing tree. How does the error change?

**L3.4.** Suppose you did not know how the ticket data was made. Which simple measurements would have flagged the ticket column? Compute them.

**L4.5.** On the coin flip, run the search with 1, 5, 25 and 200 settings. How does the best score change?

**L4.6.** Check the Rust split against the Python rule on the first 10,000 keys, and time the Python rule on 1,100,000 keys.

**Answer sketches.** The numbers come from `ch3_6_exercise_check.py`, whose output is saved as `ch3_6_exercise_check.out`.

- **L2.1.** Depth 4 twice, 5 nine times and 6 nine times; the test error of the chosen tree ranges from 0.659 to 0.968. The choice of depth is fairly stable, the resulting quality much less so: which 300 rides the tree learns from matters as much as its depth. With so little training data, more data would help more than finer tuning.
- **L2.2.** 5-fold: mean 0.912, standard deviation 0.0061 over the 200 shuffles. 10-fold: mean 0.913, standard deviation 0.0048. Ten folds are a little steadier, at twice the number of fits; both are far steadier than a single split, whose standard deviation was 0.032.
- **L3.3.** 0.720 with no copies, then 0.712, 0.696, 0.662, 0.600 and 0.505 as the copies grow to 2.4%, 5.9%, 11.1%, 20.0% and 33.3% of the rows. Even 5.9% of copies makes the model look 3% better than it is, and the effect keeps growing with the share.
- **L3.4.** Each feature's AUC on its own, and the target rate with and without the feature. The delay alone gives an AUC of 0.689, the ticket alone 0.787; 87.1% of rides with a ticket were rated low, against 11.6% of the others. A column that on its own beats every feature known in advance, and nearly restates the target, should get a timeline check before it is trusted. The ticket is far from perfect, so the warning sign is not "too good to be true" but "better than anything that could be known at prediction time".
- **L4.5.** One setting: 0.420. Five: 0.560. Twenty-five: 0.560. Two hundred: 0.560. The best score can only rise as settings are added; here one lucky setting, a single neighbour, took it to 0.560 early. The honest estimate stays near chance: 0.433 from the nested run.
- **L4.6.** 0 mismatches. The Python rule split 1,100,000 keys in 0.15 to 0.18 s over four runs, with 220,658 keys in test, the count the Rust program printed; Rust took 28.9 to 36.0 ms.

## Interview questions

**L2. Why do we need both a validation set and a test set?** The validation set is used to make choices (models, features, hyperparameters), and every choice made with it fits it a little, so its score becomes optimistic. The test set takes part in no choice and is used once, so its score is an honest estimate of performance on new data. If the test set is used to choose, it turns into a second validation set and an honest estimate no longer exists.

**L2. What is k-fold cross-validation, and when would you use it?** The data is divided into k folds; the model is fitted k times, each time on k − 1 folds, and scored on the remaining one, and the scores are averaged. Every row is tested once, so the estimate depends much less on the luck of one split, at the cost of k fits. It suits small and medium datasets; with very large data a single large validation set is usually precise enough. Stratify for classification, shuffle unless order matters, and choose time-ordered or grouped folds when rows are not independent.

**L2. A model has 99% training accuracy and 70% test accuracy. What is happening, and what do you do?** It is overfitting: it has learned details of the training rows, noise included, that do not carry over. Reduce its flexibility (a shallower tree, stronger regularization, fewer features), get more training data, and choose the level of complexity with cross-validation rather than training error. Also check for a split problem: if test rows differ systematically from training rows (a later period, other customers), the gap may be a shift in the data rather than overfitting.

**L3. How would you validate a demand forecasting model?** With time-ordered folds: train on everything up to a date, forecast the following period at the real horizon, then move the date forward and repeat (a rolling forecasting origin). Never random folds, which let the model interpolate between known periods: in this chapter they put the error at 4.8% against a real 9.9%. Use only features known at forecast time, look at the error per period as well as on average, and keep the most recent period as a final test.

**L3. What is data leakage? Give examples.** Information in the training data that will not be available when the model is used, which makes evaluation look better than reality. Feature leaks: a value recorded after the outcome (a complaint ticket opened after a bad rating), a field updated later (a final status), an encoding or a selection computed with the target on all rows. Row leaks: duplicates across the split, rows of the same customer on both sides, random splits of time series. The remedies are a timeline for every column, deduplication before splitting, pipelines that fit every step inside the folds, and splits that match how the model will be used.

**L3. When would you use GroupKFold?** When several rows belong to one entity (a customer, a patient, a device, a document's author) and the model will be used on entities it has not seen. Random folds let the model recognize the entity and score well for the wrong reason: in this chapter a forest went from R² 0.593 with random folds to 0.021 on new riders. If the model will only ever score known entities, random folds answer the right question.

**L4. Why is the best cross-validation score after a hyperparameter search optimistic, and what do you do about it?** The search picks the maximum of many noisy scores, so it favours settings whose folds happened to suit them; the expected maximum exceeds the true score of the chosen setting, more so with more settings and less data. On a coin flip, the best of 200 settings scored 0.560. Use nested cross-validation (the search inside each outer training fold) or a final untouched test set, and report how many settings were tried.

**L4. How do you keep a test set stable as the dataset grows?** Assign each row by a hash of a stable key, for example test if murmur3(key, seed) mod 10,000 is below 2,000. The assignment never depends on the other rows, so old rows never move and new rows join both sides in proportion, while a redone random split moved 22.9% of rows in this chapter. Hash the group key (customer, rider) when rows of a group must stay together, fix and record the seed, and still split by time for forecasting.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | scikit-learn User Guide, "Cross-validation: evaluating estimator performance" | Every splitter used here, with diagrams of how each cuts the data |
| L2 | Trevor Hastie, Robert Tibshirani and Jerome Friedman, *The Elements of Statistical Learning*, 2nd edition (Springer, 2009), chapter 7, "Model Assessment and Selection" | Training error, test error and cross-validation, with the theory behind them |
| L3 | Rob Hyndman and George Athanasopoulos, *Forecasting: Principles and Practice*, 3rd edition, section 5.10, "Time series cross-validation", free online at otexts.com/fpp3 | Evaluation on a rolling forecasting origin, with examples |
| L3 | Shachar Kaufman, Saharon Rosset and Claudia Perlich, "Leakage in data mining: formulation, detection, and avoidance", KDD 2011, 556–563 | Real leaks from competitions and industry, and learn-predict separation |
| L3 | Ron Kohavi, "A study of cross-validation and bootstrap for accuracy estimation and model selection", IJCAI 1995 | The large experiment behind the advice to use stratified ten-fold cross-validation |
| L4 | Gavin Cawley and Nicola Talbot, "On over-fitting in model selection and subsequent selection bias in performance evaluation", *Journal of Machine Learning Research* 11, 2079–2107 (2010) | Why the search for hyperparameters needs a validation of its own, measured |

---

[Contents](../README.md) · [Part III](README.md) · [← 3.5 Feature engineering](05-feature-engineering.md) · [3.7 Labeling and annotation →](07-labeling-and-annotation.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
