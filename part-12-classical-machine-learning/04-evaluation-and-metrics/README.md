# 12.4 Evaluation and metrics

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.3 Logistic regression and GLMs](../03-logistic-regression-and-glms/README.md) · [12.5 Statistical learning theory →](../05-statistical-learning-theory/README.md) · [Code](code/)

Every model in this part is chosen, tuned and shipped on a number: an error, an accuracy, an area under a curve. This chapter is about those numbers: what each one measures, how to estimate it honestly from a finite test set, how sure you can be of it, and how to pick the one that matches the decision the model will drive.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain why a model is scored on data it never saw, read a confusion matrix, and say why accuracy misleads when one class is rare |
| L2 | Formal setup, worked example, Python | Compute every common metric by hand and in code, draw ROC and precision–recall curves, and check the numbers against scikit-learn |
| L3 | Derivations, in practice, Rust | Derive AUC as a probability and the effect of prevalence on precision, pick a threshold, set up splits that do not leak, report a confidence interval |
| L4 | Theory and proofs, at scale | Size a test set, compare two models with the right test, explain why a reused test set flatters, and compute metrics over billions of rows |
| L5 | Architecture and trade-offs | Choose the metric and guardrails that match a product decision, and notice when a metric stops measuring what it was meant to |
| L6 | Frontier | Explain how large language models are evaluated and what goes wrong: contamination, model judges, arenas, missing error bars |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [12.1 Linear regression](../01-linear-regression/README.md) | Squared error, R², train and test splits | L2 |
| [12.3 Logistic regression and GLMs](../03-logistic-regression-and-glms/README.md) | Predicted probabilities, thresholds from costs, log loss, calibration | L2 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) and [1.8 Statistics](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | The binomial distribution, confidence intervals, hypothesis tests | L2 |
| [2.3 NumPy and vectorization](../../part-02-programming-and-tools/03-numpy-and-vectorization.md) | Python | L2 |
| [12.2 Regularization](../02-regularization/README.md) | Cross-validation | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |

## [L1] The big idea

A model is judged by how well it does on examples it has never seen, measured by a number chosen to match the decision the model will make. Both halves matter: a fair test and the right number.

**Why unseen data.** A student who has memorized last year's exam answers scores perfectly on last year's exam and tells you nothing about this year's. A model is the same: on the data it was fitted to, it looks better than it is. So before training, set aside a *test set* that the model, and you, will not touch until the end. Its score estimates how the model will do on new cases.

**Four outcomes.** A spam filter that says "spam" or "not spam" can be right in two ways and wrong in two ways. It can flag a spam message (a *true positive*), flag a real message (a *false positive*), let a spam message through (a *false negative*), or let a real message through (a *true negative*). Counting the four outcomes on the test set gives the *confusion matrix*, and almost every classification metric is a ratio of its four counts.

**Why accuracy misleads.** Accuracy, the share of cases the model gets right, is the first number everyone reaches for. But if 1 card payment in 1,000 is fraud, a model that never says "fraud" is 99.9% accurate and catches nothing. When one class is rare, accuracy mostly measures how rare it is.

**Two questions with different answers.** *Precision* asks: of the messages the filter flagged, how many were spam? *Recall* asks: of the spam that arrived, how much did the filter catch? A filter that flags only the most obvious spam has high precision and low recall; one that flags anything slightly suspicious has the reverse. Most classifiers output a score, and the threshold on that score moves you along this trade-off.

**Three things a classifier can be good at.** It can make good *decisions* at a threshold (measured by precision, recall and their relatives); it can *rank* cases well, putting likely positives above unlikely ones (measured by the area under the ROC curve); and its scores can be good *probabilities*, so that among cases given 30%, about 30% turn out positive (measured by log loss, the Brier score and calibration, chapter [12.3](../03-logistic-regression-and-glms/README.md)). A model can be good at one and poor at another.

**Errors for numbers.** For a model that predicts a number, the *mean absolute error* is the typical size of a miss, in the target's own units. The *root mean squared error* weighs large misses more heavily, so one bad miss moves it a lot. *R²* compares the model with the simplest possible one, which always predicts the average.

**The number must match the decision.** A cancer screen that sends positives for a second test cares most about recall: a missed cancer is far worse than an extra test. A spam filter cares about precision: a lost real email is worse than a little spam. An ad system that orders ads by predicted click rate needs good ranking and good probabilities, because prices are set from them. Choosing the metric is choosing what you will optimize, so it is a decision about the product, not a technical detail.

**A number is an estimate.** A test set is a sample. With 500 test cases, an accuracy of 0.91 and one of 0.92 are often within each other's noise. A score without a confidence interval invites you to trust a difference that may not be there.

**One warning.** Every time you look at the test score and change something, the test set leaks into the model, and its score drifts up from the truth. Tune on separate validation data or by cross-validation, and use the test set once, at the end.

## [L2] Formal setup

A metric is a function of the test set's true values and the model's outputs. This layer defines the common ones in four groups: errors for numbers, rates for decisions, curves for rankings, and scores for probabilities.

**Data.** The test set has n examples with true values yᵢ. A regression model predicts numbers ŷᵢ. A binary classifier gives each example a score sᵢ, a probability or any number where larger means "more likely positive"; a threshold t turns it into a decision, ŷᵢ = 1 when sᵢ ≥ t. There are P positives and N negatives, and π = P/n is the *prevalence*.

**Errors for numbers.**

```math
\text{MSE} = \frac{1}{n}\sum_{i=1}^{n} (y_i - \hat y_i)^2, \qquad \text{RMSE} = \sqrt{\text{MSE}}, \qquad \text{MAE} = \frac{1}{n}\sum_{i=1}^{n} \lvert y_i - \hat y_i \rvert, \qquad R^2 = 1 - \frac{\sum_i (y_i - \hat y_i)^2}{\sum_i (y_i - \bar y)^2}
```

R² is 1 minus the ratio of the model's squared error to that of always predicting the test mean, so it is negative for a model worse than that. The mean minimizes squared error and the median minimizes absolute error (the derivations layer). For a quantile τ, the *pinball loss* ρ\_τ(u) = u(τ − 1\[u < 0\]) of the residual u = y − ŷ scores a predicted quantile; τ = 0.5 gives half the absolute error. The mean absolute percentage error divides each miss by yᵢ, so it explodes near zero and punishes over-prediction more than under-prediction.

**The confusion matrix.** At a threshold, every test case falls in one of four cells:

|  | Predicted positive | Predicted negative | Total |
| --- | --- | --- | --- |
| Actually positive | TP (true positive) | FN (false negative) | P |
| Actually negative | FP (false positive) | TN (true negative) | N |

**Rates at a threshold.**

| Metric | Formula | The question it answers |
| --- | --- | --- |
| Accuracy | (TP + TN)/n | How often is the decision right? |
| Precision (positive predictive value) | TP/(TP + FP) | When it says positive, how often is it right? |
| Recall (sensitivity, true positive rate) | TP/P | What share of the positives does it catch? |
| Specificity (true negative rate) | TN/N | What share of the negatives does it clear? |
| False positive rate | FP/N = 1 − specificity | What share of the negatives does it wrongly flag? |
| F1 | 2 · precision · recall/(precision + recall) = 2TP/(2TP + FP + FN) | Precision and recall in one number, their harmonic mean |
| F\_β | (1 + β²) · precision · recall/(β² · precision + recall) | The same, with recall counted β times as heavily |
| Balanced accuracy | (recall + specificity)/2 | Accuracy with both classes weighted equally |
| Matthews correlation (MCC) | the formula below | The correlation between decision and truth, from −1 to 1 |

```math
\text{MCC} = \frac{TP \cdot TN - FP \cdot FN}{\sqrt{(TP + FP)(TP + FN)(TN + FP)(TN + FN)}}
```

F1 ignores the true negatives entirely, so it suits problems where the negatives are numerous and uninteresting; MCC and balanced accuracy use all four cells.

**Curves for rankings.** Lowering t from the highest score to the lowest traces the *ROC curve*, the points (false positive rate, recall), from (0, 0) to (1, 1); a classifier that guesses at random follows the diagonal. Its area, *ROC AUC*, equals the probability that a randomly chosen positive scores above a randomly chosen negative, counting ties as half (the derivations layer proves it). The *precision–recall curve* plots (recall, precision) over the same thresholds; a random classifier sits at precision π. Its usual summary is *average precision*, the precision at each threshold weighted by the step in recall there:

```math
\text{AP} = \sum_{k} (R_k - R_{k-1})\, P_k
```

**Scores for probabilities.** For predicted probabilities pᵢ:

```math
\text{log loss} = -\frac{1}{n}\sum_{i} \big[y_i \log p_i + (1 - y_i)\log(1 - p_i)\big], \qquad \text{Brier} = \frac{1}{n}\sum_i (p_i - y_i)^2
```

Both are strictly proper (chapter [12.3](../03-logistic-regression-and-glms/README.md)): they are best, in expectation, when the probabilities are true. A *skill score* rescales them against the model that predicts the base rate π for everyone: skill = 1 − score/score\_base, 1 for perfect and 0 for no better than the base rate. Calibration is checked with a reliability table (chapter [12.3](../03-logistic-regression-and-glms/README.md)); its one-number summary, the *expected calibration error*, is the bin-weighted average of |observed rate − mean prediction| over B bins, and its value depends on how the bins are chosen.

**More than two classes.** Precision, recall and F1 are computed for each class against the rest and then averaged: the *macro* average weighs every class equally, the *weighted* average by how many cases each class has, and the *micro* average pools the counts first. With one label per case, micro precision, micro recall and micro F1 all equal accuracy. Log loss and the Brier score extend directly, summing over classes.

**Library naming.**

| Quantity | scikit-learn 1.10 | Watch for |
| --- | --- | --- |
| Confusion matrix | `confusion_matrix(y, y_hat)` | Rows are true classes and columns predictions, labels sorted: a binary matrix prints \[\[TN, FP\], \[FN, TP\]\] |
| Counts at every threshold | `confusion_matrix_at_thresholds(y, s)` | New in 1.8 |
| Precision, recall, F1 | `precision_score`, `recall_score`, `f1_score`, `fbeta_score` | Binary by default, for `pos_label=1`; multiclass needs `average=` |
| MCC, balanced accuracy | `matthews_corrcoef`, `balanced_accuracy_score` |  |
| ROC | `roc_curve`, `roc_auc_score` | Multiclass needs `multi_class="ovr"` or `"ovo"` |
| Precision–recall | `precision_recall_curve`, `average_precision_score` | AP is the step sum above, not the trapezoid area, which can flatter |
| Log loss | `log_loss(y, y_proba)` | The `y_pred` argument was deprecated in 1.9 and goes in 1.11; probabilities are clipped away from 0 and 1 |
| Brier score | `brier_score_loss` | Binary in \[0, 1\]; multiclass in \[0, 2\] unless `scale_by_half=True` |
| Skill scores | `d2_brier_score`, `d2_log_loss_score` | 1 − score/score of the base-rate model |
| Regression | `mean_squared_error`, `root_mean_squared_error`, `mean_absolute_error`, `r2_score`, `mean_pinball_loss` |  |
| Calibration | `sklearn.calibration.calibration_curve` | Set `n_bins` and `strategy`; scikit-learn has no expected-calibration-error function |
| Scoring strings for cross-validation | `"neg_log_loss"`, `"roc_auc"`, `"average_precision"`, `"neg_brier_score"`, `"neg_root_mean_squared_error"` | Losses are negated so that greater is always better |

## [L2] Worked example

A spam filter scores ten emails, four of which are spam. At a threshold of 0.5 it is right 7 times in 10, with precision 0.60 and recall 0.75; its ranking has ROC AUC 0.875 and average precision 0.854. The script `worked_example.py` computes every number below from its definition and checks it against scikit-learn.

| Email | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Score | 0.95 | 0.85 | 0.80 | 0.70 | 0.55 | 0.45 | 0.40 | 0.30 | 0.20 | 0.10 |
| Spam? | yes | yes | no | yes | no | yes | no | no | no | no |

**Step 1: the confusion matrix at 0.5.** Emails 1 to 5 score at least 0.5 and are flagged. Three of them are spam (TP = 3) and two are not (FP = 2). Of the five let through, one is spam (FN = 1, email 6) and four are not (TN = 4).

|  | Flagged | Let through |
| --- | --- | --- |
| Spam | TP = 3 | FN = 1 |
| Not spam | FP = 2 | TN = 4 |

**Step 2: the rates.** Accuracy is 7/10 = 0.70, precision 3/5 = 0.60, recall 3/4 = 0.75 and specificity 4/6 = 0.667. F1 is 2 · 0.60 · 0.75/(0.60 + 0.75) = 0.667, balanced accuracy (0.75 + 0.667)/2 = 0.708, and MCC = (3 · 4 − 2 · 1)/√(5 · 4 · 6 · 5) = 10/√600 = 0.408. A filter that never flags anything is 0.60 accurate with recall 0, so the real filter's accuracy is only 0.10 above a useless one.

**Step 3: walk down the ranking.** Put the threshold just at each score in turn, from the highest, and count what is flagged:

| Threshold | TP | FP | Recall (TPR) | Precision | FPR |
| --- | --- | --- | --- | --- | --- |
| 0.95 | 1 | 0 | 0.250 | 1.000 | 0.000 |
| 0.85 | 2 | 0 | 0.500 | 1.000 | 0.000 |
| 0.80 | 2 | 1 | 0.500 | 0.667 | 0.167 |
| 0.70 | 3 | 1 | 0.750 | 0.750 | 0.167 |
| 0.55 | 3 | 2 | 0.750 | 0.600 | 0.333 |
| 0.45 | 4 | 2 | 1.000 | 0.667 | 0.333 |
| 0.40 | 4 | 3 | 1.000 | 0.571 | 0.500 |
| 0.30 | 4 | 4 | 1.000 | 0.500 | 0.667 |
| 0.20 | 4 | 5 | 1.000 | 0.444 | 0.833 |
| 0.10 | [4](../../part-00-orientation/10-from-app-to-model.md) | 6 | 1.000 | 0.400 | 1.000 |

Each spam email moves the ROC curve up by 1/4, each other email moves it right by 1/6. The (FPR, recall) columns are the ROC curve's corners; the (recall, precision) columns are the precision–recall curve's points.

**Step 4: ROC AUC by counting pairs.** There are 4 × 6 = 24 (spam, not spam) pairs. Email 1 scores above all 6 non-spam emails, email 2 above all 6, email 4 (0.70) above 5 of them and email 6 (0.45) above 4. So 21 of 24 pairs are ranked correctly: AUC = 21/24 = 0.875, the same as the area under the staircase of Step 3.

**Step 5: average precision.** Recall rises by 1/4 at four thresholds, 0.95, 0.85, 0.70 and 0.45, where precision is 1.000, 1.000, 0.750 and 0.667. AP = (1.000 + 1.000 + 0.750 + 0.667)/4 = 0.854. A random ranking would score about the share of spam, 0.40.

**Step 6: the scores as probabilities.** Reading each score as a probability of spam, the log loss is 0.497 and the Brier score 0.166. A model that says 0.40 to every email scores 0.673 and 0.240, so the Brier skill is 1 − 0.166/0.240 = 0.308.

**Step 7: errors for numbers.** Five true values (3, 5, 2, 8, 7) predicted as (2.5, 5, 4, 7, 6) give MAE 0.900, RMSE 1.118 and R² 0.760. Make the last prediction 1 instead of 6, a single miss of 6: MAE rises to 1.900, RMSE to 2.872 and R² falls to −0.587, worse than predicting the mean. RMSE grows 2.6-fold to MAE's 2.1-fold because squaring gives the big miss more weight.

## [L2] Python

Computed from their definitions, every metric matches scikit-learn to the last printed digit. On a rare outcome, the ROC curve barely notices how rare the positives are, while the precision–recall curve follows it.

| Script | What it does | Layer |
| --- | --- | --- |
| `worked_example.py` | The ten emails and five regression predictions of the worked example | L2 |
| `metrics.py` | Every metric from its definition, checked against scikit-learn on three datasets | L2 |
| `curves.py` | ROC and precision–recall curves for a rare outcome, at three prevalences (writes `curves.csv`) | L2 |
| `practice_pipeline.py` | A leak that fakes skill, baselines, and choosing a threshold (writes `thresholds.csv`) | L3 |
| `uncertainty.py` | Confidence intervals and paired tests for accuracy and AUC | L4 |
| `timings.py` | Exact and binned ROC AUC over 10,000,000 scores | L4 |

**The data.** Four datasets that ship with scikit-learn and statsmodels: 569 breast-cancer tumours, 212 of them malignant (chapter [12.3](../03-logistic-regression-and-glms/README.md)); 1,797 images of handwritten digits in ten nearly equal classes; 442 diabetes patients with a number to predict (chapter [12.1](../01-linear-regression/README.md)); and the RAND Health Insurance Experiment's 20,190 person-years (chapter [12.3](../03-logistic-regression-and-glms/README.md)). For RAND the outcome here is a year with 10 or more doctor visits: 1,156 person-years, a prevalence of 5.7%. Every score is computed *out of fold*: each prediction comes from a model trained in cross-validation on the other folds, so no model is scored on cases it saw.

### Every metric from scratch: `metrics.py`

The functions take NumPy arrays of labels and scores. One helper, `threshold_counts`, sorts the scores once and counts true and false positives with the threshold at each distinct score; the ROC curve and average precision both read from it. `auc_rank` computes the same area another way, from the ranks of the scores (the derivations layer shows why the two agree).

```python
"""Classification and regression metrics from their definitions, checked against scikit-learn.

Three test beds, all scored out of fold (every prediction comes from a model that did not
see that example): breast-cancer tumours (binary), handwritten digits (ten classes) and
diabetes progression (regression). The functions are reused by curves.py and uncertainty.py.
"""

import numpy as np
from scipy.stats import rankdata
from sklearn import metrics as skm
from sklearn.calibration import calibration_curve
from sklearn.datasets import load_breast_cancer, load_diabetes, load_digits
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

Array = np.ndarray


def counts(y: Array, y_hat: Array) -> tuple[int, int, int, int]:
    """TP, FP, FN, TN for 0/1 labels and 0/1 decisions."""
    tp = int(np.sum((y_hat == 1) & (y == 1)))
    fp = int(np.sum((y_hat == 1) & (y == 0)))
    fn = int(np.sum((y_hat == 0) & (y == 1)))
    return tp, fp, fn, len(y) - tp - fp - fn


def precision_recall_f1(y: Array, y_hat: Array) -> tuple[float, float, float]:
    tp, fp, fn, _ = counts(y, y_hat)
    return tp / (tp + fp), tp / (tp + fn), 2 * tp / (2 * tp + fp + fn)


def mcc(y: Array, y_hat: Array) -> float:
    tp, fp, fn, tn = counts(y, y_hat)
    return (tp * tn - fp * fn) / np.sqrt(
        float((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    )


def threshold_counts(y: Array, s: Array) -> tuple[Array, Array, Array]:
    """Cumulative TP and FP counts with the threshold at each distinct score, highest first."""
    order = np.argsort(-s, kind="mergesort")
    s_sorted, y_sorted = s[order], y[order]
    # keep one point per distinct score: the last position of each run of ties
    last_of_tie = np.r_[np.diff(s_sorted) != 0, True]
    tps = np.cumsum(y_sorted)[last_of_tie]
    fps = np.cumsum(1 - y_sorted)[last_of_tie]
    return tps, fps, s_sorted[last_of_tie]


def roc_points(y: Array, s: Array) -> tuple[Array, Array]:
    tps, fps, _ = threshold_counts(y, s)
    return np.r_[0.0, fps / fps[-1]], np.r_[0.0, tps / tps[-1]]


def auc_trapezoid(x: Array, y: Array) -> float:
    return float(np.sum(np.diff(x) * (y[1:] + y[:-1]) / 2))


def auc_rank(y: Array, s: Array) -> float:
    """Mann-Whitney: the share of (positive, negative) pairs ranked correctly, ties half."""
    ranks = rankdata(s)  # average ranks for ties
    n_pos = int(y.sum())
    n_neg = len(y) - n_pos
    return float((ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def average_precision(y: Array, s: Array) -> float:
    tps, fps, _ = threshold_counts(y, s)
    precision = tps / (tps + fps)
    recall = tps / tps[-1]
    return float(np.sum(np.diff(np.r_[0.0, recall]) * precision))


def log_loss(y: Array, p: Array) -> float:
    eps = np.finfo(float).eps
    p = np.clip(p, eps, 1 - eps)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def brier(y: Array, p: Array) -> float:
    return float(np.mean((p - y) ** 2))


def ece(y: Array, p: Array, n_bins: int = 10) -> float:
    """Expected calibration error with equal-width bins on [0, 1]."""
    bins = np.minimum((p * n_bins).astype(int), n_bins - 1)
    total = 0.0
    for b in range(n_bins):
        in_bin = bins == b
        if in_bin.any():
            total += in_bin.mean() * abs(y[in_bin].mean() - p[in_bin].mean())
    return total


def f1_averages(y: Array, y_hat: Array, k: int) -> tuple[float, float, float]:
    """Macro, support-weighted and micro F1 over k classes, one class against the rest."""
    tp = np.array([np.sum((y_hat == c) & (y == c)) for c in range(k)])
    fp = np.array([np.sum((y_hat == c) & (y != c)) for c in range(k)])
    fn = np.array([np.sum((y_hat != c) & (y == c)) for c in range(k)])
    f1 = 2 * tp / (2 * tp + fp + fn)
    support = tp + fn
    micro = 2 * tp.sum() / (2 * tp.sum() + fp.sum() + fn.sum())
    return float(f1.mean()), float(np.sum(f1 * support) / support.sum()), float(micro)


def regression_errors(y: Array, y_hat: Array) -> tuple[float, float, float, float]:
    r = y - y_hat
    mae = float(np.mean(np.abs(r)))
    rmse = float(np.sqrt(np.mean(r**2)))
    r2 = float(1 - np.sum(r**2) / np.sum((y - y.mean()) ** 2))
    mape = float(np.mean(np.abs(r) / np.abs(y)))
    return mae, rmse, r2, mape


def check(name: str, ours: float, theirs: float) -> None:
    print(f"  {name:28s} {ours:10.6f} {theirs:10.6f}   diff {abs(ours - theirs):.1e}")


def main() -> None:
    header = f"  {'metric':28s} {'ours':>10s} {'sklearn':>10s}"

    # Binary: breast cancer, malignant = 1, logistic regression probabilities out of fold.
    X, target = load_breast_cancer(return_X_y=True)
    y = (target == 0).astype(int)
    model = make_pipeline(StandardScaler(), LogisticRegression())
    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    p = cross_val_predict(model, X, y, cv=folds, method="predict_proba")[:, 1]
    y_hat = (p >= 0.5).astype(int)
    tp, fp, fn, tn = counts(y, y_hat)
    print(
        f"breast cancer: {len(y)} tumours, {y.sum()} malignant; 5-fold out-of-fold probabilities"
    )
    print(f"threshold 0.5: TP {tp}, FP {fp}, FN {fn}, TN {tn}")
    print(header)
    prec, rec, f1 = precision_recall_f1(y, y_hat)
    check("accuracy", (tp + tn) / len(y), skm.accuracy_score(y, y_hat))
    check("precision", prec, skm.precision_score(y, y_hat))
    check("recall", rec, skm.recall_score(y, y_hat))
    check("F1", f1, skm.f1_score(y, y_hat))
    check("MCC", mcc(y, y_hat), skm.matthews_corrcoef(y, y_hat))
    fpr, tpr = roc_points(y, p)
    check("ROC AUC (trapezoid)", auc_trapezoid(fpr, tpr), skm.roc_auc_score(y, p))
    check("ROC AUC (rank-sum)", auc_rank(y, p), skm.roc_auc_score(y, p))
    check(
        "average precision", average_precision(y, p), skm.average_precision_score(y, p)
    )
    check("log loss", log_loss(y, p), skm.log_loss(y, p))
    check("Brier score", brier(y, p), skm.brier_score_loss(y, p))
    prob_true, prob_pred = calibration_curve(y, p, n_bins=10, strategy="uniform")
    nonempty = np.histogram(p, bins=np.linspace(0, 1, 11))[0]
    nonempty = nonempty[nonempty > 0] / len(p)
    check(
        "ECE (10 bins)",
        ece(y, p),
        float(np.sum(nonempty * np.abs(prob_true - prob_pred))),
    )

    # Ten classes: digits, multinomial logistic regression, out of fold.
    Xd, yd = load_digits(return_X_y=True)
    model_d = make_pipeline(StandardScaler(), LogisticRegression())
    probs = cross_val_predict(model_d, Xd, yd, cv=folds, method="predict_proba")
    yd_hat = probs.argmax(axis=1)
    macro, weighted, micro = f1_averages(yd, yd_hat, 10)
    print(f"\ndigits: {len(yd)} images, 10 classes; 5-fold out-of-fold probabilities")
    print(header)
    check("accuracy", float(np.mean(yd_hat == yd)), skm.accuracy_score(yd, yd_hat))
    check("F1 macro", macro, skm.f1_score(yd, yd_hat, average="macro"))
    check("F1 weighted", weighted, skm.f1_score(yd, yd_hat, average="weighted"))
    check("F1 micro (= accuracy)", micro, skm.f1_score(yd, yd_hat, average="micro"))
    ovr = float(
        np.mean([auc_rank((yd == c).astype(int), probs[:, c]) for c in range(10)])
    )
    check(
        "ROC AUC one-vs-rest, macro",
        ovr,
        skm.roc_auc_score(yd, probs, multi_class="ovr"),
    )
    ll = float(-np.mean(np.log(np.clip(probs[np.arange(len(yd)), yd], 1e-15, 1))))
    check("log loss", ll, skm.log_loss(yd, probs))
    top2 = float(
        np.mean((np.argsort(-probs, axis=1)[:, :2] == yd[:, None]).any(axis=1))
    )
    check("top-2 accuracy", top2, skm.top_k_accuracy_score(yd, probs, k=2))

    # Regression: diabetes progression, least squares, out of fold.
    Xr, yr = load_diabetes(return_X_y=True)
    yr_hat = cross_val_predict(
        LinearRegression(), Xr, yr, cv=KFold(10, shuffle=True, random_state=0)
    )
    mae, rmse, r2, mape = regression_errors(yr, yr_hat)
    print(
        f"\ndiabetes: {len(yr)} patients; least squares, 10-fold out-of-fold predictions"
    )
    print(header)
    check("MAE", mae, skm.mean_absolute_error(yr, yr_hat))
    check("RMSE", rmse, skm.root_mean_squared_error(yr, yr_hat))
    check("R^2", r2, skm.r2_score(yr, yr_hat))
    check("MAPE", mape, skm.mean_absolute_percentage_error(yr, yr_hat))
    print(
        f"  always predicting the overall mean: MAE {np.mean(np.abs(yr - yr.mean())):.2f}, "
        f"RMSE {np.std(yr):.2f}"
    )


if __name__ == "__main__":
    main()
```

Output:

```text
breast cancer: 569 tumours, 212 malignant; 5-fold out-of-fold probabilities
threshold 0.5: TP 203, FP 3, FN 9, TN 354
  metric                             ours    sklearn
  accuracy                       0.978910   0.978910   diff 0.0e+00
  precision                      0.985437   0.985437   diff 0.0e+00
  recall                         0.957547   0.957547   diff 0.0e+00
  F1                             0.971292   0.971292   diff 0.0e+00
  MCC                            0.954876   0.954876   diff 0.0e+00
  ROC AUC (trapezoid)            0.995283   0.995283   diff 0.0e+00
  ROC AUC (rank-sum)             0.995283   0.995283   diff 1.1e-16
  average precision              0.994152   0.994152   diff 0.0e+00
  log loss                       0.073837   0.073837   diff 0.0e+00
  Brier score                    0.019503   0.019503   diff 0.0e+00
  ECE (10 bins)                  0.016267   0.016267   diff 3.5e-18

digits: 1797 images, 10 classes; 5-fold out-of-fold probabilities
  metric                             ours    sklearn
  accuracy                       0.969393   0.969393   diff 0.0e+00
  F1 macro                       0.969414   0.969414   diff 0.0e+00
  F1 weighted                    0.969432   0.969432   diff 0.0e+00
  F1 micro (= accuracy)          0.969393   0.969393   diff 0.0e+00
  ROC AUC one-vs-rest, macro     0.999096   0.999096   diff 0.0e+00
  log loss                       0.107876   0.107876   diff 0.0e+00
  top-2 accuracy                 0.988870   0.988870   diff 0.0e+00

diabetes: 442 patients; least squares, 10-fold out-of-fold predictions
  metric                             ours    sklearn
  MAE                           44.277579  44.277579   diff 0.0e+00
  RMSE                          54.656123  54.656123   diff 0.0e+00
  R^2                            0.496231   0.496231   diff 0.0e+00
  MAPE                           0.396597   0.396597   diff 0.0e+00
  always predicting the overall mean: MAE 65.76, RMSE 77.01
```

**Reading it.**

- Every value matches scikit-learn; the largest difference is 1.1e-16, a rounding error. The trapezoid under the ROC curve and the rank-sum give the same AUC, 0.995283, as the derivations layer proves they must.
- On the digits, the macro, weighted and micro F1 differ only in the fifth decimal, because the ten classes are nearly the same size; micro F1 equals accuracy exactly, as it must with one label per image.
- scikit-learn has no expected-calibration-error function, so `ece` is checked against one assembled from `calibration_curve` and the bin counts.
- For diabetes, out-of-fold R² is 0.496: the model's squared error is about half that of always predicting the mean. Its MAE of 44.3 against 65.8 for the mean says the same thing in the target's units.

### A rare outcome: `curves.py`

The RAND model predicts a year with 10 or more doctor visits. Its out-of-fold scores are then evaluated three times: on the person-years as observed (5.7% positive), on a resample with every positive and as many negatives (50% positive), and on one with every negative and a sample of 192 positives (1% positive).

```python
"""ROC and precision-recall curves for a rare outcome, and what prevalence does to them.

RAND Health Insurance Experiment: predict a year with 10 or more doctor visits (5.7% of
person-years) from nine features, by logistic regression scored out of fold. The same scores
are then evaluated on two resampled test sets, one with 50% positives and one with 1%.
Writes curves.csv for the chart.
"""

import numpy as np
import statsmodels.api as sm
from sklearn import metrics as skm
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from metrics import auc_rank, average_precision, counts, threshold_counts

df = sm.datasets.randhie.load_pandas().data
y = (df["mdvis"] >= 10).to_numpy(dtype=int)
X = df.drop(columns="mdvis").to_numpy(dtype=float)
model = make_pipeline(StandardScaler(), LogisticRegression())
folds = StratifiedKFold(5, shuffle=True, random_state=0)
s = cross_val_predict(model, X, y, cv=folds, method="predict_proba")[:, 1]
pi = y.mean()
print(f"{len(y)} person-years, {y.sum()} with 10+ visits: prevalence {pi:.4f}")

y_hat = (s >= 0.5).astype(int)
tp, fp, fn, tn = counts(y, y_hat)
print(
    f"threshold 0.5: TP {tp}, FP {fp}, FN {fn}, TN {tn}; accuracy {(tp + tn) / len(y):.4f}"
)
print(f"always 'no': accuracy {1 - pi:.4f}")
print(f"highest predicted probability {s.max():.3f}; mean {s.mean():.4f}")

# Three test sets with the same scores: as observed, 50% positives, 1% positives.
rng = np.random.default_rng(0)
pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
balanced = np.r_[pos, rng.choice(neg, size=len(pos), replace=False)]
n_rare = round(len(neg) * 0.01 / 0.99)
rare = np.r_[rng.choice(pos, size=n_rare, replace=False), neg]
sets = {"observed": np.arange(len(y)), "50% positive": balanced, "1% positive": rare}

grid = np.linspace(0, 1, 101)
columns: dict[str, np.ndarray] = {}
print("\ntest set        n    positives   ROC AUC   average precision")
for name, idx in sets.items():
    yy, ss = y[idx], s[idx]
    tps, fps, _ = threshold_counts(yy, ss)
    tpr, fpr = tps / tps[-1], fps / fps[-1]
    precision = tps / (tps + fps)
    # ROC: the best recall reachable at each false positive rate.
    # PR: the precision at the first threshold where recall reaches r.
    columns[f"roc_{name}"] = np.array([tpr[fpr <= x].max(initial=0.0) for x in grid])
    columns[f"pr_{name}"] = np.array([precision[np.argmax(tpr >= r)] for r in grid])
    print(
        f"{name:13s} {len(yy):6d} {yy.mean():10.4f} {auc_rank(yy, ss):9.4f}"
        f" {average_precision(yy, ss):12.4f}  (sklearn {skm.roc_auc_score(yy, ss):.4f},"
        f" {skm.average_precision_score(yy, ss):.4f})"
    )

# Precision at one threshold, measured and predicted from recall, FPR and prevalence alone.
t = float(np.quantile(s, 0.9))  # flag the top 10% of the observed set
tpr_t = np.mean(s[y == 1] >= t)
fpr_t = np.mean(s[y == 0] >= t)
print(
    f"\nflag the top 10% (threshold {t:.4f}): recall {tpr_t:.4f}, false positive rate {fpr_t:.4f}"
)
print("test set       precision measured   predicted by TPR*pi / (TPR*pi + FPR*(1-pi))")
for name, idx in sets.items():
    yy, ss = y[idx], s[idx]
    measured = np.sum((ss >= t) & (yy == 1)) / np.sum(ss >= t)
    p_set = yy.mean()
    predicted = tpr_t * p_set / (tpr_t * p_set + fpr_t * (1 - p_set))
    print(f"{name:13s} {measured:12.4f} {predicted:22.4f}")

with open("curves.csv", "w") as f:
    names = list(columns)
    f.write(
        "grid,"
        + ",".join(n.replace(" ", "_").replace("%", "pct") for n in names)
        + "\n"
    )
    f.writelines(
        f"{g:.2f}," + ",".join(f"{columns[n][i]:.4f}" for n in names) + "\n"
        for i, g in enumerate(grid)
    )
```

Output:

```text
20190 person-years, 1156 with 10+ visits: prevalence 0.0573
threshold 0.5: TP 4, FP 7, FN 1152, TN 19027; accuracy 0.9426
always 'no': accuracy 0.9427
highest predicted probability 0.809; mean 0.0572

test set        n    positives   ROC AUC   average precision
observed       20190     0.0573    0.6780       0.1352  (sklearn 0.6780, 0.1352)
50% positive    2312     0.5000    0.6854       0.6972  (sklearn 0.6854, 0.6972)
1% positive    19226     0.0100    0.6917       0.0325  (sklearn 0.6917, 0.0325)

flag the top 10% (threshold 0.0929): recall 0.2846, false positive rate 0.0888
test set       precision measured   predicted by TPR*pi / (TPR*pi + FPR*(1-pi))
observed            0.1630                 0.1630
50% positive        0.7723                 0.7622
1% positive         0.0359                 0.0313
```

**Reading it.**

- At the default threshold of 0.5 the model flags 11 person-years and gets 4 of them right. Its accuracy, 0.9426, is a hair *below* that of always saying no, 0.9427. The model is not useless: its probabilities average 0.0572 against a true rate of 0.0573, and they rank cases clearly better than chance. The threshold is wrong for a rare outcome, and accuracy cannot tell.
- ROC AUC is 0.678, 0.685 and 0.692 on the three test sets: the same model, give or take sampling noise. Both of its rates are computed within one class, so the mix of classes does not enter.
- Average precision is 0.135, 0.697 and 0.033, following prevalence. Each must be read against its own base rate, 0.057, 0.500 and 0.010; an AP compared across test sets with different prevalences compares the test sets, not the models.
- At one fixed threshold, precision predicted from recall, false positive rate and prevalence alone matches the measured value: 0.163 against 0.163 on the observed set, 0.762 against 0.772 and 0.031 against 0.036 on the resampled ones, where fewer cases make the measurement noisier. The derivations layer proves the formula.

**The curves.** Drawn from `curves.csv`: on the left, the three ROC curves lie almost on top of one another; on the right, the three precision–recall curves sit at very different heights, each falling towards its own prevalence as recall reaches 1.

![Lowering the prevalence moves the precision–recall curve, not the ROC curve. curves.csv from curves.py · RAND test sets: observed (5.75% positive), 50% and 1% positive · curves interpolated on a grid of 101 points](images/1-lowering-the-prevalence-moves-the-precision.png)

*curves.csv from curves.py · RAND test sets: observed (5.75% positive), 50% and 1% positive · curves interpolated on a grid of 101 points*

## [L3] Derivations

Six short derivations explain the behaviour seen in the Python layer: why ROC AUC ignores prevalence while precision does not, where the best threshold for F1 lies, what the Brier score is made of, and which summary each regression error rewards.

### 1. ROC AUC is the probability of a correct ranking

Sort the cases by score, highest first, and walk down the list. Each positive moves the ROC curve up by 1/P and each negative moves it right by 1/N, so the curve is a staircase. The area under it is a sum of vertical strips, one per negative: the strip for negative j has width 1/N and height equal to the share of positives that scored above it. Adding up the strips:

```math
\text{AUC} = \frac{1}{PN}\sum_{i:\,y_i = 1}\ \sum_{j:\,y_j = 0} \Big( \mathbf{1}[s_i \gt s_j] + \tfrac{1}{2}\,\mathbf{1}[s_i = s_j] \Big) = P(S^{+} \gt S^{-}) + \tfrac{1}{2} P(S^{+} = S^{-})
```

A tie between a positive and a negative moves the curve diagonally, which adds half a strip; hence the ½. The double sum counts the (positive, negative) pairs in the right order: it is the Mann–Whitney U statistic divided by PN, as Hanley and McNeil (1982) pointed out for radiology. With Rᵢ the rank of case i among all n scores (average ranks for ties), U = Σ Rᵢ over the positives − P(P + 1)/2, which is how `auc_rank` computes it in one sort.

Three consequences follow at once. AUC is unchanged by any strictly increasing transformation of the scores, so it says nothing about calibration. It is computed within each class, so changing the mix of positives and negatives leaves it unchanged in expectation, as the three test sets of `curves.py` showed. And it weighs every pair equally, including pairs far from any threshold you would use.

### 2. Precision depends on prevalence

At a threshold with true positive rate TPR and false positive rate FPR, the expected counts are TP = TPR · πn and FP = FPR · (1 − π)n. So:

```math
\text{precision} = \frac{\text{TPR}\cdot\pi}{\text{TPR}\cdot\pi + \text{FPR}\cdot(1-\pi)}, \qquad \frac{\text{precision}}{1 - \text{precision}} = \frac{\text{TPR}}{\text{FPR}} \cdot \frac{\pi}{1 - \pi}
```

The second form is Bayes' rule in odds: the odds that a flagged case is positive equal the likelihood ratio of the test times the prior odds. The same point on the ROC curve gives precision 0.163 at 5.7% prevalence and 0.772 at 50%, as `curves.py` measured. A classifier that guesses at random has TPR = FPR at every threshold, so its precision is π everywhere: that is the floor of the precision–recall plot and, approximately, the average precision of a random ranking. Davis and Goadrich (2006) proved the deeper link: one curve dominates another in ROC space if and only if it dominates in precision–recall space; but a model that maximizes ROC AUC need not maximize average precision.

### 3. The threshold that minimizes expected cost

Chapter [12.3](../03-logistic-regression-and-glms/README.md) derived it: with calibrated probabilities p, flagging a case costs c\_FP · (1 − p) in expectation and letting it through costs c\_FN · p, so flag exactly when p > c\_FP/(c\_FP + c\_FN). The threshold depends only on the ratio of the two costs, not on prevalence: prevalence is already inside p.

### 4. The threshold that maximizes F1 is half the best F1

Write F1 = 2TP/(2TP + FP + FN) = 2TP/D with D = TP + FP + P, since FN = P − TP. Now consider flagging one more case, whose calibrated probability of being positive is p. In expectation TP grows by p while D grows by exactly 1, because TP + FP counts every flagged case. The ratio improves when

```math
\frac{2(TP + p)}{D + 1} \gt \frac{2\,TP}{D} \iff D\,p \gt TP \iff p \gt \frac{TP}{D} = \frac{F_1}{2}
```

So at the optimum every case with p above F1\*/2 is flagged and none below it: the best threshold is half the best F1 (Lipton, Elkan and Naryanaswamy, 2014). Two consequences: a model with a low achievable F1, as on rare outcomes, needs a low threshold; and the default threshold of 0.5 is F1-optimal only for a perfect model. On the RAND training folds, the empirical best threshold was 0.078 with F1 0.216, and the threshold F1\*/2 = 0.108 gave F1 0.200: the F1 curve is flat and noisy near its top, and the probabilities are only approximately calibrated.

### 5. The Brier score splits into reliability, resolution and uncertainty

Group the predictions into K bins; in bin k there are nₖ cases, all predicted fₖ, of which a share ōₖ are positive; ō is the overall rate. Within a bin, Σ(fₖ − yᵢ)² = nₖ(fₖ − ōₖ)² + nₖōₖ(1 − ōₖ), the usual split of a sum of squares around the bin mean. Summing over bins and using Σ nₖōₖ(1 − ōₖ) = nō(1 − ō) − Σ nₖ(ōₖ − ō)² gives Murphy's (1973) decomposition:

```math
\text{Brier} = \underbrace{\frac{1}{n}\sum_k n_k (f_k - \bar o_k)^2}_{\text{reliability}} \; - \; \underbrace{\frac{1}{n}\sum_k n_k (\bar o_k - \bar o)^2}_{\text{resolution}} \; + \; \underbrace{\bar o\,(1 - \bar o)}_{\text{uncertainty}}
```

Reliability is the calibration error, zero when each bin's prediction equals its observed rate. Resolution rewards predictions that separate cases into groups with different rates; a model that predicts the base rate for everyone has zero resolution and zero reliability error, and its Brier score is the uncertainty ō(1 − ō), 0.24 in the worked example. Uncertainty belongs to the data, not the model, which is why Brier scores on test sets with different prevalences cannot be compared. The split is exact when the predictions take K distinct values and approximate when continuous predictions are binned.

### 6. Each regression error rewards a different summary

For a target Y with some distribution, choose the single prediction c that minimizes the expected error. For squared error, d/dc E(Y − c)² = −2E(Y − c) = 0 gives c = E\[Y\], the mean. For absolute error, the derivative of E|Y − c| is P(Y < c) − P(Y > c), zero at the median. For the pinball loss at level τ it is (1 − τ)P(Y < c) − τ P(Y > c), zero where P(Y < c) = τ, the τ-quantile. So RMSE favours models that predict the mean and MAE models that predict the median. On skewed targets such as costs or doctor visits the two differ, and a model fitted for one is handicapped when scored by the other: pick the error that names the summary your decision needs.

## [L3] In practice

Most wrong evaluations are not wrong formulas: they are leaks between training and test data, missing baselines, thresholds tuned on the test set, and differences reported without their noise. This layer is a workflow that avoids them, with a script that shows three of them.

### A workflow

1. **Write down the decision first.** Who acts on the prediction, what they do, and what each kind of error costs. The metric follows from that, not from habit.
2. **Pick one primary metric and a few guardrails.** The primary metric decides between models; guardrails (calibration, latency, performance on key slices) must not get worse.
3. **Split before you look.** Hold out a test set and do not touch it until the end. Choose the split to match how the model will be used (the table below).
4. **Put every learned step inside the pipeline.** Scaling, imputation, feature selection and target encoding all learn from data; fitted on all the data before the split, they leak the test labels into training.
5. **Compare with baselines.** A model that predicts the base rate, the majority class or the mean, and the simple model you would ship otherwise. A number without a baseline cannot be read.
6. **Tune on validation folds, test once.** Hyperparameters and the decision threshold are chosen by cross-validation on the training data; scikit-learn's `TunedThresholdClassifierCV` (since 1.5) does the threshold. The test set is scored once.
7. **Report the interval and the slices.** The test score with a confidence interval (the theory layer), and the score on the groups that matter: regions, devices, age bands, rare classes.

### Choosing a split

| Situation | Split | Why |
| --- | --- | --- |
| Independent cases | `KFold` or `StratifiedKFold` | Stratifying keeps each fold's class mix, which matters for rare positives |
| Several rows per person, patient, user or session | `GroupKFold`, `StratifiedGroupKFold` | A person in both training and test lets the model recognize the person instead of learning the pattern |
| Predicting the future | `TimeSeriesSplit`, or train on the past and test on a later period | A random split lets the model see the future it will be asked to predict |
| Hyperparameters chosen and error estimated | Nested cross-validation | The folds that choose cannot also judge the choice |
| A few hundred cases | `RepeatedStratifiedKFold` | One split's score varies a lot; averaging over repeats steadies it |

The RAND experiment followed its participants for several years, so its 20,190 person-years include several years of the same people. The statsmodels copy carries no person identifier, so the random splits in this chapter can put years of one person on both sides of a split, which can flatter the scores. With an identifier, `StratifiedGroupKFold` would be the right split.

### Three mistakes, measured: `practice_pipeline.py`

```python
"""Evaluation in practice: a leak that fakes skill, baselines, and choosing a threshold.

1. Pure noise: selecting features on all the data before cross-validation reports skill
   that does not exist; selecting inside the pipeline does not.
2. RAND, 10+ doctor visits: a logistic regression against base-rate and coin-flip baselines,
   on six scores at once.
3. The F1-optimal threshold, chosen on training folds and applied to a held-out test set,
   compared with one chosen on the test set itself. Writes thresholds.csv.
"""

import numpy as np
import statsmodels.api as sm
from sklearn.dummy import DummyClassifier
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_predict,
    cross_val_score,
    cross_validate,
    train_test_split,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from metrics import threshold_counts

rng = np.random.default_rng(0)
folds = StratifiedKFold(5, shuffle=True, random_state=0)

# 1. A leak: 100 cases, 10,000 noise features, random labels
X_noise = rng.normal(size=(100, 10_000))
y_noise = rng.integers(0, 2, size=100)
# the leak: the 20 features are picked using every label, test folds included
leaky_X = SelectKBest(f_classif, k=20).fit_transform(X_noise, y_noise)
leaky = cross_val_score(LogisticRegression(), leaky_X, y_noise, cv=folds)
honest = cross_val_score(
    make_pipeline(SelectKBest(f_classif, k=20), LogisticRegression()),
    X_noise,
    y_noise,
    cv=folds,
)
print("1. noise only (true accuracy 0.5), 5-fold cross-validated accuracy")
print(
    f"   features chosen before the split: {leaky.mean():.3f} (folds {np.round(leaky, 2)})"
)
print(
    f"   features chosen inside each fold: {honest.mean():.3f} (folds {np.round(honest, 2)})"
)

# 2. Baselines on the RAND data
df = sm.datasets.randhie.load_pandas().data
y = (df["mdvis"] >= 10).to_numpy(dtype=int)
X = df.drop(columns="mdvis").to_numpy(dtype=float)
scoring = [
    "accuracy",
    "balanced_accuracy",
    "roc_auc",
    "average_precision",
    "neg_log_loss",
    "neg_brier_score",
]
models = {
    "base rate (prior)": DummyClassifier(strategy="prior"),
    "coin flip": DummyClassifier(strategy="uniform", random_state=0),
    "logistic regression": make_pipeline(StandardScaler(), LogisticRegression()),
}
print(f"\n2. RAND, {len(y)} person-years, prevalence {y.mean():.4f}; 5-fold means")
labels = ["accuracy", "bal. acc.", "ROC AUC", "AP", "log loss", "Brier"]
print(f"   {'model':20s}" + "".join(f"{label:>10s}" for label in labels))
for name, model in models.items():
    res = cross_validate(model, X, y, cv=folds, scoring=scoring)
    vals = [abs(res[f"test_{s}"].mean()) for s in scoring]
    print(f"   {name:20s}" + "".join(f"{v:10.4f}" for v in vals))

# 3. The threshold that maximizes F1: choose it on training folds, then test it
X_tr, X_te, y_tr, y_te = train_test_split(
    X, y, test_size=0.3, stratify=y, random_state=0
)
model = make_pipeline(StandardScaler(), LogisticRegression())
p_oof = cross_val_predict(model, X_tr, y_tr, cv=folds, method="predict_proba")[:, 1]


def f1_by_threshold(yy: np.ndarray, pp: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    tps, fps, thr = threshold_counts(yy, pp)
    return thr, 2 * tps / (tps + fps + tps[-1])  # 2TP / (2TP + FP + FN), as FN = P - TP


thr_tr, f1_tr = f1_by_threshold(y_tr, p_oof)
best = int(np.argmax(f1_tr))
t_star, f1_star = float(thr_tr[best]), float(f1_tr[best])
print("\n3. F1 against the threshold, on out-of-fold training predictions")
print(
    f"   best threshold {t_star:.4f} gives F1 {f1_star:.4f}; F1*/2 = {f1_star / 2:.4f}"
)
half = f1_score(y_tr, (p_oof >= f1_star / 2).astype(int))
print(f"   at the threshold F1*/2 instead: F1 {half:.4f}")
print(
    f"   at the default threshold 0.5: F1 {f1_score(y_tr, (p_oof >= 0.5).astype(int)):.4f}"
)
model.fit(X_tr, y_tr)
p_te = model.predict_proba(X_te)[:, 1]
thr_te, f1_te = f1_by_threshold(y_te, p_te)
print(
    f"   test set ({len(y_te)} cases), threshold {t_star:.4f} from training: "
    f"F1 {f1_score(y_te, (p_te >= t_star).astype(int)):.4f}"
)
print(
    f"   test set, threshold tuned on the test set itself ({thr_te[np.argmax(f1_te)]:.4f}): "
    f"F1 {f1_te.max():.4f}  <- optimistic"
)

# precision, recall and F1 against the threshold, on the training folds, for the chart
grid = np.round(np.arange(0.01, 0.41, 0.01), 2)
with open("thresholds.csv", "w") as f:
    f.write("threshold,precision,recall,f1\n")
    for t in grid:
        flagged = p_oof >= t
        tp = int(np.sum(flagged & (y_tr == 1)))
        prec = tp / max(int(flagged.sum()), 1)
        rec = tp / int(y_tr.sum())
        f1 = 2 * prec * rec / (prec + rec) if tp else 0.0
        f.write(f"{t:.2f},{prec:.4f},{rec:.4f},{f1:.4f}\n")
```

Output:

```text
1. noise only (true accuracy 0.5), 5-fold cross-validated accuracy
   features chosen before the split: 0.870 (folds [0.95 0.85 0.75 0.95 0.85])
   features chosen inside each fold: 0.470 (folds [0.55 0.6  0.4  0.35 0.45])

2. RAND, 20190 person-years, prevalence 0.0573; 5-fold means
   model                 accuracy bal. acc.   ROC AUC        AP  log loss     Brier
   base rate (prior)       0.9427    0.5000    0.5000    0.0573    0.2193    0.0540
   coin flip               0.4939    0.5101    0.5000    0.0573    0.6931    0.2500
   logistic regression     0.9426    0.5015    0.6786    0.1395    0.2070    0.0523

3. F1 against the threshold, on out-of-fold training predictions
   best threshold 0.0780 gives F1 0.2156; F1*/2 = 0.1078
   at the threshold F1*/2 instead: F1 0.2002
   at the default threshold 0.5: F1 0.0073
   test set (6057 cases), threshold 0.0780 from training: F1 0.2016
   test set, threshold tuned on the test set itself (0.0748): F1 0.2063  <- optimistic
```

**Reading it.**

- **The leak.** On pure noise, where no model can beat 0.5, choosing the 20 "best" of 10,000 features on all the data before cross-validating reports an accuracy of 0.870. The same selection inside each fold reports 0.470, the truth plus noise. The leaky version picked features that happen to match the labels of the test folds.
- **The baselines.** The logistic regression's accuracy, 0.9426, is below the base-rate model's 0.9427, and its balanced accuracy at the default threshold, 0.5015, is barely above a coin's. The scores that use the whole ranking or the probabilities tell the truth: ROC AUC 0.679 against 0.500, average precision 0.140 against the base rate 0.057, log loss 0.207 against 0.219, Brier 0.0523 against 0.0540. The coin flip's log loss of 0.693 and Brier score of 0.250 show what proper scores do to a model that says 0.5 for everyone.
- **The threshold.** At the default 0.5 the F1 is 0.007. The threshold chosen on the training folds, 0.078, gives F1 0.202 on the test set. Tuning it on the test set itself reports 0.206: a small optimism here, with one parameter and 6,057 cases, and a larger one with many choices and fewer cases (the theory layer).

**Precision, recall and F1 against the threshold.** Drawn from `thresholds.csv`, the training-fold curves show the trade: lowering the threshold raises recall and lowers precision, and F1 peaks in a broad, noisy plateau between about 0.07 and 0.12, well below the default 0.5.

![F1 is highest near a threshold of 0.08, far below the default 0.5. thresholds.csv from practice_pipeline.py · RAND training folds · thresholds 0.01 to 0.40 in steps of 0.01](images/2-f1-is-highest-near-a-threshold.png)

*thresholds.csv from practice\_pipeline.py · RAND training folds · thresholds 0.01 to 0.40 in steps of 0.01*

### More than two classes, and rare ones

- **Say which average.** Macro F1 treats every class equally, so a rare class with poor F1 pulls it down; micro F1 is accuracy in disguise and hides that class. Report per-class precision and recall next to any average (`classification_report`).
- **Read average precision against its base rate.** An AP of 0.14 is good at 5.7% prevalence and poor at 50%.
- **Resampling changes the test set, not only the training set.** Oversampled or undersampled training data is fine with the intercept correction of chapter [12.3](../03-logistic-regression-and-glms/README.md); a resampled *test* set changes precision, AP, accuracy and the Brier score, and must not be reported as if it were the real population.

### Common mistakes

- Scoring on the training data, or tuning anything on the test set and reporting it.
- Fitting a scaler, imputer, feature selector or target encoder before the split.
- Random splits for grouped or time-ordered data.
- Reporting accuracy on a rare outcome, or ROC AUC alone when the decision depends on precision.
- Comparing AP or the Brier score across test sets with different prevalences.
- Using the default threshold of 0.5 without asking what the costs are.
- Reporting a difference of 0.01 between two models without an interval or a paired test.
- Reporting `r2_score` or `accuracy` from `model.score` without checking which metric that method computes.

## [L3–L4] Rust

Two crates. `metrics-rs` has no dependencies: it reproduces the worked example and the RAND comparison of the Python layer to the last digit, and computes an exact ROC AUC over 10,000,000 scores in 0.6–0.7 seconds. `metrics-ext` runs the same cases through linfa 0.9.0's metrics and finds two faults: with the call order its documentation shows, precision and recall come out swapped, and its ROC curve counts in 32-bit floats, which stop counting at 16,777,216 and give a wrong AUC on larger data. Both crates pass `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings`.

### Design

- **Counts are integers.** `Counts` holds u64 cells and computes each rate from them in f64, so nothing is lost however many cases there are.
- **One sort, one sweep.** `roc_auc` sorts (score, label) pairs once and walks up from the lowest score, a group of tied scores at a time; a positive earns one point for every negative below it and half a point for each tied negative. That is the pair-counting definition of AUC, computed in O(n log n).
- **DeLong from ranks.** `delong` computes, for each positive, the share of negatives it beats, and for each negative, the share of positives above it, from three rankings; their variances and covariances across models give the covariance matrix of the AUCs (the theory layer).
- **A mergeable sketch.** `BinnedAuc` keeps two histograms of the scores, one per class. Histograms built on separate shards add up to the histogram of the whole data, so it can be computed in one pass, on many machines, and merged.

### The library: `src/lib.rs`

```rust
//! Evaluation metrics for binary classifiers, with no dependencies.
//!
//! Counts at a threshold and the rates built from them; exact ROC AUC and average precision
//! from one sort; DeLong's covariance for comparing AUCs on the same cases; and a streaming,
//! mergeable histogram that approximates ROC AUC in one pass over data of any size.

/// The four cells of a binary confusion matrix.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct Counts {
    pub tp: u64,
    pub fp: u64,
    pub fn_: u64,
    pub tn: u64,
}

impl Counts {
    /// Counts for labels `y` and decisions `pred` (true = positive).
    pub fn new(y: &[bool], pred: &[bool]) -> Self {
        let mut c = Counts::default();
        for (&t, &p) in y.iter().zip(pred) {
            match (t, p) {
                (true, true) => c.tp += 1,
                (false, true) => c.fp += 1,
                (true, false) => c.fn_ += 1,
                (false, false) => c.tn += 1,
            }
        }
        c
    }

    fn total(&self) -> f64 {
        (self.tp + self.fp + self.fn_ + self.tn) as f64
    }

    pub fn accuracy(&self) -> f64 {
        (self.tp + self.tn) as f64 / self.total()
    }

    /// TP / (TP + FP): of the cases flagged, the share that are positive.
    pub fn precision(&self) -> f64 {
        self.tp as f64 / (self.tp + self.fp) as f64
    }

    /// TP / (TP + FN): of the positives, the share flagged.
    pub fn recall(&self) -> f64 {
        self.tp as f64 / (self.tp + self.fn_) as f64
    }

    pub fn f1(&self) -> f64 {
        2.0 * self.tp as f64 / (2 * self.tp + self.fp + self.fn_) as f64
    }

    pub fn mcc(&self) -> f64 {
        let (tp, fp, fn_, tn) = (
            self.tp as f64,
            self.fp as f64,
            self.fn_ as f64,
            self.tn as f64,
        );
        (tp * tn - fp * fn_) / ((tp + fp) * (tp + fn_) * (tn + fp) * (tn + fn_)).sqrt()
    }
}

/// Indices that sort `s` in increasing order.
fn order(s: &[f64]) -> Vec<usize> {
    let mut idx: Vec<usize> = (0..s.len()).collect();
    idx.sort_unstable_by(|&a, &b| s[a].total_cmp(&s[b]));
    idx
}

/// Exact ROC AUC: the share of (positive, negative) pairs ranked correctly, ties counting half.
/// One sort of (score, label) pairs, then one sweep from the lowest score up, a group of tied
/// scores at a time.
pub fn roc_auc(y: &[bool], s: &[f64]) -> f64 {
    let mut pairs: Vec<(f64, bool)> = s.iter().copied().zip(y.iter().copied()).collect();
    pairs.sort_unstable_by(|a, b| a.0.total_cmp(&b.0));
    let (mut neg_below, mut correct) = (0u64, 0.0f64);
    let mut i = 0;
    while i < pairs.len() {
        let (mut pos, mut neg) = (0u64, 0u64);
        let mut j = i;
        while j < pairs.len() && pairs[j].0 == pairs[i].0 {
            if pairs[j].1 {
                pos += 1
            } else {
                neg += 1
            }
            j += 1;
        }
        correct += pos as f64 * (neg_below as f64 + 0.5 * neg as f64);
        neg_below += neg;
        i = j;
    }
    let n_pos = y.iter().filter(|&&t| t).count() as f64;
    correct / (n_pos * (y.len() as f64 - n_pos))
}

/// Average precision: sum over thresholds of (recall step) x (precision there),
/// one threshold per distinct score, as in scikit-learn.
pub fn average_precision(y: &[bool], s: &[f64]) -> f64 {
    let mut pairs: Vec<(f64, bool)> = s.iter().copied().zip(y.iter().copied()).collect();
    pairs.sort_unstable_by(|a, b| b.0.total_cmp(&a.0)); // highest first
    let n_pos = y.iter().filter(|&&t| t).count() as f64;
    let (mut tp, mut fp, mut ap) = (0u64, 0u64, 0.0);
    let mut i = 0;
    while i < pairs.len() {
        let tp_before = tp;
        let mut j = i;
        while j < pairs.len() && pairs[j].0 == pairs[i].0 {
            if pairs[j].1 {
                tp += 1
            } else {
                fp += 1
            }
            j += 1;
        }
        ap += (tp - tp_before) as f64 / n_pos * (tp as f64 / (tp + fp) as f64);
        i = j;
    }
    ap
}

/// Mean log loss, probabilities clipped to [eps, 1 - eps].
pub fn log_loss(y: &[bool], p: &[f64]) -> f64 {
    let eps = f64::EPSILON;
    let total: f64 = y
        .iter()
        .zip(p)
        .map(|(&t, &q)| {
            let q = q.clamp(eps, 1.0 - eps);
            if t { -q.ln() } else { -(1.0 - q).ln() }
        })
        .sum();
    total / y.len() as f64
}

pub fn brier(y: &[bool], p: &[f64]) -> f64 {
    let total: f64 = y
        .iter()
        .zip(p)
        .map(|(&t, &q)| (q - f64::from(u8::from(t))).powi(2))
        .sum();
    total / y.len() as f64
}

/// Ranks 1..n of `s`, ties sharing their average rank.
fn midranks(s: &[f64]) -> Vec<f64> {
    let idx = order(s);
    let mut r = vec![0.0; s.len()];
    let mut i = 0;
    while i < idx.len() {
        let mut j = i;
        while j < idx.len() && s[idx[j]] == s[idx[i]] {
            j += 1;
        }
        let avg = (i + 1 + j) as f64 / 2.0; // ranks i+1 ..= j
        for &k in &idx[i..j] {
            r[k] = avg;
        }
        i = j;
    }
    r
}

/// DeLong (1988): AUCs of several score vectors on the same cases, and their covariance matrix.
pub fn delong(y: &[bool], scores: &[&[f64]]) -> (Vec<f64>, Vec<Vec<f64>>) {
    let m = y.iter().filter(|&&t| t).count();
    let n = y.len() - m;
    let mut v10 = Vec::new(); // per score vector: for each positive, the share of negatives below it
    let mut v01 = Vec::new(); // for each negative, the share of positives above it
    for s in scores {
        let all = midranks(s);
        let pos: Vec<f64> = s
            .iter()
            .zip(y)
            .filter(|(_, t)| **t)
            .map(|(v, _)| *v)
            .collect();
        let neg: Vec<f64> = s
            .iter()
            .zip(y)
            .filter(|(_, t)| !**t)
            .map(|(v, _)| *v)
            .collect();
        let (r_pos, r_neg) = (midranks(&pos), midranks(&neg));
        let (mut a, mut b) = (Vec::with_capacity(m), Vec::with_capacity(n));
        let (mut ip, mut ineg) = (0, 0);
        for (k, &t) in y.iter().enumerate() {
            if t {
                a.push((all[k] - r_pos[ip]) / n as f64);
                ip += 1;
            } else {
                b.push(1.0 - (all[k] - r_neg[ineg]) / m as f64);
                ineg += 1;
            }
        }
        v10.push(a);
        v01.push(b);
    }
    let mean = |v: &[f64]| v.iter().sum::<f64>() / v.len() as f64;
    let cov = |a: &[f64], b: &[f64]| {
        let (ma, mb) = (mean(a), mean(b));
        a.iter()
            .zip(b)
            .map(|(x, z)| (x - ma) * (z - mb))
            .sum::<f64>()
            / (a.len() - 1) as f64
    };
    let aucs: Vec<f64> = v10.iter().map(|v| mean(v)).collect();
    let k = scores.len();
    let c = (0..k)
        .map(|i| {
            (0..k)
                .map(|j| cov(&v10[i], &v10[j]) / m as f64 + cov(&v01[i], &v01[j]) / n as f64)
                .collect()
        })
        .collect();
    (aucs, c)
}

/// A one-pass, mergeable approximation of ROC AUC: per-class histograms of scores in [0, 1].
/// Two histograms built on different shards add up to the histogram of the whole data.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BinnedAuc {
    pos: Vec<u64>,
    neg: Vec<u64>,
}

impl BinnedAuc {
    pub fn new(bins: usize) -> Self {
        BinnedAuc {
            pos: vec![0; bins],
            neg: vec![0; bins],
        }
    }

    pub fn update(&mut self, label: bool, score: f64) {
        let bins = self.pos.len();
        let b = ((score * bins as f64) as usize).min(bins - 1);
        if label {
            self.pos[b] += 1
        } else {
            self.neg[b] += 1
        }
    }

    pub fn merge(&mut self, other: &BinnedAuc) {
        for (a, b) in self.pos.iter_mut().zip(&other.pos) {
            *a += b;
        }
        for (a, b) in self.neg.iter_mut().zip(&other.neg) {
            *a += b;
        }
    }

    /// Pairs in different bins count by bin order; pairs in the same bin count half.
    pub fn auc(&self) -> f64 {
        let (mut neg_below, mut pairs) = (0u64, 0.0f64);
        for (&p, &n) in self.pos.iter().zip(&self.neg) {
            pairs += p as f64 * (neg_below as f64 + 0.5 * n as f64);
            neg_below += n;
        }
        let n_pos: u64 = self.pos.iter().sum();
        pairs / (n_pos as f64 * neg_below as f64)
    }
}
```

Seven tests check the worked example by hand: the four counts and five rates, AUC as 21 of 24 pairs and 0.5 when every score ties, AUC unchanged when probabilities are replaced by their log-odds, average precision, DeLong's variance computed from the two lists of shares, log loss and the Brier score, and that two histograms built on alternate cases merge into the histogram of all of them.

```text
running 7 tests
test tests::auc_counts_pairs ... ok
test tests::auc_ignores_monotone_transforms ... ok
test tests::average_precision_by_hand ... ok
test tests::binned_auc_merges_and_converges ... ok
test tests::delong_variance_by_hand ... ok
test tests::log_loss_and_brier ... ok
test tests::rates_at_threshold ... ok
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

### A program: `src/main.rs`

The program scores the worked example, repeats the paired comparison of the two RAND models from the labels and scores that `uncertainty.py` saved, and then times exact and binned AUC on 10,000,000 scores it generates itself.

```rust
use metrics_rs::{BinnedAuc, Counts, average_precision, brier, delong, log_loss, roc_auc};
use std::time::Instant;

type Scores = (Vec<bool>, Vec<f64>, Vec<f64>);

/// Labels and the two models' scores written by python/uncertainty.py.
fn read_scores(path: &str) -> Result<Scores, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let (mut y, mut a, mut b) = (Vec::new(), Vec::new(), Vec::new());
    for line in text.lines().skip(1).filter(|l| !l.is_empty()) {
        let mut parts = line.split(',');
        let mut next = || parts.next().ok_or("short line");
        y.push(next()? == "1");
        a.push(next()?.parse()?);
        b.push(next()?.parse()?);
    }
    Ok((y, a, b))
}

