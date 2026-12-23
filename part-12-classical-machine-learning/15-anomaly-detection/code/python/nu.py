"""The one promise of the one-class machine: at most a share nu outside, at least a share nu
of support vectors. Checked on the eruptions of Old Faithful."""

import numpy as np
import pandas as pd

import data
import oneclass

z = data.standardize(pd.read_csv(data.fetch("faithful.csv"), index_col=0).to_numpy())
rng = np.random.default_rng(0)
order = rng.permutation(len(z))
fit, fresh = z[order[:200]], z[order[200:]]
print(f"{len(fit)} eruptions to learn from, {len(fresh)} new ones")
print("  nu  gamma   outside   support vectors   new ones outside")
for nu in (0.02, 0.1, 0.3):
    for gamma in (0.1, 2.0, 50.0):
        border = oneclass.fit(fit, nu, gamma, tolerance=1e-6)
        outside = (border.score(fit) > 1e-6 * border.level).mean()
        new = (border.score(fresh) > 0).mean()
        print(
            f"{nu:4}{gamma:7}{outside:10.1%}{len(border.rows) / len(fit):18.1%}{new:19.1%}"
        )
