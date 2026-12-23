"""Three experiments that nobody planned as such: cholera in London, close elections, and the
worth of a visit to a shop."""

import numpy as np
import pandas as pd

import data
from natural import jump, nudge
from trial import compare

rows = data.cholera()
rate = rows.pivot(index="supplier", columns="year", values="deathrate")
clean, dirty = rate.loc["Lambeth + Others"], rate.loc["Non-Lambeth Only"]
print("deaths from cholera per 10,000 people")
print(rate.round(1).to_string())
print(
    f"after minus before: {clean[1854] - clean[1849]:.1f} and {dirty[1854] - dirty[1849]:.1f}"
)
print(
    f"difference of the differences: {(clean[1854] - clean[1849]) - (dirty[1854] - dirty[1849]):.1f}"
)

votes = data.elections()
before, now = votes["before"].to_numpy(), votes["now"].to_numpy()
won = before > 0.5
print(
    f"\n{len(votes):,} elections: after a victory {now[won].mean():.1%} of the votes",
    end="",
)
print(f", after a defeat {now[~won].mean():.1%}")
for width in (0.05, 0.1, 0.2):
    effect = jump(before, now, 0.5, width)
    near = (np.abs(before - 0.5) < width).sum()
    print(f"  step at 50%, districts within {width:.0%}: {effect.value:+.1%}", end="")
    print(f" ± {1.96 * effect.error:.1%} ({near:,} elections)")
for border in (0.35, 0.40, 0.60, 0.65):
    side = won if border > 0.5 else ~won
    effect = jump(before[side], now[side], border, 0.1)
    print(f"  step at {border:.0%}, where nothing happens: {effect.value:+.1%}", end="")
    print(f" ± {1.96 * effect.error:.1%}")
bins = pd.cut(votes["before"], np.arange(0.20, 0.805, 0.02).tolist())
points = votes.groupby(bins, observed=True).agg(
    before=("before", "mean"), now=("now", "mean"), n=("now", "size")
)
points.round(4).to_csv("elections.csv", index=False)

mails = data.emails()
print("\nwhat is one more visit worth? (dollars)")
for mail in ("men", "women"):
    part = mails[mails["mail"].isin([mail, "none"])]
    pushed = (part["mail"] == mail).to_numpy()
    visit, spend = part["visit"].to_numpy(float), part["spend"].to_numpy(float)
    more, money = compare(visit, pushed), compare(spend, pushed)
    worth = nudge(spend, visit, pushed)
    print(
        f"  {mail:6} mail: {money.value:.3f} / {more.value:.4f} = {worth.value:.2f}",
        end="",
    )
    print(f" ± {1.96 * worth.error:.2f}")
usual = mails[(mails["visit"] == 1) & (mails["mail"] == "none")]["spend"].mean()
print(f"  visitors without a mail spend {usual:.2f} on average")
