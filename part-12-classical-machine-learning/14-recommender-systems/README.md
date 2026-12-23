# 12.14 Recommender systems

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.13 Time series](../13-time-series/README.md) · [12.15 Anomaly detection →](../15-anomaly-detection/README.md) · [Code](code/)

A recommender system picks a few things for one person out of very many. This chapter covers collaborative filtering, matrix factorization and learning to rank: who liked what, what that says about the next choice, and in which order to show it. It also covers what decides whether any of this works: tests that hide the future, clicks that depend on the place on the screen, and systems that learn from their own lists.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain how a program can know which books belong together without reading a page, and why a good score in the usual test may mean little |
| L2 | Formal setup, worked example, Python | Compute offsets, neighbours, one step of a factorization and NDCG by hand, and implement five models that agree with scikit-learn and LensKit |
| L3 | Derivations, in practice, Rust | Derive the models; test in order of time; ask for the next book and not for the missing one; order candidates in a second stage; deal with new readers, new books and a system that learns from its own lists; train it all in seconds in Rust |
| L4 | Theory and proofs, at scale | Say which order is best, why the factorization has one optimum, how many ratings are enough, what clicks can prove, and what a test with 100 random books hides; search a million books in milliseconds |
| L5 | Architecture and trade-offs | Choose sources, a model and a library; decide what to maximise, how often to train and what to record; name the rules that apply in the European Union |
| L6 | Frontier | Discuss models that generate the next item, language models as recommenders, and whether the new methods are better than the old ones |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [12.1 Linear regression](../01-linear-regression/README.md) | Least squares and the normal equations | L2 |
| [12.2 Regularization](../02-regularization/README.md) | Ridge regression, the step inside every model of this chapter | L2 |
| [12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) | AUC, leaks, and tests that hide the future | L2 |
| [12.6 k-NN and naive Bayes](../06-k-nn-and-naive-bayes/README.md) | Neighbours, cosine similarity, weights for rare words | L2 |
| [12.9 Ensembles](../09-ensembles/README.md) | Boosted trees, for the second stage | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) | Expected values and variances | L4 |
| [1.3 Linear algebra in depth](../../part-01-mathematical-foundations/03-linear-algebra-in-depth.md) | Singular values and rank | L4 |

## [L1] The big idea

A large shop has ten thousand books, and a reader has time for ten. A good bookseller remembers that people who loved this book also loved that one. A **recommender system** does the same for millions of readers, and it has never opened a book.

The map below was drawn from nothing but lists of who has rated what. The program knew no title, no author and no genre; the colours were added afterwards. Still, the books have sorted themselves. Of the ten nearest neighbours of a book, 73% belong to the same genre. By chance it would be 16%. Next to *Pride and Prejudice* stand *Jane Eyre*, *Wuthering Heights*, *Sense and Sensibility* and *Little Women*.

![Books sort themselves by who has read them. first_picture.csv from first_picture.py · 64 numbers per book from matrix factorization, laid out in the plane by t-SNE (12.11)](images/1-books-sort-themselves-by-who-has.png)

*first\_picture.csv from first\_picture.py · 64 numbers per book from matrix factorization, laid out in the plane by t-SNE (12.11)*

**Why it works.** Tastes come in patterns. If two books share many readers, they have something in common, even if nobody can say what. The readers sort the books for each other. This is called **collaborative filtering**.

**Two kinds of traces.** Stars are what people say, choices are what they do. There are many more choices than stars, but they are harder to read. A book that was not chosen is not a book that was disliked. Mostly, the reader has never heard of it.

**Three families of methods.**

- **Neighbours.** Recommend the books whose readers overlap most with those of the books you know.
- **Factors.** Give every reader and every book a short list of numbers, so that they match when the reader would like the book. This is called **matrix factorization**.
- **Learning to rank.** Take many signals (the score of another model, an author you know, the next volume of your series, what sells this week) and learn how to order a list.

**What wins?** That depends on the question. In this chapter, six million ratings from the website Goodreads are used. In the usual test, some ratings are hidden at random, and the best model is almost six times as good as the list of bestsellers. In a second test, everything after one day is hidden. Now the same model is worse than a list of the current bestsellers. Then the question is changed: not “which book is missing?” but “which book comes next?”. A model of the same simple kind is now twice as good as the bestsellers.

**What can go wrong.** A test that knows the future. Clicks that say more about the place on the screen than about the book: in a simulation of this chapter, an order learned from clicks does not get better, however many clicks there are. And a system that learns from the lists it has made itself. If it records only what was picked, and not what was shown and refused, it gets stuck at 24% good suggestions. With both, it reaches 59%.

**Where it is used.** Shops, music, films, news, jobs, maps, advertising, and the order of nearly every feed. Whenever there is more to show than room on the screen, something has to decide what comes first.

## [L2] Formal setup

There are m readers and n books. (Read “users” and “items” if you do not sell books.) What is known is a set S of pairs of a reader u and a book i. For **explicit** feedback, every pair comes with stars r\_ui. For **implicit** feedback, only the pair itself is known, and x\_ui is 1 for the pairs in S and 0 for all others. In the data of this chapter, S holds 1.1% of all pairs. That is dense as such data go. A customer who has bought 100 of ten million articles fills one place in 100,000.

**Offsets.** Most of what a star says is about the reader, who may be generous or strict, and about the book. The first model needs one number for each:

```math
\hat r_{ui} = \mu + b_u + b_i
```

**Neighbours.** Let n\_i be the number of readers of book i, and n\_ij the number of readers that i and j have in common. The cosine of two columns of X measures how much they overlap. The score of a book is the sum over those of its closest books N(i) that the reader knows:

```math
s_{ij} = \frac{n_{ij}}{\sqrt{n_i\, n_j}}, \qquad \text{score}(u, i) = \sum_{j \in N(i)} s_{ij}\, x_{uj}
```

**Matrix factorization** gives every reader a vector p\_u and every book a vector q\_i with k numbers, where k is much smaller than m and n. For stars, the inner product explains what the offsets leave over, and the sum runs over the known pairs only:

```math
\min_{P, Q} \sum_{(u,i) \in S} \left( r_{ui} - \mu - b_u - b_i - p_u^\top q_i \right)^2 + \lambda \Big( \sum_u |p_u|^2 + \sum_i |q_i|^2 \Big)
```

For choices, that would be useless: all known entries are 1, and “1 for everything” fits them perfectly. So all pairs take part, and those outside S are pulled towards 0 with a small weight α (Hu, Koren and Volinsky, 2008):

```math
\min_{P, Q} \sum_{(u,i) \in S} \left( 1 - p_u^\top q_i \right)^2 + \alpha \sum_{u, i} \left( p_u^\top q_i \right)^2 + \text{penalty}
```

The weight is small because a 0 is weak evidence. This model is called implicit ALS, after the way it is solved: for fixed books, the best vector of every reader is a small least-squares problem, and the other way round. **Alternating least squares** switches between the two.

**Item regression** writes every column of X as a weighted sum of the other columns. The diagonal of B must be 0, or every book would simply predict itself (Ning and Karypis, 2011; Steck, 2019):

```math
\min_{B} |X - XB|^2 + \lambda |B|^2, \qquad B_{ii} = 0
```

It has n² weights and is solved in one step (derivation 3). In the literature it is known as EASE.

**The next books.** Let X be what was known at some moment, and let Y hold what the same readers liked in the period after it. Then the same regression can be asked what comes next:

```math
\min_{B, c} |Y - c - XB|^2 + \lambda |B|^2
```

The constant c is the list of current bestsellers, and B corrects it for every reader.

**What a list is worth.** Readers see the first places and hardly the rest. **NDCG** at 10 places counts a hit at place j with 1/log₂(j + 1) and divides by the value of the best possible list (Järvelin and Kekäläinen, 2002). It is 1 for a perfect list and 0 for a list without a hit. In this chapter, a hit is a hidden book to which the reader gave 4 or 5 stars.

**Learning to rank** trains a model s(x) on features x of a reader and a book, for its effect on the order. There are three ways to look at it:

|  | One training example | Loss |
| --- | --- | --- |
| Pointwise | One book: liked or not | Logistic loss, as in 12.3 |
| Pairwise | Two books of one reader, i liked and j not | ln(1 + exp(s\_j − s\_i)): i should score higher |
| Listwise | A whole list | The pairwise loss, every pair weighted by what a swap would change in NDCG |

The last line is LambdaRank, and with boosted trees **LambdaMART** (Burges, 2010).

**Three tests.** All of them hide 10% of the ratings, learn from the rest, and look for the hidden books in a list of ten:

| Hidden | What the model may see |
| --- | --- |
| Ratings at random | Later ratings of the same reader, and of everybody else |
| The last ratings of every reader | Later ratings of other readers |
| Everything after one moment | Nothing later |

Only the last one is what happens in use.

**What was shown.** A click needs a look and an interest. If the visitor looks at place j with probability l\_j, and likes book i with probability a\_i, then

```math
P(\text{click}) = l_j \cdot a_i
```

The probability of being seen is called the **propensity**. Dividing by it removes the effect of the place (Joachims, Swaminathan and Schnabel, 2017).

## [L2] Worked example

Six small problems, one for each idea. Everything can be checked by hand, and worked\_example.py prints it.

**1. Stars from offsets.** Three readers have rated some of four books. The mean of the eight ratings is 3.5.

|  | Book 1 | Book 2 | Book 3 | Book 4 | Offset of the reader |
| --- | --- | --- | --- | --- | --- |
| Reader 1 | 5 | 4 | ? | 2 | +0.125 |
| Reader 2 | 4 |  | 3 | 1 | −0.458 |
| Reader 3 |  | 5 | 4 | ? | +0.444 |
| Offset of the book | +0.667 | +0.667 | 0 | −1.333 |  |

The offset of a book says how far its ratings lie above the mean. Book 1 has +1.5 and +0.5. Their sum is divided by 3, not by 2, as if one more reader had given it exactly the mean: a book with two ratings should not be trusted fully. The offset of a reader is found in the same way from what is left over. Reader 1 should give book 3 about 3.5 + 0.125 + 0 = 3.6 stars, and reader 3 should give book 4 about 2.6.

**2. Neighbours.** Six readers and three books. Reader A knows book 1, B and C know 1 and 2, D and E know 2 and 3, F knows book 3. So the books have 3, 4 and 3 readers. Books 1 and 2 have two readers in common, books 2 and 3 as well, books 1 and 3 none. The similarity of books 2 and 3 is 2/√(4 · 3) = 0.577, that of books 1 and 3 is 0.

**3. The same table, and a regression.** Now every book is to be a weighted sum of the others. Write the common readers into a matrix, add a penalty of 1 on the diagonal, and invert it:

```math
\begin{pmatrix} 4 & 2 & 0 \\ 2 & 5 & 2 \\ 0 & 2 & 4 \end{pmatrix}^{-1}
= \frac{1}{48}
\begin{pmatrix} 16 & -8 & 4 \\ -8 & 16 & -8 \\ 4 & -8 & 16 \end{pmatrix}
```

The weight of book i for book j is minus the entry (i, j), divided by the diagonal entry of column j. That gives 0.5 between neighbours and −0.25 between books 1 and 3. A reader who knows only book 2 gets 0.5 for book 3. A reader who knows books 1 and 2 gets 0.5 − 0.25 = 0.25. The neighbours of problem 2 give 0.577 in both cases. The regression has noticed that readers of book 1 do not go on to book 3.

**4. One step of matrix factorization.** Four books have one number each: 1, 0.8, −0.5 and 0.1. A reader knows the first two. Which number p fits best, if p times the number of a book should be 1 for known books and 0 for all, with the weight 0.1 for “0 for all” and a penalty of 0.1 on p²?

```math
p = \frac{1 + 0.8}{(1 + 0.64) + 0.1 \cdot 1.9 + 0.1} = \frac{1.8}{1.93} = 0.933
```

Here 1.9 is the sum of all four squares. The scores are 0.93, 0.75, −0.47 and 0.09, so the fourth book comes next. If the reader also knew the third book, p would fall to 0.596: the numbers no longer agree.

**5. What a list is worth.** A list of five has hits at places 2 and 4, and the reader would have liked three books in all. A hit at place j counts 1/log₂(j + 1):

| Place | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Worth | 1 | 0.631 | 0.5 | 0.431 | 0.387 |
| Hit |  | yes |  | yes |  |

The list has 0.631 + 0.431 = 1.062. The best possible list has three hits at the top, 1 + 0.631 + 0.5 = 2.131. The quotient is 0.498: this is **NDCG**. Swapping places 1 and 2 would add 0.173, swapping places 3 and 4 only 0.033. A model that learns to rank should care about the first swap five times as much.

**6. Clicks and places.** Two books were shown 100 times each. The first one stood at the top and got 30 clicks. The second one stood lower, where only half of the visitors look, and got 20. Per visitor who looked, that is 30% against 40%. The second book is better.

## [L2] Python

Five short scripts hold the models, and the listings show them in full. Loading the data, making the lists, the tests and the comparisons are in the [code bundle](code/).

| Script | What it does |
| --- | --- |
| data.py | Downloads the ratings, checks the files, and cuts them at a moment |
| lists.py | Hides ratings in three ways, makes lists of ten, computes NDCG |
| stars.py | Predicts stars: offsets, then vectors for what they leave over |
| neighbours.py | Finds the books that share most readers |
| choices.py | Matrix factorization for choices |
| ease.py | Item regression |
| ranker.py | The gradient of LambdaRank, for boosted trees |

