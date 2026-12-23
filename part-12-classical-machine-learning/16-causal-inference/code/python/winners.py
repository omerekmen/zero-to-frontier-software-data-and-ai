"""What a significant result is worth. The record shop tests thousands of ideas. Some of them
raise the spending by 10%, the others do nothing. How many of the winners are real, and how
large do they look?"""

import numpy as np

import data
from trial import compare, without_past

TESTS, LIFT = 6000, 0.10
y = data.per_customer("1998-01-01", "1998-07-01")
before = data.per_customer("1997-01-01", "1998-01-01")
rng, n = np.random.default_rng(0), len(y)
results: dict[tuple[bool, str], list[tuple[float, float]]] = {
    (works, way): [] for works in (False, True) for way in ("plain", "CUPED")
}
for works in (False, True):
    for _ in range(TESTS):
        treated = rng.permutation(n) < n // 2
        seen = np.where(treated, y * (1 + LIFT * works), y)
        for way, values in (("plain", seen), ("CUPED", without_past(seen, before))):
            effect = compare(values, treated)
            results[works, way].append((effect.value / y.mean(), effect.p_value()))

print(
    "                         ideas that work   winners that are no good   winners look like"
)
for way in ("plain", "CUPED"):
    good, bad = (np.array(results[works, way]) for works in (True, False))
    wins_good, wins_bad = (t[(t[:, 1] < 0.05) & (t[:, 0] > 0)] for t in (good, bad))
    for share in (0.1, 0.33):
        a, b = share * len(wins_good), (1 - share) * len(wins_bad)
        looks = (a * wins_good[:, 0].mean() + b * wins_bad[:, 0].mean()) / (a + b)
        print(f"  {way:18}{share:20.0%}{b / (a + b):27.0%}{looks:20.1%}")
    print(
        f"  {'':18}power {len(wins_good) / TESTS:.0%}, real winners look like", end=""
    )
    print(f" {wins_good[:, 0].mean():+.1%} instead of {LIFT:+.0%}")