/// xorshift64* uniform numbers on [0, 1) and Box-Muller normals, so the crate needs no rand.
struct Rng(u64);

impl Rng {
    fn uniform(&mut self) -> f64 {
        self.0 ^= self.0 >> 12;
        self.0 ^= self.0 << 25;
        self.0 ^= self.0 >> 27;
        (self.0.wrapping_mul(0x2545_F491_4F6C_DD1D) >> 11) as f64 / (1u64 << 53) as f64
    }

    fn normal(&mut self) -> f64 {
        let (u, v) = (1.0 - self.uniform(), self.uniform());
        (-2.0 * u.ln()).sqrt() * (std::f64::consts::TAU * v).cos()
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1. The worked example
    let s = [0.95, 0.85, 0.80, 0.70, 0.55, 0.45, 0.40, 0.30, 0.20, 0.10];
    let y = [
        true, true, false, true, false, true, false, false, false, false,
    ];
    let pred: Vec<bool> = s.iter().map(|&v| v >= 0.5).collect();
    let c = Counts::new(&y, &pred);
    println!(
        "worked example: TP {}, FP {}, FN {}, TN {}; precision {:.4}, recall {:.4}, F1 {:.4}, MCC {:.4}",
        c.tp,
        c.fp,
        c.fn_,
        c.tn,
        c.precision(),
        c.recall(),
        c.f1(),
        c.mcc()
    );
    let (aucs, cov) = delong(&y, &[&s]);
    println!(
        "  ROC AUC {:.4} (DeLong s.e. {:.4}), average precision {:.4}, log loss {:.4}, Brier {:.4}",
        roc_auc(&y, &s),
        cov[0][0].sqrt(),
        average_precision(&y, &s),
        log_loss(&y, &s),
        brier(&y, &s)
    );
    assert!((aucs[0] - roc_auc(&y, &s)).abs() < 1e-12);

    // 2. Two models on the RAND test set: DeLong's paired comparison, as in uncertainty.py
    let (y, a, b) = read_scores("../python/rand_test_scores.csv")?;
    let (aucs, cov) = delong(&y, &[&a, &b]);
    let diff = aucs[0] - aucs[1];
    let se_diff = (cov[0][0] + cov[1][1] - 2.0 * cov[0][1]).sqrt();
    println!("\nRAND test set: {} person-years", y.len());
    println!(
        "  model A: AUC {:.4} (s.e. {:.4}); model B: AUC {:.4} (s.e. {:.4})",
        aucs[0],
        cov[0][0].sqrt(),
        aucs[1],
        cov[1][1].sqrt()
    );
    println!(
        "  difference {:.4}, paired s.e. {:.4}, z = {:.2}; average precision A {:.4}, B {:.4}",
        diff,
        se_diff,
        diff / se_diff,
        average_precision(&y, &a),
        average_precision(&y, &b)
    );

    // 3. Scale: 10,000,000 scores, exact by sorting and approximate by binning
    let n = 10_000_000;
    let mut rng = Rng(42);
    let mut labels = Vec::with_capacity(n);
    let mut scores = Vec::with_capacity(n);
    for _ in 0..n {
        let t = rng.uniform() < 0.05;
        let z = rng.normal() + if t { 1.0 } else { 0.0 } - 3.0;
        labels.push(t);
        scores.push(1.0 / (1.0 + (-z).exp()));
    }
    let n_pos = labels.iter().filter(|&&t| t).count();
    println!("\n{n} scores, {n_pos} positive");
    let t0 = Instant::now();
    let exact = roc_auc(&labels, &scores);
    println!(
        "  exact AUC (sort and sweep)      {exact:.6}  {:8.1} ms",
        t0.elapsed().as_secs_f64() * 1e3
    );
    for bins in [100, 1_000, 100_000] {
        let t0 = Instant::now();
        let mut h = BinnedAuc::new(bins);
        for (&t, &v) in labels.iter().zip(&scores) {
            h.update(t, v);
        }
        let approx = h.auc();
        println!(
            "  binned, {bins:>7} bins           {approx:.6}  {:8.1} ms   error {:+.1e}",
            t0.elapsed().as_secs_f64() * 1e3,
            approx - exact
        );
    }
    // eight shards, as eight machines would see them, merged into one histogram
    let mut whole = BinnedAuc::new(1_000);
    let shard = n / 8;
    for k in 0..8 {
        let mut part = BinnedAuc::new(1_000);
        for i in k * shard..(k + 1) * shard {
            part.update(labels[i], scores[i]);
        }
        whole.merge(&part);
    }
    let mut single = BinnedAuc::new(1_000);
    for (&t, &v) in labels.iter().zip(&scores) {
        single.update(t, v);
    }
    println!(
        "  eight shards merged give the same histogram as one pass: {}",
        whole == single
    );
    Ok(())
}
```

Output (the fourth of four runs):

```text
worked example: TP 3, FP 2, FN 1, TN 4; precision 0.6000, recall 0.7500, F1 0.6667, MCC 0.4082
  ROC AUC 0.8750 (DeLong s.e. 0.1169), average precision 0.8542, log loss 0.4973, Brier 0.1660

RAND test set: 6057 person-years
  model A: AUC 0.6590 (s.e. 0.0158); model B: AUC 0.5530 (s.e. 0.0160)
  difference 0.1059, paired s.e. 0.0159, z = 6.65; average precision A 0.1369, B 0.0688

10000000 scores, 499525 positive
  exact AUC (sort and sweep)      0.759637     724.5 ms
  binned,     100 bins           0.758792      54.2 ms   error -8.5e-4
  binned,    1000 bins           0.759628      41.7 ms   error -8.8e-6
  binned,  100000 bins           0.759637      35.8 ms   error +2.4e-10
  eight shards merged give the same histogram as one pass: true
```

**Reading it.** The worked example's numbers match the hand calculation and the Python layer; its DeLong standard error of 0.117 says that, with ten cases, an AUC of 0.875 is compatible with anything from mediocre to perfect. The RAND comparison reproduces `uncertainty.py` exactly: AUCs 0.6590 and 0.5530, standard errors 0.0158 and 0.0160, a paired standard error of 0.0159 for the difference and z = 6.65. On 10,000,000 scores, a histogram with 1,000 bins is off by 8.8e-6 and with 100,000 bins by 2.4e-10, in about 40 ms against 600–725 ms for the exact sort, and eight shards merge into exactly the same histogram.

### The library route: linfa

`metrics-ext` puts the same cases through linfa 0.9.0, whose `ConfusionMatrix` and `BinaryClassification::roc` are the crate's classification metrics. linfa works in f32 throughout.

```rust
//! The library route: linfa 0.9's classification metrics on the same cases as metrics-rs.
//! linfa computes in f32 and keeps its ROC counts in f32 as well.

use linfa::prelude::*;
use metrics_rs::{Counts, roc_auc};
use ndarray::Array1;
use std::time::Instant;

type Scores = (Vec<bool>, Vec<f64>, Vec<f64>);

fn read_scores(path: &str) -> Result<Scores, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let (mut y, mut a, mut b) = (Vec::new(), Vec::new(), Vec::new());
    for line in text.lines().skip(1).filter(|l| !l.is_empty()) {
        let mut parts = line.split(',');
        let mut next = || parts.next().ok_or("short line");
        y.push(next()? == "1");
        a.push(next()?.parse()?);
        b.push(next()?.parse()?);
    }
    Ok((y, a, b))
}

