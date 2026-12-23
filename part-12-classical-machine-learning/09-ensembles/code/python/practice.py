"""Tree ensembles in practice, on 327,346 flights: how the split decides the score, seven
models on the same folds, how many trees, which knobs matter, a category with 4,037
values, weights for the rare class, and what the model uses."""

import csv
import json
import time
from collections.abc import Callable
from copy import copy
from dataclasses import dataclass
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder
from sklearn.tree import DecisionTreeClassifier

from flights import (
    CATEGORICAL,
    FEATURES,
    NUMERIC,
    Array,
    Masks,
    by_day,
    by_random_rows,
    by_time,
    daily_loss,
    load,
    mean_and_error,
)

type Fit = Callable[[Masks], tuple[Array, float]]  # test predictions, number of trees

flights = load()
y = flights["late"].to_numpy()
x = flights[FEATURES]
codes = x.assign(**{c: x[c].cat.codes for c in CATEGORICAL}).to_numpy(np.float32)
per_day = np.bincount(flights["day"], minlength=367)
folds = by_day(flights)


def xgboost(x: pd.DataFrame, **changes: Any) -> Fit:
    """XGBoost's defaults, but learning rate 0.1 and early stopping on validation days."""

    def fit(masks: Masks) -> tuple[Array, float]:
        train, valid, test = masks
        settings = {"n_estimators": 5000, "learning_rate": 0.1, "n_jobs": 2} | changes
        model = xgb.XGBClassifier(early_stopping_rounds=50, **settings)
        model.fit(x[train], y[train], eval_set=[(x[valid], y[valid])], verbose=False)
        return model.predict_proba(x[test])[:, 1], model.best_iteration + 1

    return fit


def lightgbm(x: pd.DataFrame) -> Fit:
    def fit(masks: Masks) -> tuple[Array, float]:
        train, valid, test = masks
        model = lgb.LGBMClassifier(n_estimators=5000, n_jobs=2, verbose=-1)
        stop = lgb.early_stopping(50, verbose=False)
        held_out = {"eval_X": x[valid], "eval_y": y[valid]}
        model.fit(x[train], y[train], callbacks=[stop], **held_out)
        return np.asarray(model.predict_proba(x[test]))[:, 1], model.best_iteration_

    return fit


def histogram_boosting(masks: Masks) -> tuple[Array, float]:
    train, valid, test = masks
    model = HistGradientBoostingClassifier(
        max_iter=5000, early_stopping=True, n_iter_no_change=50, random_state=0
    )
    model.fit(x[train], y[train], X_val=x[valid], y_val=y[valid])
    return model.predict_proba(x[test])[:, 1], model.n_iter_


def grow_forest(train: Array) -> RandomForestClassifier:
    model = RandomForestClassifier(
        200,
        min_samples_leaf=20,
        categorical_features=[name in CATEGORICAL for name in FEATURES],
        oob_score=True,
        n_jobs=2,
        random_state=0,
    )
    return model.fit(codes[train], y[train])


def forest(masks: Masks) -> tuple[Array, float]:
    return grow_forest(masks[0]).predict_proba(codes[masks[2]])[:, 1], 200


def one_tree(masks: Masks) -> tuple[Array, float]:
    model = DecisionTreeClassifier(
        min_samples_leaf=1000,
        categorical_features=[name in CATEGORICAL for name in FEATURES],
        random_state=0,
    ).fit(codes[masks[0]], y[masks[0]])
    return model.predict_proba(codes[masks[2]])[:, 1], 1


def logistic(masks: Masks) -> tuple[Array, float]:
    numbers = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler())
    groups = OneHotEncoder(handle_unknown="ignore", min_frequency=20)
    columns = make_column_transformer((numbers, NUMERIC), (groups, CATEGORICAL))
    model = make_pipeline(columns, LogisticRegression(max_iter=1000))
    model.fit(x[masks[0]], y[masks[0]])
    return model.predict_proba(x[masks[2]])[:, 1], 0


def constant(masks: Masks) -> tuple[Array, float]:
    return np.full(masks[2].sum(), y[masks[0]].mean()), 0


@dataclass
class Result:
    """Log loss summed by day, AUC, and trees and seconds per fold."""

    daily: Array
    auc: float
    trees: float
    seconds: float

    def against(self, reference: "Result") -> str:
        """The difference in mean log loss, with its standard error over days."""
        gap = np.subtract(self.daily, reference.daily)
        return "{:+.4f} ({:.4f})".format(*mean_and_error(gap, per_day))


def cross_validate(fit: Fit) -> Result:
    """Predict every flight by the fold that tests it."""
    p, trees, start = np.empty(len(y)), [], time.perf_counter()
    for masks in folds:
        p[masks[2]], n = fit(masks)
        trees.append(n)
    seconds = (time.perf_counter() - start) / len(folds)
    auc = float(roc_auc_score(y, p))
    return Result(daily_loss(flights, p), auc, float(np.mean(trees)), seconds)


