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
