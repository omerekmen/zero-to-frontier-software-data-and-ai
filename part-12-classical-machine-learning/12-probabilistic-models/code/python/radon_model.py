"""The model of the radon in 919 houses, written out: the logarithm of its posterior
density up to a constant, and the gradient. 90 unknowns: the overall level, the effect of
uranium, the effect of the first floor, the logarithms of the spread between the counties
and of the noise, and one standard normal number per county."""

import numpy as np

from data import radon

type Array = np.ndarray

COUNTY, FLOOR, Y, URANIUM = radon()
SIZE = 5 + len(URANIUM)
NAMES = ("level", "uranium", "first floor", "spread", "noise")


def target(x: Array) -> tuple[float, Array]:
    """Priors: N(0, 10^2) for the first three, half-normal for the spread (scale 1) and
    the noise (scale 2)."""
    (a, g, b), (tau, noise), z = x[:3], np.exp(x[3:5]), x[5:]
    rest = Y - (a + g * URANIUM + tau * z)[COUNTY] - b * FLOOR
    pull = rest / noise**2
    by_county = np.bincount(COUNTY, pull, len(URANIUM))
    fit = rest @ pull
    height = -0.5 * (
        fit + (a * a + g * g + b * b) / 100 + tau**2 + noise**2 / 4 + z @ z
    )
    height += x[3] - (len(Y) - 1) * x[4]
    slope = [
        by_county.sum() - a / 100,
        URANIUM @ by_county - g / 100,
        FLOOR @ pull - b / 100,
        tau * (z @ by_county) - tau**2 + 1,
        fit - len(Y) - noise**2 / 4 + 1,
    ]
    return float(height), np.concatenate([slope, tau * by_county - z])


def readable(x: Array) -> Array:
    """The five shared numbers and the level of every county, for draws in the last axis."""
    shared = np.concatenate([x[..., :3], np.exp(x[..., 3:5])], axis=-1)
    a, g, tau = x[..., :1], x[..., 1:2], np.exp(x[..., 3:4])
    return np.concatenate([shared, a + g * URANIUM + tau * x[..., 5:]], axis=-1)


if __name__ == "__main__":
    at = np.random.default_rng(0).normal(size=SIZE) * 0.3
    slope, step = target(at)[1], 1e-6
    numeric = [
        (target(at + step * e)[0] - target(at - step * e)[0]) / (2 * step)
        for e in np.eye(SIZE)
    ]
    print(f"{len(Y)} houses, {SIZE} unknowns, log density {target(at)[0]:.3f}")
    print(f"gradient against differences: {abs(slope - np.array(numeric)).max():.0e}")