def the_split_decides(bagged: RandomForestClassifier) -> None:
    print(
        "\n1. The split decides the score (XGBoost, early stopping on the validation part)"
    )
    print("   validation and test on   trees   test log loss   constant   test AUC")
    for name, masks in (
        ("random rows", by_random_rows(flights)),
        ("other days", folds[0]),
        ("later months", by_time(flights)),
    ):
        p, n = xgboost(x)(masks)
        truth = y[masks[2]]
        print(
            f"   {name:22s}   {n:5.0f}   {log_loss(truth, p):13.4f}"
            f"   {log_loss(truth, constant(masks)[0]):8.4f}   {roc_auc_score(truth, p):8.4f}"
        )
    train, _, test = folds[0]
    oob = roc_auc_score(y[train], bagged.oob_decision_function_[:, 1])
    unseen = roc_auc_score(y[test], bagged.predict_proba(codes[test])[:, 1])
    print(f"   random forest: out-of-bag AUC {oob:.4f}, AUC on other days {unseen:.4f}")


def seven_models() -> dict[str, Result]:
    print("\n2. Seven models, five folds of days; a positive difference is worse")
    print(
        "   model                    log loss   against XGBoost      AUC   trees   s/fold"
    )
    base = cross_validate(xgboost(x))
    results = {
        "XGBoost": base,
        "LightGBM": cross_validate(lightgbm(x)),
        "scikit-learn histogram": cross_validate(histogram_boosting),
        "CatBoost (own script)": catboost["18 features"],
        "random forest, leaves 20": cross_validate(forest),
        "one tree, leaves 1,000": cross_validate(one_tree),
        "logistic regression": cross_validate(logistic),
    }
    for name, r in results.items():
        print(
            f"   {name:24s}   {np.sum(r.daily) / len(y):6.4f}   {r.against(base):>16s}"
            f"   {r.auc:6.4f}   {r.trees:5.0f}   {r.seconds:6.1f}"
        )
    flat = cross_validate(constant)
    print(f"   {'the training share':24s}   {flat.daily.sum() / len(y):6.4f}", end="")
    print(f"   {flat.against(base):>16s}")
    return results


