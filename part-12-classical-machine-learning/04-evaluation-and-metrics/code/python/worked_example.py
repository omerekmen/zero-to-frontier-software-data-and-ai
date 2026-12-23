"""The worked example of chapter 12.4: ten scored predictions, every metric by hand.

Four of the ten cases are positive. Each metric is computed from its definition and then
checked against scikit-learn. A short regression example follows.
"""

import math

import numpy as np
from sklearn import metrics as skm

scores = np.array([0.95, 0.85, 0.80, 0.70, 0.55, 0.45, 0.40, 0.30, 0.20, 0.10])
labels = np.array([1, 1, 0, 1, 0, 1, 0, 0, 0, 0])
n, n_pos = len(labels), int(labels.sum())
n_neg = n - n_pos

# Step 1: the confusion matrix at threshold 0.5
pred = (scores >= 0.5).astype(int)
tp = int(np.sum((pred == 1) & (labels == 1)))
fp = int(np.sum((pred == 1) & (labels == 0)))
fn = int(np.sum((pred == 0) & (labels == 1)))
tn = int(np.sum((pred == 0) & (labels == 0)))
print(f"threshold 0.5: TP {tp}, FP {fp}, FN {fn}, TN {tn}")
print("scikit-learn confusion_matrix (rows true 0/1, columns predicted 0/1):")
print(skm.confusion_matrix(labels, pred))

# Step 2: the rates
acc = (tp + tn) / n
precision = tp / (tp + fp)
recall = tp / (tp + fn)
specificity = tn / (tn + fp)
f1 = 2 * precision * recall / (precision + recall)
balanced = (recall + specificity) / 2
mcc = (tp * tn - fp * fn) / math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
print(f"\naccuracy {acc:.4f}  (scikit-learn {skm.accuracy_score(labels, pred):.4f})")
print(
    f"precision {precision:.4f}  (scikit-learn {skm.precision_score(labels, pred):.4f})"
)
print(f"recall {recall:.4f}  (scikit-learn {skm.recall_score(labels, pred):.4f})")
print(f"specificity {specificity:.4f}")
print(f"F1 {f1:.4f}  (scikit-learn {skm.f1_score(labels, pred):.4f})")
print(
    f"balanced accuracy {balanced:.4f}  (scikit-learn {skm.balanced_accuracy_score(labels, pred):.4f})"
)
print(f"MCC {mcc:.4f}  (scikit-learn {skm.matthews_corrcoef(labels, pred):.4f})")
print(f"always predicting 'negative': accuracy {n_neg / n:.4f}, recall 0")

# Step 3: ROC AUC by counting pairs
wins = 0.0
for sp in scores[labels == 1]:
    for sn in scores[labels == 0]:
        wins += 1.0 if sp > sn else 0.5 if sp == sn else 0.0
auc = wins / (n_pos * n_neg)
print(
    f"\nROC AUC: {wins:.0f} of {n_pos * n_neg} pairs ranked correctly = {auc:.4f}"
    f"  (scikit-learn {skm.roc_auc_score(labels, scores):.4f})"
)
print("one threshold per score: threshold, TP, FP, recall (TPR), precision, FPR")
for t in scores:
    p = scores >= t
    tp_t = int(np.sum(p & (labels == 1)))
    fp_t = int(np.sum(p & (labels == 0)))
    print(
        f"  {t:.2f}  {tp_t}  {fp_t}  {tp_t / n_pos:.3f}  {tp_t / (tp_t + fp_t):.3f}"
        f"  {fp_t / n_neg:.3f}"
    )

# Step 4: average precision, walking down the ranking
order = np.argsort(-scores)
ap, hits = 0.0, 0
for rank, i in enumerate(order, start=1):
    if labels[i] == 1:
        hits += 1
        ap += (1 / n_pos) * (hits / rank)  # recall step 1/n_pos times precision here
print(
    f"\naverage precision {ap:.4f}  (scikit-learn {skm.average_precision_score(labels, scores):.4f})"
)
print(f"a random ranking scores about the base rate, {n_pos / n:.2f}")

# Step 5: scores for the probabilities themselves
ll = -np.mean(labels * np.log(scores) + (1 - labels) * np.log(1 - scores))
brier = np.mean((scores - labels) ** 2)
base = n_pos / n
ll0 = -(base * math.log(base) + (1 - base) * math.log(1 - base))
brier0 = base * (1 - base)
print(f"\nlog loss {ll:.4f}  (scikit-learn {skm.log_loss(labels, scores):.4f})")
print(
    f"Brier score {brier:.4f}  (scikit-learn {skm.brier_score_loss(labels, scores):.4f})"
)
print(
    f"base-rate model ({base:.1f} for everyone): log loss {ll0:.4f}, Brier {brier0:.4f}"
)
print(
    f"skill: 1 - Brier / Brier_base = {1 - brier / brier0:.4f}"
    f"  (scikit-learn d2_brier_score {skm.d2_brier_score(labels, scores):.4f})"
)

# Step 6: a regression example, five predictions and then one big miss
y = np.array([3.0, 5.0, 2.0, 8.0, 7.0])
y_hat = np.array([2.5, 5.0, 4.0, 7.0, 6.0])
for label, yh in (
    ("as predicted", y_hat),
    ("last one off by 6", y_hat + [0, 0, 0, 0, -5]),
):
    mae = np.mean(np.abs(y - yh))
    rmse = math.sqrt(np.mean((y - yh) ** 2))
    r2 = 1 - np.sum((y - yh) ** 2) / np.sum((y - y.mean()) ** 2)
    print(
        f"\n{label}: MAE {mae:.3f}, RMSE {rmse:.3f}, R^2 {r2:.4f}"
        f"  (scikit-learn {skm.mean_absolute_error(y, yh):.3f},"
        f" {skm.root_mean_squared_error(y, yh):.3f}, {skm.r2_score(y, yh):.4f})"
    )