/// linfa's ROC AUC for f64 scores (converted to its f32 probability type).
fn linfa_auc(y: &[bool], s: &[f64]) -> Result<f32, linfa::Error> {
    let probs: Array1<Pr> = s.iter().map(|&v| Pr::new(v as f32)).collect();
    Ok(probs.roc(y)?.area_under_curve())
}

/// The same xorshift64* and Box-Muller generator as metrics-rs, so the data match.
struct Rng(u64);

impl Rng {
    fn uniform(&mut self) -> f64 {
        self.0 ^= self.0 >> 12;
        self.0 ^= self.0 << 25;
        self.0 ^= self.0 >> 27;
        (self.0.wrapping_mul(0x2545_F491_4F6C_DD1D) >> 11) as f64 / (1u64 << 53) as f64
    }

    fn normal(&mut self) -> f64 {
        let (u, v) = (1.0 - self.uniform(), self.uniform());
        (-2.0 * u.ln()).sqrt() * (std::f64::consts::TAU * v).cos()
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1. The worked example: confusion matrix and its rates, both libraries
    let s = [0.95, 0.85, 0.80, 0.70, 0.55, 0.45, 0.40, 0.30, 0.20, 0.10];
    let y = [
        true, true, false, true, false, true, false, false, false, false,
    ];
    let pred: Vec<bool> = s.iter().map(|&v| v >= 0.5).collect();
    let ours = Counts::new(&y, &pred);
    let truth: Array1<usize> = y.iter().map(|&t| usize::from(t)).collect();
    let decided: Array1<usize> = pred.iter().map(|&p| usize::from(p)).collect();
    let cm = decided.confusion_matrix(&truth)?; // the call order linfa's documentation shows
    println!("worked example, linfa: predictions.confusion_matrix(&truth)");
    println!("{cm:?}");
    println!("            ours    linfa");
    println!("precision   {:.4}  {:.4}", ours.precision(), cm.precision());
    println!("recall      {:.4}  {:.4}", ours.recall(), cm.recall());
    println!("F1          {:.4}  {:.4}", ours.f1(), cm.f1_score());
    println!("accuracy    {:.4}  {:.4}", ours.accuracy(), cm.accuracy());
    println!("MCC         {:.4}  {:.4}", ours.mcc(), cm.mcc());
    let swapped = truth.confusion_matrix(&decided)?;
    println!(
        "truth.confusion_matrix(&predictions) instead: precision {:.4}, recall {:.4}",
        swapped.precision(),
        swapped.recall()
    );
    println!(
        "ROC AUC: ours {:.4}, linfa {:.4}",
        roc_auc(&y, &s),
        linfa_auc(&y, &s)?
    );

    // 2. The RAND test set
    let (y, a, b) = read_scores("../python/rand_test_scores.csv")?;
    println!("\nRAND test set, {} person-years", y.len());
    for (name, sc) in [("A", &a), ("B", &b)] {
        println!(
            "  model {name}: ROC AUC ours {:.6}, linfa {:.6}",
            roc_auc(&y, sc),
            linfa_auc(&y, sc)?
        );
    }

    // 3. Scale: f32 counts stop at 2^24 = 16,777,216
    for n in [10_000_000usize, 20_000_000] {
        let mut rng = Rng(42);
        let mut labels = Vec::with_capacity(n);
        let mut scores = Vec::with_capacity(n);
        for _ in 0..n {
            let t = rng.uniform() < 0.05;
            let z = rng.normal() + if t { 1.0 } else { 0.0 } - 3.0;
            labels.push(t);
            scores.push(1.0 / (1.0 + (-z).exp()));
        }
        let n_neg = labels.iter().filter(|&&t| !t).count();
        let t0 = Instant::now();
        let exact = roc_auc(&labels, &scores);
        let t_ours = t0.elapsed().as_secs_f64() * 1e3;
        let t0 = Instant::now();
        let lin = linfa_auc(&labels, &scores)?;
        let t_lin = t0.elapsed().as_secs_f64() * 1e3;
        println!(
            "\n{n} scores ({n_neg} negative): ours {exact:.6} ({t_ours:.1} ms), \
             linfa {lin:.6} ({t_lin:.1} ms), difference {:+.1e}",
            f64::from(lin) - exact
        );
    }
    Ok(())
}
```

Output (the fourth of four runs):

```text
worked example, linfa: predictions.confusion_matrix(&truth)

classes    | 1          | 0         
1          | 3          | 2         
0          | 1          | 4         