**The data** is goodbooks-10k by Zygmunt Zając (CC BY-SA 4.0): 5,976,479 ratings of 10,000 popular books by 53,424 readers of goodreads.com. A reader has rated between 19 and 200 books, 111 in the median. 69% of the ratings are 4 or 5 stars, because people read what they expect to like. The top 1% of the books have 17% of all ratings, the lower half has 13%.

The file is sorted by time but has no dates, so this chapter gives moments in percent: “after 90%” means after nine tenths of all ratings. The order can be checked. The ratings of books published in 2012 begin after 25% of the file, those of 2014 after 56%, and those of 2016 after 84%.

### Predicting stars: stars.py

The offsets follow derivation 1, for books and readers in turn. Vectors explain what is left over, by alternating least squares: with fixed books, the best vector of a reader is a ridge regression (12.2) with k columns, and the other way round.

```python
"""How many stars will a reader give a book? A mean, a reader, a book, and their match."""

from dataclasses import dataclass

import numpy as np
from scipy.sparse import csr_array

from data import BOOKS, USERS, Ratings

type Array = np.ndarray


@dataclass
class Stars:
    """The mean, what the reader and the book add to it, and vectors for their match."""

    mean: float
    reader: Array
    book: Array
    reader_vectors: Array
    book_vectors: Array

    def predict(self, user: Array, book: Array) -> Array:
        match = np.einsum(
            "ij,ij->i", self.reader_vectors[user], self.book_vectors[book]
        )
        return self.mean + self.reader[user] + self.book[book] + match


def fit_offsets(known: Ratings, shrink: float = 5.0, rounds: int = 10) -> Stars:
    """Means of what the others leave over, pulled towards 0 as if by `shrink` extra ratings."""
    mean = float(known.stars.mean())
    reader, book = np.zeros(USERS), np.zeros(BOOKS)
    readers = np.bincount(known.user, minlength=USERS)
    books = np.bincount(known.book, minlength=BOOKS)
    for _ in range(rounds):
        rest = known.stars - mean - reader[known.user]
        book = np.bincount(known.book, rest, BOOKS) / (books + shrink)
        rest = known.stars - mean - book[known.book]
        reader = np.bincount(known.user, rest, USERS) / (readers + shrink)
    return Stars(mean, reader, book, np.zeros((USERS, 1)), np.zeros((BOOKS, 1)))


def fit_vectors(
    known: Ratings, k: int = 32, penalty: float = 30.0, sweeps: int = 8
) -> Stars:
    """Offsets, then vectors for what they leave over, by alternating least squares."""
    model = fit_offsets(known)
    rest = (known.stars - model.predict(known.user, known.book)).astype(np.float32)
    table = known.matrix(rest)
    turned = table.T.tocsr()
    start = np.random.default_rng(0).normal(0, 0.1, (BOOKS, k))
    books, identity = start.astype(np.float32), penalty * np.eye(k, dtype=np.float32)

    def best(table: csr_array, fixed: Array) -> Array:
        vectors = np.zeros((table.shape[0], k), np.float32)
        for row, (start, stop) in enumerate(zip(table.indptr, table.indptr[1:])):
            own = fixed[table.indices[start:stop]]
            vectors[row] = np.linalg.solve(
                own.T @ own + identity, own.T @ table.data[start:stop]
            )
        return vectors

    for _ in range(sweeps):
        readers = best(table, books)
        books = best(turned, readers)
    return Stars(model.mean, model.reader, model.book, readers, books)
```

The error is the root of the mean squared difference, in stars (predict\_stars.py). It is measured on hidden ratings of readers and books that the model knows:

|  | Hidden at random | Variance explained | After one moment | Variance explained |
| --- | --- | --- | --- | --- |
| Mean of all ratings | 0.991 |  | 0.948 |  |
| Mean of the book | 0.954 | 7.3% | 0.915 | 6.7% |
| Mean of the reader | 0.894 | 18.7% | 0.915 | 6.7% |
| Offsets of both | 0.853 | 25.9% | 0.855 | 18.6% |
| Offsets and vectors | 0.825 | 30.6% | 0.850 | 19.5% |

Two numbers say most of what can be said: how generous the reader is, and how loved the book is. The vectors add almost five points when ratings are hidden at random, and only one when the future is hidden.

### Neighbours: neighbours.py

The product XᵀX counts the common readers of all pairs of books at once. Each book keeps its 20 closest ones.

```python
"""Books like yours: neighbours by the readers that two books share."""

import numpy as np
from scipy.sparse import csr_array

type Array = np.ndarray


def cosines(seen: csr_array, keep: int = 20) -> csr_array:
    """For every book its closest ones: common readers / √(readers · readers)."""
    common = (seen.T @ seen).toarray()
    size = np.maximum(common.diagonal(), 1)
    np.fill_diagonal(common, 0)
    close = common / np.sqrt(np.outer(size, size))
    least = np.partition(close, -keep, axis=1)[:, -keep, None]
    return csr_array(np.where(close >= least, close, 0))
```

### Vectors for choices: choices.py

best\_vectors is derivation 2. The matrix shared is computed once for all rows, and each row adds only its own books. The penalty of a row grows with the weight of its entries, which works better than one penalty for all (Rendle et al., 2022).

```python
"""Matrix factorization for choices (Hu, Koren and Volinsky, 2008): a short vector for every
reader and every book, whose product is close to 1 for books that were read and close to 0
for all others."""

import numpy as np
from scipy.sparse import csr_array

type Array = np.ndarray


def best_vectors(seen: csr_array, fixed: Array, alpha: float, penalty: float) -> Array:
    """The best vector for every row, given the vectors of the columns."""
    k = fixed.shape[1]
    shared = alpha * fixed.T @ fixed  # the part that all rows have in common
    vectors = np.zeros((seen.shape[0], k), np.float32)
    for row, (start, stop) in enumerate(zip(seen.indptr, seen.indptr[1:])):
        own = fixed[seen.indices[start:stop]]
        weight = len(own) + alpha * len(fixed)
        system = shared + own.T @ own + penalty * weight * np.eye(k, dtype=np.float32)
        vectors[row] = np.linalg.solve(system, own.sum(0))
    return vectors


def factorize(
    seen: csr_array, k: int, alpha: float = 0.3, penalty: float = 0.003, sweeps: int = 8
) -> tuple[Array, Array]:
    """Alternates between the best readers and the best books."""
    start = np.random.default_rng(0).normal(0, 0.1, (seen.shape[1], k))
    books, turned = start.astype(np.float32), seen.T.tocsr()
    for _ in range(sweeps):
        readers = best_vectors(seen, books, alpha, penalty)
        books = best_vectors(turned, readers, alpha, penalty)
    return readers, books


def loss(
    seen: csr_array, readers: Array, books: Array, alpha: float, penalty: float
) -> float:
    """What the two steps minimize. The sum over all pairs needs only two small matrices."""
    rows = np.repeat(np.arange(len(readers)), np.diff(seen.indptr))
    fit = np.einsum("ij,ij->i", readers[rows], books[seen.indices])
    everywhere = alpha * np.sum((readers.T @ readers) * (books.T @ books))
    length = 0.0
    for vectors, table in ((readers, seen), (books, seen.T.tocsr())):
        weight = np.diff(table.indptr) + alpha * table.shape[1]
        length += float(weight @ np.einsum("ij,ij->i", vectors, vectors))
    return float(np.sum((1 - fit) ** 2) + everywhere + penalty * length)
```

### One regression per book: ease.py

Derivation 3 in ten lines. The inverse of a matrix with 10,000 rows takes some seconds, and it holds all 10,000 regressions.

```python
"""Every book is a weighted sum of the other books that a reader knows (Steck, 2019)."""

import numpy as np
from scipy.linalg import inv
from scipy.sparse import csr_array

type Array = np.ndarray


def item_weights(seen: csr_array, penalty: float) -> Array:
    """The B with a zero diagonal that minimizes |X - X B|² + penalty · |B|²."""
    gram = (seen.T @ seen).toarray().astype(np.float32)
    gram[np.diag_indices_from(gram)] += penalty
    inverse = inv(gram, overwrite_a=True, check_finite=False, assume_a="pos")
    weights = -inverse / inverse.diagonal()
    np.fill_diagonal(weights, 0)
    return weights
```

**The usual test.** 10% of all ratings are hidden at random. Each of 53,040 readers gets ten books that he or she has not rated yet, and has liked 7.8 hidden ones on average (three\_tests.py):

| Model | NDCG at 10 | Hits per list | Different books shown |
| --- | --- | --- | --- |
| Highest predicted stars | 0.0226 | 0.15 | 437 |
| Bestsellers of all time | 0.0572 | 0.41 | 53 |
| Matrix factorization, 64 numbers | 0.2042 | 1.41 | 1,920 |
| 20 neighbours | 0.2314 | 1.55 | 6,252 |
| Item regression | **0.3346** | 2.31 | 6,595 |

The model for stars makes the worst list, although it predicts stars well. It answers another question: how much would you like this book if you had chosen it? The books with the highest offsets are collections such as *The Complete Calvin and Hobbes*, or the second volume of a long fantasy series. The few who picked them love them. Most others would never pick them.

The vectors sum up a reader in 64 numbers. That is enough for “fantasy, a little history”, but not for “volume four comes after volume three”. A weight for every pair of books can say that. Whether this test means anything is the subject of practice 1.

### Learning to rank: ranker.py

This is derivation 7 as a gradient for XGBoost. For every list, the code goes through all pairs of a liked and another book. The pull is large if the model is unsure about the pair and if swapping the two would change NDCG a lot.

```python
"""Learning to rank: trees that learn where a swap would change NDCG most (LambdaMART)."""

import numpy as np
import xgboost as xgb

type Array = np.ndarray

SETTINGS = {
    "eta": 0.1,
    "max_depth": 6,
    "min_child_weight": 1.0,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "nthread": 2,
    "seed": 0,
    "disable_default_eval_metric": True,
}


class SwapGradient:
    """The gradient of LambdaRank (Burges, 2010) for lists of equal length.

    Every pair of a liked and another book pulls the two apart: by how unsure the scores
    are about their order, times what NDCG would change if they swapped places."""

    def __init__(self, liked: Array) -> None:
        lists, self.length = liked.shape
        place = np.arange(self.length)
        good, bad = liked[:, :, None] > 0, liked[:, None, :] == 0
        which, i, j = np.nonzero(good & bad)  # pairs within the same list
        self.good, self.bad = which * self.length + i, which * self.length + j
        gain = 1 / np.log2(place + 2.0)
        self.gain = np.where(place < 10, gain, 0.0)
        count = np.minimum((liked > 0).sum(1), 10)
        ideal = np.append(0, np.cumsum(self.gain))[count]
        self.unit = 1 / ideal[which]
        self.lists = lists

    def __call__(self, scores: Array, _: xgb.DMatrix) -> tuple[Array, Array]:
        table = scores.reshape(self.lists, self.length)
        order = np.argsort(-table, axis=1, kind="stable")
        place = np.empty_like(order)
        np.put_along_axis(place, order, np.arange(self.length)[None, :], 1)
        gain = self.gain[place.ravel()]
        change = np.abs(gain[self.good] - gain[self.bad]) * self.unit
        unsure = 1 / (1 + np.exp(scores[self.good] - scores[self.bad]))
        pull, curve = change * unsure, change * unsure * (1 - unsure)
        n = len(scores)
        gradient = np.bincount(self.bad, pull, n) - np.bincount(self.good, pull, n)
        curvature = np.bincount(self.bad, curve, n) + np.bincount(self.good, curve, n)
        return gradient, np.maximum(curvature, 1e-6)
```

Practice 3 uses it to order a hundred books per reader.

### Checks: checks.py

The offsets equal a ridge regression of scikit-learn on 4,000 columns. The item weights equal those of LensKit’s EASE, and one column equals a ridge regression on the other books. The vector of a reader equals a dense weighted least-squares problem, and the loss falls in every half sweep. NDCG equals that of scikit-learn. On all data, the factorization from scratch reaches 0.2042, and that of LensKit with the same settings and another random start 0.2053.

## [L3] Derivations

Eight short derivations: one for the offsets, one for matrix factorization, three for the regressions between books, two for learning to rank, and one for fast search.

### 1. Why offsets are pulled towards 0

A book has n ratings, and y\_1, …, y\_n are what the other parts of the model leave over. The offset b minimises

```math
\sum_{j=1}^{n} (y_j - b)^2 + \lambda b^2 \quad\Longrightarrow\quad b = \frac{\sum_j y_j}{n + \lambda} = \frac{n}{n + \lambda}\, \bar y
```

The penalty acts like λ extra ratings that say “as usual”. With λ = 5, a book with 5 ratings gets half of its mean, one with 500 ratings gets 99%. In the language of Bayes, the offset has a normal prior around 0, and b is the mean of the posterior (12.2).

### 2. What all readers share

Take the loss for choices and fix the books. For one reader u with the known books S\_u, setting the gradient to 0 gives

