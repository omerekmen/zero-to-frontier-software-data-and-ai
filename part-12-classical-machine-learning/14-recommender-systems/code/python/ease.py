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
