"""Chapter 3.5: checks for the exercise answer sketches."""

import time

import numpy as np
import polars as pl
from sklearn.feature_extraction import FeatureHasher  # type: ignore[import-untyped]
from sklearn.feature_extraction.text import (  # type: ignore[import-untyped]
    TfidfVectorizer,
)
from sklearn.feature_selection import (  # type: ignore[import-untyped]
    SelectKBest,
    f_classif,
)
from sklearn.linear_model import (  # type: ignore[import-untyped]
    LinearRegression,
    LogisticRegression,
)
from sklearn.model_selection import (  # type: ignore[import-untyped]
    KFold,
    cross_val_score,
)
from sklearn.neighbors import KNeighborsClassifier  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import (  # type: ignore[import-untyped]
    StandardScaler,
    TargetEncoder,
)

# L2.1: does scaling on all rows before cross-validation inflate the penguin score?
COLS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
penguins = pl.read_csv("data/penguins.csv").drop_nulls(COLS)
X, y = penguins.select(COLS).to_numpy(), penguins["species"].to_numpy()
cv = KFold(5, shuffle=True, random_state=0)
outside = cross_val_score(
    KNeighborsClassifier(5), StandardScaler().fit_transform(X), y, cv=cv
)
inside = cross_val_score(
    make_pipeline(StandardScaler(), KNeighborsClassifier(5)), X, y, cv=cv
)
print(
    f"L2.1 scaler fitted on all rows {outside.mean():.4f}, inside each fold {inside.mean():.4f}"
)

# L2.2: all five city columns and an intercept
rides = pl.read_parquet(
    "data/rides.parquet", columns=["city", "distance_km", "fare_eur"], n_rows=50_000
)
dummies = rides["city"].to_dummies().to_numpy().astype(float)
km, fare = rides["distance_km"].to_numpy(), rides["fare_eur"].to_numpy()
full = np.column_stack([km, dummies])
drop = np.column_stack([km, dummies[:, 1:]])
m_full, m_drop = LinearRegression().fit(full, fare), LinearRegression().fit(drop, fare)
gap = np.abs(m_full.predict(full) - m_drop.predict(drop)).max()
print(
    f"L2.2 rank of intercept + distance + 5 city columns: {np.linalg.matrix_rank(np.column_stack([np.ones(len(km)), full]))} of 7 columns"
)
print(f"     largest difference in predictions {gap:.1e}")
print(
    f"     intercept + city coefficients, all five: {m_full.intercept_:.3f} + "
    + ", ".join(f"{c:+.3f}" for c in m_full.coef_[1:])
)
print(
    f"     intercept + city coefficients, one dropped: {m_drop.intercept_:.3f} + 0, "
    + ", ".join(f"{c:+.3f}" for c in m_drop.coef_[1:])
)

# L2.3: one wave instead of two for the flights months
flights = pl.read_csv("data/flights.csv")
t = np.arange(flights.height, dtype=float)
angle = 2 * np.pi * (t % 12) / 12
yf = flights["passengers"].to_numpy().astype(float)
train = t < 120
for k in (1, 2, 3):
    cols = [t] + [f(j * angle) for j in range(1, k + 1) for f in (np.sin, np.cos)]
    Xf = np.column_stack(cols)
    pred = np.exp(
        LinearRegression().fit(Xf[train], np.log(yf[train])).predict(Xf[~train])
    )
    err = pred - yf[~train]
    print(
        f"L2.3 {k} wave(s), {2 * k} columns: MAPE {np.mean(np.abs(err) / yf[~train]):.1%}, spread {err.std():.1f}"
    )

# L3.4: the strongest word-pair features
rng = np.random.default_rng(11)
ratings = (
    pl.read_parquet("data/rides.parquet", columns=["rating"], n_rows=40_000)
    .drop_nulls()["rating"]
    .to_numpy()
)
GOOD = ["great", "friendly", "clean", "smooth", "quick", "polite"]
BAD = ["late", "rude", "dirty", "detour", "slow", "loud"]
FILLER = [
    "the",
    "driver",
    "car",
    "ride",
    "was",
    "trip",
    "very",
    "and",
    "a",
    "to",
    "airport",
    "centre",
    "music",
]


