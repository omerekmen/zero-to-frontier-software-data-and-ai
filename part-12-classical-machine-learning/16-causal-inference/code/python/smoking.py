"""Does stopping to smoke make people gain weight? 1,566 smokers of 1971, seen again in 1982.
Nobody drew lots. Those who stopped were different from the start."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import adjust
import data
from trial import compare

type Array = np.ndarray

x, stopped, gain = data.smokers()
line = make_pipeline(StandardScaler(), LinearRegression())
chance = make_pipeline(StandardScaler(), LogisticRegression(alpha=0))


def columns(x: pd.DataFrame) -> Array:
    """Curves for the numbers, and one column for every kind of the others."""
    numbers = [c for c in ("age", "weight", "cigarettes", "years smoked") if c in x]
    kinds = [c for c in ("education", "little exercise", "inactive") if c in x]
    rest = [c for c in x if c not in kinds]
    parts = [x[rest], x[numbers] ** 2]
    parts += [
        pd.get_dummies(x[c], prefix=c, drop_first=True, dtype=float) for c in kinds
    ]
    return pd.concat(parts, axis=1).to_numpy()


def robust(x: pd.DataFrame) -> tuple[Array, Array, Array]:
    return adjust.learn(columns(x), stopped, gain, line, chance, folds=10)


def main() -> None:
    print(f"{stopped.sum()} stopped, {(~stopped).sum()} went on")
    means = pd.DataFrame({"stopped": x[stopped].mean(), "went on": x[~stopped].mean()})
    print(means.round(2).to_string())

    plain = compare(gain, stopped)
    yes, no, share = robust(x)
    effect = adjust.doubly_robust(gain, stopped, yes, no, share)
    print(
        f"\nextra kilograms\n  plain difference   {plain.value:.2f} ± {1.96 * plain.error:.2f}"
    )
    print(f"  standardized       {adjust.standardized(yes, no):.2f}")
    print(f"  weighted           {adjust.weighted(gain, stopped, share):.2f}")
    print(f"  doubly robust      {effect.value:.2f} ± {1.96 * effect.error:.2f}")
    print(f"chance of stopping: from {share.min():.2f} to {share.max():.2f}")

    print("\nwithout one column, the doubly robust effect changes by")
    changes = {}
    for name in x:
        a, b, c = robust(x.drop(columns=name))
        changes[name] = (
            adjust.doubly_robust(gain, stopped, a, b, c).value - effect.value
        )
    for name, change in sorted(changes.items(), key=lambda item: -abs(item[1]))[:4]:
        print(f"  {name:16}{change:+.2f}")

    print(
        "\na hidden cause that is d more frequent among those who stopped, and that adds g"
    )
    print("kilograms by itself, leaves this effect:")
    print("       d   " + "".join(f"g = {g:<6}" for g in (2, 4, 8)))
    for d in (0.1, 0.2, 0.4):
        print(
            f"  {d:6.1f}  "
            + "".join(f"{effect.value - d * g:8.2f}  " for g in (2, 4, 8))
        )


if __name__ == "__main__":
    main()
