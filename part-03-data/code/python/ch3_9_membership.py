"""Chapter 3.9, layer 6: a model can reveal who was in its training data (membership inference)."""

import numpy as np
from sklearn.ensemble import RandomForestClassifier  # type: ignore[import-untyped]
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

rng = np.random.default_rng(14)
n = 8_000
X = rng.normal(size=(n, 8))
logit = X[:, 0] - 0.8 * X[:, 1] + 0.6 * X[:, 2] * X[:, 3] + 0.5 * np.sin(2 * X[:, 4])
y = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
member = np.arange(n) < n // 2  # the first half trains the model; the rest never seen

models = {
    "forest, leaves of 1 rider or more": RandomForestClassifier(300, random_state=0),
    "forest, leaves of 50 or more": RandomForestClassifier(
        300, min_samples_leaf=50, random_state=0
    ),
    "logistic regression": LogisticRegression(),
}
print("model                             train acc   test acc   attack AUC   surest 5%")
for name, model in models.items():
    model.fit(X[member], y[member])
    p_true = model.predict_proba(X)[np.arange(n), y]  # confidence in the true label
    train_acc = model.score(X[member], y[member])
    test_acc = model.score(X[~member], y[~member])
    # The attacker guesses "was in the training data" when the confidence is high
    attack = roc_auc_score(member, p_true)
    surest = member[np.argsort(-p_true)[: n // 20]].mean()  # share who really were in
    print(f"{name:<33} {train_acc:9.3f} {test_acc:10.3f} {attack:12.3f} {surest:11.1%}")