```math
\Big( \sum_{i \in S_u} q_i q_i^\top + \alpha \sum_{i=1}^{n} q_i q_i^\top + \lambda I \Big)\, p_u = \sum_{i \in S_u} q_i
```

The second sum runs over all n books, but it is the same for every reader. It is computed once per sweep. What is left for one reader are the known books, about 100 instead of 10,000. A whole sweep costs about |S|k² + (m + n)k³ operations instead of mnk². This is why a model with a target for all 534 million pairs can be trained in seconds.

### 3. Item regression in one step

Write G = XᵀX. The condition B\_jj = 0 gets a multiplier γ\_j for every column (12.7 used the same tool for the margin). The gradient of

```math
|X - XB|^2 + \lambda |B|^2 + 2 \sum_j \gamma_j B_{jj}
```

is 0 where (G + λI)B = G − diag(γ). Let P = (G + λI)⁻¹. Then

```math
B = P\,\big( P^{-1} - \lambda I - \mathrm{diag}(\gamma) \big) = I - P\, \mathrm{diag}(\lambda + \gamma)
```

The diagonal of B is 0 exactly if λ + γ\_j = 1/P\_jj. So

```math
B_{ij} = -\frac{P_{ij}}{P_{jj}} \quad (i \neq j), \qquad B_{jj} = 0
```

One inverse replaces n regressions (Steck, 2019).

### 4. What the inverse knows

Column j of B is the ridge regression of book j on all other books. checks.py confirms it to six decimals. A weight B\_ij is large only if book i says something about book j that no other book says as well. In statistics, −P\_ij/√(P\_ii P\_jj) is known as the partial correlation. The cosine asks “do they share readers?”. The inverse asks “do they share readers once everything else is known?”. If a reader knows ten fantasy novels, it is mostly volume four of a series that says something about volume five. The cosine adds up all ten.

### 5. The regression for the next period

With a free constant c, the best one is c = ȳ − x̄B, where x̄ and ȳ are the column means. What remains is a ridge regression between centred tables:

```math
B = \left( X^\top X - n\, \bar x^\top \bar x + \lambda I \right)^{-1} \left( X^\top Y - n\, \bar x^\top \bar y \right)
```

X and Y are sparse, and the centred tables would not be. The formula never needs them: it subtracts the product of the means from a sparse product. The diagonal of B needs no condition here. A reader who knows a book does not get it into Y again.

### 6. The pull between two books

A reader likes book i and not book j. The pairwise loss and its slopes are

```math
\ell = \ln\!\left( 1 + e^{-(s_i - s_j)} \right), \qquad -\frac{\partial \ell}{\partial s_i} = \frac{\partial \ell}{\partial s_j} = \rho, \qquad \rho = \frac{1}{1 + e^{\,s_i - s_j}}
```

The pull ρ is the probability that the model gives to the wrong order. If the order is clear, nothing happens. The curvature is ρ(1 − ρ). Divided by ln 2, the loss is at least 1 for every pair in the wrong order. So its sum is an upper bound for the number of wrong pairs, which is what AUC counts (12.4). With s = p\_uᵀq\_i, this is the model BPR (Rendle et al., 2009).

### 7. What a swap is worth

For a list of ten, most pairs do not matter: whether a book stands at place 4,000 or 5,000 changes nothing. NDCG itself cannot be followed downhill, because places jump and its slope is 0 almost everywhere. LambdaRank goes around the problem. It takes the pull ρ and multiplies it by what a swap of the two books would change now. For a liked book at place a and another one at place b:

```math
|\Delta \text{NDCG}| = \frac{1}{\text{ideal}} \left| \frac{1}{\log_2(a + 1)} - \frac{1}{\log_2(b + 1)} \right|
```

Places beyond the tenth count 0. With sums G of the pulls and H of the curvatures, a leaf of a boosted tree gets the value −G/H, as in 12.9.

### 8. The largest product is the nearest vector

Programs for fast search find the nearest vector, but a list needs the largest inner product. Let M be the length of the longest book vector. Give every book one more number, and every reader a 0:

```math
q' = \left( q, \sqrt{M^2 - |q|^2} \right), \quad p' = (p, 0) \quad\Longrightarrow\quad |p' - q'|^2 = |p|^2 + M^2 - 2\, p^\top q
```

The first two terms are the same for all books. So the nearest q′ has the largest product (Bachrach et al., 2014).

## [L3] In practice

Six cases. The first one shows that the test decides who wins. The others build a better list step by step: ask the right question, look twice, and deal with new readers, new books and a system that learns from itself.

### 1. Three tests, three winners

three\_tests.py runs the same six models through the three tests of the formal setup. This is NDCG at ten places:

| Model | Hidden at random | The last of each reader | Everything after one moment |
| --- | --- | --- | --- |
| Highest predicted stars | 0.0226 | 0.0095 | 0.0102 |
| Bestsellers of all time | 0.0572 | 0.0227 | 0.0296 |
| Bestsellers of the last 1% | 0.0054 | 0.0282 | **0.0611** |
| Matrix factorization | 0.2042 | 0.0382 | 0.0469 |
| Neighbours | 0.2314 | 0.0484 | 0.0461 |
| Item regression | **0.3346** | **0.0515** | 0.0504 |

**Hidden at random**, item regression is far ahead. But look at what it finds. For 74% of its hits, the model already knew that the reader had gone on to another book of the same author. It saw volume five on the shelf and found that volume four was missing. That is filling a gap, not looking ahead.

**After one moment**, nobody tells the model what comes next, and the list of the current bestsellers beats all three clever models. They learned from years of ratings which books belong together. They do not know which of them people are reading now.

**The last ratings of each reader** look like an honest test, but they are only half of one. The model does not know the future of the reader, and still knows that of everybody else: which books will come out, and which will be loved.

None of the three numbers is wrong. They answer different questions, and only the last one is the question of a shop. If a paper or a colleague reports a gain, ask first how the test was cut.

### 2. Ask for what is wanted: next\_books.py

Item regression was asked which books belong together. A shop wants to know which book comes next. So cut the known ratings once more. X holds everything up to a moment shortly before today, and Y holds what the same readers liked between that moment and today. The regression learns the step from X to Y (derivation 5). Then it is given all that is known today.

```python
"""Ask for what is wanted: which books does a reader like next, given the books so far?

Not "which book is missing in this row" but a regression from the past to the period that
follows it. The model is linear and is solved in one step."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import solve
from scipy.sparse import csr_array

from data import Ratings

type Array = np.ndarray


@dataclass(frozen=True)
class NextBooks:
    base: Array  # how often a book is liked in one period, for a reader without a past
    weights: Array  # what every known book adds

    def __call__(self, seen: csr_array) -> Array:
        return seen @ self.weights + self.base


def fit(
    ratings: Ratings,
    period: float = 0.05,
    penalty: float = 1000.0,
    least: int = 5,
    memory: int | None = None,
) -> NextBooks:
    """Learns from the last `period` of the ratings and from all that came before it, or only
    from the last `memory` books of every reader before it."""
    past, target = ratings.part(0, 1 - period), ratings.part(1 - period, 1)
    seen, liked = past.matrix(), target.where(target.stars >= 4).matrix()
    # readers who joined during the period rate their old favourites first: leave them out
    ready = (np.diff(seen.indptr) >= least) & (np.diff(liked.indptr) > 0)
    if memory is not None:
        seen = past.latest(memory).matrix()
    seen, liked = seen[ready], liked[ready]
    n, mean_seen, mean_liked = seen.shape[0], seen.mean(0), liked.mean(0)
    gram = (seen.T @ seen).toarray() - n * np.outer(mean_seen, mean_seen)
    cross = (seen.T @ liked).toarray() - n * np.outer(mean_seen, mean_liked)
    gram[np.diag_indices_from(gram)] += penalty
    weights = solve(gram, cross, overwrite_a=True, overwrite_b=True, assume_a="pos")
    return NextBooks(mean_liked - mean_seen @ weights, weights)
```

The third test again, with everything after one moment hidden:

| Model | NDCG | Hits per list | Different books shown |
| --- | --- | --- | --- |
| Item regression | 0.0504 | 0.44 | 5,709 |
| Bestsellers of the last 1% | 0.0611 | 0.48 | 39 |
| Next books | **0.1235** | 0.89 | 1,190 |

It is the same kind of model, trained on the same ratings, and it is two and a half times as good. The method was never the problem. The question was. YouTube reported the same in 2016: a model that learned to predict the next video was much better than one that learned to predict a video taken out at random (Covington, Adams and Sargin, 2016).

**Which details matter?** details.py changes one thing at a time:

| Change | NDCG |
| --- | --- |
| As in the listing | 0.1235 |
| The constant alone, without any weights | 0.0597 |
| Readers who joined during the period take part, too | 0.1193 |
| A period of 2% instead of 5%, or of 10% | 0.1123, 0.1228 |
| A penalty of 300 instead of 1,000, or of 3,000 | 0.1176, 0.1210 |

The settings of the listing were chosen one period earlier. They are good here as well, and the other values cost at most 9%. The readers who joined during the period do some harm, because newcomers rate the favourites of a lifetime first, and to the model that looks like a fashion.

**Look at the lists.** A number like 0.1235 does not say how a list feels. example.py invents three readers and prints the first books for each of them:

| Known books | 20 neighbours | Next books | Next books, without the constant |
| --- | --- | --- | --- |
| Pride and Prejudice; Jane Eyre; Emma | Sense and Sensibility; Wuthering Heights; Persuasion | Three volumes of Harry Potter | Sense and Sensibility; Wuthering Heights; The Fault in Our Stars |
| The Hunger Games; Divergent | Catching Fire; Mockingjay; Insurgent | Three volumes of Harry Potter | Two volumes of Harry Potter, and Mockingjay |
| The Lean Startup; Thinking, Fast and Slow; Steve Jobs | Zero to One; The Hard Thing About Hard Things; Elon Musk | Three volumes of Harry Potter | When Breath Becomes Air; Shoe Dog; Elon Musk |

The model with the best score has the dullest lists. It takes the two or three books for all that these people have ever read (practice 4), and for somebody who has never opened Harry Potter, that is a likely next book. But nobody needs a recommender to hear of Harry Potter. In the test, the model shows *The Martian* to 68% of all readers.

The cure is one line. The constant says what everybody reads now, and the weights say what this reader reads more than others. So count less of the constant:

| Part of the constant | NDCG | Different books shown | Books that fill 80% of all places | The Martian is shown to |
| --- | --- | --- | --- | --- |
| 100% | 0.1235 | 1,190 | 101 | 68% |
| 50% | 0.1246 | 1,765 | 156 | 49% |
| 0% | 0.1205 | 2,630 | 246 | 27% |

The score falls by 2%, and the lists show more than twice as many books. No test on old data can set this dial. It counts a book that the reader would have found anyway as a hit, like any other.

### 3. A second look at a hundred books

One score per book cannot say everything. It does not know that the reader finished volume two last week, or that a book has been the talk of the month. So the work is split. The fast model picks 100 books for every reader, and a careful one puts them in order. features.py describes each pair of a reader and a book with 16 numbers:

| About | Features |
| --- | --- |
| The first stage | The score, and the place in its list |
| The book | Ratings in the last 1%, in the last 10% and so far; mean stars; time since its first rating; year of publication |
| The reader | Books known, books known lately, mean of the stars given |
| The reader and the author | Books known by this author, stars given to them, time since the last one |
| The reader and the series | Number of this volume minus the last one read, and the time since then |

The trees learn from one period (80 to 90% of the ratings) and are tested on the next (90 to 100%). How many trees are best was decided one period earlier. The results of two\_stages.py:

| Order of the 100 books | NDCG | Hits per list |
| --- | --- | --- |
| As the first stage has them | 0.1235 | 0.89 |
| ranker.py, 57 trees | 0.1417 | 1.00 |
| XGBoost with rank:ndcg, 118 trees | **0.1451** | 1.01 |
| XGBoost with the chance of a like, 99 trees | 0.1428 | 1.01 |
| ranker.py, only the features of the first stage | 0.1235 | 0.89 |
| ranker.py, without author and series | 0.1233 | 0.87 |

Three lessons. The second look adds 15 to 17%. All of that comes from the features of the author and the series: without them, 57 trees and eleven features add nothing. And the choice of the loss hardly matters. A plain model for the chance of a like is as good as the one that knows about swaps, as it should be if the chances are right (Theory, result 1).

The first stage sets the limit. Of all books that the readers will like, 23.5% are among its 100. What it misses, no ranker can bring back.

**What a careless test promises.** The same ranker, judged in two ways:

| Test | Before | After | Gain |
| --- | --- | --- | --- |
| Other readers, the same weeks | 0.1257 | 0.1592 | 27% |
| The weeks after | 0.1235 | 0.1415 | 15% |

Holding out readers is not enough. The trees also learn which books were popular in these weeks, and that does not last. It gets worse if the number of ratings of a book is counted up to today, and not up to the moment of the list. Then the test promises 0.1603, and the weeks after bring 0.1325, less than with honest features. This happens easily: somebody joins the lists of last month with a table of books as it looks now.

### 4. A new reader

How many books must be known before a list is worth something? new\_readers.py takes 22,857 readers with at least 50 known books and shows the model only their last few.

![Every known book helps, and a model trained on short histories uses it better. new_readers.csv from new_readers.py · everything after one moment hidden](images/2-every-known-book-helps-and-a.png)

