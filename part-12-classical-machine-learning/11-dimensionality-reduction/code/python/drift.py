"""An alarm that needs no labels: the part of a picture that 50 components cannot hold. Fitted on
nine kinds of clothes, then shown new pictures of these kinds, a kind that it has never seen, and
pictures that were changed on the way."""

import numpy as np
from sklearn.decomposition import PCA

from data import NAMES, Array, clothes

UNSEEN = NAMES.index("Bag")


def moved(x: Array, pixels: int) -> Array:
    """The pictures moved to the right; what leaves on that side is lost."""
    squares = np.roll(x.reshape(-1, 28, 28), pixels, axis=2)
    squares[:, :, :pixels] = 0
    return squares.reshape(len(x), -1)


def batches(loss: Array, size: int = 100) -> Array:
    """The mean loss of every batch of pictures."""
    return loss[: len(loss) // size * size].reshape(-1, size).mean(axis=1)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    x, y = clothes("train")
    x = x[y != UNSEEN]
    pca = PCA(50, random_state=0).fit(x)

    def lost(a: Array) -> Array:
        """The squared distance of every picture to the plane of the components."""
        return ((a - pca.inverse_transform(pca.transform(a))) ** 2).sum(axis=1)

    usual = lost(x)
    one, many = np.quantile(usual, 0.99), np.quantile(batches(usual), 0.99)
    new, kind = clothes("t10k")
    known = new[kind != UNSEEN]
    noise = 0.1 * rng.normal(size=known.shape).astype(np.float32)
    print("the loss that 99% of the training data stay below: one picture", end=" ")
    print(f"{one:.1f}, the mean of 100 pictures {many:.1f}")
    print("                                mean loss   pictures above   batches above")
    for name, a in {
        "new pictures of known kinds": known,
        "bags, a kind not seen before": new[kind == UNSEEN],
        "moved by two pixels": moved(known, 2),
        "a tenth brighter": 1.1 * known,
        "with noise of 0.1": known + noise,
    }.items():
        loss = lost(a)
        print(
            f"   {name:30s} {loss.mean():7.1f}   {(loss > one).mean():14.1%}"
            f"   {(batches(loss) > many).mean():13.1%}"
        )
