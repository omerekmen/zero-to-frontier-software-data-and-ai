"""Chapter 3.5, layers 2 and 3: text as features: word counts, TF-IDF, and word pairs that catch "not"."""

import numpy as np
import polars as pl
from sklearn.feature_extraction.text import (  # type: ignore[import-untyped]
    CountVectorizer,
    TfidfVectorizer,
)
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.model_selection import cross_val_score  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]

# Comments generated from each ride's rating, so the words that matter are known in advance
rng = np.random.default_rng(11)
ratings = (
    pl.read_parquet("data/rides.parquet", columns=["rating"], n_rows=40_000)
    .drop_nulls()["rating"]
    .to_numpy()
)
GOOD = ["great", "friendly", "clean", "smooth", "quick", "polite"]
BAD = ["late", "rude", "dirty", "detour", "slow", "loud"]
FILLER = ["the", "driver", "car", "ride", "was", "trip", "very", "and", "a", "to"]
FILLER += ["airport", "centre", "music"]


def comment(rating: int) -> str:
    """Filler words, then one or two words of praise or complaint; "not" turns one into the other."""
    words = list(rng.choice(FILLER, size=rng.integers(3, 7)))
    p_good = (rating - 1) / 4  # 0 for one star, 1 for five
    for _ in range(rng.integers(1, 3)):
        happy = rng.random() < p_good
        # In 4 cases out of 10 the rider negates: "not late" if happy, "not clean" if not
        if rng.random() < 0.4:
            words += ["not", rng.choice(BAD if happy else GOOD)]
        else:
            words.append(rng.choice(GOOD if happy else BAD))
    return " ".join(words)


texts = [comment(int(r)) for r in ratings]
low = ratings <= 2
print(
    f"1. {len(texts):,} comments, {low.mean():.1%} from rides rated 1 or 2; examples:"
)
for i in range(3):
    print(f"   {int(ratings[i])} stars: {texts[i]!r}")

# 2. Three ways to turn the comments into columns, each with the same classifier
print(
    "2. predicting a rating of 1 or 2 from the comment, 5-fold cross-validated ROC AUC:"
)
vectorizers = {
    "word counts": CountVectorizer(),
    "TF-IDF": TfidfVectorizer(),
    "TF-IDF, words and word pairs": TfidfVectorizer(ngram_range=(1, 2)),
}
for name, vec in vectorizers.items():
    pipe = make_pipeline(vec, LogisticRegression(max_iter=2000))
    auc = cross_val_score(pipe, texts, low, cv=5, scoring="roc_auc")
    n_cols = vec.fit(texts).transform(texts[:1]).shape[1]
    print(f"   {name:<30} {n_cols:>4} columns  AUC {auc.mean():.4f}")

# 3. What the models learned about "clean"
for name in ["word counts", "TF-IDF, words and word pairs"]:
    pipe = make_pipeline(vectorizers[name], LogisticRegression(max_iter=2000)).fit(
        texts, low
    )
    vocab = pipe[0].vocabulary_
    coef = pipe[1].coef_[0]
    shown = {
        w: coef[vocab[w]]
        for w in ["clean", "not clean", "late", "not late", "not", "the"]
        if w in vocab
    }
    print(
        f"3. {name}: weights towards a low rating: "
        + ", ".join(f"{w!r} {c:+.2f}" for w, c in shown.items())
    )