*new\_readers.csv from new\_readers.py · everything after one moment hidden*

Every book helps, and the first ones are worth having: with three books, the list has come a fifth of the way from knowing nothing (0.0535) to knowing everything (0.1188). So asking a new reader for two or three favourites pays.

The chart also shows a trap. The first model learned from readers with long histories. A short history means something different: not “this person has read five books” but “five books are known so far”. A model that learned from the last five books of every reader is 14% better at five books (0.0725 against 0.0637). Train for the situation in which the model will be used.

### 5. A new book

A book that came out this morning has no ratings. Its column is empty, and no method of this chapter can place it. What is known are its author and its content. new\_books.py takes the 122 books that had no rating before the moment and at least 20 readers after it. For each of them, the publisher may write to 1,000 of 52,299 readers. How many of the later readers are among them?

| Whom to tell | Share of the later readers |
| --- | --- |
| 1,000 readers by chance | 1.9% |
| Readers of the same author | 14.0% |
| Those to whom the model would show the ten most similar books | 27.3% |
| Both together | **29.6%** |

Two books are similar if readers have put them on shelves with the same names, weighted as in 12.6. So the new book borrows the weights of books that it resembles, until it has ratings of its own. Only 68 of the 122 authors had an older book in the data, and that limits the second line.

The tags were collected later, when the books had readers. Here they stand in for the description that a publisher writes in advance. A real description will probably be somewhat worse.

### 6. A system that learns from its own lists

Until now, the readers found their books without us. A running system is different: people pick from what it shows, and it learns from what they pick. feedback\_loop.py builds a small world in which the truth is known. 2,000 readers get a list of ten out of 500 books every week, and pick what they like. The system starts with random lists and learns every week from everything that has happened.

![A system that does not know what it has shown stops learning. feedback_loop.csv from feedback_loop.py · 2,000 readers, 500 books, lists of ten](images/3-a-system-that-does-not-know.png)

*feedback\_loop.csv from feedback\_loop.py · 2,000 readers, 500 books, lists of ten*

| Learns from | Picked in week 5 | Picked in week 60 | Books that fill 80% of all places |
| --- | --- | --- | --- |
| Nothing: lists by chance | 10.2% | 10.2% | 376 |
| Picks only | 21.0% | 24.3% | 34 |
| Picks and showings | 37.9% | **58.8%** | 51 |
| Picks and showings, one place by chance | 35.3% | 55.9% | 61 |
| The truth is known | 63.6% | 63.6% | 91 |

The numbers are the share of shown books that are picked. The second line treats every book without a pick as a weak “no”, as the model for choices does. Then a book that was refused and a book that was never shown look the same. The system shows what was picked, which is what it has shown, and stops learning at 24%.

The third line records what was shown. Now a “no” is a book that somebody saw and left. This one change more than doubles the result, and it costs nothing but disk space.

The fourth line gives one of the ten places to a book drawn by lot. The other nine places become better, 61.0% against 58.8%, because the system learns about books that it would never have shown. But the tenth place costs more than that within these sixty weeks. Exploration is an investment. It pays if there are many visitors, if the catalogue changes, or if it is stopped in time.

### Common mistakes

- **Testing with ratings hidden at random.** The model sees the future of the reader and of the world.
- **Features as they are today for lists of last month.** Every number needs the time from which it was known.
- **Weak opponents.** Compare with the bestsellers of this week, and with a regression whose penalty was tuned with the same care as the new model.
- **Ranking against 100 random books.** The winner may change (Theory, result 4).
- **Predicted stars as an order.** They say how much a reader would like a book after choosing it, not whether the reader would choose it.
- **“Not chosen” taken for “disliked”.** Give it a small weight, and record what was shown.
- **Averages over ratings instead of readers.** Then the busiest readers decide what is good.
- **Counting what would have happened anyway.** Somebody who finished volume two buys volume three without help. Only a group that gets no recommendations shows what the system adds (12.16).
- **Showing what the reader already owns.** It is the first thing that people notice, so print ten lists for people you know before you trust a score.

## [L3–L4] Rust

Two crates. recommend-rs has no dependencies: neighbours, matrix factorization, and search in a large catalogue, on several threads. recommend-ext runs published crates on the same data. Both read the ratings that data.py has downloaded. One of the published crates, discorec, has few users. But it is five years old, it needs no other package, and its 1,200 lines contain no network access and no unsafe code (chapter [0.9](../../part-00-orientation/09-your-workstation.md)).

| Crate | Version | Role here |
| --- | --- | --- |
| recommend-rs | this chapter | Neighbours, factorization and search; 10 tests, timings |
| discorec | 0.3.0 | Factorization, on one thread |
| hnsw\_rs | 0.3.5 | An index for the nearest vectors |

### The library

data.rs reads six million lines in a fifth of a second and stores the table by rows. lists.rs keeps the best scores while they come in, neighbours.rs counts common readers, and trial.rs hides ratings. In parallel.rs, every thread takes the next block of rows as soon as it has finished one, because some readers have 200 books and others 19. The listings show the two files with the numerical work in full, and the heart of a third.

**Small matrices: linalg.rs.** Eight sweeps over 53,424 readers and 10,000 books are half a million systems of equations, with 64 unknowns each. Nearly all the time goes into two steps: adding up the products of vectors with themselves, and the Cholesky factorization. Both come down to one function, add\_multiples, which adds multiples of eight vectors to one row. Eight at once, because then one load and one store of the row serve eight multiplications. Everything works on strips of sixteen numbers, as wide as the largest registers of the processor, and the compiler turns the plain loops into vector instructions.

```rust
//! The few operations on small dense matrices that the models need. Everything works on strips
//! of sixteen numbers, so that the compiler can use its widest registers.

const LANES: usize = 16;
type Strip = [f32; LANES];

fn strips(vector: &[f32]) -> &[Strip] {
    vector.as_chunks().0
}

/// How many vectors are added at once: one load and one store for eight multiplications.
pub const BATCH: usize = 8;

/// Fills a batch that has fewer than eight vectors. Also the limit for their length.
pub static ZERO: [f32; 1024] = [0.0; 1024];

/// The inner product, with sixteen running sums.
pub fn dot(a: &[f32], b: &[f32]) -> f32 {
    let (a_strips, a_rest) = a.as_chunks::<LANES>();
    let (b_strips, b_rest) = b.as_chunks::<LANES>();
    let mut sums = [0.0f32; LANES];
    for (x, y) in a_strips.iter().zip(b_strips) {
        for l in 0..LANES {
            sums[l] = x[l].mul_add(y[l], sums[l]);
        }
    }
    let mut half = LANES / 2;
    while half > 0 {
        for l in 0..half {
            sums[l] += sums[l + half];
        }
        half /= 2;
    }
    sums[0] + a_rest.iter().zip(b_rest).map(|(x, y)| x * y).sum::<f32>()
}

/// row += Σ factor · vector, for eight vectors of the same length.
fn add_multiples(row: &mut [Strip], vectors: [&[Strip]; BATCH], factors: [f32; BATCH]) {
    let vectors = vectors.map(|v| &v[..row.len()]);
    for (s, strip) in row.iter_mut().enumerate() {
        let mut sums = *strip;
        for (vector, factor) in vectors.iter().zip(factors) {
            for (sum, value) in sums.iter_mut().zip(vector[s]) {
                *sum = value.mul_add(factor, *sum);
            }
        }
        *strip = sums;
    }
}

/// Adds v vᵀ for eight vectors to a k × k matrix, on and above the diagonal.
/// k has to be a multiple of 16.
pub fn add_products(a: &mut [f32], k: usize, vectors: [&[f32]; BATCH]) {
    for (block, rows) in a.chunks_exact_mut(LANES * k).enumerate() {
        let vectors = vectors.map(|v| &strips(&v[..k])[block..]);
        for (r, row) in rows.chunks_exact_mut(k).enumerate() {
            let row = &mut row.as_chunks_mut().0[block..];
            add_multiples(row, vectors, vectors.map(|v| v[0][r]));
        }
    }
}

/// Solves A x = b for a symmetric, positive definite A, of which only the entries on and above
/// the diagonal are used. Overwrites them with the factor U of A = Uᵀ U, and b with x.
pub fn solve(a: &mut [f32], k: usize, b: &mut [f32]) {
    for i in 0..k {
        let (above, rest) = a.split_at_mut(i * k);
        let row = &mut rest[..k];
        for rows in above.chunks(BATCH * k) {
            let vectors: [&[f32]; BATCH] =
                std::array::from_fn(|l| rows.get(l * k..(l + 1) * k).unwrap_or(&ZERO[..k]));
            let tails = vectors.map(|u| &strips(u)[i / LANES..]);
            let row = &mut row.as_chunks_mut().0[i / LANES..];
            add_multiples(row, tails, vectors.map(|u| -u[i]));
        }
        let scale = 1.0 / row[i].sqrt();
        row[i..].iter_mut().for_each(|value| *value *= scale);
        b[i] *= scale;
        let (known, open) = b.split_at_mut(i + 1);
        for (value, factor) in open.iter_mut().zip(&row[i + 1..]) {
            *value -= factor * known[i];
        }
    }
    for i in (0..k).rev() {
        let row = &a[i * k..][..k];
        b[i] = (b[i] - dot(&row[i + 1..], &b[i + 1..])) / row[i];
    }
}
```

**Factorization: factors.rs.** fold\_in is derivation 2: the matrix that all readers share, plus the products of the reader’s own books, plus the penalty. best calls it for all rows of a table in parallel, because no row needs another one. In the turned table the books are the rows, so the same function serves both halves of a sweep.

```rust
//! Matrix factorization for choices (Hu, Koren and Volinsky, 2008): a short vector for every
//! reader and every book, whose inner product is close to 1 for the books that were read and
//! close to 0 for the others.

use crate::data::Table;
use crate::linalg::{BATCH, ZERO, add_products, dot, solve};
use crate::parallel::blocks;
use crate::trial::Random;

#[derive(Clone, Copy)]
pub struct Settings {
    /// The length of the vectors.
    pub k: usize,
    /// The weight of "should be 0", for every pair of a reader and a book.
    pub alpha: f32,
    /// The weight of the squared length of a vector, per unit of the weights it has to fit.
    pub lambda: f32,
    pub sweeps: usize,
    pub threads: usize,
}

pub struct Factors {
    pub k: usize,
    pub readers: Vec<f32>,
    pub books: Vec<f32>,
}

impl Factors {
    /// Alternates between the best readers for given books and the best books for given readers.
    pub fn fit(seen: &Table, settings: Settings) -> Self {
        let Settings { k, sweeps, .. } = settings;
        let turned = seen.turned();
        let mut model = Self {
            k,
            readers: vec![0.0; seen.height() * k],
            books: start(seen.width, k),
        };
        for _ in 0..sweeps {
            best(seen, &model.books, &mut model.readers, settings);
            best(&turned, &model.readers, &mut model.books, settings);
        }
        model
    }

    pub fn reader(&self, reader: usize) -> &[f32] {
        &self.readers[reader * self.k..][..self.k]
    }

    /// The scores of all books for one reader.
    pub fn scores(&self, reader: &[f32], scores: &mut [f32]) {
        for (score, book) in scores.iter_mut().zip(self.books.chunks_exact(self.k)) {
            *score = dot(reader, book);
        }
    }
}

/// Small random numbers, always the same ones.
fn start(rows: usize, k: usize) -> Vec<f32> {
    let mut random = Random::new(1);
    let scale = (1.0 / k as f32).sqrt();
    (0..rows * k)
        .map(|_| scale * (random.uniform() - 0.5))
        .collect()
}

/// Σ v vᵀ over some vectors, added to `sum` on and above the diagonal.
fn add_all<'a>(sum: &mut [f32], k: usize, mut vectors: impl Iterator<Item = &'a [f32]>) {
    while let Some(first) = vectors.next() {
        let mut batch = [&ZERO[..k]; BATCH];
        batch[0] = first;
        batch[1..]
            .iter_mut()
            .zip(&mut vectors)
            .for_each(|(place, v)| *place = v);
        add_products(sum, k, batch);
    }
}

/// α Σ v vᵀ over all vectors: what every least-squares problem has in common.
pub fn shared(vectors: &[f32], k: usize, alpha: f32) -> Vec<f32> {
    let mut sum = vec![0.0; k * k];
    add_all(&mut sum, k, vectors.chunks_exact(k));
    sum.iter_mut().for_each(|value| *value *= alpha);
    sum
}

/// The best vector for one row of the table, given the vectors of its columns.
pub fn fold_in(columns: &[u32], fixed: &[f32], shared: &[f32], s: Settings, x: &mut [f32]) {
    let k = s.k;
    let own = || {
        columns
            .iter()
            .map(|&column| &fixed[column as usize * k..][..k])
    };
    let mut system = shared.to_vec();
    add_all(&mut system, k, own());
    let weight = columns.len() as f32 + s.alpha * (fixed.len() / k) as f32;
    system
        .iter_mut()
        .step_by(k + 1)
        .for_each(|value| *value += s.lambda * weight);
    x.fill(0.0);
    for vector in own() {
        x.iter_mut()
            .zip(vector)
            .for_each(|(sum, value)| *sum += value);
    }
    solve(&mut system, k, x);
}

/// The best vectors for all rows, in parallel: no row needs another one.
fn best(seen: &Table, fixed: &[f32], free: &mut [f32], s: Settings) {
    let shared = shared(fixed, s.k, s.alpha);
    blocks(free, s.k, 32, s.threads, |first, part| {
        for (i, x) in part.chunks_exact_mut(s.k).enumerate() {
            fold_in(seen.row(first + i), fixed, &shared, s, x);
        }
    });
}
```