            ours    linfa
precision   0.6000  0.7500
recall      0.7500  0.6000
F1          0.6667  0.6667
accuracy    0.7000  0.7000
MCC         0.4082  0.4082
truth.confusion_matrix(&predictions) instead: precision 0.6000, recall 0.7500
ROC AUC: ours 0.8750, linfa 0.8750

RAND test set, 6057 person-years
  model A: ROC AUC ours 0.658959, linfa 0.658960
  model B: ROC AUC ours 0.553049, linfa 0.553049

10000000 scores (9500475 negative): ours 0.759637 (720.4 ms), linfa 0.759898 (689.6 ms), difference +2.6e-4

20000000 scores (19000612 negative): ours 0.760231 (1317.5 ms), linfa 0.825635 (1283.2 ms), difference +6.5e-2
```

**Reading it.**

- **Precision and recall are swapped.** linfa's documentation builds the matrix as `predictions.confusion_matrix(&truth)`, and so does this program. The matrix it prints has predictions in its rows (3 and 2 in the row for "predicted 1"), but `precision()` divides by a column total and `recall()` by a row total, so linfa reports precision 0.75 and recall 0.60 where the true values are 0.60 and 0.75. Building the matrix the other way round, `truth.confusion_matrix(&predictions)`, gives the right values. F1, accuracy and MCC are symmetric in the two and come out right either way. linfa's own unit test of these metrics expects the swapped values, so its test suite does not catch it.
- **ROC AUC is right on small data.** 0.8750 on the worked example, and the RAND AUCs agree to six decimals.
- **And wrong on large data.** linfa's ROC routine keeps its running counts of true and false positives in f32, which represents every whole number only up to 2^24 = 16,777,216; past that, adding 1 no longer changes the count. With 10,000,000 scores the f32 arithmetic costs 2.6e-4 of AUC. With 20,000,000 scores, 19,000,612 of them negative, the negative count stops growing and the AUC comes out 0.8256 instead of 0.7602, with no warning.
- **What to do.** For classification metrics in Rust, count in integers and accumulate in f64 (as `metrics-rs` does); if you use linfa's `ConfusionMatrix`, build it as `truth.confusion_matrix(&predictions)` and check one case by hand; do not use its ROC AUC beyond about 16 million cases of either class.

### Performance

One thread on a two-core Intel Xeon at 2.1 GHz (the same machine for every program), 10,000,000 scores with 5% positives, the range over four runs of each program. The Rust programs time one call per run; `timings.py` takes the best of three calls per run. The Python and Rust programs generate their data with different random generators, so the two problems are alike but not identical (exact AUC 0.7602 and 0.7596).

| Task | Python | Rust |
| --- | --- | --- |
| Exact ROC AUC, sorting all scores | scikit-learn `roc_auc_score` 4,164–4,653 ms; SciPy rank sum 2,228–2,363 ms; NumPy sort and trapezoid 2,376–2,718 ms | `metrics-rs` 599–725 ms; linfa 604–771 ms |
| Binned AUC, 1,000 bins | NumPy `bincount` 143–182 ms | `BinnedAuc` 39–43 ms |
| Binned AUC, 100,000 bins | 144–160 ms | 36–62 ms |
| Exact ROC AUC, 20,000,000 scores |  | `metrics-rs` 1,275–1,343 ms; linfa 1,267–1,285 ms, with the wrong answer |

**Reading it.** Sorting dominates every exact method; Rust's in-place sort of (score, label) pairs is three to eight times faster than the Python routes. Binning avoids the sort entirely, so its cost is one pass over the data, and at 1,000 bins its error is below anything a test set of this size can resolve. `timings.py` is listed in the [code bundle](code/); its output is in the scale layer.

## [L4] Theory and proofs

A test score is a statistic with a sampling distribution. This layer derives how wide that distribution is for accuracy and for ROC AUC, how to compare two models on the same test cases, and why a test set that has been used to choose between models is no longer an unbiased judge of the winner. `uncertainty.py` puts numbers on each result.

### 1. How much a test set can tell you

With n independent test cases and true accuracy p, the number of correct predictions is Binomial(n, p), so the observed accuracy p̂ has standard error √(p(1 − p)/n). The usual *Wald* interval, p̂ ± z · √(p̂(1 − p̂)/n), is centred on p̂ and can spill past 1; it covers the truth less often than promised near 0 and 1 and for small n. The *Wilson* interval (Wilson, 1927) inverts the test instead of plugging in p̂, and stays inside \[0, 1\]:

```math
\frac{\hat p + \frac{z^2}{2n}}{1 + \frac{z^2}{n}} \;\pm\; \frac{z}{1 + \frac{z^2}{n}}\sqrt{\frac{\hat p(1-\hat p)}{n} + \frac{z^2}{4n^2}}
```

For a guarantee that assumes nothing about p, Hoeffding's inequality bounds any average of n independent losses in \[0, 1\]: P(|L̂ − L| ≥ ε) ≤ 2e^(−2nε²). Setting the right side to δ gives the test-set size n ≥ ln(2/δ)/(2ε²).

The numbers are sobering. Near an accuracy of 0.90 the 95% half-width is 0.026 with 500 test cases and 0.006 with 10,000. Pinning accuracy down to ±0.01 needs 3,458 cases by the normal approximation, and 18,445 by Hoeffding's bound, which holds whatever the accuracy. On the 171 breast-cancer test tumours below, the 30-feature model's accuracy of 0.9532 has a Wald interval reaching 0.985, a Wilson interval of \[0.910, 0.976\] pulled towards the middle, and a bootstrap interval of \[0.918, 0.983\].

### 2. The variance of ROC AUC

The derivations layer showed that AUC is an average over all (positive, negative) pairs of the indicator ψ(x, y) = 1\[x > y\] + ½ · 1\[x = y\]: a two-sample U-statistic. Give each case its share of the pairs it takes part in:

```math
V_{10}(X_i) = \frac{1}{n}\sum_{j=1}^{n} \psi(X_i, Y_j), \qquad V_{01}(Y_j) = \frac{1}{m}\sum_{i=1}^{m} \psi(X_i, Y_j), \qquad \widehat{\mathrm{AUC}} = \overline{V_{10}} = \overline{V_{01}}
```

for m positives Xᵢ and n negatives Yⱼ. To first order, the AUC's error is the sum of a term from each positive and a term from each negative, and these are independent across cases (Hoeffding's decomposition of U-statistics). That gives DeLong, DeLong and Clarke-Pearson's (1988) estimate, and, for two models scored on the same cases, their covariance:

```math
\widehat{\mathrm{Var}}(\widehat{\mathrm{AUC}}) = \frac{S_{10}}{m} + \frac{S_{01}}{n}, \qquad \widehat{\mathrm{Cov}}(\widehat{\mathrm{AUC}}_1, \widehat{\mathrm{AUC}}_2) = \frac{S_{10}^{(12)}}{m} + \frac{S_{01}^{(12)}}{n}
```

where S₁₀ is the sample variance of the V₁₀ values over the positives, S₀₁ over the negatives, and S^(12) the sample covariances between the two models' values. The difference of two AUCs then has variance Var₁ + Var₂ − 2Cov, and z = (AUC₁ − AUC₂)/√(that) is DeLong's test. Hanley and McNeil (1982) gave a closed form that needs only the AUC and the two class sizes. Both make the point that the rarer class sets the precision: on the RAND test set, the 347 positives matter more than the 5,710 negatives.

### 3. Comparing two models on the same cases

Two models scored on one test set make correlated errors, so their scores must be compared as a pair. For accuracy, only the cases where they disagree carry information: if b cases are right for A and wrong for B and c the reverse, then under the hypothesis of equal accuracy each disagreement is a fair coin, b \~ Binomial(b + c, ½). That is McNemar's exact test. Dietterich (1998) compared five tests for this question: McNemar's had a low false-alarm rate and is the one to use when each learning algorithm can be run only once; for algorithms that can be run ten times, his 5 × 2 cross-validated t test; the common t tests over resampled splits declared differences that were not there. Cross-validation itself has a further catch: the folds share training data, so their scores are correlated, and Bengio and Grandvalet (2004) proved that no estimator of the variance of K-fold cross-validation is unbiased for every distribution; the naive one, which treats the folds as independent, can grossly understate it.

### 4. A test set used for choosing stops being a test set

Score K models of equal true accuracy p on the same n cases and keep the best. Each observed accuracy is p plus noise with standard deviation σ = √(p(1 − p)/n), so with independent errors the winner's expected score is about p + σ · E\[max of K standard normals\]. That maximum grows without bound, like √(2 ln K), so the best score overstates the truth more the more models are tried, and the overstatement shrinks only as 1/√n. Variants of one model make correlated errors and inflate less; a search in which each choice depends on the last score can inflate more.

Recht, Roelofs, Schmidt and Shankar (2019) tested this on two of the most reused benchmarks in machine learning by building new test sets for CIFAR-10 and ImageNet, following the original collection procedures. Accuracies fell by 3–15% on CIFAR-10 and 11–14% on ImageNet, yet the order of the models was preserved and gains on the old test sets carried over to the new ones; they concluded the drops came from slightly harder images, a shift in the data, rather than from years of adaptive overfitting. Dwork and colleagues (2015) showed how to make a holdout reusable: route the queries through a mechanism that adds noise and answers from the holdout only when it disagrees with the training data, which keeps the holdout valid through many adaptive queries.

### The numbers: `uncertainty.py`

```python
"""How sure is a test score? Confidence intervals and paired comparisons.

Part 1: accuracy on 171 held-out breast-cancer tumours, two models; Wald, Wilson and bootstrap
intervals, and McNemar's test for the difference.
Part 2: ROC AUC on 6,057 held-out RAND person-years (rare outcome), two models; DeLong,
Hanley-McNeil and bootstrap standard errors, and DeLong's paired test.
Part 3: how the width of an interval shrinks with the size of the test set.
Part 4: how much the best of K models flatters itself on a shared test set.
Writes rand_test_scores.csv (the Part 2 test labels and both models' scores) and
winners_curse.csv (Part 4).
"""

import numpy as np
import statsmodels.api as sm
from scipy.stats import binomtest, norm, rankdata
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from metrics import auc_rank

Z = float(norm.ppf(0.975))
rng = np.random.default_rng(0)


def wald(k: int, n: int) -> tuple[float, float]:
    p = k / n
    h = Z * np.sqrt(p * (1 - p) / n)
    return p - h, p + h


def wilson(k: int, n: int) -> tuple[float, float]:
    p = k / n
    centre = (p + Z**2 / (2 * n)) / (1 + Z**2 / n)
    h = Z * np.sqrt(p * (1 - p) / n + Z**2 / (4 * n**2)) / (1 + Z**2 / n)
    return centre - h, centre + h


def delong(y: np.ndarray, scores: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """AUCs of several score vectors on the same cases and their covariance (DeLong 1988)."""
    pos, neg = y == 1, y == 0
    m, n = int(pos.sum()), int(neg.sum())
    v10, v01 = [], []
    for s in scores:
        r_all = rankdata(s)
        # for each positive, the share of negatives it beats; for each negative,
        # the share of positives above it
        v10.append((r_all[pos] - rankdata(s[pos])) / n)
        v01.append(1 - (r_all[neg] - rankdata(s[neg])) / m)
    a10, a01 = np.array(v10), np.array(v01)
    aucs = a10.mean(axis=1)
    cov = np.atleast_2d(np.cov(a10)) / m + np.atleast_2d(np.cov(a01)) / n
    return aucs, cov


def hanley_mcneil(auc: float, m: int, n: int) -> float:
    q1, q2 = auc / (2 - auc), 2 * auc**2 / (1 + auc)
    var = (auc * (1 - auc) + (m - 1) * (q1 - auc**2) + (n - 1) * (q2 - auc**2)) / (
        m * n
    )
    return float(np.sqrt(var))


# Part 1: accuracy, breast cancer, 30 features against 3
X, target = load_breast_cancer(return_X_y=True)
y = (target == 0).astype(int)
X_tr, X_te, y_tr, y_te = train_test_split(
    X, y, test_size=0.3, stratify=y, random_state=0
)
three = [0, 1, 7]  # mean radius, mean texture, mean concave points
correct = {}
for name, cols in (("A: 30 features", list(range(30))), ("B: 3 features", three)):
    model = make_pipeline(StandardScaler(), LogisticRegression()).fit(
        X_tr[:, cols], y_tr
    )
    correct[name] = model.predict(X_te[:, cols]) == y_te
n_te = len(y_te)
print(f"Part 1: {n_te} test tumours")
print("model            accuracy   Wald 95%          Wilson 95%        bootstrap 95%")
boot_idx = rng.integers(0, n_te, size=(10_000, n_te))
for name, c in correct.items():
    k = int(c.sum())
    lo_w, hi_w = wald(k, n_te)
    lo_s, hi_s = wilson(k, n_te)
    lo_b, hi_b = np.quantile(c[boot_idx].mean(axis=1), [0.025, 0.975])
    print(
        f"{name:15s} {k / n_te:8.4f}   [{lo_w:.4f}, {hi_w:.4f}]  [{lo_s:.4f}, {hi_s:.4f}]"
        f"  [{lo_b:.4f}, {hi_b:.4f}]"
    )
a, b = correct["A: 30 features"], correct["B: 3 features"]
only_a, only_b = int(np.sum(a & ~b)), int(np.sum(~a & b))
p_mcnemar = binomtest(only_a, only_a + only_b, 0.5).pvalue
diff_boot = a[boot_idx].mean(axis=1) - b[boot_idx].mean(axis=1)
lo_d, hi_d = np.quantile(diff_boot, [0.025, 0.975])
print(
    f"difference A - B: {a.mean() - b.mean():.4f}, paired bootstrap 95% [{lo_d:.4f}, {hi_d:.4f}]"
)
print(
    f"McNemar: A right and B wrong {only_a}, B right and A wrong {only_b}; exact p = {p_mcnemar:.3f}"
)

# Part 2: ROC AUC, RAND 10+ visits, all nine features against the four insurance features
df = sm.datasets.randhie.load_pandas().data
yr = (df["mdvis"] >= 10).to_numpy(dtype=int)
Xr = df.drop(columns="mdvis")
Xr_tr, Xr_te, yr_tr, yr_te = train_test_split(
    Xr, yr, test_size=0.3, stratify=yr, random_state=0
)
insurance = ["lncoins", "idp", "lpi", "fmde"]
scores = []
feature_sets: list[list[str]] = [list(Xr.columns), insurance]
for features in feature_sets:
    model = make_pipeline(StandardScaler(), LogisticRegression()).fit(
        Xr_tr[features], yr_tr
    )
    scores.append(model.predict_proba(Xr_te[features])[:, 1])
m, n = int(yr_te.sum()), int(len(yr_te) - yr_te.sum())
with open("rand_test_scores.csv", "w") as f:  # read by the Rust crates
    f.write("y,score_a,score_b\n")
    f.writelines(f"{t},{a:.17g},{b:.17g}\n" for t, a, b in zip(yr_te, *scores))
aucs, cov = delong(yr_te, scores)
boot = rng.integers(0, len(yr_te), size=(2000, len(yr_te)))
boot_aucs = np.array([[auc_rank(yr_te[i], s[i]) for s in scores] for i in boot])
print(f"\nPart 2: {len(yr_te)} test person-years, {m} positive")
print(
    "model                ROC AUC   s.e. DeLong   Hanley-McNeil   bootstrap   DeLong 95%"
)
for j, name in enumerate(("A: all nine features", "B: insurance only")):
    se = float(np.sqrt(cov[j, j]))
    print(
        f"{name:20s} {aucs[j]:8.4f} {se:11.4f} {hanley_mcneil(aucs[j], m, n):14.4f}"
        f" {boot_aucs[:, j].std(ddof=1):11.4f}   [{aucs[j] - Z * se:.4f}, {aucs[j] + Z * se:.4f}]"
    )
d = aucs[0] - aucs[1]
se_paired = float(np.sqrt(cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]))
se_unpaired = float(np.sqrt(cov[0, 0] + cov[1, 1]))
corr = cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1])
print(f"difference A - B {d:.4f}; correlation of the two AUC estimates {corr:.3f}")
print(
    f"paired s.e. {se_paired:.4f} (z = {d / se_paired:.2f}, p = {2 * norm.sf(abs(d / se_paired)):.2g});"
    f" ignoring the pairing {se_unpaired:.4f} (z = {d / se_unpaired:.2f})"
)
print(
    f"paired bootstrap s.e. of the difference {np.std(boot_aucs[:, 0] - boot_aucs[:, 1], ddof=1):.4f}"
)

