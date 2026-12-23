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
