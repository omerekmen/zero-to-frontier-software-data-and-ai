"""Chapter 3.7, layer 3: finding the wrong labels with the model's own out-of-fold predictions."""

import numpy as np
from sklearn.feature_extraction.text import (  # type: ignore[import-untyped]
    TfidfVectorizer,
)
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.model_selection import cross_val_predict  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]

from ch3_7_comments import make_comments

texts, ratings = make_comments()
truth = ratings <= 2
n_train = 20_000
rng = np.random.default_rng(5)
wrong = rng.random(n_train) < 0.10  # 10% of the training labels are flipped
given = np.where(wrong, ~truth[:n_train], truth[:n_train])
print(
    f"1. {n_train:,} training labels, {wrong.sum():,} of them wrong ({wrong.mean():.1%})"
)

# 2. Out-of-fold probabilities: each comment is scored by a model that never saw its label
pipe = make_pipeline(
    TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=2000)
)
oof = cross_val_predict(pipe, texts[:n_train], given, cv=5, method="predict_proba")
prob = oof[:, 1]  # out-of-fold probability of a complaint
# The model's belief in the label each comment was given
p_given = np.where(given, prob, 1 - prob)
order = np.argsort(p_given)  # least believed first
print("2. labels the model believes least, checked against the truth:")
for k in [250, 500, 1000, 2000]:
    found = wrong[order[:k]].sum()
    print(
        f"   lowest {k:>5,}: {found:>5,} wrong ({found / k:.1%} precision, {found / wrong.sum():.1%} of all wrong labels)"
    )

# 3. Confident learning's threshold: a label is suspect when the other class is more
#    likely than the average confidence of comments labelled with that other class
t_pos, t_neg = prob[given].mean(), (1 - prob[~given]).mean()
suspect = np.where(given, (1 - prob) >= t_neg, prob >= t_pos)
print(
    f"3. thresholds {t_pos:.3f} (complaint) and {t_neg:.3f} (fine): {suspect.sum():,} flagged,"
    f" {wrong[suspect].mean():.1%} of them wrong, {suspect[wrong].mean():.1%} of wrong labels caught"
)

false_alarm = suspect & ~wrong
border = np.isin(ratings[:n_train], [2, 3])
print(
    f"   flagged labels that are right: {false_alarm.sum():,}; {border[false_alarm].mean():.1%}"
    f" of them from 2- or 3-star rides, against {border.mean():.1%} of all comments"
)

# 4. Does cleaning help? Train on all labels, on the unflagged ones, and on the truth
X_test, y_test = texts[n_train:], truth[n_train:]
for name, rows, y in [
    ("noisy labels", np.ones(n_train, bool), given),
    ("flagged rows removed", ~suspect, given),
    ("true labels", np.ones(n_train, bool), truth[:n_train]),
]:
    model = pipe.fit(
        [t for t, keep in zip(texts[:n_train], rows, strict=True) if keep], y[rows]
    )
    acc = np.mean(model.predict(X_test) == y_test)
    print(f"4. trained on {name:<22} {rows.sum():>6,} rows, test accuracy {acc:.3f}")