# Part 3: interval width against test-set size
print("\nPart 3: 95% half-width of an accuracy near 0.90, by test-set size")
for size in (100, 500, 1000, 5000, 10_000, 100_000):
    print(f"  n = {size:7,d}: +/- {Z * np.sqrt(0.9 * 0.1 / size):.4f}")
need = int(np.ceil((Z / 0.01) ** 2 * 0.9 * 0.1))
print(f"half-width 0.01 needs n = {need:,} (normal approximation at 0.90)")
hoeffding = int(np.ceil(np.log(2 / 0.05) / (2 * 0.01**2)))
print(f"half-width 0.01 for any accuracy, Hoeffding's bound: n = {hoeffding:,}")

# Part 4: the winner's curse. K models with the same true accuracy, 0.90, and independent
# errors are scored on one test set; the best observed score overstates the truth.
print("\nPart 4: best of K equally good models (true accuracy 0.90), 2,000 repetitions")
print("and the normal approximation sigma * E[max of K standard normals]")
print("     K   E[max]   n = 500: simulated  approx   n = 5,000: simulated  approx")
ks = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000]
grid_z = np.linspace(-8, 8, 16_001)
rows = []
for k in ks:
    # E[max] = integral of z * K * phi(z) * Phi(z)^(K-1)
    e_max = float(
        np.trapezoid(
            grid_z * k * norm.pdf(grid_z) * norm.cdf(grid_z) ** (k - 1), grid_z
        )
    )
    gains, approx = [], []
    for size in (500, 5000):
        best = rng.binomial(size, 0.9, size=(2000, k)).max(axis=1) / size
        # rounded to five decimals; adding 0.0 turns a rounded -0.0 into 0.0
        gains.append(round(float(best.mean() - 0.9), 5) + 0.0)
        approx.append(e_max * np.sqrt(0.9 * 0.1 / size))
    rows.append((k, *gains))
    print(
        f"{k:6d} {e_max:8.4f} {gains[0]:19.4f} {approx[0]:7.4f}"
        f" {gains[1]:21.4f} {approx[1]:7.4f}"
    )
