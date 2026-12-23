"""Chapter 3.7, layer 1: what wrong labels do to a model, and to the score that judges it."""

import numpy as np
from sklearn.feature_extraction.text import (  # type: ignore[import-untyped]
    TfidfVectorizer,
)
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

from ch3_7_comments import make_comments

texts, ratings = make_comments()
low = ratings <= 2  # the label: a complaint, from a ride rated 1 or 2
n_train = 20_000
vec = TfidfVectorizer(ngram_range=(1, 2)).fit(texts[:n_train])
X_train, X_test = vec.transform(texts[:n_train]), vec.transform(texts[n_train:])
y_train, y_test = low[:n_train], low[n_train:]
rng = np.random.default_rng(37)
print(
    f"1. {len(texts):,} comments; {n_train:,} to train, {len(y_test):,} to test; {low.mean():.1%} complaints"
)


def flip(y: np.ndarray, rate_pos: float, rate_neg: float) -> np.ndarray:
    """Wrong labels: each complaint loses its label with rate_pos, each other comment gains one with rate_neg."""
    u = rng.random(len(y))
    return np.where(y, u >= rate_pos, u < rate_neg)


def report(name: str, y_fit: np.ndarray, y_judge: np.ndarray | None = None) -> None:
    """Fit on y_fit; score against the true test labels, and against y_judge if given."""
    model = LogisticRegression(max_iter=2000).fit(X_train, y_fit)
    prob = model.predict_proba(X_test)[:, 1]
    pred = prob >= 0.5
    noisy = (
        ""
        if y_judge is None
        else f", vs noisy test labels {np.mean(pred == y_judge):.3f}"
    )
    print(
        f"   {name:<26} accuracy {np.mean(pred == y_test):.3f}{noisy};"
        f" AUC {roc_auc_score(y_test, prob):.3f}; complaints found {pred[y_test].mean():.1%}"
    )


# 2. Random mistakes, in training labels and in the test labels used to score
print("2. random mistakes both ways, at one rate in training and test labels")
print("   (accuracy, AUC and complaints found are measured against the true labels):")
for rate in [0.0, 0.1, 0.2, 0.3, 0.4]:
    report(
        f"{rate:.0%} of labels flipped",
        flip(y_train, rate, rate),
        flip(y_test, rate, rate),
    )

# 3. One-sided mistakes: annotators who miss complaints
print("3. one-sided mistakes in the training labels: complaints labelled as fine")
for rate in [0.15, 0.3, 0.45]:
    report(f"{rate:.0%} of complaints missed", flip(y_train, rate, 0.0))
