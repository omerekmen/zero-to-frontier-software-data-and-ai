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