with open("winners_curse.csv", "w") as f:
    f.write("models,optimism_n500,optimism_n5000\n")
    f.writelines(f"{k},{g500:.5f},{g5000:.5f}\n" for k, g500, g5000 in rows)
```

Output:

```text
Part 1: 171 test tumours
model            accuracy   Wald 95%          Wilson 95%        bootstrap 95%
A: 30 features    0.9532   [0.9216, 0.9849]  [0.9104, 0.9761]  [0.9181, 0.9825]
B: 3 features     0.9357   [0.8989, 0.9724]  [0.8885, 0.9637]  [0.8947, 0.9708]
difference A - B: 0.0175, paired bootstrap 95% [-0.0175, 0.0526]
McNemar: A right and B wrong 6, B right and A wrong 3; exact p = 0.508

Part 2: 6057 test person-years, 347 positive
model                ROC AUC   s.e. DeLong   Hanley-McNeil   bootstrap   DeLong 95%
A: all nine features   0.6590      0.0158         0.0163      0.0162   [0.6279, 0.6900]
B: insurance only      0.5530      0.0160         0.0163      0.0156   [0.5217, 0.5844]
difference A - B 0.1059; correlation of the two AUC estimates 0.499
paired s.e. 0.0159 (z = 6.65, p = 3e-11); ignoring the pairing 0.0225 (z = 4.71)
paired bootstrap s.e. of the difference 0.0159

Part 3: 95% half-width of an accuracy near 0.90, by test-set size
  n =     100: +/- 0.0588
  n =     500: +/- 0.0263
  n =   1,000: +/- 0.0186
  n =   5,000: +/- 0.0083
  n =  10,000: +/- 0.0059
  n = 100,000: +/- 0.0019
half-width 0.01 needs n = 3,458 (normal approximation at 0.90)
half-width 0.01 for any accuracy, Hoeffding's bound: n = 18,445

Part 4: best of K equally good models (true accuracy 0.90), 2,000 repetitions
and the normal approximation sigma * E[max of K standard normals]
     K   E[max]   n = 500: simulated  approx   n = 5,000: simulated  approx
     1   0.0000              0.0006  0.0000                0.0000  0.0000
     2   0.5642              0.0077  0.0076                0.0024  0.0024
     5   1.1630              0.0157  0.0156                0.0049  0.0049
    10   1.5388              0.0204  0.0206                0.0066  0.0065
    20   1.8675              0.0246  0.0251                0.0079  0.0079
    50   2.2491              0.0288  0.0302                0.0094  0.0095
   100   2.5076              0.0320  0.0336                0.0104  0.0106
   200   2.7460              0.0350  0.0368                0.0115  0.0117
   500   3.0367              0.0385  0.0407                0.0126  0.0129
  1000   3.2414              0.0405  0.0435                0.0135  0.0138
```

**Reading it.**

- **Accuracy.** The 30-feature model beats the 3-feature model by 0.0175 on 171 tumours. The two disagree on only nine tumours, six in A's favour and three in B's: McNemar's p = 0.508, and the paired bootstrap interval for the difference, \[−0.018, 0.053\], straddles zero. On this test set the two cannot be told apart.
- **AUC.** DeLong, Hanley–McNeil and the bootstrap agree on a standard error of about 0.016 for each RAND model. The two AUC estimates are correlated (0.499) because they share their cases, so the difference has a standard error of 0.0159 with the pairing and 0.0225 without it; the paired bootstrap agrees with DeLong's 0.0159. Here the difference is large enough either way (z = 6.65 or 4.71), but a smaller one could be significant only when the pairing is used.
- **Test-set size.** Precision grows as √n: 4 times the cases halve the interval. The difference between 3,458 and 18,445 is the price of a bound that holds for any accuracy.
- **The winner's curse.** With 500 test cases, the best of 10 equally good models looks 0.020 better than it is, and the best of 1,000 looks 0.041 better; with 5,000 cases those shrink to 0.007 and 0.014. The normal approximation σ · E\[max\] tracks the simulation closely, a little above it for large K because accuracy cannot pass 1.

**The winner's curse, drawn.** Drawn from `winners_curse.csv`: the optimism of the best of K models against K on a log scale, for 500 and 5,000 test cases; each tenfold increase in the number of models tried adds a little less than the one before, and ten times the test cases cut it to about a third.

![The best of K models looks better than it is, and less so on a larger test set. winners_curse.csv from uncertainty.py · true accuracy 0.90 · K = 1 to 1,000 models · 2,000 repetitions per point](images/3-the-best-of-k-models-looks.png)

*winners\_curse.csv from uncertainty.py · true accuracy 0.90 · K = 1 to 1,000 models · 2,000 repetitions per point*

## [L4] At scale and in production

Most metrics are sums, and sums scale: compute them per shard and add. The exceptions are the ranking metrics, which need an order over all the scores; a histogram per class replaces the order with counts and makes them mergeable at a small, controllable error. In production the harder problems are not arithmetic: labels arrive late or only for some cases, offline gains do not always survive contact with users, and a model's own decisions change the data it is judged on.

### Metrics that merge

| Metric | What each shard keeps | Merge |
| --- | --- | --- |
| Accuracy, precision, recall, F1, MCC at fixed thresholds | Four counts per threshold, per slice | Add the counts |
| Log loss, Brier score, squared and absolute error | The sum of the losses and the count | Add both |
| R² | n, Σy, Σy² and the sum of squared errors | Add, then compute Σ(y − ȳ)² = Σy² − (Σy)²/n |
| ROC AUC, average precision (approximate) | A histogram of the scores per class | Add the histograms bin by bin |
| ROC AUC (exact) | All scores and labels | A global sort, or per-shard sorts merged |
| Medians, quantiles of the error | A quantile sketch | Merge the sketches |

One pass then gives every metric for every slice: group by (slice, score bucket) and count. TensorFlow's `tf.keras.metrics.AUC` works this way, with 200 evenly spaced thresholds by default; its documentation warns that the approximation is poor when the predictions are not spread across \[0, 1\], which is exactly the case for a rare outcome whose scores crowd near zero. Thresholds placed at quantiles of the scores, or many more bins, fix that.

### The cost: `timings.py`

```python
"""ROC AUC over 10,000,000 scores: exact by sorting, and approximate in one pass by binning.

One thread; each time is the best of three calls. The binned version is what streaming and
distributed systems compute: two histograms, one per class, merged by adding counts.
"""

