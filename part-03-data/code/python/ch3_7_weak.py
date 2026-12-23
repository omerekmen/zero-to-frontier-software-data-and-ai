"""Chapter 3.7, layer 4: weak supervision: rules instead of hand labels, combined by a label model."""

import numpy as np
from sklearn.feature_extraction.text import (  # type: ignore[import-untyped]
    TfidfVectorizer,
)
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

from ch3_7_comments import BAD, GOOD, make_comments

ABSTAIN, FINE, COMPLAINT = -1, 0, 1
texts, ratings = make_comments()
truth = (ratings <= 2).astype(int)
n_train = 20_000


def plain(words: list[str], vocab: list[str]) -> bool:
    """True if a word from vocab appears without "not" just before it."""
    return any(
        w in vocab and (i == 0 or words[i - 1] != "not") for i, w in enumerate(words)
    )


def negated(words: list[str], vocab: list[str]) -> bool:
    """True if a word from vocab appears right after "not"."""
    return any(
        w in vocab and i > 0 and words[i - 1] == "not" for i, w in enumerate(words)
    )


# Labeling functions: quick rules a person could write in an afternoon, each allowed to abstain
RULES = {
    "plain praise": lambda w: FINE if plain(w, GOOD) else ABSTAIN,
    "plain complaint": lambda w: COMPLAINT if plain(w, BAD) else ABSTAIN,
    "not + praise": lambda w: COMPLAINT if negated(w, GOOD) else ABSTAIN,
    "not + complaint": lambda w: FINE if negated(w, BAD) else ABSTAIN,
    "says great": lambda w: FINE if "great" in w else ABSTAIN,
    "says late": lambda w: COMPLAINT if "late" in w else ABSTAIN,
    "says not": lambda w: COMPLAINT if "not" in w else ABSTAIN,
}
words = [t.split() for t in texts]
L = np.array([[rule(w) for rule in RULES.values()] for w in words])  # comments x rules
print(f"1. {len(RULES)} rules over {len(texts):,} comments:")
for j, name in enumerate(RULES):
    on = L[:, j] != ABSTAIN
    print(
        f"   {name:<20} covers {on.mean():6.1%}, right on {np.mean(L[on, j] == truth[on]):.1%} of those"
    )


# 2. Combining the rules: a majority vote, and a label model that weighs each rule
def majority(lab: np.ndarray) -> np.ndarray:
    votes = (lab == COMPLAINT).sum(axis=1) - (lab == FINE).sum(axis=1)
    return np.select([votes > 0, votes < 0], [COMPLAINT, FINE], ABSTAIN)


def label_model(lab: np.ndarray, dev: np.ndarray, y_dev: np.ndarray) -> np.ndarray:
    """P(complaint) per comment. How often each rule says abstain, fine or complaint for each
    true class is counted on a small hand-labelled dev set; the rules are then combined as
    independent evidence (naive Bayes)."""
    outputs = np.stack([lab == v for v in (ABSTAIN, FINE, COMPLAINT)], axis=2).astype(
        float
    )
    prior = np.array([1 - y_dev.mean(), y_dev.mean()])
    # pi[r, k, v]: share of dev comments of class k for which rule r gave output v (+1 smoothing)
    pi = np.stack([outputs[dev][y_dev == k].sum(axis=0) + 1 for k in (0, 1)], axis=1)
    pi /= pi.sum(axis=2, keepdims=True)
    log_t = np.log(prior) + np.einsum("irv,rkv->ik", outputs, np.log(pi))
    return 1 / (1 + np.exp(log_t[:, 0] - log_t[:, 1]))


dev = np.arange(200)  # 200 comments labelled by hand, to measure the rules
mv = majority(L[:n_train])
p_lm = label_model(L[:n_train], dev, truth[dev])
covered = mv != ABSTAIN
print(
    f"2. majority vote labels {covered.mean():.1%} of the {n_train:,} training comments,"
    f" right on {np.mean(mv[covered] == truth[:n_train][covered]):.1%} of them"
)
print(
    f"   label model (rules measured on {len(dev)} hand labels) labels all of them,"
    f" right on {np.mean((p_lm >= 0.5) == truth[:n_train]):.1%}"
)


def unsupervised(lab: np.ndarray, iterations: int = 50) -> np.ndarray:
    """P(complaint) from the rules alone: EM with one accuracy per rule, no hand labels."""
    fires = lab != ABSTAIN
    vote = np.where(lab == COMPLAINT, 1.0, -1.0)
    start = majority(lab)
    p = np.where(start == ABSTAIN, 0.5, start.astype(float))
    for _ in range(iterations):
        prior = np.clip(p.mean(), 1e-6, 1 - 1e-6)
        agrees = np.where(lab == COMPLAINT, p[:, None], 1 - p[:, None])
        acc = np.clip((agrees * fires).sum(axis=0) / fires.sum(axis=0), 0.01, 0.99)
        logit = np.log(prior / (1 - prior)) + (
            fires * vote * np.log(acc / (1 - acc))
        ).sum(axis=1)
        p = 1 / (1 + np.exp(-logit))
    return p


p_em = unsupervised(L[:n_train])
print(
    f"   label model from the rules alone (EM, no hand labels): right on"
    f" {np.mean((p_em >= 0.5) == truth[:n_train]):.1%}, calls {np.mean(p_em >= 0.5):.1%} complaints"
)

# 3. Train the same classifier on weak labels and on hand labels; score on the true test labels
vec = TfidfVectorizer(ngram_range=(1, 2)).fit(texts[:n_train])
X_train, X_test = vec.transform(texts[:n_train]), vec.transform(texts[n_train:])
y_test = truth[n_train:]


def auc(X: object, y: np.ndarray, weight: np.ndarray | None = None) -> float:
    model = LogisticRegression(max_iter=2000).fit(X, y, sample_weight=weight)
    return float(roc_auc_score(y_test, model.predict_proba(X_test)[:, 1]))


print("3. test AUC of a classifier trained on:")
confidence = np.abs(p_lm - 0.5) * 2  # 0 when the label model is unsure, 1 when certain
rows = [
    (
        f"majority-vote labels ({covered.sum():,} comments)",
        auc(X_train[covered], mv[covered]),
    ),
    (
        "label-model labels, weighted by confidence",
        auc(X_train, (p_lm >= 0.5).astype(int), confidence),
    ),
]
rows += [
    (f"{n:,} hand labels", auc(X_train[:n], truth[:n]))
    for n in [100, 200, 1000, 3000, 20_000]
]
for label, value in rows:
    print(f"   {label:<44} {value:.3f}")