**The best ten: from search.rs.** A list needs the inner product of one vector with those of all books. Taken book by book, every product ends with adding up the sixteen numbers inside a register, and each of these steps has to wait for the one before. So a Catalogue stores the vectors in blocks of 64 books: the first number of all 64, then the second, and so on. Now 64 products grow side by side, and nothing is added up inside a register. A block is read from memory once, and then used for all readers that are served together.

```rust
    /// The best books for some readers. Each block is read from memory once for all of them.
    pub fn exact(&self, readers: &[Reader], length: usize) -> Vec<Vec<u32>> {
        let mut lists: Vec<Best> = readers.iter().map(|_| Best::new(length)).collect();
        for (block, rows) in self.blocks.chunks_exact(self.k).enumerate() {
            for (reader, list) in readers.iter().zip(&mut lists) {
                let mut scores = [0.0f32; BLOCK];
                for (row, &x) in rows.iter().zip(reader.vector) {
                    for (score, value) in scores.iter_mut().zip(row) {
                        *score = value.mul_add(x, *score);
                    }
                }
                self.offer(list, block * BLOCK, scores, reader.known);
            }
        }
        lists.into_iter().map(Best::finish).collect()
    }
```

### Tests

Ten tests of the public interface: one step of the factorization with the numbers of the worked example and with those of exercise 6; the cosines of six readers; a list with two hits; known books that must not appear; the products of eight vectors and a system of 48 equations, against plain loops; a table turned twice; a catalogue that does not fill its last block; and a loss that falls with every sweep.

```
test result: ok. 10 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.02s
```

### What the Rust runs show

**Training.** 5.4 million ratings, two threads, eight sweeps for the factorization. The times are ranges over four runs:

| Program | Neighbours | Factorization, k = 64 | Item regression |
| --- | --- | --- | --- |
| recommend-rs | 0.66–0.71 s | 9.2–10.9 s |  |
| Python of this chapter | 4.5–7.1 s | 29.8–32.2 s | 11.3–13.1 s |
| LensKit |  | 18.1–19.6 s | 15.7–21.0 s |
| implicit, conjugate gradients | 1.7–2.9 s | 5.3–7.2 s |  |
| implicit, Cholesky |  | 28.7–40.2 s |  |
| discorec, one thread |  | 27.3–29.6 s |  |

The factorizations are equally good, with an NDCG between 0.204 and 0.208 in the usual test. Only one program is faster than the 119 lines above: implicit with conjugate gradients. It does not solve the equations. It takes three steps towards the solution, starting from the vector of the sweep before, and that is enough. Item regression is one large inverse, and there the old library LAPACK, which SciPy calls, is hard to beat.

**Longer vectors.** Each doubling still helps in the usual test, because this test rewards remembering pairs of books:

| Numbers per vector | 16 | 32 | 64 | 128 |
| --- | --- | --- | --- | --- |
| Eight sweeps | 1.6–1.7 s | 3.5–4.4 s | 9.2–10.9 s | 28–32 s |
| NDCG, hidden at random | 0.142 | 0.170 | 0.204 | 0.233 |

**One reader.** A new reader gets a vector in 20–28 µs, and then a list of ten out of 10,000 books in 62–116 µs. Book by book, the same list takes 107–179 µs, in each run 1.4 to 1.9 times as long. The arithmetic is the same. Only the order of the numbers in memory differs.

The program hides other ratings than the Python scripts, because it has its own random numbers. So its scores differ from theirs in the third digit: 0.2302 for the neighbours instead of 0.2314.

## [L4] Theory and proofs

Seven results about lists, tables with gaps, and clicks. Each one comes with an experiment; the scripts are in the [code bundle](code/).

### 1. Sort by the chance of a like

Let a\_i be the probability that the reader likes book i, and let place j be worth d\_j, with d\_1 ≥ d\_2 ≥ … . The value of a list is the sum over its places: d\_j times the chance of the book that stands there. The list sorted by a\_i has the largest expected value.

**Proof.** Suppose that a list is not sorted: at two places j < l stand books with the chances a < b. Swapping them changes the value by (d\_j − d\_l)(b − a), which is not negative. After finitely many swaps the list is sorted, and its value has never fallen. ∎

This is the probability ranking principle (Robertson, 1977). It needs no independence, because expected values add up in any case. It also says that only the order of the scores matters.

**What it does not cover** is a list that is worth more, or less, than the sum of its places. A reader wants a crime novel tonight with a probability of 60%, and a cookery book with 40%. In the right mood, a crime novel pleases with 50% and a cookery book with 60%. So the chances are 30% and 24%, and the sorted list of two holds two crime novels. It gives at least one hit with a probability of 0.6 · (1 − 0.5²) = 45%. One book of each kind gives 30% + 24% = 54%. Building the list one book at a time, always the one that adds most to the chance of at least one hit, reaches at least 63% of the best possible value (Nemhauser, Wolsey and Fisher, 1978). This is the reason behind most methods for diverse lists.

### 2. One optimum from every start

The loss of matrix factorization is not convex. Still, alternating least squares ends at the same value from every start. The reason is that a penalty on the vectors is a penalty on the table (Srebro, Rennie and Jaakkola, 2005). Let |X|∗ be the sum of the singular values of X. If k is at least the rank of X, then

```math
\min_{P Q^\top = X} \tfrac{1}{2} \left( |P|^2 + |Q|^2 \right) = |X|_* = \sum_j \sigma_j(X)
```

**Proof.** Let X = UΣVᵀ be the singular value decomposition. The choice P = UΣ^½, Q = VΣ^½ has the value ½(tr Σ + tr Σ) = Σ σ\_j. No other choice is better: for every PQᵀ = X, the inequality of Cauchy and Schwarz gives

```math
\sum_j \sigma_j = \mathrm{tr}(U^\top P\, Q^\top V) \le |U^\top P|\,|V^\top Q| \le |P|\,|Q| \le \tfrac{1}{2} \left( |P|^2 + |Q|^2 \right) \qquad \blacksquare
```

The sum of singular values is convex. So behind the factorization stands a convex problem for the whole table, and its solution has a low rank by itself. The experiment uses the stars of 300 readers for 200 books, after the offsets. The convex problem is solved by another method (Mazumder, Hastie and Tibshirani, 2010), and its solution has rank 6. Ten random starts for each length of the vectors, compared with the convex optimum (one\_minimum.py):

| Numbers per vector | 1 | 2 | 4 | 6 | 8 | 16 |
| --- | --- | --- | --- | --- | --- | --- |
| Loss above the optimum, best start | 1.018% | 0.465% | 0.068% | 0.000% | 0.000% | 0.000% |
| Loss above the optimum, worst start | 1.018% | 0.465% | 0.068% | 0.000% | 0.000% | 0.000% |

From six numbers on, the factorization solves the convex problem. With fewer, no start did better or worse than another. For long enough vectors, this can be proved (Haeffele and Vidal, 2020).

### 3. How many ratings are enough?

A table of rank r with m rows and n columns has r(m + n − r) free numbers. With fewer known entries, the others cannot be found. There is a second condition. Every row needs at least r known entries, or nothing determines its vector. The same holds for every column.

If the known entries lie at random, the second condition is the hard one. Some row is always unlucky. For all of them to have r entries, their number must grow like n ln n and not like n: the last empty place takes the longest, as with the last missing picture in a collector’s album.

Candès and Recht (2009) proved that a convex method finds the whole table from not many more entries. The experiment uses alternating least squares on tables of rank 3 (completion.py, 40 tables each). “Possible” means that every row and column has at least three known entries:

| Known entries per free number | 1.25 | 1.5 | 1.75 | 2 | 2.5 | 3 |
| --- | --- | --- | --- | --- | --- | --- |
| 100 × 100, possible | 2% | 42% | 82% | 100% | 100% | 100% |
| 100 × 100, found | 0% | 38% | 80% | 100% | 100% | 100% |
| 100 × 100, found without a penalty | 0% | 0% | 0% | 0% | 15% | 45% |
| 400 × 400, possible | 0% | 0% | 35% | 70% | 100% | 100% |
| 400 × 400, found | 0% | 0% | 28% | 70% | 100% | 100% |

Where it is possible, the method finds the hidden entries nearly always. But only with a penalty that starts large and shrinks. Without it, the vectors fit the first entries too well and get stuck. A penalty is not only a protection against noise. It also shows the way.

For real ratings, the lesson is about the rare books. A book with three ratings has three equations for 32 numbers, however many millions of ratings there are elsewhere.

### 4. A shortcut that turns the order around

Ranking all books for every reader is slow, so many papers rank each liked book among 100 random others. Krichene and Rendle (2020) showed what this does.

Let r of the N other books score higher than the liked one. Among s random ones, the number of higher ones is binomial with the mean s · r/N. A book at place 101 of 10,001 is useless in a list of ten. Among 100 random books, one of those above it appears on average, so it lands in the top ten practically always. With s = 1, the score becomes the chance 1 − r/N to stand before one random book. This is AUC, and it is linear in the place: the step from 5,000 to 4,999 counts as much as the step from 2 to 1.

Here is NDCG for one liked book at a time, after one moment (sampled.py):

|  | Among all books | Among 1,000 | Among 100 | Chance to stand before one |
| --- | --- | --- | --- | --- |
| Bestsellers of all time | 0.013 | 0.054 | 0.205 | 0.641 |
| Bestsellers of the last 1% | 0.021 | 0.080 | 0.276 | 0.740 |
| Matrix factorization | 0.018 | 0.099 | **0.354** | **0.818** |
| Neighbours | 0.019 | 0.097 | 0.331 | 0.755 |
| Item regression | 0.018 | 0.108 | 0.345 | 0.745 |
| Next books (practice 2) | **0.042** | **0.143** | 0.352 | 0.738 |

In a real list, the last model is more than twice as good as matrix factorization. Among 100 random books, matrix factorization wins. If ranking everything is too slow, use fewer readers, not fewer books.

### 5. Clicks are right on average, for a price

A place is looked at with the known probability l > 0, and the book there is liked with probability a. Let c be 1 for a click and 0 otherwise. Then c/l has the mean a and the variance a(1/l − a).

**Proof.** E\[c/l\] = la/l = a, and E\[(c/l)²\] = la/l² = a/l. Subtract a². ∎

Without the division, the mean is la. No number of clicks repairs that: a book that stood low yesterday gets few clicks and stands low tomorrow. With the division, the error goes to 0, but slowly for the places that few people see. For a = 10%, a place that 5% look at needs 22 times as many showings as one that everybody looks at. And l must not be 0: about what was never shown, clicks say nothing.

The experiment lets an old list be shown in a fixed order. Place j is looked at with probability 1/j, which the program does not know. For 5% of the visitors the list is shuffled, and this tells it how often each place is looked at (clicks.py, NDCG of the learned order, mean of 2,000 worlds):

![More visits do not repair a biased order. clicks.csv from clicks.py · 30 books, 5% of the visitors get a shuffled list](images/4-more-visits-do-not-repair-a.png)

*clicks.csv from clicks.py · 30 books, 5% of the visitors get a shuffled list*

With few visits, the biased order is better, 0.919 against 0.887 after a thousand visits, because its errors are small. With many, it stays at 0.92. The corrected order reaches 0.990 after 100,000 visits and 0.999 after a million.

### 6. Always the best so far

Two books have the chances 15% and 10%. Each is shown once, and from then on the one with the better record. How often does the worse one win for good?

As long as nobody has liked either, both have the record 0, and chance decides which one is shown. The first one that is liked has a record above 0 forever, and the other one stays at 0 and is never shown again. The race is won by the worse book with a probability of about 0.10/(0.10 + 0.15) = 40%. From then on, every visitor loses something, so the total loss grows in proportion to the number of visitors. The simulation (greedy.py) shows the share of visitors who get the worse book:

| First tries of each book | 1 of 10 by chance | Visitor 100 | Visitor 2,000 |
| --- | --- | --- | --- |
| 1 | no | 40.2% | 40.1% |
| 1 | yes | 33.9% | 8.1% |
| 10 | no | 29.9% | 27.4% |
| 10 | yes | 29.3% | 7.8% |
| 100 | no | 10.9% | 5.2% |
| 100 | yes | 14.8% | 6.2% |

A system that always shows what looks best never learns that it is wrong. One showing in ten by chance repairs this, but it costs something forever. Methods whose exploration fades are the subject of Part XV.

### 7. What a short vector can do

With 2k numbers per book, every set of k books can be the top of some reader’s list, however many books there are.

**Proof.** Give every book its own number t and the vector (t, t², …, t²ᵏ). For the books at t\_1, …, t\_k, take the polynomial

```math
f(t) = -\prod_{j=1}^{k} (t - t_j)^2
```

It is 0 at the k books and negative at all others. Its degree is 2k. So, apart from a constant, it is an inner product of the book’s vector with a vector of coefficients, and that is the vector of the reader. ∎

