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
