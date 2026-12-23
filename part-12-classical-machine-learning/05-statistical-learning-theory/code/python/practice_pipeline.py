"""Diagnosing underfitting and overfitting on the digits data (1,797 images, 10 classes).

1. Learning curves: training and cross-validated accuracy against the number of training
   images, for a too-simple model, a balanced one and a too-flexible one.
2. A validation curve: accuracy against the penalty strength alpha of logistic regression.
3. A random-label test: how much of a shuffled labeling each model can memorize.
Writes learning_curves.csv for the chart.
"""

import numpy as np
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    StratifiedKFold,
    cross_validate,
    learning_curve,
    validation_curve,
)
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

x, y = load_digits(return_X_y=True)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)


def logistic(alpha: float) -> Pipeline:
    return make_pipeline(
        StandardScaler(), LogisticRegression(alpha=alpha, max_iter=5000)
    )


models = {
    "too simple (logistic, alpha 1000)": logistic(1000.0),
    "balanced (logistic, alpha 1)": logistic(1.0),
    "too flexible (full tree)": make_pipeline(DecisionTreeClassifier(random_state=0)),
}
slugs = dict(zip(models, ("simple", "balanced", "flexible"), strict=True))

print(f"1. Learning curves, {len(y)} images, 5-fold cross-validation")
rows = []
for name, model in models.items():
    sizes, train, test = learning_curve(
        model, x, y, train_sizes=np.linspace(0.1, 1.0, 8), cv=cv, scoring="accuracy"
    )
    print(f"  {name}")
    print("     n   train      cv     gap")
    for n, tr, te in zip(sizes, train.mean(axis=1), test.mean(axis=1), strict=True):
        rows.append((slugs[name], int(n), float(tr), float(te)))
        print(f"  {n:4d}  {tr:6.4f}  {te:6.4f}  {tr - te:6.4f}")

print("\n2. Validation curve for logistic regression: accuracy against alpha")
alphas = np.logspace(-3, 4, 8)
train, test = validation_curve(
    logistic(1.0),
    x,
    y,
    param_name="logisticregression__alpha",
    param_range=alphas,
    cv=cv,
)
print("     alpha   train      cv")
for a, tr, te in zip(alphas, train.mean(axis=1), test.mean(axis=1), strict=True):
    print(f"  {a:8.3g}  {tr:6.4f}  {te:6.4f}")

print("\n3. Random labels: training accuracy on a shuffled labeling (chance is 0.10)")
shuffled = np.random.default_rng(3).permutation(y)
for name, model in (
    ("full tree", make_pipeline(DecisionTreeClassifier(random_state=0))),
    ("logistic, alpha 0.001", logistic(0.001)),
    ("logistic, alpha 1", logistic(1.0)),
):
    res = cross_validate(model, x, shuffled, cv=cv, return_train_score=True)
    print(
        f"  {name:22s} train {res['train_score'].mean():.4f}"
        f"  cross-validated {res['test_score'].mean():.4f}"
    )

with open("learning_curves.csv", "w") as out:
    out.write("model,n_train,train_accuracy,cv_accuracy\n")
    out.writelines(f"{m},{n},{tr:.4f},{te:.4f}\n" for m, n, tr, te in rows)
