"""Chapter 3.7: the ride comments of chapter 3.5, as a module the labeling programs share."""

import numpy as np
import polars as pl

GOOD = ["great", "friendly", "clean", "smooth", "quick", "polite"]
BAD = ["late", "rude", "dirty", "detour", "slow", "loud"]
FILLER = ["the", "driver", "car", "ride", "was", "trip", "very", "and", "a", "to"]
FILLER += ["airport", "centre", "music"]


def make_comments(n_rows: int = 40_000, seed: int = 11) -> tuple[list[str], np.ndarray]:
    """One comment per rated ride, written from its rating; returns the texts and ratings."""
    rng = np.random.default_rng(seed)
    ratings = (
        pl.read_parquet("data/rides.parquet", columns=["rating"], n_rows=n_rows)
        .drop_nulls()["rating"]
        .to_numpy()
    )
    texts = []
    for rating in ratings:
        words = list(rng.choice(FILLER, size=rng.integers(3, 7)))
        p_good = (int(rating) - 1) / 4
        for _ in range(rng.integers(1, 3)):
            happy = rng.random() < p_good
            if rng.random() < 0.4:
                words += ["not", rng.choice(BAD if happy else GOOD)]
            else:
                words.append(rng.choice(GOOD if happy else BAD))
        texts.append(" ".join(words))
    return texts, ratings
