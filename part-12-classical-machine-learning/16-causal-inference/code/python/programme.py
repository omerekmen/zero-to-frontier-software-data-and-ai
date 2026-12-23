"""Can statistics replace the lottery? The effect of the job programme, estimated from a survey
in six ways, and compared with the answer of the lottery. Then the same for the earnings of
1975, before the programme began, where the right answer is zero."""

import numpy as np
import pandas as pd
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
)
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import adjust
import data
from trial import Effect, compare

type Array = np.ndarray

rows = data.programme()


def columns(part: pd.DataFrame, known: list[str]) -> pd.DataFrame:
    """The columns that were known in time, squares, and marks for years without any work."""
    x = part[known].astype(float)
    for name in ("age", "educ", "re74", "re75"):
        if name in known:
            x[name + "²"] = x[name] ** 2
            if name.startswith("re"):
                x[name + "=0"] = (x[name] == 0).astype(float)
    return x


def ways(part: pd.DataFrame, target: str, known: list[str]) -> dict[str, Effect]:
    x = StandardScaler().fit_transform(columns(part, known))
    treated, y = (part["group"] == "programme").to_numpy(), part[target].to_numpy()
    line = LinearRegression()
    chance = make_pipeline(StandardScaler(), LogisticRegression(alpha=0.01))
    trees = HistGradientBoostingRegressor(
        max_iter=100, learning_rate=0.05, max_leaf_nodes=8, random_state=0
    )
    leaves = HistGradientBoostingClassifier(
        max_iter=60, learning_rate=0.05, max_leaf_nodes=8, random_state=0
    )
    found = {"plain difference": compare(y, treated)}
    whole = np.column_stack([treated, x])
    found["regression"] = Effect(float(line.fit(whole, y).coef_[0]), np.nan)
    _, no, share = adjust.learn(x, treated, y, line, chance)
    found["prediction"] = compare_one(y, treated, no)
    twin = NearestNeighbors(n_neighbors=1).fit(x[~treated])
    closest = twin.kneighbors(x[treated], return_distance=False)[:, 0]
    found["twins"] = Effect(float((y[treated] - y[~treated][closest]).mean()), np.nan)
    found["weights"] = adjust.on_the_treated(y, treated, np.zeros(len(y)), share)
    found["doubly robust"] = adjust.on_the_treated(y, treated, no, share)
    _, no, share = adjust.learn(x, treated, y, trees, leaves)
    found["doubly robust, boosting"] = adjust.on_the_treated(y, treated, no, share)
    return found


def compare_one(y: Array, treated: Array, no: Array) -> Effect:
    gap = (y - no)[treated]
    return Effect(float(gap.mean()), float(gap.std(ddof=1) / len(gap) ** 0.5))


def main() -> None:
    lines = []
    for others in ("losing lot", "survey"):
        part = rows[rows["group"].isin(["programme", others])]
        real = ways(part, "re78", data.PEOPLE)
        placebo = ways(part, "re75", data.PEOPLE[:-1])
        for way, effect in real.items():
            lines.append(
                (
                    others,
                    way,
                    effect.value,
                    effect.error,
                    placebo[way].value,
                    placebo[way].error,
                )
            )
    table = pd.DataFrame(
        lines, columns=["compared with", "way", "1978", "error", "1975", "error 1975"]
    )
    print(table.round(0).to_string(index=False))
    names = [
        "compared",
        "way",
        "effect_1978",
        "error_1978",
        "effect_1975",
        "error_1975",
    ]
    table.set_axis(names, axis=1).round(1).to_csv("programme.csv", index=False)


if __name__ == "__main__":
    main()
