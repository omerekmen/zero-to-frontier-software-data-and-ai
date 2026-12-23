"""Naive Bayes on text, where it is most at home: the movie-review polarity data of Pang
and Lee (2004), 1,000 positive and 1,000 negative reviews, as distributed with NLTK."""

import hashlib
import urllib.request
import warnings
import zipfile
from pathlib import Path

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.naive_bayes import BernoulliNB, ComplementNB, MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline

warnings.filterwarnings("ignore", category=ConvergenceWarning)
URL = (
    "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/"
    "movie_reviews.zip"
)
SHA256 = "a41211ae685019137410268134db6a1a14428c89b671eb83056151a878539008"
archive = Path("data/movie_reviews.zip")
if not archive.exists():
    archive.parent.mkdir(exist_ok=True)
    urllib.request.urlretrieve(URL, archive)
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
assert digest == SHA256, f"unexpected file: sha256 {digest}"

texts, labels = [], []
with zipfile.ZipFile(archive) as z:
    for name in sorted(z.namelist()):
        for label, folder in ((1, "/pos/"), (0, "/neg/")):
            if folder in name and name.endswith(".txt"):
                texts.append(z.read(name).decode("utf-8"))
                labels.append(label)
y = np.array(labels)
lengths = np.array([len(t.split()) for t in texts])
print(
    f"{len(texts)} reviews ({y.sum()} positive), median length {int(np.median(lengths))} "
    f"tokens, longest {lengths.max()}"
)
counts = CountVectorizer().fit(texts)
print(f"vocabulary over all reviews: {len(counts.vocabulary_):,} words")

folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
print("\n1. Accuracy, 5-fold cross-validation (vectorizer fitted inside each fold)")
print("   model                                     accuracy   folds")
models = {
    "multinomial NB, word counts": make_pipeline(CountVectorizer(), MultinomialNB()),
    "multinomial NB, word present (0/1)": make_pipeline(
        CountVectorizer(binary=True), MultinomialNB()
    ),
    "Bernoulli NB, word present": make_pipeline(
        CountVectorizer(binary=True), BernoulliNB()
    ),
    "complement NB, word counts": make_pipeline(CountVectorizer(), ComplementNB()),
    "logistic regression, tf-idf": make_pipeline(
        TfidfVectorizer(), LogisticRegression(alpha=0.1, max_iter=5000)
    ),
    "25-NN, tf-idf, cosine": make_pipeline(
        TfidfVectorizer(), KNeighborsClassifier(25, metric="cosine", algorithm="brute")
    ),
}
for name, model in models.items():
    s = cross_val_score(model, texts, y, cv=folds)
    print(f"   {name:40}  {s.mean():8.4f}   {s.min():.3f}-{s.max():.3f}")

print("\n2. Smoothing: multinomial NB on word counts, 5-fold accuracy against alpha")
for alpha in (0.001, 0.01, 0.1, 0.5, 1.0, 2.0, 5.0):
    s = cross_val_score(
        make_pipeline(CountVectorizer(), MultinomialNB(alpha=alpha)), texts, y, cv=folds
    )
    print(f"   alpha {alpha:6}: {s.mean():.4f}")

print("\n3. The words that move the decision most (all 2,000 reviews, alpha = 1)")
vec = CountVectorizer(min_df=20)
x = vec.fit_transform(texts)
nb = MultinomialNB().fit(x, y)
ratio = nb.feature_log_prob_[1] - nb.feature_log_prob_[0]  # log P(w|pos) - log P(w|neg)
words = np.array(vec.get_feature_names_out())
order = np.argsort(ratio)
print(f"   ({len(words):,} words that appear in at least 20 reviews)")
print(
    "   negative: "
    + ", ".join(
        f"{w} {r:.2f}" for w, r in zip(words[order[:8]], ratio[order[:8]], strict=True)
    )
)
print(
    "   positive: "
    + ", ".join(
        f"{w} {r:.2f}"
        for w, r in zip(words[order[-8:][::-1]], ratio[order[-8:][::-1]], strict=True)
    )
)

print("\n4. Why it is computed in logs: the first review")
x_all = CountVectorizer().fit(texts)
x1 = x_all.transform(texts[:1])
nb_all = MultinomialNB().fit(x_all.transform(texts), y)
jll = nb_all.predict_joint_log_proba(x1)[0]
log_proba = nb_all.predict_log_proba(x1)[0]
print(
    f"   {x1.sum()} tokens; joint log-likelihoods {jll[0]:.1f} (negative), "
    f"{jll[1]:.1f} (positive)"
)
print(
    f"   exp() of either is {np.exp(jll).max()}; log-probabilities {log_proba.round(4)}"
)

print("\n5. Why k-NN fails here: hubs in 39,659 dimensions")
for k in (1, 5, 25, 101):
    knn = make_pipeline(
        TfidfVectorizer(), KNeighborsClassifier(k, metric="cosine", algorithm="brute")
    )
    s = cross_val_score(knn, texts, y, cv=folds)
    print(f"   {k:3}-NN, tf-idf, cosine: 5-fold accuracy {s.mean():.4f}")
tfidf = TfidfVectorizer().fit_transform(texts)
sim = (tfidf @ tfidf.T).toarray()
np.fill_diagonal(sim, -np.inf)  # a review is not its own neighbour
K = 25
nbrs = np.argpartition(-sim, K - 1, axis=1)[:, :K]
# N_k: how many other reviews list each review among their K nearest
occurrence = np.bincount(nbrs.ravel(), minlength=len(texts))
top = np.argsort(occurrence)[::-1][: len(texts) // 20]
print(
    f"   N_{K}: mean {occurrence.mean():.0f}, median {int(np.median(occurrence))}, "
    f"max {occurrence.max()}"
)
print(
    f"   reviews never chosen: {(occurrence == 0).sum()}; the 5% most chosen fill "
    f"{occurrence[top].sum() / occurrence.sum():.1%} of all neighbour slots"
)
print(
    f"   those hubs: {y[top].mean():.1%} positive, median length "
    f"{int(np.median(lengths[top]))} tokens against {int(np.median(lengths))} overall"
)
print(f"   share of neighbour slots held by positive reviews: {y[nbrs].mean():.1%}")
