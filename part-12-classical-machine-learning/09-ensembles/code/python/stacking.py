"""Averaging and stacking different models of the flights. Every prediction comes from a model
that never saw the flight's day; the combiner learns from the predictions of the other folds."""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from flights import Array, daily_loss, mean_and_error
from practice import (
    Fit,
    flights,
    folds,
    forest,
    histogram_boosting,
    lightgbm,
    logistic,
    per_day,
    x,
    xgboost,
    y,
)

members: dict[str, Fit] = {
    "XGBoost": xgboost(x),
    "LightGBM": lightgbm(x),
    "scikit-learn histogram": histogram_boosting,
    "random forest": forest,
    "logistic regression": logistic,
}
predictions = {name: np.empty(len(y)) for name in members}
for masks in folds:
    for name, fit in members.items():
        predictions[name][masks[2]] = fit(masks)[0]
log_odds = np.column_stack([np.log(p / (1 - p)) for p in predictions.values()])


def average(*names: str) -> Array:
    """The mean of the members' probabilities."""
    return np.mean([predictions[name] for name in names], axis=0)


def stack() -> tuple[Array, Array]:
    """A logistic regression on the members' log-odds, fitted without the test fold; its
    predictions and its mean weights."""
    combined, weights = np.empty(len(y)), []
    for _, _, test in folds:
        model = LogisticRegression().fit(log_odds[~test], y[~test])
        combined[test] = model.predict_proba(log_odds[test])[:, 1]
        weights.append(model.coef_[0])
    return combined, np.mean(weights, axis=0)


reference = daily_loss(flights, predictions["XGBoost"])


def report(name: str, p: Array) -> None:
    loss = daily_loss(flights, p)
    gap, error = mean_and_error(loss - reference, per_day)
    print(
        f"   {name:34s}   {loss.sum() / len(y):.4f}   {gap:+.4f} ({error:.4f})"
        f"   {roc_auc_score(y, p):.4f}"
    )


print(
    "1. Members and combinations, five folds of days; a negative difference is better"
)
print("   model                                log loss   against XGBoost      AUC")
for name, p in predictions.items():
    report(name, p)
report("mean of XGBoost and LightGBM", average("XGBoost", "LightGBM"))
report("mean of XGBoost and random forest", average("XGBoost", "random forest"))
report("mean of all five", average(*members))
stacked, weights = stack()
report("stacked", stacked)

print("\n2. How alike are the members? Correlation of their log-odds with XGBoost's,")
print("   and the weight that the combiner gives each of them")
for j, name in enumerate(members):
    alike = np.corrcoef(log_odds[:, 0], log_odds[:, j])[0, 1]
    print(f"   {name:22s}   {alike:.3f}   {weights[j]:+.2f}")
