"""The numbers of the worked example, in the order of the text."""

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from forest import usual
from neighbours import distance as distance_to
from neighbours import local_outlier_factor
from robust import mahalanobis, robust_z
from thresholds import alarms, p_values

values = np.array([20, 21, 19, 22, 20, 21, 20, 19, 21, 97.0])
z = (values - values.mean()) / values.std(ddof=1)
print(f"mean {values.mean():.1f}, standard deviation {values.std(ddof=1):.2f}")
print(f"z-score of 97: {z[-1]:.3f}, limit (n - 1) / sqrt(n) = {9 / np.sqrt(10):.3f}")
distance = np.abs(values - np.median(values))
print(f"median {np.median(values)}, median distance {np.median(distance)}")
print(f"robust z-score of 97: {robust_z(values)[-1]:.1f}")

points = np.array([[2.0, 2.0], [1.5, -1.5]])
squared = mahalanobis(points, np.zeros(2), np.array([[1, 0.8], [0.8, 1]]))
print(f"\nsquared distances of (2, 2) and (1.5, -1.5): {squared.round(2)}")

line = np.array([0, 1, 2, 3, 6, 30, 40, 50, 60.0])[:, None]
print(f"\nsecond neighbours: {distance_to(line, line, 3)}")
print(f"local outlier factors, k = 2: {local_outlier_factor(line, 2).round(2)}")

cuts = np.array([0, 1, 2, 10.0])
expected = []
for i, x in enumerate(cuts):
    right = sum((cuts[j] - cuts[j - 1]) / (cuts[j] - x) for j in range(i + 1, 4))
    left = sum((cuts[j + 1] - cuts[j]) / (x - cuts[j]) for j in range(i))
    expected.append(right + left)
print(f"\nexpected cuts for 0, 1, 2 and 10: {np.round(expected, 3)}")
print(f"usual for four rows: {usual(4):.3f}")
print(f"scores: {(2 ** (-np.array(expected) / usual(4))).round(3)}")

strange = np.array([0, 1, 1, 0, 0, 0])
order = np.array([6, 5, 4, 3, 2, 1])
print(
    f"\nanomalies at places 2 and 3 of 6: AUC {roc_auc_score(strange, order):.3f}",
    end="",
)
print(f", average precision {average_precision_score(strange, order):.3f}")
found, wrong = 0.9 * 100, 0.01 * 99_900
print(f"base rate: {found:.0f} right and {wrong:.0f} false alarms", end="")
print(f", {found / (found + wrong):.1%} right")

known = np.arange(1, 20)  # 19 normal scores
new = np.array([25, 24, 23, 17.5, 12.5, 8.5, 5.5, 2.5])
p = p_values(known, new)
print(f"\np-values: {p}")
print(f"limits for 20%: {0.2 * np.arange(1, 9) / 8}")
print(f"alarms: {alarms(p, 0.2).astype(int)}")
