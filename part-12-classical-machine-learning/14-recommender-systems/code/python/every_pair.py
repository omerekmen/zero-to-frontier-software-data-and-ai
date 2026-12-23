"""Four numbers per book are enough to make every pair of books the best two of some reader.
In theory: the book at t gets (t, t², t³, t⁴), and the reader of the pair (a, b) the weights of
the polynomial -(t - a)²(t - b)², which is 0 at a and b and negative everywhere else."""

import numpy as np

type Array = np.ndarray


def share(n: int, kind: type) -> float:
    """How many pairs (at most 100,000 of them) come out as the best two of their reader."""
    t = np.linspace(-1, 1, n)
    books: Array = np.stack([t, t**2, t**3, t**4], axis=1).astype(kind)
    i, j = np.triu_indices(n, 1)
    if len(i) > 100_000:
        some = np.random.default_rng(0).choice(len(i), 100_000, replace=False)
        i, j = i[some], j[some]
    a, b = t[i], t[j]
    s, p = (
        a + b,
        a * b,
    )  # -(t² - s t + p)² = -t⁴ + 2 s t³ - (s² + 2 p) t² + 2 s p t - p²
    readers = np.stack([2 * s * p, -(s**2 + 2 * p), 2 * s, -np.ones_like(s)], axis=1)
    right = 0
    for start in range(0, len(i), 5000):
        part = slice(start, start + 5000)
        scores = readers[part].astype(kind) @ books.T
        best = np.sort(np.argpartition(-scores, 1, axis=1)[:, :2], axis=1)
        right += int(np.sum((best[:, 0] == i[part]) & (best[:, 1] == j[part])))
    return right / len(i)


def main() -> None:
    print("Pairs of books that are the best two of their reader, four numbers per book")
    print(f"  {'books':>8s}{'pairs':>12s}{'32 bits':>10s}{'64 bits':>10s}")
    for n in (10, 100, 1000, 10_000):
        pairs = n * (n - 1) // 2
        print(
            f"  {n:8,}{pairs:12,}{share(n, np.float32):10.1%}{share(n, np.float64):10.1%}"
        )


if __name__ == "__main__":
    main()
