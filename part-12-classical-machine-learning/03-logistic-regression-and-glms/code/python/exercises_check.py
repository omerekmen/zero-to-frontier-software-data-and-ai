"""Numbers behind the answer sketches of chapter 12.3's exercises."""

import math
import warnings

import numpy as np
import statsmodels.api as sm


def sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-z))


def exercise_1() -> None:
    p = 0.8
    odds = p / (1 - p)
    logit = math.log(odds)
    print(
        f"1. odds {odds:.3f}, log-odds {logit:.4f}, after +1: p = {sigmoid(logit + 1):.4f}"
    )


def exercise_2() -> None:
    factor = math.exp(0.7)
    print(f"2. odds ratio e^0.7 = {factor:.3f}")
    for base in (0.5, 0.2, 0.01):
        odds = base / (1 - base) * factor
        p = odds / (1 + odds)
        print(f"   baseline {base:.2f} -> {p:.4f} (risk ratio {p / base:.3f})")


def exercise_4() -> None:
    # 15 of 20 treated recover, 9 of 20 controls recover
    a, b, c, d = 15, 5, 9, 11
    intercept = math.log(c / d)
    slope = math.log((a / b) / (c / d))
    se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    lo, hi = math.exp(slope - 1.96 * se), math.exp(slope + 1.96 * se)
    print(
        f"4. odds treated {a / b:.3f}, control {c / d:.4f}, odds ratio {math.exp(slope):.4f}"
    )
    print(f"   intercept {intercept:.4f}, slope {slope:.4f}, se {se:.4f}")
    print(f"   95% CI for the odds ratio {lo:.3f} to {hi:.3f}")
    x = np.repeat([1.0, 1.0, 0.0, 0.0], [a, b, c, d])
    y = np.repeat([1.0, 0.0, 1.0, 0.0], [a, b, c, d])
    fit = sm.Logit(y, sm.add_constant(x)).fit(disp=0)
    print(
        f"   statsmodels: weights {fit.params[0]:.4f} {fit.params[1]:.4f}, se {fit.bse[1]:.4f}"
    )


def exercise_5() -> None:
    counts = np.array([12.0, 20.0])
    days = np.array([30.0, 40.0])
    rates = counts / days
    print(
        f"5. rates {rates[0]:.4f} and {rates[1]:.4f} per day, rate ratio {rates[1] / rates[0]:.4f}"
    )
    print(
        f"   intercept log {rates[0]:.2f} = {math.log(rates[0]):.4f}, slope {math.log(rates[1] / rates[0]):.4f}"
    )
    x = sm.add_constant(np.array([0.0, 1.0]))
    # Two shops, two weights: the fit is exact (saturated), which statsmodels
    # reports as zero residual degrees of freedom; the estimates are fine.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = sm.GLM(counts, x, family=sm.families.Poisson(), offset=np.log(days)).fit()
    print(f"   statsmodels: weights {fit.params[0]:.4f} {fit.params[1]:.4f}")
    pooled = counts.sum() / days.sum()
    print(f"   intercept-only model: {pooled:.4f} per day")


def exercise_6() -> None:
    print(f"6. threshold with c_FN = 20, c_FP = 1: {1 / 21:.4f} (was {1 / 11:.4f})")


def exercise_14() -> None:
    n_day = 50_000_000
    rate = 0.001
    c_fp, c_fn = 5.0, 500.0
    r = 0.01
    positives = n_day * rate
    negatives_kept = n_day * (1 - rate) * r
    print(f"14. threshold {c_fp / (c_fp + c_fn):.4f}")
    print(
        f"    per day: {positives:,.0f} frauds, {negatives_kept:,.0f} negatives kept at r = {r}"
    )
    print(f"    intercept correction log r = {math.log(r):.4f}")


def main() -> None:
    exercise_1()
    exercise_2()
    exercise_4()
    exercise_5()
    exercise_6()
    exercise_14()


if __name__ == "__main__":
    main()