Four numbers are enough for every pair out of ten thousand books. That sounds too good, and it is: the gaps between the scores become tiny. every\_pair.py tries it. Computed with 64 bits, all pairs come out right. With 32 bits, 92% are right for 1,000 books and 51% for 10,000. What limits short vectors is not geometry but precision, and that nobody tells the training where to put the books. In practice, much longer vectors are needed (Frontier).

## [L4] At scale and in production

Four questions decide what a recommender costs: how training grows with the number of items, how fast ten items are found among millions, what a new reader needs, and how quickly a model gets old.

### What grows how

Let |S| be the number of ratings, m that of the readers, n that of the items, and k the length of the vectors.

| Method | Time | Memory | 10,000 books, two cores | A million items |
| --- | --- | --- | --- | --- |
| Neighbours | Sum over the readers of (books known)² | 20 entries per item | 0.66–0.71 s (Rust) | Works |
| Factorization | \|S\|k² + (m + n)k³ per sweep | (m + n)k numbers | 9.2–10.9 s (Rust) | Works |
| Item regression | n³ | n² numbers | 11.3–13.1 s (Python), 0.4 GB | 4 TB, and a million times the work |
| Next books | n³ | 2n² numbers | 19.2–24.4 s (Python), 0.8 GB | The same |

The regressions give the better lists, and their cost has a wall. With 50,000 items they need 125 times the work of 10,000, about half an hour. Beyond that, keep them for the items that bring most of the traffic, and let vectors take care of the rest.

### Ten out of a million

A catalogue of a million books, made from a hundred noisy copies of each real one, with 64 numbers per book. One thread looks for the best ten (recommend-rs, ranges over four runs):

| Way | Time per reader | Of the true ten, found |
| --- | --- | --- |
| All books, one reader after the other | 18–25 ms | 100% |
| All books, 100 readers at once | 2.1–2.8 ms | 100% |
| One byte per number, then the best 20 exactly | 12–22 ms | 99.8% |
| One byte per number, then the best 50 exactly | 13–21 ms | 100.0% |

The multiplications are not the problem. The vectors fill 256 MB, and for one reader all of it has to come from memory. If a hundred readers are served together, each block is fetched once and used a hundred times. Rounding every number to one byte cuts the memory to a quarter, and the few errors disappear when the best candidates are computed again exactly.

**An index** goes further and does not look at everything. HNSW links every vector to some near ones and walks along these links (Malkov and Yashunin, 2020). With the extra number of derivation 8, the nearest vector is the one with the largest product. With 200,000 books, looking at all of them takes 1.8–2.4 ms. hnsw\_rs needs 33–38 s to build its index, and then this per reader (recommend-ext):

| Effort of the search | 20 | 50 | 100 | 200 | 400 |
| --- | --- | --- | --- | --- | --- |
| Time | 46–64 µs | 67–95 µs | 109–138 µs | 196–231 µs | 377–458 µs |
| Found | 57–61% | 74–77% | 82–84% | 89–91% | 94–95% |

Four to six times as fast, for one book in twenty missed. That is a poor trade for a small catalogue. An index pays with many millions of items, or when requests come one at a time and must be quick. Below that, look at everything: the result is exact, new items need no building, and a filter such as “only what is in stock” costs nothing.

### A new reader needs no training

The weights of a model describe the books, not the readers. So a new history can be used at once. With vectors, one small system of equations gives the vector of the reader, in 20–28 µs. With a regression, the scores are the sum of the rows of B that belong to the known books. For the lists of all 53,040 readers, Python needs 3.1–5.0 s with vectors and 30–41 s with the regression.

This is the cheapest way to be up to date: old weights, and a history that ends a second ago.

### How quickly a model gets old

aging.py makes the lists of practice 2 with everything that is known of the readers today, but with weights that were learned earlier. How early may that be?

![Weights that have missed a tenth of the ratings are 29% worse. aging.csv from aging.py · lists for 25,181 readers after 90% of all ratings](images/5-weights-that-have-missed-a-tenth.png)

*aging.csv from aging.py · lists for 25,181 readers after 90% of all ratings*

Weights that have missed only the last 1% of all ratings are 6% worse, and those that have missed a tenth are 29% worse. After a fifth, the list of the current bestsellers is better. People have not changed so quickly, but the books have. Weights learned today hardly know the books of 9% of the later ratings. Weights learned from the first half of the file hardly know a third. So train often, and give new items a source of their own (practice 5).

How long 1% lasts depends on the traffic. Here it means 60,000 ratings. Measure it once with your own data: it tells you whether to train every hour, every night or every week.

## [L5] Architecture and trade-offs

A recommender system is a loop. It shows something, records what happens, and learns from the record. The model is one part of the loop, and rarely the part that fails.

### Three questions before any model

1. **What is success?** A click is easy to count. What you want is a reader who finishes the book and comes back. The further the counted thing is from the wanted one, the faster a good model learns the wrong lesson. Write down the goal, and two numbers that must not get worse, such as returned goods or “not interested”.
2. **What is known when the list is made?** The history up to this minute, or up to last night? The stock? Every feature needs the time from which it was available, or the test will lie (practice 3).
3. **How much is there to choose from?** With fifty things to show, a good order for everybody and a little exploration are enough. With ten million, most of the work is to find the few hundred that are worth a closer look.

### The funnel

| Step | From → to | How |
| --- | --- | --- |
| Sources | Millions → some hundreds | Several cheap methods side by side: the next-books model, neighbours of the last book, new books by known authors, current bestsellers |
| Filters |  | Already known, sold out, blocked, wrong language, wrong age |
| Ranking | Some hundreds → scores | A careful model with features of this reader and this book |
| The list | → Ten | Variety, a place for something new, rules of the house |
| The record |  | What was shown, at which place, with which probability, by which version |

Each source covers what the others miss. The sources are measured by how much they find, the ranking by its order, and the list by what people do. The last line is the one that is forgotten, and without it nothing can be corrected later (practice 6).

### A real system to read

X publishes the code of its feed, much of it in Rust (github.com/xai-org/x-algorithm, read on December 23, 2026). The same funnel is easy to recognise:

- **Sources:** recent posts of the accounts one follows, posts whose vector is closest to that of the reader, posts from clusters of accounts, and a shared list of popular posts.
- **Filters:** posts that were already seen, posts older than 48 hours, blocked and muted accounts and words.
- **Ranking:** a transformer reads the last actions of the reader and predicts, for each of up to 2,800 posts, the probability of more than twenty actions: a like, a reply, a longer look, a report. The candidates do not see each other, so the score of a post does not depend on its rivals.
- **One number:** a weighted sum. The weights stand in the code: 0.708 for a like, 5 for a reply, −234 for a report. The predictions belong to the model, the weights are a decision of people.
- **The list:** further posts of the same author count less, new authors get a boost, and a last step takes care of variety.

### Which approach?

| Situation | Choose | Why |
| --- | --- | --- |
| Nothing is known about the reader | Current bestsellers, per subject; ask for two or three favourites | The hardest list to beat without a history (practice 1 and 4) |
| Up to about 50,000 items, readers with a history | A regression for the next period | One solve, no tuning to speak of, twice as good as the bestsellers here |
| Many more items | Factorization or a network with two towers, and an index | The cost no longer grows with the square of the number of items |
| Many signals for every pair | Two stages, with boosted trees or a network on top | The gain comes from features of the pair (practice 3) |
| Visitors without an account | Neighbours of the last few items, or a sequence model | The session is all there is |
| News, and other things that are old after a day | Content, and popularity within the last minutes | Nobody has rated them yet (practice 5) |
| A few banners, much traffic | Bandits (Part XV) | Learning while showing |

### Which library?

| Need | Python | Rust |
| --- | --- | --- |
| Neighbours, factorization for choices | implicit (for now with Python 3.14), LensKit | recommend-rs of this chapter; discorec, a small crate |
| Item regression, next books | ease.py and next\_books.py, ten lines each; LensKit for the first | No established crate in December 2026 |
| Experiments with clean splits and many metrics | LensKit |  |
| Learning to rank | XGBoost, LightGBM, CatBoost | The crates xgb and lightgbm3, which call the same libraries |
| The nearest among millions of vectors | faiss, usearch, or pgvector inside PostgreSQL | search.rs up to a million, hnsw\_rs |

### Decisions around the model

- **Prepared or on request?** Lists made at night are cheap and simple. But the last thing a person did says most about the next one. A good middle: the weights are a day old, the history is fresh, and the product of the two is computed on request.
- **How often to train?** More often than one thinks. In this chapter, a model that has missed the last 1% of the ratings is 6% worse, and one that has missed a tenth is 29% worse (At scale).
- **One goal or many?** Predict each action on its own, and add up with weights that somebody has signed. When the goal changes, only the weights change.
- **How much variety?** Sorting by the chance of a like gives ten times the same. Building the list one item at a time costs little (Theory, result 1).
- **How much exploration?** Give new things a few places, choose them by chance, and record the probability. In the simulation of practice 6, one place in ten cost more than it brought within sixty weeks. It pays when the catalogue changes, and it is the only way to find out what is missing.
- **Say why.** With item weights, the reason comes for free: the known book with the largest weight. “Because you read …” is more honest than “for you”.
- **Let people steer.** “Not interested”, “I have it already”, a reset, and an order by time are features, and also good training data.

### Privacy and law

A list of what somebody has watched is a fingerprint. In the anonymous data of the Netflix Prize, eight ratings with approximate dates were enough to single out 99% of the records, even if two of the eight were wrong (Narayanan and Shmatikov, 2008).

In the European Union, the Digital Services Act has rules for these systems. Online platforms must explain in their terms which main parameters decide the order, and how users can change them (Article 27). The very large ones must offer at least one order that is not based on a profile (Article 38). On December 17, 2026, the Commission fined TikTok 1.91 billion euros for a design that it considers addictive. It named infinite scroll, autoplay, short videos and highly personalised feeds. So the question what a feed does to people is no longer only one of taste.

### Running it

- **The bestseller list runs along** on a small share of the traffic. If the clever list does not beat it any more, somebody is told.
- **Replay yesterday.** Make the lists of yesterday again, with the data of yesterday. If they differ, a feature has looked into the future or a record is missing.
- **Watch the loop, not only the hits:** the share of places that goes to the top 1% of the items, the share of new items, the age of the weights, and how often a list is empty after the filters.
- **Keep a group that never gets the new system.** Tests of two weeks miss habits. After half a year, this group tells what the system is worth (12.16).
- **Check the boring things first.** Books that the reader already owns, that are sold out, or that appear twice annoy more than a weak model.

## [L6] Frontier

Three ideas are changing the large recommenders. Items get names that a model can spell. One model writes the list and replaces the funnel. And language models read what people have done. Most numbers below were measured by companies on their own users, so nobody else can check them, and several sources are preprints. Treat them as claims of their authors.

### Names that a model can spell

For the models of this chapter, a book is a row number. The number says nothing, and a new book starts from nothing. A **semantic ID** is a short row of codes made from what is known about the item. The first code names the nearest of, say, 64 centres (k-means, 12.10). The second one names the nearest centre for what the first leaves over, and so on. So similar items have names that begin alike.

codes.py does this in small, with the book vectors of choices.py and three codes from 0 to 63. Of all pairs of books, 15% belong to the same genre. With the same first code it is 65%, and with the same first two codes 83%. *The Hunger Games* is called 1-54-46, and both of its sequels are called 1-54-23. Such twins are common: only 23% of the books have a name of their own. Real systems make the codes from texts, pictures and sound, so that an item has a name on its first day.

Rajput et al. (2023) built a new kind of recommender on such names. It reads the names of what somebody has chosen, as a language model reads a text, and writes the name of the next item, code by code. There is no index and no list of candidates. The model is the catalogue.

### One model instead of a funnel

| System | What it does | What its makers report |
| --- | --- | --- |
| HSTU, Meta (Zhai et al., 2024) | One sequence model with 1.5 trillion parameters reads the actions of a user | 12.4% better in online tests |
| OneRec, Kuaishou (Zhou et al., 2025) | Writes the next videos directly, without sources and ranker | Answers a quarter of all requests; people stay 0.54% and 1.24% longer in its two apps; running it costs 10.6% of the old system |
| GLIDE, Spotify (D’Amico et al., 2026) | A language model writes the names of podcasts | Up to 5.4% more listening outside of old habits, up to 14.3% more new shows found |
| GenRec, Netflix (Li et al., 2026) | A language model reads the history as text instead of thousands of features | Better in an online test, without figures |

Half a percent looks small, but the systems that were replaced had been tuned for years. The other gain is simplicity: one model to train and to serve, instead of dozens that wait for each other. The price is control. A funnel can be opened and inspected at every step. A model that writes has to be stopped from naming what is sold out, blocked or does not exist.

### Are the new methods better?

On public data, the answer is sobering. Ferrari Dacrema, Boglio, Cremonesi and Jannach (2021) tried to repeat neural recommenders from leading conferences of the years 2015 to 2018. Twelve could be repeated. Eleven of these can be beaten by simple methods, such as neighbours, if their settings are tuned with the same care. An update of December 2026 has the title “Keep Defeating Defaults?”. According to its summary, only one of seven newer methods reliably beats the tuned simple ones. And a study that compared designs of semantic IDs found none that is best everywhere (Chen et al., 2026).

