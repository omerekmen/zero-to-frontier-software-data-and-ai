"""Brains and bodies of 65 species. Which ones do not fit, and what does the program think
of the rest?"""

import numpy as np
import pandas as pd

import data
from robust import mahalanobis, robust_covariance, robust_z

table = data.animals()
x = np.log10(table.to_numpy())
z = (x - x.mean(0)) / x.std(0, ddof=1)
print(f"{len(x)} species; largest z-score in one column: {np.abs(z).max():.2f}")
print(f"largest robust z-score in one column: {np.abs(robust_z(x)).max():.2f}")

plain = (x.mean(0), np.cov(x.T))
robust = robust_covariance(x)
table["plain"], table["robust"] = mahalanobis(x, *plain), mahalanobis(x, *robust)
limit = -2 * np.log([0.025, 0.001])  # for 97.5% and 99.9% of the rows, in two columns
print(f"limits for squared distances: {limit.round(2)}")
print(table.nlargest(8, "robust").round(1).to_string())
print(f"above {limit[1]:.1f}: plain {(table['plain'] > limit[1]).sum()}", end="")
print(f", robust {(table['robust'] > limit[1]).sum()}")
for name, (_, cov) in (("all rows", plain), ("the clean half", robust)):
    print(f"{name}: slope {cov[0, 1] / cov[0, 0]:.2f}, correlation ", end="")
    print(f"{cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1]):.2f}")

kilograms = (table[["body", "brain"]] - table[["body", "brain"]].mean()).to_numpy()
raw = mahalanobis(kilograms, np.zeros(2), np.cov(kilograms.T))
print(
    "without logarithms the strangest are", ", ".join(table.index[(-raw).argsort()[:4]])
)

angle = np.linspace(0, 2 * np.pi, 61)
circle = np.sqrt(limit[0]) * np.column_stack([np.cos(angle), np.sin(angle)])
rows = [pd.DataFrame({"kind": 0, "x": x[:, 0], "y": x[:, 1]})]
for kind, (mean, cov) in enumerate((plain, robust), start=1):
    ellipse = mean + circle @ np.linalg.cholesky(cov).T
    rows.append(pd.DataFrame({"kind": kind, "x": ellipse[:, 0], "y": ellipse[:, 1]}))
out = pd.concat(rows)
out["name"] = [*table.index, *[""] * (len(out) - len(table))]
out.round(3).to_csv("animals.csv", index=False)