import time
from collections.abc import Callable
from functools import partial

import numpy as np
from sklearn.metrics import roc_auc_score
from threadpoolctl import threadpool_limits

from metrics import auc_rank, auc_trapezoid, roc_points


def binned_auc(y: np.ndarray, s: np.ndarray, bins: int) -> float:
    """AUC from per-class histograms of the scores on [0, 1]; ties within a bin count half."""
    b = np.minimum((s * bins).astype(np.int64), bins - 1)
    pos = np.bincount(b[y == 1], minlength=bins).astype(float)
    neg = np.bincount(b[y == 0], minlength=bins).astype(float)
    neg_below = np.cumsum(neg) - neg  # negatives in lower bins
    return float(np.sum(pos * (neg_below + 0.5 * neg)) / (pos.sum() * neg.sum()))


def best_of_three(f: Callable[[], float]) -> tuple[float, float]:
    times, value = [], 0.0
    for _ in range(3):
        t0 = time.perf_counter()
        value = f()
        times.append(time.perf_counter() - t0)
    return value, min(times) * 1e3


rng = np.random.default_rng(0)
n = 10_000_000
y = (rng.random(n) < 0.05).astype(np.int64)
s = 1 / (1 + np.exp(-(rng.normal(size=n) + 1.0 * y - 3.0)))
print(f"{n:,} scores, {y.sum():,} positive")

with threadpool_limits(1):
    exact, t_sk = best_of_three(lambda: roc_auc_score(y, s))
    rank, t_rank = best_of_three(lambda: auc_rank(y, s))
    trap, t_trap = best_of_three(lambda: auc_trapezoid(*roc_points(y, s)))
    print(f"scikit-learn roc_auc_score      {exact:.6f}  {t_sk:8.1f} ms")
    print(f"rank sum (scipy rankdata)       {rank:.6f}  {t_rank:8.1f} ms")
    print(f"sort, sweep and trapezoid       {trap:.6f}  {t_trap:8.1f} ms")
    for bins in (100, 1_000, 100_000):
        approx, t_bin = best_of_three(partial(binned_auc, y, s, bins))
        print(
            f"binned, {bins:>7,} bins            {approx:.6f}  {t_bin:8.1f} ms"
            f"   error {approx - exact:+.1e}"
        )
