"""Two stages: a fast model picks 100 books for every reader, a careful one orders them."""

from dataclasses import dataclass

import numpy as np
import xgboost as xgb

import next_books
from data import Ratings, ratings
from features import NAMES, features
from lists import Test, after, best, found, ndcg, summary
from ranker import SETTINGS, SwapGradient

type Array = np.ndarray

LENGTH = 100
EVERYTHING = np.arange(len(NAMES))


@dataclass(frozen=True)
class Stage:
    """The candidates of one period, their features, and which of them were liked later."""

    test: Test
    lists: Array
    table: Array
    liked: Array

    def rows(self, keep: Array | slice, columns: Array) -> xgb.DMatrix:
        rows = self.table.reshape(*self.lists.shape, -1)[keep][:, :, columns]
        labels = self.liked[keep]
        return xgb.DMatrix(
            rows.reshape(-1, len(columns)),
            labels.ravel().astype(np.float32),
            group=np.full(len(labels), LENGTH),
        )

    def order(
        self, scores: Array, keep: Array | slice = slice(None)
    ) -> tuple[Array, Test]:
        """The lists sorted by new scores, for some of the readers."""
        lists = self.lists[keep]
        order = np.argsort(-scores.reshape(lists.shape), axis=1, kind="stable")
        test = self.test
        some = Test(test.hide, test.known, test.seen, test.readers[keep], test.liked)
        return np.take_along_axis(lists, order, 1), some


def first_stage(test: Test, total: int, counted: Ratings | None = None) -> Stage:
    model = next_books.fit(test.known)
    lists = best(lambda readers: model(test.seen[readers]), test, LENGTH)
    parts = np.array_split(np.arange(len(lists)), 30)
    scores = [
        np.take_along_axis(model(test.seen[test.readers[part]]), lists[part], 1)
        for part in parts
    ]
    table = features(
        test.known, test.readers, lists, np.concatenate(scores), total, counted
    )
    return Stage(test, lists, table, found(lists, test))


def train(
    stage: Stage,
    trees: int,
    kind: str = "swaps",
    keep: Array | slice = slice(None),
    columns: Array = EVERYTHING,
    watch: Stage | None = None,
) -> xgb.Booster:
    """Boosted trees. With `watch`, stops when that stage no longer gets better lists."""
    settings: dict[str, object] = dict(SETTINGS)
    gradient = None
    if kind == "swaps":
        gradient = SwapGradient(stage.liked[keep])
    elif kind == "chances":
        settings |= {"objective": "binary:logistic", "min_child_weight": 20}
    else:
        settings |= {"objective": "rank:ndcg", "ndcg_exp_gain": False}
        settings |= {
            "lambdarank_pair_method": "topk",
            "lambdarank_num_pair_per_sample": 10,
        }

    options: dict[str, object] = {}
    if watch is not None:

        def quality(scores: Array, _: xgb.DMatrix) -> tuple[str, float]:
            return "ndcg", float(ndcg(*watch.order(scores)).mean())

        options = {
            "evals": [(watch.rows(slice(None), columns), "watch")],
            "custom_metric": quality,
            "maximize": True,
            "early_stopping_rounds": 30,
            "verbose_eval": False,
        }
    rows = stage.rows(keep, columns)
    return xgb.train(settings, rows, trees, obj=gradient, **options)


def main() -> None:
    everything = ratings()
    total = len(everything)
    older, newer, future = (
        first_stage(after(everything, start, start + 0.1), total)
        for start in (0.7, 0.8, 0.9)
    )
    print("First stage: 100 books for every reader")
    for name, stage in (
        ("70 to 80%", older),
        ("80 to 90%", newer),
        ("90 to 100%", future),
    ):
        all_liked = np.diff(stage.test.liked.indptr)[stage.test.readers].sum()
        print(f"  {name:11s}{summary(stage.lists, stage.test)}", end="")
        print(
            f"   among the 100: {stage.liked.sum() / all_liked:.1%} of the liked books"
        )

    print("\nSecond stage. Trees chosen on the period after the first training period,")
    print("then learned from 80 to 90%, tested on 90 to 100%")
    kinds = {
        "swaps": "Gradient of swaps, from scratch",
        "xgboost": "XGBoost, rank:ndcg",
        "chances": "Chance of a like, logistic",
    }
    chosen = 0
    for kind, name in kinds.items():
        trees = train(older, 500, kind, watch=newer).best_iteration + 1
        chosen = trees if kind == "swaps" else chosen
        scores = train(newer, trees, kind).predict(future.rows(slice(None), EVERYTHING))
        print(f"  {name:33s}{trees:4d} trees   {summary(*future.order(scores))}")

    print("\nWhat the ranker needs (gradient of swaps, the same number of trees)")
    alone = np.array(
        [i for i, n in enumerate(NAMES) if not n.startswith(("author", "series"))]
    )
    for name, columns in (
        ("only the first stage", EVERYTHING[:2]),
        ("no author, no series", alone),
    ):
        model = train(newer, chosen, columns=columns)
        scores = model.predict(future.rows(slice(None), columns))
        print(f"  {name:43s}{summary(*future.order(scores))}")

    print("\nWhat a wrong test promises")
    others = np.random.default_rng(0).random(len(newer.lists)) < 0.15
    before = ndcg(
        newer.lists[others], newer.order(np.zeros(others.sum() * LENGTH), others)[1]
    )
    model = train(newer, chosen, keep=~others)
    promise = ndcg(*newer.order(model.predict(newer.rows(others, EVERYTHING)), others))
    print(
        f"  other readers, same weeks: {before.mean():.4f} -> {promise.mean():.4f}",
        end="",
    )
    print(f" ({promise.mean() / before.mean() - 1:+.0%})")
    later = ndcg(
        *future.order(model.predict(future.rows(slice(None), EVERYTHING)))
    ).mean()
    first = ndcg(future.lists, future.test).mean()
    print(
        f"  the weeks after:           {first:.4f} -> {later:.4f} ({later / first - 1:+.0%})"
    )
    peek = first_stage(newer.test, total, counted=everything.part(0, 0.9))
    model = train(peek, chosen, keep=~others)
    promise = ndcg(
        *peek.order(model.predict(peek.rows(others, EVERYTHING)), others)
    ).mean()
    later = ndcg(
        *future.order(model.predict(future.rows(slice(None), EVERYTHING)))
    ).mean()
    print(
        f"  books counted up to the end of the test: promised {promise:.4f}, real {later:.4f}"
    )


if __name__ == "__main__":
    main()
