"""A heartbeat, the hum of the mains and the breath, mixed on three electrodes and taken apart
again. The heartbeat is a real recording; the other two signals and the mixing are made up.
Writes heartbeat.csv for the chart of the practice section."""

import numpy as np
import pandas as pd
from scipy.stats import kurtosis
from sklearn.decomposition import PCA, FastICA

from data import RATE, Array, heartbeat
from ica import match

NAMES = ("heart", "hum", "breath")
MIXING = np.array([[1.0, 0.8, 0.6], [0.7, -0.9, 0.5], [0.5, 0.4, -1.0]])


def signals(seconds: int) -> Array:
    """The three true signals, each with mean 0 and standard deviation 1."""
    t = np.arange(seconds * RATE) / RATE
    hum, breath = np.sin(2 * np.pi * 50 * t + 0.3), np.sin(2 * np.pi * 0.25 * t)
    s = np.column_stack([heartbeat(seconds), hum, breath])
    return (s - s.mean(axis=0)) / s.std(axis=0)


def independent(x: Array, seed: int = 0) -> Array:
    return FastICA(3, whiten="unit-variance", random_state=seed).fit_transform(x)


def separate(x: Array) -> dict[str, Array]:
    return {
        "electrode": x,
        "principal component": PCA(3, whiten=True).fit_transform(x),
        "independent component": independent(x),
    }


def aligned(found: Array, true: Array) -> Array:
    """The found signals in the order and with the signs of the true ones."""
    c = np.corrcoef(found.T, true.T)[:3, 3:]
    order = np.abs(c).argmax(axis=0)
    return found[:, order] * np.sign(c[order, range(3)])


if __name__ == "__main__":
    s = signals(60)
    print("excess kurtosis:", dict(zip(NAMES, kurtosis(s).round(2).tolist())))
    rng = np.random.default_rng(0)
    print(
        "\nlargest correlation of a channel with the true signal, by the noise added to"
    )
    print("every electrode (its standard deviation; the signals have 1)")
    print("   noise   channels                 heart   hum     breath")
    for noise in (0, 0.1, 0.2, 0.4):
        x = s @ MIXING.T + noise * rng.normal(size=s.shape)
        for name, found in separate(x).items():
            text = "   ".join(f"{c:.3f}" for c in match(found, s))
            print(f"   {noise:<5g}   {name + 's':22s}   {text}")

    print("\nthe heart by the length of the recording, for ten random starts of ICA")
    for seconds in (10, 60, 300):
        long = signals(seconds)
        r = [match(independent(long @ MIXING.T, k), long)[0] for k in range(10)]
        print(f"   {seconds:3d} seconds   {min(r):.3f} to {max(r):.3f}")

    x = s @ MIXING.T + 0.1 * rng.normal(size=s.shape)
    window = slice(32 * RATE, 34 * RATE)
    parts = separate(x)
    ica = aligned(parts["independent component"], s)
    table = pd.DataFrame({"seconds": np.arange(2 * RATE) / RATE})
    for name, a in (
        ("electrode", x),
        ("pc", parts["principal component"]),
        ("ic", ica),
    ):
        for j in range(3):
            table[f"{name}{j + 1}"] = a[window, j]
    table.round(3).to_csv("heartbeat.csv", index=False)