```

Output (the fourth of four runs):

```text
10,000,000 scores, 500,533 positive
scikit-learn roc_auc_score      0.760221    4214.7 ms
rank sum (scipy rankdata)       0.760221    2336.7 ms
sort, sweep and trapezoid       0.760221    2470.6 ms
binned,     100 bins            0.759366     141.5 ms   error -8.6e-04
binned,   1,000 bins            0.760210     142.6 ms   error -1.1e-05
binned, 100,000 bins            0.760221     159.6 ms   error -1.4e-08
```

**Reading it.** The three exact methods agree to six decimals and spend their time sorting. The histogram takes about 150 ms, a fifteenth to a thirtieth of the exact methods, and its error falls from 8.6e-4 at 100 bins to 1.1e-5 at 1,000 and 1.4e-8 at 100,000. For scale, the Hanley–McNeil standard error of this AUC, with 500,533 positives among 10,000,000 cases, is 4.0e-4 (`exercises_check.py`), about 36 times the error of 1,000 bins, so 1,000 bins lose nothing a test of this size could detect. With 100 bins the error is of the size that decides close comparisons. The ranges over four runs, and the Rust equivalents, are in the Rust layer's performance table.

### Delayed, missing and selective labels

- **Labels arrive late.** A chargeback confirms fraud weeks after the payment; a churn label exists only after the renewal date passes. Evaluate on cases old enough for their labels to have matured, and report the label delay next to the metric. A metric on recent cases with immature labels is biased, usually towards "negative".
- **Labels exist only where you acted.** A lender learns whether a loan was repaid only for the loans it granted. Lakkaraju and colleagues (2017) called this the *selective labels* problem: the decisions being compared determine which cases have labels at all, so a new model cannot be scored on the cases the old process rejected. Holding back a small random share of decisions, or exploiting decision-makers who differ in leniency, are the standard ways out.
- **The model changes its own data.** A fraud model that blocks transactions removes the fraud it caught from the future data; a recommender's clicks come from the items it chose to show. Train-and-test splits on such logged data measure agreement with the old policy, not quality.

### Offline and online

An offline metric is a proxy for what the business cares about, so the last step of evaluation is a controlled experiment: show the new model to a random share of traffic and compare the business metric and its guardrails (chapter [12.16](../16-causal-inference/README.md)). Offline evaluation chooses which models deserve an experiment; the experiment decides. Track the size of the offline gain against the online result over many launches: if the two stop moving together, the offline metric has stopped measuring what matters.

### Monitoring

- **Watch inputs and outputs before labels arrive.** The distribution of the predicted scores and of the key features, compared with training; a shift there is the earliest warning.
- **Watch calibration when labels arrive.** Mean prediction against the observed rate, overall and by slice (chapter [12.3](../03-logistic-regression-and-glms/README.md)); a drift in the intercept is cheap to fix, a change in the ranking is not.
- **Report slices with intervals.** A metric per region or device with 200 cases in it has a wide interval; flag a slice only when its interval excludes the overall value, and remember that with many slices some will look bad by chance (the theory layer's winner's curse, in reverse).

## [L5] Architecture and trade-offs

Choosing a metric is choosing what the system will become good at, so it is a product decision made before any modelling. The rule that covers most cases: one primary metric that measures the decision the model drives, a few guardrails that must not get worse, and a regular check that the metric still tracks the outcome it stands for.

### From the decision to the metric

| The model drives | Primary metric | Guardrails and notes |
| --- | --- | --- |
| A queue with fixed capacity (review 500 cases a day) | Precision among the top k, and the recall it buys | Only the ranking near the cut matters; ROC AUC over all pairs dilutes it |
| An action taken when its expected benefit beats its cost | Expected cost at the cost-optimal threshold; log loss for the probabilities behind it | Calibration by slice: the threshold assumes it |
| Prices, bids or budgets computed from probabilities | Log loss or the Brier score, and calibration | ROC AUC as a secondary check on ranking |
| A screen for a rare, costly condition | Recall at a fixed false positive rate, or partial AUC up to that rate (`roc_auc_score(max_fpr=...)`) | Precision, which sets the follow-up workload |
| A ranked list shown to a person (search, feeds) | A ranking metric that weighs the top positions, such as NDCG (chapter [12.14](../14-recommender-systems/README.md)) | Diversity, latency, freshness |
| A score whose threshold is not yet known | ROC AUC; average precision when positives are rare | Report both with intervals |
| A forecast used for planning | MAE, or the pinball loss at the quantile the plan uses, by forecast horizon | Bias (mean error) and the coverage of prediction intervals |

Two patterns run through the table. When a cost or capacity is known, the metric should be evaluated *at* the operating point, not averaged over all thresholds. When the probabilities themselves are consumed, a proper score (log loss or Brier) is primary and ranking metrics are secondary.

### A hierarchy of metrics

- **The outcome**: what the business or user actually cares about (losses prevented, visits booked, time saved), measured in controlled experiments (chapter [12.16](../16-causal-inference/README.md)).
- **The model metric**: the offline proxy for the outcome, used to choose between models cheaply and often.
- **Guardrails**: what must not get worse while the model metric improves, such as calibration, latency, cost, performance on protected or high-value slices, and the rate of user complaints.
- **Diagnostics**: the confusion matrix, reliability tables, per-slice errors; looked at, not optimized.

The hierarchy matters because each level is a proxy for the one above, and a proxy optimized hard enough drifts from what it stands for.

### Goodhart's law

Marilyn Strathern (1997) gave the usual wording of the economist Charles Goodhart's observation: "When a measure becomes a target, it ceases to be a good measure." Manheim and Garrabrant (2018) separated four ways it happens, and each has a machine-learning form:

| Kind | What happens | In machine learning |
| --- | --- | --- |
| Regressional | Selecting on a noisy proxy also selects the noise | The winner's curse of the theory layer: the best of many models on one test set |
| Extremal | Optimizing pushes into a region where the proxy and the goal no longer move together | A click-through model tuned until it favours sensational items that users click and then regret |
| Causal | Acting on the proxy breaks the relation that made it a good proxy | A fraud model whose blocks remove the fraud it would have been scored on |
| Adversarial | Someone with other goals games the proxy | Spammers probing a spam filter's threshold |

The defences are the ones this chapter has built up: held-out data used once, guardrails, experiments on the real outcome, and periodic checks that the offline metric still predicts the online result.

### Metrics across groups

The same confusion matrix computed separately for groups of people (by age, region, sex or other protected attributes) gives the group fairness metrics: equal rates of positive decisions (demographic parity), equal true and false positive rates (equalized odds, Hardt, Price and Srebro 2016), or calibration within each group. They cannot all hold at once. Kleinberg, Mullainathan and Raghavan (2017) proved that calibration within groups and balance of the scores for the positive and for the negative class can hold together only when prediction is perfect or the groups have equal base rates; Chouldechova (2017) showed the same tension between equal precision and equal error rates when prevalence differs. Which criterion fits is a judgement about the decision and the law that governs it, not a technical default; what evaluation contributes is computing every criterion, by group, with its interval, so that the trade-off is chosen knowingly.

### Engineering choices

- **Evaluation is code.** The test sets, the splits, the metric implementations and their versions are kept under version control, so that a number reported in March can be recomputed in June.
- **Freeze a golden set.** A fixed, labelled test set that never trains anything, refreshed on a schedule with a record of which models saw which version.
- **One implementation per metric.** The training pipeline, the offline report and the production monitor compute a metric with the same code, tested against a hand-worked example, as `metrics-rs` and `metrics.py` are.

## [L6] Frontier

Large language models have made evaluation a research field of its own. Its problems are this chapter's, at a larger scale: test sets that leak into training, outputs with no single right answer, scores reported without error bars, and benchmarks that stop measuring ability once everyone optimizes for them.

### The test set in the training data

A model trained on a large share of the public web may have read a benchmark's questions, or close copies of them. The remedy is the one Recht and colleagues used for ImageNet: build a fresh test set the same way and compare. Zhang and colleagues (2024) wrote GSM1k, 1,250 new grade-school maths problems matched to the widely used GSM8k in difficulty and style. Some models' accuracy dropped by up to 8% on the new set (13% in the first preprint), and a model's gap grew with how readily it could generate GSM8k examples (Spearman r² = 0.36), a sign of partial memorization; the strongest models showed little sign of overfitting. Private held-out sets, problems written after a model's training cut-off, and regularly refreshed benchmarks are the current defences.

### Many metrics, many scenarios

A single leaderboard number hides the guardrails of the architecture layer. HELM, the Holistic Evaluation of Language Models (Liang and colleagues, 2023), measures seven metrics (accuracy, calibration, robustness, fairness, bias, toxicity and efficiency) on each of 16 core scenarios, and reported that before it, models had on average been evaluated on 17.9% of those scenarios, often with no scenario in common.

### Metrics for sampled outputs

A language model can be asked the same question many times. For code, a problem counts as solved if any of k sampled programs passes its unit tests. Chen and colleagues (2021) noted that estimating this from exactly k samples is noisy, and gave an unbiased estimator: draw n ≥ k samples, count the c that pass, and average over problems

```math
\text{pass@}k = \mathbb{E}_{\text{problems}}\left[\,1 - \binom{n-c}{k}\Big/\binom{n}{k}\,\right]
```

the probability that a random subset of k of the n samples contains at least one that passes.

### No label: model judges and arenas

An essay or a conversation has no single correct answer to compare against. Two substitutes have spread:

- **A model as judge.** Zheng and colleagues (2023) found that a strong model, GPT-4, agreed with human preferences more than 80% of the time, the same level at which humans agree with each other, and documented its biases: towards the answer shown first, towards longer answers, and towards its own outputs. A judge is a classifier, and is evaluated like one, against human labels, with the same attention to slices and calibration.
- **An arena.** Chatbot Arena (Chiang and colleagues, 2024) shows a user the answers of two anonymous models and records which the user prefers. Ratings come from the Bradley–Terry model, P(A beats B) = σ(r\_A − r\_B): a logistic regression (chapter [12.3](../03-logistic-regression-and-glms/README.md)) on the outcomes of the battles, with confidence intervals on every rating. The pairing, anonymity and randomization are the experiment design of chapter [12.16](../16-causal-inference/README.md) applied to evaluation.

### Error bars for evals

Miller (2024) argued that an eval is an experiment and should be analysed like one: treat the questions as a sample from a larger population of possible questions, report the standard error of the mean score, cluster the standard errors when questions come in related groups (several questions about one passage), compare two models on the *same* questions with a paired test, and choose the number of questions by power analysis. Every one of these is a result of this chapter's theory layer. With a few hundred questions, an accuracy is uncertain by several points (the half-width is 0.026 at 500 questions and an accuracy of 0.90), so a one-point lead on a leaderboard says little unless the comparison is paired and the interval is shown.

### Open questions

- How to keep benchmarks informative when models saturate them within months, and when any published test set can leak into the next model's training data.
- How far model judges can be trusted when they share training data, and biases, with the models they judge.
- How to evaluate agents that act over many steps, where one run is a noisy sample, labels come late or not at all, and the agent's own actions change what is observed: the selective-labels problem of the scale layer, again.

## Summary

A model is judged on data it never saw, by a metric that matches the decision it drives, with an interval that says how sure the judgement is. Errors for numbers, rates for decisions, curves for rankings and proper scores for probabilities each answer a different question, and the test set stays a fair judge only as long as nothing is chosen on it.

### Key results

- Almost every classification metric is a ratio of the four cells of the confusion matrix at a threshold. Accuracy is dominated by the majority class: on the RAND data a useful model was less accurate than always saying no.
- Precision depends on prevalence through Bayes' rule; recall, the false positive rate and ROC AUC do not. Compare average precision and the Brier score only between test sets with the same prevalence, and read each against its base rate.
- ROC AUC is the probability that a random positive outscores a random negative, ties counting half: the Mann–Whitney statistic. It ignores calibration and weighs every pair, including pairs far from any useful threshold.
- The best threshold comes from the decision: c\_FP/(c\_FP + c\_FN) for expected cost with calibrated probabilities, F1\*/2 for F1, a quantile of the scores for a fixed capacity. The default 0.5 is rarely right.
- The Brier score splits into reliability minus resolution plus uncertainty; the uncertainty belongs to the data, not the model.
- RMSE rewards predicting the mean, MAE the median, the pinball loss a quantile.
- A test score has a sampling distribution: about ±0.026 at 500 cases and an accuracy of 0.90. Wilson intervals behave better than Wald intervals near 0 and 1.
- Two models scored on the same cases must be compared as a pair: McNemar's test for accuracy, DeLong's test for AUC, or a paired bootstrap. Ignoring the pairing overstated the standard error of an AUC difference by 42% on the RAND data (0.0225 against 0.0159).
- Choosing the best of K models on one test set inflates its score by about σ · E\[max of K normals\]; leaks before the split can fake skill entirely (0.870 accuracy on pure noise).
- Counts and sums merge across shards; ROC AUC merges approximately through per-class histograms, with an error of 1e-5 at 1,000 bins on 10,000,000 scores.

### Formula sheet

```math
\begin{aligned}
&\text{Rates:} && \text{precision} = \frac{TP}{TP + FP}, \quad \text{recall} = \frac{TP}{P}, \quad \text{FPR} = \frac{FP}{N}, \quad F_1 = \frac{2\,TP}{2\,TP + FP + FN}, \quad F_\beta = \frac{(1+\beta^2)\,TP}{(1+\beta^2)\,TP + \beta^2 FN + FP} \\
&\text{MCC:} && \frac{TP \cdot TN - FP \cdot FN}{\sqrt{(TP+FP)(TP+FN)(TN+FP)(TN+FN)}} \\
&\text{Prevalence:} && \text{precision} = \frac{\text{TPR}\,\pi}{\text{TPR}\,\pi + \text{FPR}\,(1-\pi)} \\
&\text{ROC AUC:} && P(S^+ \gt S^-) + \tfrac12 P(S^+ = S^-) = \frac{\sum_{i:\,y_i = 1} R_i - P(P+1)/2}{P\,N} \\
&\text{AP:} && \sum_k (R_k - R_{k-1})\,P_k \\
&\text{Probabilities:} && \text{log loss} = -\frac1n\sum_i \big[y_i \log p_i + (1-y_i)\log(1-p_i)\big], \quad \text{Brier} = \frac1n\sum_i (p_i - y_i)^2 = \text{REL} - \text{RES} + \bar o(1-\bar o) \\
&\text{Regression:} && \text{MAE} = \frac1n\sum_i |y_i - \hat y_i|, \quad \text{RMSE} = \sqrt{\frac1n\sum_i (y_i - \hat y_i)^2}, \quad R^2 = 1 - \frac{\sum_i (y_i - \hat y_i)^2}{\sum_i (y_i - \bar y)^2} \\
&\text{Thresholds:} && t^*_{\text{cost}} = \frac{c_{FP}}{c_{FP} + c_{FN}}, \qquad t^*_{F_1} = \frac{F_1^*}{2} \\
&\text{Intervals:} && \hat p \pm z\sqrt{\hat p(1-\hat p)/n}, \qquad n \ge \frac{\ln(2/\delta)}{2\varepsilon^2} \ \text{(Hoeffding)}, \qquad \widehat{\mathrm{Var}}(\widehat{\mathrm{AUC}}) = \frac{S_{10}}{m} + \frac{S_{01}}{n} \ \text{(DeLong)}
\end{aligned}
```

### Glossary

| Term | Meaning |
| --- | --- |
| Confusion matrix | The counts of true and false positives and negatives at one threshold |
| Prevalence | The share of positive cases, π = P/n |
| Precision | Of the cases flagged, the share that are positive |
| Recall, sensitivity, TPR | Of the positive cases, the share flagged |
| Specificity, TNR | Of the negative cases, the share not flagged |
| False positive rate | Of the negative cases, the share flagged; 1 − specificity |
| F1 | The harmonic mean of precision and recall |
| MCC | The correlation between decisions and labels, using all four cells |
| ROC curve | Recall against the false positive rate as the threshold moves |
| ROC AUC | The area under it: the probability of ranking a random positive above a random negative |
| Precision–recall curve | Precision against recall as the threshold moves |
| Average precision | The precision at each threshold weighted by the step in recall |
| Proper scoring rule | A score that is best in expectation for the true probabilities (log loss, Brier) |
| Skill score | 1 − score/score of the base-rate model |
| Out of fold | Predictions made for each case by a model trained without it |
| Leakage | Information from the test data reaching the model or its choices |
| Winner's curse | The upward bias of the best of several scores measured on the same data |
| Selective labels | Labels observed only for cases the decision allowed |

### Cheat sheet

| Question | Default answer |
| --- | --- |
| Which metric? | The one that measures the decision: precision at k for a fixed queue, expected cost at the cost threshold, log loss when probabilities are used, recall at a fixed FPR for screening |
| Rare positives? | Average precision and precision–recall curves next to ROC AUC; never accuracy alone |
| Which split? | Stratified K-fold; grouped by person, patient or user when rows repeat; by time when predicting the future; nested when tuning and estimating |
| Which threshold? | From costs or capacity, chosen on validation folds; not 0.5 by default |
| How sure? | A Wilson or bootstrap interval for accuracy, DeLong or bootstrap for AUC |
| Model A or model B? | A paired test on the same cases: McNemar, DeLong or a paired bootstrap |
| Many slices or models? | Expect some to look good or bad by chance; confirm on fresh data |
| Billions of rows? | Counts and sums per shard; histograms per class for AUC |

## Exercises

Eighteen exercises, two to four per level. Do the ones at your level and one level above; answer sketches for selected exercises follow the list. The numbers in the sketches come from `exercises_check.py` in the [code bundle](code/).

**L1: concepts**

1. A disease affects 2 in 1,000 people. A model that says "healthy" for everyone is 99.8% accurate. What is its recall? Name two metrics that would expose it at once.
2. For each task, say whether precision or recall matters more, and why: a filter that deletes spam without showing it to anyone; the first stage of a cancer screening programme, whose positives get a second test; the ten results on the first page of a search engine.
3. A team tries fifty ideas, keeps each one that raises accuracy on the test set, and reports the final test accuracy. What is wrong with the reported number, and what should they have done?

**L2: computing**

4. A classifier has TP 40, FP 10, FN 20 and TN 930. By hand, compute accuracy, precision, recall, F1, specificity, balanced accuracy and MCC. Check with scikit-learn.
5. Six cases have scores 0.9, 0.8, 0.7, 0.6, 0.4 and 0.2 and labels 1, 0, 1, 1, 0, 0. Compute the ROC AUC by counting pairs and the average precision by hand. Check with `roc_auc_score` and `average_precision_score`.
6. A test has recall 0.80 and a false positive rate of 0.05. What is its precision when the prevalence is 1%, 10% and 50%? Which of the four numbers would you print on the test's label?

**L3: deriving**

7. Show that the ROC AUC with ties counting half equals (Σ ranks of the positives − P(P + 1)/2)/(PN), using midranks for ties.
8. With calibrated probabilities, a false positive costing c\_FP and a false negative costing c\_FN, derive the threshold that minimizes expected cost. What happens to it when the costs are equal?
9. Show that F1 = 2TP/(2TP + FP + FN), so that it ignores the true negatives. Give two confusion matrices with the same F1 and very different specificity.
10. Show that among constant forecasts q, both the Brier score and the log loss are minimized at the base rate π, with minimum values π(1 − π) and the binary entropy. Compute both for the RAND data, 1,156 positives in 20,190 rows, and compare with the baselines in `practice_pipeline.py`.

**L4: proving**

11. From Hoeffding's inequality, show that n ≥ ln(2/δ)/(2ε²) test cases put the accuracy estimate within ε of the truth with probability at least 1 − δ. Compute n for ε = 0.02 and δ = 0.05, and compare with the normal approximation at accuracy 0.5 and 0.9. Why is the Hoeffding bound larger?
12. Two classifiers are scored on the same cases. Prove that under the null hypothesis of equal accuracy, the number b of cases only the first gets right, given b + c discordant cases, is Binomial(b + c, 1/2), and that the concordant cases drop out. Compute the exact p-value for b = 15, c = 5, and the chi-squared approximation with continuity correction.
13. K models have the same true accuracy, and each is measured with an independent normal error of standard deviation σ. Prove that the probability that the best measured score exceeds the truth by more than 2σ is 1 − Φ(2)^K, and compute it for K = 20. Real models are scored on the same test set, so their errors are positively correlated: does that raise or lower the probability?

**L5: designing**

14. A hospital network admits 200,000 patients a year and wants a sepsis alert. The rapid-response teams can handle 30 alerts a day. Choose the metric, the threshold, the evaluation split and the monitoring, and say what the treated patients do to your labels.
15. Your team's leaderboard has used the same 10,000-case test set for two years, and the top twenty entries are within 0.4 points of each other. Design a protocol that keeps the leaderboard honest from now on.
16. A lender's credit model is calibrated within each of two groups whose default rates are 5% and 10%. A regulator asks for equal false positive rates across the groups as well. Explain why both cannot hold for an imperfect model, and what you would report and recommend.

**L6: researching**

17. Simulate adaptive overfitting: a holdout of 1,000 cases with random labels, and an analyst who submits 500 random classifiers, keeps those that score above 0.5 and submits their majority vote. How high does the holdout accuracy climb, and what is the accuracy on fresh data? Repeat with the reusable holdout of Dwork and colleagues (2015).
18. Simulate an eval of 500 questions in 50 groups of 10 (ten questions on each passage), with an intra-group correlation of 0.3 in the correctness of answers. Compare the naive and clustered standard errors of accuracy, and find how many groups a paired comparison needs to detect a 2-point difference with 80% power. Relate the results to Miller (2024).

### Answer sketches

**1.** Recall is 0: it finds none of the 2 sick people in 1,000. Its balanced accuracy is 0.5, its MCC is 0 by convention, it has no positive predictions so precision is undefined, and its ROC AUC is 0.5 because it ranks nobody above anybody.

**4.** Accuracy 970/1,000 = 0.9700, precision 40/50 = 0.8000, recall 40/60 = 0.6667, F1 80/110 = 0.7273, specificity 930/940 = 0.9894, balanced accuracy 0.8280 and MCC 37,000/√(50·60·940·950) = 0.7149. The 97% accuracy hides that a third of the positives are missed.

**5.** Of the 3 × 3 = 9 positive–negative pairs, the positive scores higher in 7 (only 0.8 beats the positives 0.7 and 0.6), so AUC = 7/9 = 0.7778. Walking down the ranking, the positives arrive at precisions 1, 2/3 and 3/4, each adding 1/3 of recall, so AP = (1 + 2/3 + 3/4)/3 = 0.8056. scikit-learn agrees on both.

**6.** Precision = 0.8π/(0.8π + 0.05(1 − π)): 0.1391 at 1%, 0.6400 at 10% and 0.9412 at 50%. Print the recall and the false positive rate, which belong to the test; the precision belongs to the test and the population together, so give it with the prevalence it assumes.

**8.** For a case with probability p, flagging costs (1 − p)c\_FP in expectation and not flagging costs p·c\_FN. Flag when p·c\_FN > (1 − p)c\_FP, that is when p > c\_FP/(c\_FP + c\_FN). With equal costs the threshold is 0.5, the one case where the default is right.

**10.** The expected Brier score of q is π(1 − q)² + (1 − π)q², minimized at q = π with value π(1 − π); the expected log loss −π log q − (1 − π) log(1 − q) is minimized at q = π with value the entropy. On RAND, π = 0.0573 gives a Brier score of 0.0540 and a log loss of 0.2193, the same to four decimals as the cross-validated prior baselines of `practice_pipeline.py`.

**11.** Hoeffding gives P(|p̂ − p| ≥ ε) ≤ 2e^(−2nε²); setting this to δ gives the bound, n = 4,612. The normal approximation needs 2,401 cases at accuracy 0.5 and 865 at 0.9. Hoeffding holds for every n and every p, so it pays for the worst case and for not assuming normality.

**12.** Under the null, each discordant case is equally likely to favour either model, independently, so b given b + c is Binomial(b + c, 1/2); a concordant case has the same effect on both accuracies and cancels in the difference. For b = 15, c = 5 the exact two-sided p is 0.0414; the corrected chi-squared statistic (|15 − 5| − 1)²/20 = 4.05 gives p = 0.0442.

**13.** The best score is below truth + 2σ only if every one is, which has probability Φ(2)^K by independence. For K = 20 the probability of exceeding is 0.3689: more than one time in three. Positive correlation lowers it, because the models then tend to be lucky or unlucky together; that is why the winner's curse is milder between similar models than between unrelated ones.

**14.** 30 alerts a day is 10,950 a year, 5.48% of admissions: set the threshold at that quantile of the scores and report the precision and recall there, not the ROC AUC. Split by time and by hospital, since the alert will run on future patients in hospitals that may not be in the training data. Patients treated early may never meet the sepsis definition, so the labels understate the risk of exactly the patients the alert helps; measure outcomes against a period or a site without the alert, and watch alert volume, precision and time to treatment after launch.

## Interview questions

Typical questions at each level, with the core of a strong answer. Interviewers usually care less about the formulas than about whether you can tie a metric to a decision and say how sure a number is.

### L2: junior

**Why is accuracy misleading on imbalanced data?** With 1% positives, predicting "no" for everyone is 99% accurate and useless. Report precision and recall at the threshold you will use, or balanced accuracy or MCC, and for rankings average precision beside ROC AUC; always against a trivial baseline.

**Explain precision and recall to a product manager.** Precision: of the cases we flagged, how many were real. Recall: of the real cases, how many we flagged. Raising the threshold usually trades recall for precision; which matters more depends on what a false alarm and a miss each cost.

**What does an ROC AUC of 0.8 mean?** That a randomly chosen positive gets a higher score than a randomly chosen negative 80% of the time. It says nothing about calibration or about any particular threshold, and 0.5 is a coin flip.

**Why split into training, validation and test sets?** The training set fits the model, the validation set (or cross-validation) chooses among models and settings, and the test set, used once at the end, estimates performance on new data. Anything chosen on the test set makes its score optimistic.

### L3: mid-level

**ROC AUC or average precision for a fraud model with 0.1% positives?** Both, but weight the decision on average precision or on precision at the review capacity. ROC AUC is unchanged by prevalence and can stay high while most flagged cases are false alarms; average precision falls with prevalence and shows that cost. Compare AP only between test sets with the same prevalence.

**How do you choose the threshold?** From the decision: c\_FP/(c\_FP + c\_FN) with calibrated probabilities, a score quantile for a fixed capacity, or the threshold that meets a required recall or precision. Choose it on validation folds, not on the test set, and not 0.5 by default; `TunedThresholdClassifierCV` does this in scikit-learn.

**Your offline AUC improved but the online metric did not move. Why?** Common causes: leakage or a split that does not match deployment (random instead of by time or user); an offline metric that does not measure the decision (AUC over all pairs when only the top few items are shown); a difference within the noise; feedback effects, where the old model chose which outcomes were observed; or a change in the population between training and launch.

**How would you detect leakage?** Suspiciously good scores, a single feature with enormous importance, features recorded after the outcome, preprocessing or feature selection fitted before the split, and duplicates or the same entity on both sides of the split. Rebuild the evaluation as a pipeline inside cross-validation, split by group or time, and check that performance falls to chance when the labels are shuffled.

### L4: senior

**How do you test whether model B is better than model A?** On the same test cases, with a paired test: McNemar for accuracy, DeLong for ROC AUC, or a paired bootstrap for any metric. Pairing removes the variation that comes from which cases are hard; on the RAND data it shrank the standard error of an AUC difference from 0.0225 to 0.0159. Fix the comparison in advance, and correct for multiple comparisons if there are many.

**Why is log loss a proper scoring rule and accuracy not?** The expected log loss of a forecast p for an outcome with probability q is minimized only at p = q, so the score rewards honest probabilities. Accuracy depends only on which side of 0.5 p falls, so every forecast on the right side scores the same and calibration is invisible to it.

**When is k-fold cross-validation biased, and what is its variance?** It is pessimistic by the effect of training on (k − 1)/k of the data, and its variance has no unbiased estimator because the folds overlap (Bengio and Grandvalet, 2004). Tuning and estimating on the same folds is optimistic; nested cross-validation separates them. Repeated rows from one entity need grouped folds, and time series need forward-chaining splits.

### L5: staff and architect

**Design the metrics for a ranking system.** One primary metric tied to the business goal (an online metric such as successful sessions, measured by A/B test), offline proxies validated against it (NDCG or precision at the number of items shown, on logged data with care for position bias), guardrails that must not get worse (latency, diversity, complaints, fairness across groups), and slices by user segment. Review the hierarchy when the proxy and the online metric disagree.

**Your benchmark is saturated and possibly in the training data. What now?** Check for contamination (n-gram overlap, canary strings, the gap between the public set and a freshly written private one), retire or refresh the benchmark, keep a private held-out set that is never published, report intervals and paired comparisons, and add tasks closer to real use. Treat a sudden jump on a public benchmark as a leak until shown otherwise.

**A model is calibrated within each group, but the false positive rates differ between groups. Is it unfair?** It depends on which property the decision needs. With different base rates, calibration within groups and equal error rates cannot both hold for an imperfect model (Kleinberg and colleagues, 2017; Chouldechova, 2017). Report both, find out what the harms of each error are and who bears them, and let that choice be made explicitly by the people accountable for it, rather than by the default of the training procedure.

## Further reading

One recommendation per need, ordered by level. The papers behind the theory and frontier layers are named where they are used.

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L2 | James, Witten, Hastie, Tibshirani and Taylor, [*An Introduction to Statistical Learning, with Applications in Python*](https://statlearning.com), chapter 5 and section 4.4 | Cross-validation and the bootstrap, and confusion matrices and ROC curves, gently, with Python labs; free PDF from the authors |
| L2 | scikit-learn user guide, [Metrics and scoring](https://scikit-learn.org/stable/modules/model_evaluation.html) and [Tuning the decision threshold](https://scikit-learn.org/stable/modules/classification_threshold.html) | Every metric in the library with its exact definition, averaging options and scorer names, and how to choose a threshold by cross-validation |
| L2–L3 | Fawcett (2006), "An introduction to ROC analysis", *Pattern Recognition Letters* 27(8) | ROC curves, their convex hull, iso-cost lines and the pitfalls of averaging, in one readable article |
| L3 | Raschka, ["Model evaluation, model selection, and algorithm selection in machine learning"](https://arxiv.org/abs/1811.12808) | Holdout, bootstrap and cross-validation, nested cross-validation and statistical tests for comparing models, with practical recommendations |
| L3–L4 | Japkowicz and Shah, *Evaluating Learning Algorithms: A Classification Perspective* (Cambridge University Press, 2011) | A whole book on metrics, resampling and significance testing for classifiers |
| L4 | Gneiting and Raftery (2007), "Strictly proper scoring rules, prediction, and estimation", and Dietterich (1998), "Approximate statistical tests for comparing supervised classification learning algorithms" | The theory of scoring probability forecasts, and which tests for comparing classifiers keep their error rates |
| L5 | Kohavi, Tang and Xu, *Trustworthy Online Controlled Experiments* (Cambridge University Press, 2020) | Metric hierarchies, guardrails and A/B tests: how offline metrics connect to decisions in production |
| L5 | Barocas, Hardt and Narayanan, [*Fairness and Machine Learning*](https://fairmlbook.org) (MIT Press, 2023) | Group fairness criteria, why they conflict, and what they leave out; free PDF |
| L6 | The papers named in the Frontier layer | Benchmark contamination, holistic evaluation, pass@k, model judges, arenas and error bars for evals |

**Companion code.** Every listing in this chapter, plus the scripts behind its charts, timings and exercise answers, is in the chapter's [code bundle](code/): a `python/` folder and two Rust crates (`metrics-rs`, dependency-free, and `metrics-ext` for the linfa comparison).

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.3 Logistic regression and GLMs](../03-logistic-regression-and-glms/README.md) · [12.5 Statistical learning theory →](../05-statistical-learning-theory/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
