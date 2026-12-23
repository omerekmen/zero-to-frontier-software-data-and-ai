"""Chapter 3.7, layer 4: active learning: let the model choose which comments to label next."""

import numpy as np
from sklearn.feature_extraction.text import (  # type: ignore[import-untyped]
    TfidfVectorizer,
)
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

from ch3_7_comments import make_comments

texts, ratings = make_comments()
truth = ratings <= 2
n_pool = 20_000
vec = TfidfVectorizer(ngram_range=(1, 2)).fit(texts[:n_pool])  # needs no labels
X_pool, X_test = vec.transform(texts[:n_pool]), vec.transform(texts[n_pool:])
y_pool, y_test = truth[:n_pool], truth[n_pool:]
START, BATCH, BUDGET, SEEDS = 20, 20, 2000, 5
CHECKPOINTS = [20, *range(100, 2001, 100)]


def run(strategy: str, seed: int) -> dict[int, float]:
    """Label START random comments, then BATCH more per round until BUDGET; test AUC per size."""
    rng = np.random.default_rng(seed)
    labelled = list(rng.choice(n_pool, START, replace=False))
    scores = {}
    while True:
        model = LogisticRegression(max_iter=2000).fit(
            X_pool[labelled], y_pool[labelled]
        )
        scores[len(labelled)] = roc_auc_score(y_test, model.predict_proba(X_test)[:, 1])
        if len(labelled) >= BUDGET:
            return scores
        rest = np.setdiff1d(np.arange(n_pool), labelled)
        if strategy == "uncertainty":  # the comments the model is least sure about
            p = model.predict_proba(X_pool[rest])[:, 1]
            pick = rest[np.argsort(np.abs(p - 0.5))[:BATCH]]
        else:
            pick = rng.choice(rest, BATCH, replace=False)
        labelled += list(pick)


results = {
    s: [run(s, seed) for seed in range(SEEDS)] for s in ["random", "uncertainty"]
}
print(
    f"1. test AUC by number of labels, mean of {SEEDS} runs (pool {n_pool:,} comments):"
)
for s, runs in results.items():
    mean = [np.mean([r[c] for r in runs]) for c in CHECKPOINTS]
    pairs = [f"{c}:{m:.3f}" for c, m in zip(CHECKPOINTS, mean, strict=True)]
    print(f"   {s:<11} " + " ".join(pairs[:11]))
    print(f"   {'':<11} " + " ".join(pairs[11:]))
print("2. labels needed to reach a mean test AUC of:")
for target in [0.80, 0.83, 0.85]:
    needed = []
    for runs in results.values():
        sizes = sorted(runs[0])
        curve = [np.mean([r[c] for r in runs]) for c in sizes]
        needed.append(
            next((c for c, v in zip(sizes, curve, strict=True) if v >= target), None)
        )
    print(f"   {target:.2f}: random {needed[0]}, uncertainty {needed[1]}")
