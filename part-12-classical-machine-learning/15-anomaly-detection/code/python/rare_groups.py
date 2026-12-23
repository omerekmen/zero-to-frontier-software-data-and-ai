"""Rare is not wrong. Penguins of two kinds; the fewer there are of one kind, the more of
them are called strange."""

import numpy as np
import pandas as pd

import data
from detectors import DETECTORS

type Array = np.ndarray

COLUMNS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
table = pd.read_csv(data.fetch("penguins.csv")).dropna(subset=COLUMNS)
adelie, gentoo = (
    table.loc[table["species"] == kind, COLUMNS].to_numpy(float)
    for kind in ("Adelie", "Gentoo")
)
print(
    f"{len(adelie)} Adelie penguins and {len(gentoo)} Gentoo penguins; 5% of all are flagged"
)
detectors = ("tails", "20th neighbour", "8 random rows", "isolation forest")
print("flagged Adelie and Gentoo penguins, mean of 200 random groups of Gentoo")
print(f"{'Gentoo':>7}" + "".join(f"{name:>20}" for name in detectors))
rng = np.random.default_rng(0)
for count in (5, 10, 20, 60, 120):
    cells = []
    for name in detectors:
        shares = []
        for _ in range(20 if name == "isolation forest" else 200):
            guests = gentoo[rng.choice(len(gentoo), count, replace=False)]
            z = data.standardize(np.vstack([adelie, guests]))
            s = DETECTORS[name](z, z)
            flagged = s > np.quantile(s, 0.95)
            shares.append(
                (flagged[: len(adelie)].mean(), flagged[len(adelie) :].mean())
            )
        a, b = np.mean(shares, axis=0)
        cells.append(f"{a:.1%} / {b:.1%}")
    print(f"{count:7}" + "".join(f"{cell:>20}" for cell in cells), flush=True)
