"""Linear SVMs on text (Joachims, 1998): the movie-review polarity data of Pang and Lee
(2004), as distributed with NLTK, against naive Bayes and logistic regression."""

import hashlib
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, cross_validate
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn.svm import SVC, LinearSVC

URL = "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/movie_reviews.zip"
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
n_words = len(TfidfVectorizer().fit(texts).vocabulary_)
n_bigrams = len(TfidfVectorizer(ngram_range=(1, 2), min_df=2).fit(texts).vocabulary_)
print(
    f"{len(texts)} reviews, {n_words:,} distinct words; {n_bigrams:,} words and word pairs seen twice or more"
)

folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
print("\n1. Accuracy, 5-fold cross-validation (vectorizer fitted inside each fold)")
print("   model                                         accuracy   folds")
models = {
    "linear SVM, tf-idf words": make_pipeline(
        TfidfVectorizer(), LinearSVC(C=1.0, random_state=0)
    ),
    "linear SVM, tf-idf words and word pairs": make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2), LinearSVC(C=1.0, random_state=0)
    ),
    "linear SVM, word present (0/1)": make_pipeline(
        CountVectorizer(binary=True), LinearSVC(C=0.01, random_state=0)
    ),
    "RBF SVM, tf-idf words": make_pipeline(TfidfVectorizer(), SVC(C=10.0)),
    "logistic regression, tf-idf words": make_pipeline(
        TfidfVectorizer(), LogisticRegression(alpha=0.01, max_iter=5000)
    ),
    "multinomial naive Bayes, word counts": make_pipeline(
        CountVectorizer(), MultinomialNB()
    ),
}
for name, model in models.items():
    s = cross_val_score(model, texts, y, cv=folds)
    print(f"   {name:44}  {s.mean():.4f}   {np.round(s, 3).tolist()}")

print("\n2. The regularization constant C (linear SVM, tf-idf words)")
print("          C   train acc   CV acc   reviews with margin <= 1 (of 1,600 per fold)")
for C in (0.01, 0.1, 0.3, 1.0, 3.0, 10.0, 100.0):
    pipe = make_pipeline(
        TfidfVectorizer(), LinearSVC(C=C, max_iter=10_000, random_state=0)
    )
    r = cross_validate(
        pipe, texts, y, cv=folds, return_train_score=True, return_estimator=True
    )
    n_sv = []
    for est, (tr, _) in zip(r["estimator"], folds.split(texts, y), strict=True):
        vec, svm = est[0], est[-1]
        margins = (2 * y[tr] - 1) * svm.decision_function(
            vec.transform([texts[i] for i in tr])
        )
        n_sv.append((margins < 1 + 1e-9).sum())
    print(
        f"   {C:8g}   {r['train_score'].mean():9.4f}   {r['test_score'].mean():.4f}"
        f"   {np.mean(n_sv):8.0f}"
    )

print(
    "\n3. The words with the largest weights (linear SVM, tf-idf, C = 1, all 2,000 reviews)"
)
pipe = make_pipeline(TfidfVectorizer(), LinearSVC(C=1.0, random_state=0)).fit(texts, y)
vocab = np.array(pipe[0].get_feature_names_out())
w = pipe[-1].coef_[0]
order = np.argsort(w)
print("   positive: " + ", ".join(f"{vocab[i]} {w[i]:.2f}" for i in order[::-1][:12]))
print("   negative: " + ", ".join(f"{vocab[i]} {w[i]:.2f}" for i in order[:12]))
X_all = pipe[0].transform(texts)
margins = (2 * y - 1) * pipe[-1].decision_function(X_all)
in_sv = np.asarray(X_all[margins < 1].sum(axis=0)).ravel() > 0
print(
    f"   {(~in_sv).sum()} words occur only in reviews with margin of at least 1; their largest |weight| is"
    f" {np.abs(w[~in_sv]).max():.1e}, against a median |weight| of {np.median(np.abs(w[in_sv])):.1e} for the rest"
)
print(
    "   (w = sum alpha_i y_i x_i, and alpha_i = 0 for every review with margin above 1)"
)