Both sides can be right. The companies have billions of examples, and users who react to the list. Public data have some million rows, and often a test that lets the model see the future. This chapter points to a third answer: the model matters less than what is asked of it. Asking for the next books doubled the score, the second stage added 15 to 17%, and the choice between three rankers moved it by 2%.

### How much fits into one vector?

Theory, result 7 says that 2k numbers per book are enough for every list of k books, in exact arithmetic. Weller et al. (2026) look from the other side. For vectors of a given length, there are always combinations of documents that no question can bring to the top together. This happens with pairs already, and even if the vectors are fitted directly to the test. On a data set built this way, with very simple questions, the best models for text search fail. The ways out are familiar: several vectors per item, words next to vectors, or a second stage that looks at each pair.

### What a feed does to people

Experiments with real users have begun to answer this question:

- **In order of time** (Guess et al., 2023). During the American election of 2020, some users of Facebook and Instagram agreed to get their feed in order of time. They spent much less time there and saw more political and more untrustworthy content. Their attitudes did not change measurably within three months.
- **Less hostility** (Piccardi et al., 2025). For ten days, a language model re-sorted the feeds of 1,256 people on X while they read. Showing them less hostility against the other party, or more, moved their feelings towards it by more than 2 points on a scale of 100.
- **A feed built by researchers** (Brady et al., 2026). 2,000 people used it for eight weeks. Ranking by expected reactions showed more emotional and moralising posts about groups than the order of time, without making people more active. A version that limits the influence of extreme users showed fewer of them, and people enjoyed it as much.

So the order has effects, they can be measured, and expected reactions are not the only goal that can be programmed.

### Open questions

- How does a new item find its first readers if the model writes only what it has seen? In one test of the second version of OneRec, comments rose by 29.2%, and in one group the views of new videos fell by 44.7% (as reported by MarkTechPost, December 2, 2026).
- How do you test a model on old data if it proposes what nobody was shown?
- How should a list be chosen in order to learn something about a person, and not only to please? The best paper of the RecSys conference of 2026 is about this (Nemirovsky et al., 2026).
- Who sets the weights of a feed, and can the people who read it change them?

## Summary

### Key results

- Lists of who has chosen what are enough to sort books by genre, without opening one of them.
- Predicting stars and making a list are different tasks. The books with the highest predicted stars make a worse list than the bestsellers.
- Vectors sum up a taste. A weight for every pair of books also knows that volume four comes after volume three.
- The test decides who wins. With ratings hidden at random, item regression is far ahead of the bestsellers. With the future hidden, it falls behind them.
- Asking for the next books, and not for the missing ones, doubles the score with the same kind of model.
- The best score can belong to the dullest lists. Counting less of what everybody reads costs 2% and shows twice as many books.
- A second stage gains through facts about the pair, such as an author whom the reader knows. The choice of the loss hardly matters.
- Clicks say what was seen as much as what was liked. Record every showing, with its place and its probability.
- A system that learns from its own lists gets stuck if it does not know what it has shown.
- A new reader needs two or three favourites, a new item needs a description.
- Weights get old quickly. A history can be used at once.
- Looking at a million items takes some milliseconds. An index can wait.

### Numbers from this chapter

| Result | Value | Source |
| --- | --- | --- |
| Ten nearest books of the same genre | 73%, by chance 16% | first\_picture.py |
| Error of predicted stars, hidden at random | 0.991 with the mean, 0.853 with offsets, 0.825 with vectors | predict\_stars.py |
| Item regression, hidden at random | NDCG 0.3346, the bestsellers 0.0572 | three\_tests.py |
| Item regression, after one moment | 0.0504, the bestsellers of the last 1% 0.0611 | three\_tests.py |
| Next books, after one moment | 0.1235, with 0.89 hits per list | details.py |
| Next books without the constant | 0.1205, with 2,630 different books instead of 1,190 | example.py |
| Second stage | 0.1417 to 0.1451; without author and series 0.1233 | two\_stages.py |
| Gain of the second stage, promised and real | 27% for other readers in the same weeks, 15% for the weeks after | two\_stages.py |
| A reader with 0, 3 or all books known | 0.0535, 0.0673, 0.1188 | new\_readers.py |
| A new book, 1,000 of 52,299 readers told | 29.6% of its later readers, by chance 1.9% | new\_books.py |
| Learning from its own lists | 24.3% with picks only, 58.8% with showings, 63.6% if the truth is known | feedback\_loop.py |
| Order learned from a million visits | 0.920 from plain clicks, 0.999 after the correction | clicks.py |
| Always the best so far | The worse of two books wins for good in 40% of the cases | greedy.py |
| One liked book among 100 random ones | Factorization 0.354, next books 0.352; among all books 0.018 and 0.042 | sampled.py |
| Factorization from ten random starts | Always the same loss; from six numbers on, that of the convex problem | one\_minimum.py |
| Weights that missed the last 1%, or a tenth | 6% and 29% worse | aging.py |
| Training on 5.4 million ratings | Neighbours 0.7 s and factorization 9 to 11 s in Rust, item regression 11 to 13 s in SciPy | recommend-rs, timings.py |
| The best ten of a million books | 18–25 ms; 2.1–2.8 ms for each of 100 readers at once | recommend-rs |

### Formula sheet

| Concept | Formula |
| --- | --- |
| Offsets | r̂ = μ + b\_u + b\_i, with b = Σy/(n + λ) |
| Cosine of two books | n\_ij/√(n\_i n\_j) |
| Vector of a reader | p = (Σ\_known qqᵀ + α Σ\_all qqᵀ + λI)⁻¹ Σ\_known q |
| Item regression | P = (XᵀX + λI)⁻¹, B\_ij = −P\_ij/P\_jj, B\_jj = 0 |
| Next books | B = (XᵀX − n x̄ᵀx̄ + λI)⁻¹(XᵀY − n x̄ᵀȳ), c = ȳ − x̄B |
| NDCG | Sum of 1/log₂(place + 1) over the hits, divided by the best possible sum |
| Pairwise loss | ln(1 + exp(s\_j − s\_i)), with the pull 1/(1 + exp(s\_i − s\_j)) |
| LambdaRank | The pull times the change of NDCG if the two swapped places |
| Clicks | P(click) = l · a; click/l has the mean a and the variance a(1/l − a) |
| Penalty on vectors | min ½(\|P\|² + \|Q\|²) over PQᵀ = X is the sum of the singular values of X |
| Free numbers in a table of rank r | r(m + n − r) |
| Largest product as the nearest vector | q′ = (q, √(M² − \|q\|²)), p′ = (p, 0) |
| Place among s random others | Binomial, with the mean s · r/N for r better ones among N |

### Glossary

| Term | Meaning |
| --- | --- |
| Collaborative filtering | Recommending by what other people chose, without looking at the content |
| Explicit, implicit feedback | What people say (stars), and what they do (choices) |
| Offset, bias | What one reader or one book adds to every rating |
| Matrix factorization | A short vector for every reader and every item, compared by their product |
| Alternating least squares | Solving for the readers with fixed items, then for the items, and so on |
| Item regression, EASE | Every item as a weighted sum of the others |
| Learning to rank | Training for the order of a list and not for single values |
| NDCG | The value of a list, with more weight on the first places; 1 is the best possible |
| First stage, candidates | The few hundred items that a cheap model picks for a closer look |
| Ranker, second stage | The careful model that orders the candidates |
| Cold start | A new reader or item without any history |
| Propensity | The probability that something was seen |
| Exploration | Showing something in order to learn about it |
| Feedback loop | A system that learns from what it has shown itself |
| Leak | A feature that was not known when the list was made |
| Index | A structure that finds near vectors without looking at all of them |
| Two towers | Two networks that turn a reader and an item into vectors |
| Semantic ID | A short row of codes as the name of an item; similar items begin alike |

### Cheat sheet

| Situation | What to do |
| --- | --- |
| Before anything else | Show the bestsellers of the last days, and record what is shown |
| Which test? | Hide everything after one moment |
| Up to some ten thousand items | A regression for the next period |
| More items | Vectors, and a look at all of them; an index for many millions |
| All lists look the same | Count less of the constant |
| Many facts about readers and items | A second stage with boosted trees, and features as they were at that time |
| Little is known about a reader | Train on short histories, ask for favourites |
| A new item | Borrow the weights of similar ones, and give it some places |
| Learning from clicks | Shuffle the list for a few visitors, divide by the chance of a look |
| A paper promises 20% more | Which test, which opponents, how were they tuned, ranked among how many? |
| After the launch | Keep a group with the plain list and compare |

## Exercises

Eighteen exercises, three per level. The numbers in the answer sketches are printed by exercises\_check.py in the [code bundle](code/).

**L1: concepts**

1. A shop shows “other customers also bought” under every article. Batteries appear under almost everything. Why, and what can be done?
2. A film service finds that documentaries get 4.4 stars on average and comedies 3.5. It now recommends documentaries to everybody. What will happen?
3. A new list brings 40% more clicks. The sales of the shop stay the same. How can that be, and what should have been measured?

**L2: computing**

4. Two books have 100 and 400 readers, 60 of them in common. A third book has 10,000 readers, among them all 100 readers of the first. Which of the two is closer to the first book, by the cosine?
5. A reader would like three books. One list of ten has hits at places 1 and 5, another at places 2 and 3. Which one has the better NDCG?
6. Three books have the vectors (1, 0), (1, 1) and (0, 1). A reader knows the first two. With α = 0.5 and a penalty of 0.5, find the vector of the reader and the score of the third book.

**L3: deriving and building**

7. With a penalty of 5, how many ratings does a book need until its offset reaches 90% of its plain mean? What happens to a book with one rating of 5 stars, if the mean is 3.9?
8. What becomes of item regression if the penalty gets very large? Use (G + λI)⁻¹ ≈ I/λ − G/λ².
9. Closeness can be the number of common readers, the same divided by the readers of the known book, or the cosine. Build the three neighbour methods and compare them in the usual test.

**L4: proving and estimating**

10. At places 1 and 2 stand books with the chances 20% and 30%. How much expected DCG is lost against the right order? Where would the same mistake cost least?
11. A liked book stands at place 101 of 10,001, another one at place 1,001. With which probability does each of them land among the best ten, if it is ranked against 100 random others?
12. A book is liked by 10% of those who look at it. How many showings are needed to know this to within one percentage point (one standard error), at a place that everybody looks at, and at one that 5% look at?

**L5: designing**

13. A shop has 200,000 articles and five million customers. Which models of this chapter can you train on a machine with 64 GB of memory? Estimate memory and time from the runs with 10,000 books.
14. On a market for second-hand things, every article exists once and is gone when it is sold. What of this chapter still works?
15. The editors of a news site say that since the new feed, everybody reads the same three topics. The dashboard says that clicks have risen by 12%. How do you find out who is right, and what do you change?

**L6: researching**

16. Generative recommenders call every item by a short row of codes, each from 0 to 255. If the codes were given by lot, how many of ten million items would share their name with another one, for three codes and for four?
17. Let the regression of practice 2 predict every book that is rated in the next period, not only the liked ones. What changes?
18. Give item regression only the newest half, quarter or tenth of the known ratings, and test it after one moment. Is forgetting good?

### Answer sketches

**1.** Everybody buys batteries, so they have many common buyers with everything. Divide by how often each article is bought, as the cosine does. Better still, ask what is bought more often than expected.

**2.** Documentaries are watched by people who like them, so their stars are high. Stars say how good a film was for those who chose it. Most people will ignore the new list. Predict the choice, not the stars.

**3.** People may click more and buy the same, or buy from the list what they would have bought anyway. Clicks on the list are easy to raise at the cost of the rest of the page. Compare the total sales of customers with and without the new list (12.16).

**4.** 60/√(100 · 400) = 0.3 against 100/√(100 · 10,000) = 0.1. The second book is closer, although it has fewer readers in common.

**5.** (1 + 0.387)/2.131 = 0.651 against (0.631 + 0.5)/2.131 = 0.531. The first place is worth a lot.

**6.** The matrix is ((3.5, 1.5), (1.5, 2.5)) and the right side (2, 1). So p = (0.538, 0.077), and the third book gets 0.077. The known ones get 0.538 and 0.615.

**7.** n/(n + 5) = 0.9 gives n = 45. With one rating of 5 stars, the offset is (5 − 3.9)/6 = 0.18. The model predicts 4.08 stars and not 5.

**8.** B\_ij = −P\_ij/P\_jj → G\_ij/λ. The weights become the numbers of common readers, up to a factor that does not change the order. So the penalty leads from a careful regression to the crudest neighbour method.

**9.** NDCG is 0.1245 for common readers, 0.2515 when divided by the readers of the known book, and 0.2314 for the cosine. Plain counts make the bestsellers the neighbours of every book. The second way has a meaning: which share of the readers of the known book also reads this one?

**10.** 0.1 · (1 − 0.631) = 0.0369. At the bottom of the list it costs least, because neighbouring places are worth nearly the same there. Below place ten it costs nothing.

**11.** The number of better books among the 100 is binomial with means 1 and 10. At most nine may be better. That happens with 100.0% and 45.1%. In a real list, both are useless.

**12.** The variance of clicks divided by looks is a(1/l − a), and it is divided by the number of showings. That gives 900 showings and 19,900.

