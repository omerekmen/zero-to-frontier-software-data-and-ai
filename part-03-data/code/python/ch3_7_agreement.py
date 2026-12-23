"""Chapter 3.7, layer 2: five annotators, how much they agree, and how to combine their labels."""

import numpy as np
from sklearn.metrics import cohen_kappa_score  # type: ignore[import-untyped]
from statsmodels.stats.inter_rater import (  # type: ignore[import-untyped]
    aggregate_raters,
    fleiss_kappa,
)

from ch3_7_comments import make_comments

CLASSES = ["negative", "neutral", "positive"]
_, ratings = make_comments()
# The true class of the first 3,000 comments: 1-2 stars, 3 stars, 4-5 stars
truth = np.select([ratings <= 2, ratings == 3], [0, 1], 2)[:3000]
n, K = len(truth), 3
rng = np.random.default_rng(73)


def confusion(correct: float) -> np.ndarray:
    """An annotator right with probability `correct`, whose mistakes go to a neighbouring class."""
    m = np.full((K, K), 0.0)
    for k in range(K):
        m[k, k] = correct
        neighbours = [j for j in (k - 1, k + 1) if 0 <= j < K]
        for j in neighbours:
            m[k, j] = (1 - correct) / len(neighbours)
    return m


# A lazy annotator answers "positive" for 60% of comments that are not positive
lazy = np.array([[0.4, 0.0, 0.6], [0.0, 0.4, 0.6], [0.0, 0.0, 1.0]])
ANNOTATORS = {
    "A expert": confusion(0.90),
    "B good": confusion(0.80),
    "C average": confusion(0.70),
    "D lazy": lazy,
    "E random": np.full((K, K), 1 / K),
}
# Every annotator labels every comment: one column per annotator
labels = np.column_stack(
    [[rng.choice(K, p=m[t]) for t in truth] for m in ANNOTATORS.values()]
)
names = list(ANNOTATORS)
print(
    f"1. {n:,} comments, true classes "
    + ", ".join(f"{c} {np.mean(truth == i):.1%}" for i, c in enumerate(CLASSES))
)

# 2. Each annotator against the truth, and against annotator A
print("2. annotator   accuracy   raw agreement with A   Cohen's kappa with A")
for j, name in enumerate(names):
    acc = np.mean(labels[:, j] == truth)
    raw = np.mean(labels[:, j] == labels[:, 0])
    kappa = cohen_kappa_score(labels[:, j], labels[:, 0])
    print(f"   {name:<11} {acc:8.3f}   {raw:20.3f}   {kappa:20.3f}")

# 3. Agreement of the whole group
table, _ = aggregate_raters(labels)
print(
    f"3. Fleiss' kappa, all five: {fleiss_kappa(table):.3f}; without E: {fleiss_kappa(aggregate_raters(labels[:, :4])[0]):.3f}"
)


# 4. Two ways to combine: majority vote, and Dawid-Skene
def majority(lab: np.ndarray) -> np.ndarray:
    counts = np.stack([(lab == k).sum(axis=1) for k in range(K)], axis=1)
    return counts.argmax(axis=1)  # ties go to the lowest class number


def dawid_skene(lab: np.ndarray, iterations: int = 50) -> tuple[np.ndarray, np.ndarray]:
    """EM estimate of each item's class probabilities and each annotator's confusion matrix."""
    raters = lab.shape[1]
    # onehot[i, r, l] is 1 when rater r gave item i the label l
    onehot = np.stack([lab == k for k in range(K)], axis=2).astype(float)
    T = onehot.sum(axis=1) / raters  # start from the vote shares
    for _ in range(iterations):
        prior = T.mean(axis=0)
        # pi[r, k, l]: probability that rater r says l when the class is k
        pi = np.einsum("ik,irl->rkl", T, onehot) + 0.01
        pi /= pi.sum(axis=2, keepdims=True)
        log_t = np.log(prior) + np.einsum("irl,rkl->ik", onehot, np.log(pi))
        T = np.exp(log_t - log_t.max(axis=1, keepdims=True))
        T /= T.sum(axis=1, keepdims=True)
    return T, pi


vote = majority(labels)
T, pi = dawid_skene(labels)
print(
    f"4. majority vote accuracy {np.mean(vote == truth):.3f}; Dawid-Skene accuracy {np.mean(T.argmax(axis=1) == truth):.3f}"
)
print(
    "   annotator accuracy estimated without the truth (Dawid-Skene) against the real one:"
)
prior = T.mean(axis=0)
for j, name in enumerate(names):
    est = float(np.sum(prior * np.diag(pi[j])))
    print(
        f"   {name:<11} estimated {est:.3f}, real {np.mean(labels[:, j] == truth):.3f}"
    )
# The labels and the result, for the Rust cross-check
np.savetxt("data/labels_5.csv", labels, fmt="%d", delimiter=",")
np.savetxt("data/ds_python.csv", T, fmt="%.17g", delimiter=",")
