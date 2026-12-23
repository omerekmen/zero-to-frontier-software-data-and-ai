"""Numbers behind the answer sketches of chapter 12.5's exercises, and one in the theory layer."""

import itertools
import math
from fractions import Fraction


def exercise_4() -> None:
    mu, sigma2, n = 2.0, 9.0, 9
    var_mean = sigma2 / n
    c_best = mu**2 / (mu**2 + var_mean)
    for c in (1.0, c_best):
        bias2, var = ((c - 1) * mu) ** 2, c**2 * var_mean
        print(
            f"4. c = {c:.2f}: bias^2 {bias2:.4f}, variance {var:.4f}, MSE {bias2 + var:.4f}"
        )


def two_intervals(points: list[float]) -> set[tuple[int, ...]]:
    """Labelings by unions of at most two closed intervals with endpoints at the points."""
    ends = sorted(points)
    pieces = [None, *itertools.combinations_with_replacement(ends, 2)]
    out = set()
    for first, second in itertools.combinations_with_replacement(pieces, 2):
        out.add(
            tuple(
                int(
                    any(
                        piece is not None and piece[0] <= x <= piece[1]
                        for piece in (first, second)
                    )
                )
                for x in points
            )
        )
    return out


def exercise_5() -> None:
    for k in (4, 5):
        pts = [float(i) for i in range(k)]
        got = two_intervals(pts)
        missing = sorted(set(itertools.product((0, 1), repeat=k)) - got)
        print(
            f"5. two intervals on {k} points: {len(got)} of {2**k}; missing {missing or 'none'}"
        )


def exercise_6() -> None:
    labelings = [
        tuple(1 if a <= i <= b else -1 for i in range(3))
        for a in range(3)
        for b in range(a, 3)
    ]
    labelings.append((-1, -1, -1))
    total = Fraction(0)
    for sigma in itertools.product((-1, 1), repeat=3):
        total += max(
            Fraction(sum(s * h for s, h in zip(sigma, lab, strict=True)), 3)
            for lab in labelings
        )
    print(
        f"6. intervals on 3 points: {len(set(labelings))} labelings, Rademacher {total / 8}"
    )


def exercise_8() -> None:
    m = math.ceil((math.log(1000) + math.log(2 / 0.01)) / (2 * 0.02**2))
    print(f"8. |H| = 1,000, epsilon 0.02, delta 0.01: m = {m:,}")


def exercise_9() -> None:
    d, m = 3, 8
    sauer = sum(math.comb(m, i) for i in range(d + 1))
    print(
        f"9. d = 3, m = 8: (em/d)^d = {(math.e * m / d) ** d:.1f}, Sauer {sauer}, Cover 58"
    )


def exercise_11() -> None:
    m = 1000
    labelings = m * (m + 1) // 2 + 1
    print(
        f"11. intervals, m = 1,000: {labelings:,} labelings, Massart bound "
        f"{math.sqrt(2 * math.log(labelings) / m):.4f}"
    )


def vc_gap(d: float, m: float, delta: float) -> float:
    return math.sqrt(2 * d * math.log(math.e * m / d) / m) + math.sqrt(
        math.log(1 / delta) / (2 * m)
    )


def exercise_12() -> None:
    d, eps, delta = 50, 0.01, 0.05
    lower = d / (320 * eps**2)
    lo, hi = float(d), 1e12
    while hi - lo > 1:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if vc_gap(d, mid, delta) > eps else (lo, mid)
    print(
        f"12. d = 50, epsilon 0.01: lower bound bites for m <= {math.floor(lower):,};"
        f" the VC bound reaches 0.01 at m = {math.ceil(hi):,}"
    )


def exercise_13() -> None:
    n, p = 500, 4000
    primal = n * p**2 + p**3 / 3
    dual = n**2 * p + n**3 / 3 + n * p
    print(
        f"13. multiply-adds, n = 500, p = 4,000: primal {primal:.3g}, dual {dual:.3g},"
        f" ratio {primal / dual:.1f}"
    )


def exercise_14() -> None:
    k, m_val, delta = 500, 500, 0.05
    gap = math.sqrt((math.log(k) + math.log(2 / delta)) / (2 * m_val))
    print(f"14. best of 500 on 500 validation examples: uniform gap {gap:.4f}")


def theory_layer() -> None:
    print(
        f"theory layer: d = 10, m = 10,000: lower bound {math.sqrt(10 / (320 * 10_000)):.4f},"
        f" VC bound {vc_gap(10, 10_000, 0.05):.4f}"
    )


def main() -> None:
    exercise_4()
    exercise_5()
    exercise_6()
    exercise_8()
    exercise_9()
    exercise_11()
    exercise_12()
    exercise_13()
    exercise_14()
    theory_layer()


if __name__ == "__main__":
    main()
