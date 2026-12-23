"""What ICA can and cannot find. Two independent sources of the same shape are mixed by a random
matrix; how many degrees is FastICA off, for shapes closer and closer to the normal one?"""

import numpy as np
from scipy.stats import gennorm, kurtosis, uniform

from data import Array
from ica import fast_ica

SHAPES = {
    "uniform": uniform(-1, 2),
    "Laplace": gennorm(1),
    "between, 1.5": gennorm(1.5),
    "between, 1.8": gennorm(1.8),
    "between, 1.9": gennorm(1.9),
    "normal": gennorm(2),
}


def error(s: Array, rng: np.random.Generator) -> float:
    """The angle between the axes that FastICA finds and the true ones, once the data are
    white. Axes at right angles, without order and sign: at most 45 degrees."""
    s = (s - s.mean(axis=0)) / s.std(axis=0)
    x = s @ rng.normal(size=(2, 2))
    found = fast_ica(x, rng.normal(size=(2, 2)), rounds=1000).sources(x)
    share = found.T @ s / len(s)  # a rotation, up to the order and the signs
    angle = np.degrees(np.arctan2(share[0, 1], share[0, 0])) % 90
    return float(min(angle, 90 - angle))


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    sizes = (1_000, 10_000, 100_000)
    print("Median error in degrees of 50 runs; a guess would be off by 22.5 on average")
    print("   sources        excess kurtosis" + "".join(f"{n:10,d}" for n in sizes))
    for name, shape in SHAPES.items():
        k = float(shape.stats("k"))
        cells = [
            np.median([error(shape.rvs((n, 2), rng), rng) for _ in range(50)])
            for n in sizes
        ]
        print(f"   {name:14s} {k:15.2f}" + "".join(f"{c:10.2f}" for c in cells))

    print("\nWhy mixing is visible: excess kurtosis of c s1 + d s2 with c^2 + d^2 = 1")
    s = SHAPES["Laplace"].rvs((1_000_000, 2), rng)
    s /= s.std(axis=0)
    for angle in (0, 15, 30, 45):
        c, d = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        print(
            f"   {angle:2d} degrees: {kurtosis(s @ [c, d]):5.2f},"
            f" by the formula {3 * (c**4 + d**4):.2f}"
        )
