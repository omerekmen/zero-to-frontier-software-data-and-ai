"""The models from scratch against scikit-learn and LensKit."""

import warnings

import numpy as np
import pandas as pd
from lenskit.als import ImplicitMFScorer
from lenskit.data import from_interactions_df
from lenskit.knn import EASEScorer
from scipy.sparse import csr_array
from sklearn.linear_model import Ridge
from sklearn.metrics import ndcg_score
from threadpoolctl import threadpool_limits

from choices import best_vectors, factorize, loss
from data import BOOKS, USERS, ratings
from ease import item_weights
from lists import GAIN, at_random, best, found, ndcg, summary
from neighbours import cosines
from stars import fit_offsets

type Array = np.ndarray


def main() -> None:
    warnings.filterwarnings("ignore")
    everything = ratings()
    small = everything.where((everything.user < 3000) & (everything.book < 1000))
    seen = small.matrix()[:3000, :1000]
    dense = seen.toarray()
    print(f"A part of the data: 3,000 readers, 1,000 books, {len(small):,} ratings")

    model = fit_offsets(small, rounds=500)
    rows = np.arange(len(small))
    columns = np.concatenate([small.user, 3000 + small.book])
    design = csr_array((np.ones(2 * len(small)), (np.tile(rows, 2), columns)))
    ridge = Ridge(alpha=5.0, fit_intercept=False, solver="cholesky")
    ridge.fit(design, small.stars - model.mean)
    gap = np.abs(np.append(model.reader[:3000], model.book[:1000]) - ridge.coef_).max()
    print(f"Offsets against ridge regression on 4,000 columns: largest gap {gap:.1e}")

    close = cosines(seen, keep=1000).toarray()
    size = np.maximum(np.linalg.norm(dense, axis=0), 1)
    exact = dense.T @ dense / np.outer(size, size)
    np.fill_diagonal(exact, 0)
    print(f"Cosines against their definition: {np.abs(close - exact).max():.1e}")

    weights = item_weights(seen, 100.0)
    others = np.arange(1000) != 7
    one = Ridge(alpha=100.0, fit_intercept=False).fit(dense[:, others], dense[:, 7])
    gap = np.abs(weights[others, 7] - one.coef_).max()
    print(
        f"Item regression, one book against ridge regression on the others: {gap:.1e}"
    )
    table = pd.DataFrame({"user_id": small.user, "item_id": small.book})
    ease = EASEScorer(regularization=100)
    ease.train(from_interactions_df(table))
    ids = np.asarray(ease.items.ids(), dtype=int)
    gap = np.abs(weights[np.ix_(ids, ids)] - ease.weights).max()
    print(f"  all weights against LensKit's EASE: {gap:.1e}")

    rng = np.random.default_rng(0)
    books = rng.normal(0, 0.1, (1000, 8))
    first, last = [], []
    for sweep in range(8):
        readers = best_vectors(seen, books, 0.3, 0.003)
        first.append(loss(seen, readers, books, 0.3, 0.003))
        if sweep == 0:
            weight = np.sqrt(0.3 + dense[5])
            strength = np.sqrt(0.003 * (dense[5].sum() + 0.3 * 1000))
            system = np.vstack([weight[:, None] * books, strength * np.eye(8)])
            target = np.append(dense[5] / weight, np.zeros(8))
            direct = np.linalg.lstsq(system, target)[0]
            gap = np.abs(direct - readers[5]).max()
        books = best_vectors(seen.T.tocsr(), readers, 0.3, 0.003)
        last.append(loss(seen, readers, books, 0.3, 0.003))
    falls = np.all(np.diff(np.stack([first, last], 1).ravel()) < 0)
    print(f"Factorization, a reader against a dense least-squares problem: {gap:.1e}")
    print(f"  the loss falls in each of the 16 half sweeps: {falls}")

    test = at_random(everything)
    pop = np.bincount(test.known.book, minlength=BOOKS)
    lists = best(lambda u: np.tile(pop, (len(u), 1)), test)
    hits, first_readers = found(lists, test), test.readers[:500]
    full = np.zeros((500, BOOKS))
    full[test.seen[first_readers].toarray() == 0] = 1
    scores = np.where(full > 0, pop, -1) + 1e-6 * np.arange(BOOKS)[::-1]
    liked = test.liked[first_readers].toarray()
    ours = ndcg(lists, test)[:500].mean()
    theirs = ndcg_score(liked, scores, k=10)
    print(f"NDCG, 500 readers: {ours:.6f}, scikit-learn {theirs:.6f}", end="")
    print(f"   ({hits[:500].sum()} hits, first place worth {GAIN[0]:.0f})")

    print("All data, hidden at random, 64 numbers per vector")
    with threadpool_limits(1):
        readers, vectors = factorize(test.seen, 64)
    print("  from scratch", summary(best(lambda u: readers[u] @ vectors.T, test), test))
    table = pd.DataFrame({"user_id": test.known.user, "item_id": test.known.book})
    library = ImplicitMFScorer(
        embedding_size=64, epochs=8, weight=1 / 0.3, regularization=70.0
    )
    library.train(from_interactions_df(table))
    assert library.users is not None and library.items is not None
    theirs_u, theirs_b = np.zeros((USERS, 64)), np.zeros((BOOKS, 64))
    theirs_u[np.asarray(library.users.ids(), int)] = library.user_embeddings
    theirs_b[np.asarray(library.items.ids(), int)] = library.item_embeddings
    print(
        "  LensKit     ", summary(best(lambda u: theirs_u[u] @ theirs_b.T, test), test)
    )


if __name__ == "__main__":
    main()
