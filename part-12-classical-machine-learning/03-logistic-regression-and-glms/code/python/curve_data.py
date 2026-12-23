"""Data for the one-feature chart: P(malignant) against mean concave points.

Writes curve.csv (the fitted curve) and points.csv (the 569 tumours).
"""

import numpy as np
import statsmodels.api as sm
from sklearn.datasets import load_breast_cancer

data = load_breast_cancer()
y = (data.target == 0).astype(float)
x = data.data[:, list(data.feature_names).index("mean concave points")]

res = sm.Logit(y, sm.add_constant(x)).fit(disp=0)
b0, b1 = res.params
x50 = -b0 / b1
print(f"P(malignant) = sigmoid({b0:.3f} + {b1:.2f} x), x = mean concave points")
print(
    f"the curve crosses 0.5 at x = {x50:.4f}; each +0.01 in x multiplies the odds by {np.exp(0.01 * b1):.2f}"
)
acc = np.mean((x > x50) == (y == 1))
print(f"accuracy of the rule 'malignant if x > {x50:.4f}': {acc:.3f}")

grid = np.linspace(0.0, 0.205, 83)
with open("curve.csv", "w") as f:
    f.write("concave_points,p_malignant\n")
    f.writelines(f"{g:.4f},{1 / (1 + np.exp(-(b0 + b1 * g))):.5f}\n" for g in grid)
with open("points.csv", "w") as f:
    f.write("concave_points,malignant\n")
    f.writelines(f"{xi:.5f},{int(yi)}\n" for xi, yi in zip(x, y, strict=True))
