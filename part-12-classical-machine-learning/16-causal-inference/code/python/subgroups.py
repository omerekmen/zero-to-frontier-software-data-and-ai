"""The best group in a table of many. The e-mail about men's clothes is looked at in more and
more groups. The best one is chosen on one half of the customers and looked at again on the
other."""

import itertools

import numpy as np

import data

rows = data.emails()
rows = rows[rows["mail"].isin(["men", "none"])].reset_index(drop=True)
y, treated = rows["visit"].to_numpy(float), (rows["mail"] == "men").to_numpy()
cuts = {
    "recency": rows["recency"].to_numpy(),
    "history": rows["history_segment"].str[0].astype(int).to_numpy(),
    "channel": rows["channel"].astype("category").cat.codes.to_numpy(),
    "place": rows["zip_code"].astype("category").cat.codes.to_numpy(),
    "bought": rows["bought"].astype("category").cat.codes.to_numpy(),
    "newbie": rows["newbie"].to_numpy(),
}


def effects(codes: np.ndarray, part: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The effect in every group, and the smaller of its two counts."""
    size = codes.max() + 1
    sums = [
        np.bincount(codes[k], y[k], size) for k in (part & treated, part & ~treated)
    ]
    counts = [
        np.bincount(codes[k], minlength=size) for k in (part & treated, part & ~treated)
    ]
    a, b = (s / np.maximum(c, 1) for s, c in zip(sums, counts, strict=True))
    return a - b, np.minimum(*counts)


whole = y[treated].mean() - y[~treated].mean()
print(f"effect on everybody: {100 * whole:+.1f} visits per 100 customers")
print(
    "columns   groups with 50 or more   best group   the same group in the other half"
)
for depth in (1, 2, 3):
    found = []
    for r in range(50):
        half = np.random.default_rng(r).random(len(y)) < 0.5
        first, again, number = -1.0, 0.0, 0
        for names in itertools.combinations(cuts, depth):
            codes = np.ravel_multi_index(
                [cuts[n] for n in names], [cuts[n].max() + 1 for n in names]
            )
            here, size = effects(codes, half)
            there, other = effects(codes, ~half)
            good = (size >= 50) & (other >= 25)
            number += int(good.sum())
            best = np.where(good, here, -1).argmax()
            if here[best] > first and good[best]:
                first, again = here[best], there[best]
        found.append((number, 100 * first, 100 * again))
    n, a, b = np.mean(found, axis=0)
    print(f"  {depth:5}{n:25.0f}{a:13.1f}{b:35.1f}")