**13.** Item regression needs a table of 200,000² numbers, 160 GB, and with 20³ times the work about 27 hours. Factorization with 64 numbers needs 1.3 GB for the vectors, and its time grows with the number of purchases. So: factorization or a network for all articles, and a regression for the few thousand that sell most.

**14.** Nothing that needs a column per article: every article is new until it is gone. What works is content. Describe an article by its text, picture, category and price, and a customer by what he or she has looked at. The neighbours of the last article come from content too, and the ranker of practice 3 works with features such as “price against what this customer usually pays”. Show new articles to a few people first, and be quick: the list of an hour ago is full of things that are sold.

**16.** Three codes give 16.8 million names, and 44.9% of the items share theirs. Four codes give 4.3 billion, and 0.23% do. Learned codes are not spread evenly, so it is worse in practice, and many systems add a last number that only tells twins apart.

**17.** NDCG falls from 0.1235 to 0.1171. Ratings of 1 to 3 stars are also choices, but not the ones we want more of. The model learns the target that it is given.

**18.** Yes, if it is the only thing one does: 0.0504 with everything, 0.0537 with the newest half, 0.0581 with a quarter and 0.0618 with a tenth. The regression of practice 2 reaches 0.1235, because it does not forget. It uses old ratings to know the reader, and only the newest ones to know what people read now.

### Unsolved exercises

Exercise 15 has no sketch; practice 6 and the part on running a system have what you need. Three more to try: give the regression of practice 2 a second table with the books that were known but disliked; let the simulated readers of practice 6 change their taste slowly, and see which system keeps up; and take a list that you use every day, write down for a week which of its entries you already knew, and ask what it was built to maximise.

## Interview questions

Typical questions by level, with the points a strong answer makes.

### L2: junior

**What is the difference between explicit and implicit feedback?** Explicit feedback is what people say, for example stars. Implicit feedback is what they do: read, buy, click. There is far more of it, but it has no clear “no”. A book that nobody chose may be unknown and not disliked. So a model for choices looks at all pairs and gives the empty ones a small weight. And predicting stars is a different task from recommending. In this chapter, the ten books with the highest predicted stars made a worse list than the bestsellers.

**How does matrix factorization work?** Every reader and every book gets a short vector, and the inner product of two vectors says how well they match. With the books fixed, the best vector of a reader is a small least-squares problem, and the other way round, so I switch between the two. The whole table never has to be written down, because the part for the empty entries is the same for every reader. A new reader gets a vector from one such problem, without any training.

**How do you judge a list?** With NDCG, which counts hits and gives the first places more weight, and with hits per list, because everybody understands them. I hide everything after one moment and learn only from what came before. And I always show the list of the current bestsellers next to it. It is a strong opponent, and it costs one line of code.

### L3: mid-level

**Offline, your model is six times as good as the bestsellers. Online, nothing changes. What happened?** Most likely, the test hid ratings at random. Then the model sees the future, and its hits are gaps in series that the reader has finished long ago. In this chapter, the same model was 5.9 times as good as the bestsellers in that test, and worse than the current bestsellers when everything after one moment was hidden. The second suspect is a feature that was computed later than the list. The third is that people would have bought these things anyway.

**A new user signs up. What do you show?** The current bestsellers, then I ask for two or three favourites. With three known books, a list has come a fifth of the way from knowing nothing to knowing everything. I train the model for short histories as well, because five known books mean something else for a new user than for an old one.

**And a new article?** It has no column in the table, so I use its content. I borrow the weights of similar articles until it has data of its own, and I add the readers of the same author. In our example, that finds 30% of the later readers among 1,000 of 52,000, and chance finds 2%. I also give new articles a few places, or they will never get any data.

**Why two stages?** Because a careful model cannot look at ten thousand books for every reader. A cheap one finds a hundred, a careful one orders them. The careful one can use facts about the pair: the next volume of a series, an author whom the reader loves. In this chapter, that added 15 to 17%, and nothing was gained without these features. I measure the first stage by how much it finds, because nobody can bring back what it misses.

### L4: senior

**Why are clicks a biased label, and what do you do?** People click what they see, and they see what stands on top. The number of clicks is the chance of a look times the chance of a like. I estimate the chance of a look by shuffling the list for a small share of the visitors, and divide by it. The result is right on average but noisier. With 1,000 visits, the biased order was better in our simulation, with 100,000 the corrected one. For places that nobody looks at, no formula helps.

**Explain LambdaMART. Do you need it?** Boosted trees whose gradient looks at pairs. For a liked and another book, the pull is the probability of the wrong order times the change of NDCG if the two were swapped. So the model works on the top of the list. In theory, sorting by the right probabilities is already the best order. In our data, a logistic loss was as good. I would start with probabilities, because they can also be added up with weights, compared and checked.

**A paper ranks every hidden book against 100 random ones. Is that a problem?** Yes. Among 100 others, a book at place 101 of 10,000 almost always lands in the top ten. So the score measures who stands well in the middle. In our data, matrix factorization wins with 100 random books, and with all books the regression for the next period is more than twice as good. If the full ranking is too slow, I take fewer readers.

**Item regression or matrix factorization?** For up to some ten thousand items, the regression: one solve, one penalty, and a weight for every pair. It can say that volume four follows volume three, and 64 numbers per book cannot. For a million items, its table does not fit into memory. Then I take vectors and an index, and keep the regression for the items that matter most.

### L5: staff and principal

**Design the recommendations of a shop with ten million articles.** I ask first what counts: orders, profit, customers who come back, and what must not get worse. Then a funnel. Several cheap sources find some hundred candidates: vectors with an index, neighbours of the last articles, new things, current bestsellers. Filters remove what is sold out or already owned. A ranker predicts the chance of each action, and a weighted sum that somebody has signed makes one number of them. The last step takes care of variety and gives a place to something new. Everything that is shown is recorded with its place, its version and its probability. On the first day, I would launch the bestseller list with this record, because every later step learns from it.

**The system has been running for two years, and the lists get narrower. Why, and what do you do?** It learns from its own lists. What it shows gets clicks, and what it does not show looks unwanted. I check whether showings are recorded and used. In our simulation, that alone raised the share of good suggestions from 24 to 59%. Then I give a few places to things drawn by lot, and record the probability. I watch how many items fill 80% of the places. And I keep a group that gets the plain list, to see what all this is worth.

**The board wants people to spend more time in the app. What do you say?** That it can be done, and that it is a decision about people and not only about models. A feed gives what it is paid for. If time is the only goal, it finds whatever keeps people from leaving. I propose to predict each action on its own, to put weights on satisfaction as well (“not interested”, returns, surveys, coming back next week), and to name two numbers that must not get worse. I offer an order without a profile, which very large platforms in the European Union must have in any case. And I would mention the fine of 1.91 billion euros that TikTok got in December 2026 for a design that the Commission found addictive.

## Further reading

One recommendation per need, then everything else this chapter cites. Entries with a linked DOI were checked in PubMed.

| Source | Why read it | Level |
| --- | --- | --- |
| Falk, *Practical Recommender Systems*, Manning, 2019 | The whole subject in plain words, with one example that grows | L1 |
| Koren, Bell and Volinsky, “Matrix factorization techniques for recommender systems”, Computer 42(8):30–37, 2009 | The classic introduction, by winners of the Netflix Prize | L2 |
| Aggarwal, *Recommender Systems: The Textbook*, Springer, 2016 | All classical methods in one place | L2 |
| Steck, “Embarrassingly shallow autoencoders for sparse data”, The Web Conference, 2019 (arXiv:1905.03375) | Item regression, short and clear | L3 |
| Covington, Adams and Sargin, “Deep neural networks for YouTube recommendations”, RecSys, 2016 | Two stages at a large scale, and why to predict the next video | L3 |
| Rendle, Krichene, Zhang and Koren, “Revisiting the performance of iALS on item recommendation benchmarks”, RecSys, 2022 (arXiv:2110.14037) | How far an old model goes when it is tuned | L3 |
| Krichene and Rendle, “On sampled metrics for item recommendation”, KDD, 2020 | Why a test with 100 random items misleads | L4 |
| Joachims, Swaminathan and Schnabel, “Unbiased learning-to-rank with biased feedback”, WSDM, 2017 (arXiv:1608.04468) | Learning from clicks, with the proof | L4 |
| The code of the feed of X, github.com/xai-org/x-algorithm, 2026 | A complete system that one can read | L5 |
| Ferrari Dacrema, Boglio, Cremonesi and Jannach, “A troubling analysis of reproducibility and progress in recommender systems research”, ACM Transactions on Information Systems 39(2), article 20, 2021 (arXiv:1911.07698) | How weak opponents make progress look large | L5 |
| Rajput et al., “Recommender systems with generative retrieval”, NeurIPS, 2023 (arXiv:2305.05065) | The idea of semantic IDs | L6 |
| Weller, Boratko, Naim and Lee, “On the theoretical limitations of embedding-based retrieval”, ICLR, 2026 (arXiv:2508.21038) | What one vector per item cannot do | L6 |

Also cited:

- **Neighbours, regressions and vectors.** Ning and Karypis, “SLIM: sparse linear methods for top-N recommender systems”, ICDM, 2011; Hu, Koren and Volinsky, “Collaborative filtering for implicit feedback datasets”, ICDM, 2008.
- **Low rank.** Srebro, Rennie and Jaakkola, “Maximum-margin matrix factorization”, Advances in Neural Information Processing Systems 17, 2005; Candès and Recht, “Exact matrix completion via convex optimization”, Foundations of Computational Mathematics 9:717–772, 2009; Mazumder, Hastie and Tibshirani, “Spectral regularization algorithms for learning large incomplete matrices”, Journal of Machine Learning Research 11:2287–2322, 2010; Haeffele and Vidal, “Structured low-rank matrix factorization: global optimality, algorithms, and applications”, IEEE Transactions on Pattern Analysis and Machine Intelligence 42(6):1468–1482, 2020, [DOI](https://doi.org/10.1109/TPAMI.2019.2900306).
- **Lists.** Robertson, “The probability ranking principle in IR”, Journal of Documentation 33(4):294–304, 1977; Nemhauser, Wolsey and Fisher, “An analysis of approximations for maximizing submodular set functions – I”, Mathematical Programming 14:265–294, 1978; Järvelin and Kekäläinen, “Cumulated gain-based evaluation of IR techniques”, ACM Transactions on Information Systems 20(4):422–446, 2002; Rendle, Freudenthaler, Gantner and Schmidt-Thieme, “BPR: Bayesian personalized ranking from implicit feedback”, UAI, 2009; Burges, “From RankNet to LambdaRank to LambdaMART: an overview”, Microsoft Research, MSR-TR-2010-82, 2010.
- **Search.** Bachrach et al., “Speeding up the Xbox recommender system using a Euclidean transformation for inner-product spaces”, RecSys, 2014; Malkov and Yashunin, “Efficient and robust approximate nearest neighbor search using hierarchical navigable small world graphs”, IEEE Transactions on Pattern Analysis and Machine Intelligence 42(4):824–836, 2020, [DOI](https://doi.org/10.1109/TPAMI.2018.2889473).
- **People and law.** Narayanan and Shmatikov, “Robust de-anonymization of large sparse datasets”, IEEE Symposium on Security and Privacy, 2008; Guess et al., “How do social media feed algorithms affect attitudes and behavior in an election campaign?”, Science 381(6656):398–404, 2023, with corrections of 2024 and 2026, [DOI](https://doi.org/10.1126/science.abp9364); Piccardi et al., “Reranking partisan animosity in algorithmic social media feeds alters affective polarization”, Science 390(6776):eadu5584, 2025, [DOI](https://doi.org/10.1126/science.adu5584); Brady et al., “Redesigning algorithms to intervene on social norm misperceptions during a national election”, Nature 655(8124):942–956, 2026, [DOI](https://doi.org/10.1038/s41586-026-10536-1); Regulation (EU) 2022/2065 (Digital Services Act), Articles 27 and 38; the press release of the European Commission on TikTok of December 17, 2026.
- **Frontier.** Zhai et al., “Actions speak louder than words: trillion-parameter sequential transducers for generative recommendations”, ICML, 2024 (arXiv:2402.17152); Zhou et al., “OneRec technical report”, arXiv:2506.13695, 2025; D’Amico et al. on GLIDE at Spotify, arXiv:2603.17540, 2026; Li et al. on GenRec at Netflix, arXiv:2608.10257, 2026; Chen et al. on the reproducibility of semantic IDs, SIGIR-AP, 2026 (arXiv:2609.24430); “Keep Defeating Defaults? An Update to a Worrying Analysis of Reproducibility and Progress in Recommender Systems”, arXiv:2612.20728, 2026; Nemirovsky, Khokher, Jois, Zagha and Delgado, “There’s something about you: epistemic recommendation for latent interest discovery”, RecSys, 2026; MarkTechPost on generative recommenders, December 2, 2026.
- **Data and programs.** goodbooks-10k by Zygmunt Zając (github.com/zygmuntz/goodbooks-10k, CC BY-SA 4.0); LensKit 2026.6.0, implicit 0.7.3, XGBoost 3.5.0 and scikit-learn 1.10.0.

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.13 Time series](../13-time-series/README.md) · [12.15 Anomaly detection →](../15-anomaly-detection/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
