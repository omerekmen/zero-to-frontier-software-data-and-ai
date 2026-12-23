"""The numbers of the worked example, computed as in the text."""

import numpy as np

np.set_printoptions(precision=3, suppress=True)

print("1. Stars from offsets")
stars = np.array([[5, 4, np.nan, 2], [4, np.nan, 3, 1], [np.nan, 5, 4, np.nan]])
mean = np.nanmean(stars)
known = ~np.isnan(stars)
book = np.nansum(stars - mean, axis=0) / (known.sum(0) + 1)
reader = np.nansum(stars - mean - book, axis=1) / (known.sum(1) + 1)
print(f"  mean {mean:.3f}, books {book}, readers {reader}")
print(f"  first reader, third book: {mean + reader[0] + book[2]:.2f}")
print(f"  third reader, fourth book: {mean + reader[2] + book[3]:.2f}")

print("2. Neighbours: who read which of three books")
seen = np.array([[1, 0, 0], [1, 1, 0], [1, 1, 0], [0, 1, 1], [0, 1, 1], [0, 0, 1]])
common = seen.T @ seen
size = common.diagonal()
print(
    f"  common readers\n{common}\n  cosines\n{common / np.sqrt(np.outer(size, size))}"
)

print("3. The same table, item regression with penalty 1")
gram = common + np.eye(3)
inverse = np.linalg.inv(gram)
weights = -inverse / inverse.diagonal()
np.fill_diagonal(weights, 0)
print(f"  inverse times 48\n{48 * inverse}\n  weights\n{weights}")
for books in ([1, 1, 0], [0, 1, 0]):
    print(
        f"  a reader of {books} gets for the third book: {np.array(books) @ weights[:, 2]:.2f}"
    )

print("4. Matrix factorization with one number per book")
q, alpha, penalty = np.array([1.0, 0.8, -0.5, 0.1]), 0.1, 0.1
for books in ([0, 1], [0, 1, 2]):
    own = q[books]
    p = own.sum() / (alpha * q @ q + own @ own + penalty)
    print(
        f"  sum {own.sum():.2f}, squares {own @ own:.2f}, all {q @ q:.2f}: p = {p:.3f}",
        end="",
    )
    print(f", scores {p * q}")

print("5. What a list is worth")
gain = 1 / np.log2(np.arange(2, 7))
liked = np.array([0, 1, 0, 1, 0])
ideal = gain[:3].sum()
print(
    f"  gains {gain}, list {liked @ gain:.3f}, ideal {ideal:.3f}, NDCG {liked @ gain / ideal:.3f}"
)
print(f"  swap places 1 and 2: {(gain[0] - gain[1]) / ideal:+.3f}", end="")
print(f", places 3 and 4: {(gain[2] - gain[3]) / ideal:+.3f}")

print("6. Clicks and places")
clicks, shown, looked = np.array([30, 20]), np.array([100, 100]), np.array([1.0, 0.5])
print(
    f"  clicks per showing {clicks / shown}, divided by who looked {clicks / shown / looked}"
)
