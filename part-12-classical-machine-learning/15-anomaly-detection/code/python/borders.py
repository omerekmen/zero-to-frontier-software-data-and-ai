"""Six detectors on the same data: 272 eruptions of the geyser Old Faithful. Every detector
draws its border so that 5% of the eruptions are outside. What do they say about four new ones?"""

import numpy as np
import pandas as pd
from contourpy import contour_generator

import data
import few
import forest
import neighbours
import oneclass
import tails
from robust import mahalanobis

table = pd.read_csv(data.fetch("faithful.csv"), index_col=0)
known = table.to_numpy()
new = np.array([[3.0, 68.0], [2.0, 85.0], [4.4, 55.0], [6.2, 105.0]])
print(
    f"{len(known)} eruptions: {known[:, 0].min()} to {known[:, 0].max()} minutes,",
    end="",
)
print(f" after waiting {known[:, 1].min():.0f} to {known[:, 1].max():.0f} minutes")
a, b = np.linspace(1, 6.6, 71), np.linspace(36, 110, 75)
plane = np.array([(x, y) for y in b for x in a])
z, z_new = data.standardize(known), data.standardize(new, known)
z_plane = data.standardize(plane, known)
everything = np.vstack([z, z_new, z_plane])
border = oneclass.fit(z, nu=0.05, gamma=2.0)
scores = {
    "tails": tails.score(z, everything),
    "Mahalanobis": mahalanobis(everything, z.mean(0), np.cov(z.T)),
    "10th neighbour": neighbours.distance(z, everything, 10),
    "8 random rows": few.score(z, everything, draws=1000),
    "isolation forest": forest.score(z, everything, trees=1000),
    "one-class machine": border.score(everything),
}
print("\nshare of the 272 eruptions with a lower score, in percent")
print(f"{'':18}{'(3, 68)':>9}{'(2, 85)':>9}{'(4.4, 55)':>11}{'(6.2, 105)':>12}")
lines: list[pd.DataFrame] = []
for kind, (name, score) in enumerate(scores.items()):
    old, fresh, field = np.split(score, [len(z), len(z) + len(z_new)])
    share = 100 * (old[:, None] < fresh).mean(0)
    print(f"{name:18}{share[0]:9.0f}{share[1]:9.0f}{share[2]:11.0f}{share[3]:12.0f}")
    level = float(np.quantile(old, 0.95))
    contours = contour_generator(a, b, field.reshape(len(b), len(a))).lines(level)
    for contour in contours:
        part = pd.DataFrame(contour, columns=["x", "y"])
        lines.append(part.assign(detector=kind, line=len(lines)))
print(f"one-class machine: {len(border.rows)} support vectors of {len(z)}")
out = pd.concat(lines).round(2)
out.to_csv("borders.csv", index=False)
points = pd.DataFrame(np.vstack([known, new]), columns=["minutes", "waited"])
points["name"] = [""] * len(known) + list("abcd")
points.to_csv("eruptions.csv", index=False)