def number_of_trees(bagged: RandomForestClassifier) -> None:
    print("\n3. How many trees? Test log loss on fold 1 after m trees")
    marks = (1, 3, 10, 30, 100, 300, 1000)
    train, _, test = folds[0]
    curves: dict[str, dict[int, float]] = {}
    for rate in (0.3, 0.1, 0.03):
        model = xgb.XGBClassifier(n_estimators=1000, learning_rate=rate, n_jobs=2)
        model.fit(x[train], y[train], eval_set=[(x[test], y[test])], verbose=False)
        losses = model.evals_result()["validation_0"]["logloss"]
        curves[f"boosting, rate {rate}"] = dict(enumerate(losses, 1))
    trees = {*np.geomspace(1, 200, 25).round().astype(int).tolist(), *marks[:5]}
    curves["random forest"] = {}
    for m in sorted(trees):
        part = copy(bagged)
        part.estimators_ = bagged.estimators_[:m]
        share = part.predict_proba(codes[test])[:, 1]
        curves["random forest"][m] = float(log_loss(y[test], share))
    print(" " * 24 + "".join(f"{m:>9,}" for m in marks) + "   lowest")
    for name, curve in curves.items():
        cells = "".join(f"{curve[m]:9.4f}" if m in curve else " " * 9 for m in marks)
        lowest = min(curve, key=curve.__getitem__)
        print(f"   {name:21s}{cells}   {curve[lowest]:.4f} at {lowest}")
    steps = np.geomspace(1, 1000, 60).round().astype(int).tolist()
    with open("trees_curve.csv", "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["trees", "model", "log_loss"])
        for name, curve in curves.items():
            kept = sorted(curve if name == "random forest" else {*steps})
            writer.writerows([(m, name, f"{curve[m]:.5f}") for m in kept])


def one_knob_at_a_time(base: Result) -> None:
    print("\n4. One knob at a time, five folds, against the XGBoost of part 2")
    knobs: tuple[dict[str, float], ...] = (
        {"learning_rate": 0.3},
        {"learning_rate": 0.03},
        {"max_depth": 3},
        {"max_depth": 10},
        {"min_child_weight": 100},
        {"reg_lambda": 100},
        {"subsample": 0.5},
        {"colsample_bynode": 0.3},
    )
    for knob in knobs:
        r = cross_validate(xgboost(x, **knob))
        name = ", ".join(f"{k}={v}" for k, v in knob.items())
        print(f"   {name:22s}   {r.against(base):>16s}   {r.trees:4.0f} trees")


def late_share(cross_fitted: bool) -> Fit:
    """XGBoost with the aircraft replaced by its share of late flights on the training
    days: from all of them, or, cross-fitted, from the four fifths that do not hold the
    flight being encoded."""

    def fit(masks: Masks) -> tuple[Array, float]:
        train, tail = masks[0], flights[["tailnum"]]
        encoder = TargetEncoder(
            smooth=1e-9, cv=KFold(5, shuffle=True, random_state=0), target_type="binary"
        )
        inside = np.asarray(encoder.fit_transform(tail[train], y[train]))[:, 0]
        share = np.asarray(encoder.transform(tail))[:, 0]
        if cross_fitted:
            share[train] = inside
        return xgboost(x.assign(tailnum=share))(masks)

    return fit


def the_aircraft(results: dict[str, Result]) -> None:
    print("\n5. Adding the aircraft, a category with 4,037 values, in seven ways;")
    print("   each against the same library without it")
    tail = flights["tailnum"].astype("category")
    wide = x.assign(tailnum=tail)
    ways: dict[str, Fit] = {
        "XGBoost, one-hot splits (default)": xgboost(wide),
        "XGBoost, partition splits": xgboost(wide, max_cat_to_onehot=2),
        "XGBoost, integer codes": xgboost(x.assign(tailnum=tail.cat.codes)),
        "XGBoost, share of late flights": late_share(cross_fitted=False),
        "XGBoost, that share, cross-fitted": late_share(cross_fitted=True),
        "LightGBM, its own grouping": lightgbm(wide),
    }
    for name, way in ways.items():
        r = cross_validate(way)
        without = results[name.split(",")[0]]
        print(f"   {name:33s}   {r.against(without):>16s}   {r.trees:4.0f} trees")
    r = catboost["and tailnum"]
    print(f"   {'CatBoost, ordered statistics':33s}", end="")
    print(f"   {r.against(catboost['18 features']):>16s}   {r.trees:4.0f} trees")


def rare_class_weights() -> None:
    print("\n6. Weighting the late flights (fold 1)")
    truth = y[folds[0][2]]
    for weight in (1.0, float((y == 0).sum() / (y == 1).sum())):
        p, n = xgboost(x, scale_pos_weight=weight)(folds[0])
        print(
            f"   scale_pos_weight {weight:.2f}: {n:3.0f} trees,"
            f" AUC {roc_auc_score(truth, p):.4f}, log loss {log_loss(truth, p):.4f},"
            f" mean prediction {p.mean():.3f} (late: {truth.mean():.3f})"
        )


def what_the_model_uses() -> None:
    print(
        "\n7. What the model uses (fold 1): share of gain, share of |SHAP|, and the rise"
    )
    print("   of the test log loss when the feature is shuffled")
    train, valid, test = folds[0]
    model = xgb.XGBClassifier(
        n_estimators=5000, learning_rate=0.1, early_stopping_rounds=50, n_jobs=2
    )
    model.fit(x[train], y[train], eval_set=[(x[valid], y[valid])], verbose=False)
    booster, sample, truth = model.get_booster(), x[test], y[test]
    shap = booster.predict(
        xgb.DMatrix(sample),
        pred_contribs=True,
        iteration_range=(0, model.best_iteration + 1),
    )
    margin = model.predict(sample, output_margin=True)
    print(
        f"   SHAP values sum to the margin within {abs(shap.sum(1) - margin).max():.1e}"
    )
    size = np.abs(shap[:, :-1]).mean(axis=0)
    gain = pd.Series(booster.get_score(importance_type="total_gain"))
    loss = log_loss(truth, model.predict_proba(sample)[:, 1])
    shuffle = np.random.default_rng(0).permutation(len(sample))
    print("   feature       gain   |SHAP|   shuffled")
    for j in np.argsort(-size)[:8]:
        name = FEATURES[j]
        mixed = sample.assign(**{name: sample[name].array[shuffle]})
        rise = log_loss(truth, model.predict_proba(mixed)[:, 1]) - loss
        print(
            f"   {name:10s}  {gain[name] / gain.sum():6.3f}   {size[j] / size.sum():6.3f}"
            f"   {rise:+8.4f}"
        )


if __name__ == "__main__":
    print(
        f"{len(y):,} flights, {y.mean():.1%} late; {len(NUMERIC)} numeric features, ",
        end="",
    )
    print(", ".join(f"{c} ({x[c].nunique()})" for c in CATEGORICAL))
    with open("catboost_flights.json") as file:
        catboost = {name: Result(**r) for name, r in json.load(file).items()}
    fold_1_forest = grow_forest(folds[0][0])
    the_split_decides(fold_1_forest)
    models = seven_models()
    number_of_trees(fold_1_forest)
    one_knob_at_a_time(models["XGBoost"])
    the_aircraft(models)
    rare_class_weights()
    what_the_model_uses()
