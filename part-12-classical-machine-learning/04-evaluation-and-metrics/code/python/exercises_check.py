"""Numbers behind the answer sketches of chapter 12.4's exercises, and one figure in the text."""

import math

import numpy as np
from scipy.stats import binomtest, chi2, norm
from sklearn import metrics as skm

from metrics import auc_rank, average_precision


def exercise_1() -> None:
    n, sick = 1000, 2
    print(
        f"1. always 'healthy': accuracy {(n - sick) / n:.3f}, recall 0, no positive predictions"
    )


def exercise_4() -> None:
    tp, fp, fn, tn = 40, 10, 20, 930
    n = tp + fp + fn + tn
    prec, rec, spec = tp / (tp + fp), tp / (tp + fn), tn / (tn + fp)
    mcc = (tp * tn - fp * fn) / math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    print(
        f"4. accuracy {(tp + tn) / n:.4f}, precision {prec:.4f}, recall {rec:.4f},"
        f" F1 {2 * tp / (2 * tp + fp + fn):.4f}, specificity {spec:.4f},"
        f" balanced accuracy {(rec + spec) / 2:.4f}, MCC {mcc:.4f}"
    )


def exercise_5() -> None:
    s = np.array([0.9, 0.8, 0.7, 0.6, 0.4, 0.2])
    y = np.array([1, 0, 1, 1, 0, 0])
    print(
        f"5. ROC AUC {auc_rank(y, s):.4f} (sklearn {skm.roc_auc_score(y, s):.4f}),"
        f" average precision {average_precision(y, s):.4f}"
        f" (sklearn {skm.average_precision_score(y, s):.4f})"
    )


def exercise_6() -> None:
    tpr, fpr = 0.80, 0.05
    for pi in (0.01, 0.10, 0.50):
        print(
            f"6. prevalence {pi:.2f}: precision {tpr * pi / (tpr * pi + fpr * (1 - pi)):.4f}"
        )


def exercise_10() -> None:
    pi = 1156 / 20190  # RAND, 10 or more visits
    brier = pi * (1 - pi)
    entropy = -(pi * math.log(pi) + (1 - pi) * math.log(1 - pi))
    print(f"10. base rate {pi:.4f}: Brier {brier:.4f}, log loss {entropy:.4f}")


def exercise_11() -> None:
    n = math.ceil(math.log(2 / 0.05) / (2 * 0.02**2))
    z = norm.ppf(0.975)
    worst = math.ceil(z**2 * 0.25 / 0.02**2)
    at_90 = math.ceil(z**2 * 0.9 * 0.1 / 0.02**2)
    print(f"11. Hoeffding, epsilon 0.02, delta 0.05: n = {n:,}")
    print(f"11. normal approximation: n = {worst:,} at accuracy 0.5, {at_90:,} at 0.9")


def exercise_12() -> None:
    p = binomtest(15, 20, 0.5).pvalue
    stat = (abs(15 - 5) - 1) ** 2 / (15 + 5)
    print(f"12. McNemar exact, b = 15, c = 5: p = {p:.4f}")
    print(
        f"12. chi-squared with continuity correction: {stat:.2f}, p = {chi2.sf(stat, 1):.4f}"
    )


def exercise_13() -> None:
    p = 1 - norm.cdf(2) ** 20
    print(f"13. best of 20 above the truth by 2 sigma: probability {p:.4f}")


def exercise_14() -> None:
    share = 30 * 365 / 200_000
    print(
        f"14. 30 alerts a day for 200,000 admissions a year: {share:.4f} of admissions"
    )


def scale_layer_figure() -> None:
    # Hanley-McNeil standard error for timings.py: AUC 0.760221, 500,533 of 10,000,000 positive
    auc, m = 0.760221, 500_533
    n = 10_000_000 - m
    q1, q2 = auc / (2 - auc), 2 * auc**2 / (1 + auc)
    se = math.sqrt(
        (auc * (1 - auc) + (m - 1) * (q1 - auc**2) + (n - 1) * (q2 - auc**2)) / (m * n)
    )
    print(
        f"scale layer: AUC standard error {se:.1e}, {se / 1.1e-5:.0f} times the 1,000-bin error"
    )


def main() -> None:
    exercise_1()
    exercise_4()
    exercise_5()
    exercise_6()
    exercise_10()
    exercise_11()
    exercise_12()
    exercise_13()
    exercise_14()
    scale_layer_figure()


if __name__ == "__main__":
    main()