def comment(rating: int) -> str:
    words = list(rng.choice(FILLER, size=rng.integers(3, 7)))
    p_good = (rating - 1) / 4
    for _ in range(rng.integers(1, 3)):
        happy = rng.random() < p_good
        if rng.random() < 0.4:
            words += ["not", rng.choice(BAD if happy else GOOD)]
        else:
            words.append(rng.choice(GOOD if happy else BAD))
    return " ".join(words)


texts = [comment(int(r)) for r in ratings]
pipe = make_pipeline(
    TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=2000)
).fit(texts, ratings <= 2)
vocab = np.array(pipe[0].get_feature_names_out())
coef = pipe[1].coef_[0]
top = vocab[np.argsort(-coef)[:12]]
planted = {f"not {w}" for w in GOOD} | set(BAD)
print(f"L3.4 12 strongest signs of a low rating: {', '.join(top)}")
print(
    f"     planted (a complaint or 'not' + praise): {sum(w in planted for w in top)} of 12"
)

# L3.5: the selection leak against the number of noise columns
for p in (50, 500, 5000, 50_000):
    noise = rng.normal(size=(200, p))
    coin = rng.integers(0, 2, size=200)
    chosen = SelectKBest(f_classif, k=20).fit(noise, coin).get_support()
    acc = cross_val_score(
        LogisticRegression(max_iter=2000), noise[:, chosen], coin, cv=5
    ).mean()
    print(f"L3.5 {p:>6,} noise columns, 20 chosen on all rows: accuracy {acc:.3f}")

# L4.6: Rust hashing against scikit-learn, and the expected number of used columns
rust = pl.read_csv("data/hash_rust.csv")
mismatches = 0
for n_features, col in [(256, "col_256"), (4096, "col_4096")]:
    hashed = (
        FeatureHasher(n_features=n_features, input_type="string")
        .transform([[z] for z in rust["zone"]])
        .tocsr()
    )
    mismatches += int((hashed.indices != rust[col].to_numpy()).sum())
    mismatches += int((np.sign(hashed.data) != rust["sign"].to_numpy()).sum())
used = rust["col_4096"].n_unique()
expected = 4096 * (1 - (1 - 1 / 4096) ** 2000)
print(
    f"L4.6 Rust vs FeatureHasher, 2,000 names x 2 table sizes: {mismatches} mismatches"
)
print(f"     columns used out of 4,096: {used}, expected {expected:.0f}")
names = [[f"zone={i}"] for i in range(1_000_000)]
hasher = FeatureHasher(n_features=2**20, input_type="string")
times = []
for _ in range(4):
    start = time.perf_counter()
    hasher.transform(names)
    times.append(time.perf_counter() - start)
print(
    f"     FeatureHasher on 1,000,000 names: {min(times) * 1e3:.0f}-{max(times) * 1e3:.0f} ms over 4 runs"
)

# L4.7: TargetEncoder used as fit(...).transform(...) on its own training rows
rng = np.random.default_rng(3)
weights = 1 / np.arange(1, 2001) ** 1.1
zone = rng.choice(2000, size=40_000, p=weights / weights.sum())
kmz = rng.lognormal(1.0, 0.6, 40_000)
tip = 0.5 + 0.1 * kmz + rng.normal(0, 1.0, 40_000)  # the zone means nothing
zn = np.array([f"Z{z:04d}" for z in zone])[:, None]
tr, te = slice(0, 30_000), slice(30_000, None)
for label, how in [
    ("fit_transform (cross-fitted)", "cross"),
    ("fit then transform", "plain"),
]:
    enc = TargetEncoder(
        target_type="continuous", cv=KFold(5, shuffle=True, random_state=0)
    )
    e_tr = (
        enc.fit_transform(zn[tr], tip[tr])
        if how == "cross"
        else enc.fit(zn[tr], tip[tr]).transform(zn[tr])
    )
    model = LinearRegression().fit(np.column_stack([kmz[tr], e_tr]), tip[tr])
    test_pred = model.predict(np.column_stack([kmz[te], enc.transform(zn[te])]))
    print(
        f"L4.7 {label:<29} weight on encoding {model.coef_[1]:+.2f}, test RMSE {np.sqrt(np.mean((test_pred - tip[te]) ** 2)):.3f}"
    )
