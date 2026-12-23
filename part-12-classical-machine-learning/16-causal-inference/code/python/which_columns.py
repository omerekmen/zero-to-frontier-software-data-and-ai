"""Which columns belong into the model? A shop sends coupons, and not by lot. In this simulated
world a coupon adds exactly 1 to the spending. Each line holds other columns fixed."""

import numpy as np

from graph import Graph, fair_sets, origins, separated

type Array = np.ndarray

HIDDEN = {"thrift", "income"}
WORLD: Graph = {
    "loyalty": set(),
    "past spending": set(),
    "region": set(),
    "thrift": set(),
    "income": set(),
    "newsletter": {"thrift", "income"},
    "coupon": {"loyalty", "region", "thrift"},
    "visits": {"coupon"},
    "spending": {"coupon", "visits", "loyalty", "past spending", "income"},
    "thanks": {"coupon", "spending"},
}


def simulate(n: int, seed: int) -> dict[str, Array]:
    rng = np.random.default_rng(seed)
    w = {name: rng.normal(size=n) for name in WORLD}  # chance, for every column its own
    w["newsletter"] += w["thrift"] + w["income"]
    urge = w["loyalty"] + w["region"] + w["thrift"] + w["coupon"]
    w["coupon"] = (urge > 0).astype(float)
    w["visits"] += w["coupon"]
    w["spending"] += 0.5 * w["coupon"] + 0.5 * w["visits"]
    w["spending"] += w["loyalty"] + 1.5 * w["past spending"] + w["income"]
    w["thanks"] += w["coupon"] + w["spending"]
    return w


def regression(w: dict[str, Array], fixed: list[str]) -> tuple[float, float, float]:
    """The slope of the coupon, its standard error, and the share of explained variance."""
    y = w["spending"]
    x = np.column_stack([w["coupon"], np.ones(len(y)), *(w[name] for name in fixed)])
    slopes = np.linalg.solve(x.T @ x, x.T @ y)
    rest = y - x @ slopes
    spread = rest @ rest / (len(y) - x.shape[1]) * np.linalg.inv(x.T @ x)[0, 0]
    return float(slopes[0]), float(np.sqrt(spread)), float(1 - rest.var() / y.var())


def fair(fixed: list[str]) -> bool:
    """The backdoor criterion, for any set of columns."""
    cut = {node: causes - {"coupon"} for node, causes in WORLD.items()}
    changed = any("coupon" in origins(WORLD, {name}) for name in fixed)
    return not changed and separated(cut, "coupon", "spending", fixed)


if __name__ == "__main__":
    smallest = fair_sets(WORLD, "coupon", "spending", HIDDEN)
    print("the smallest fair sets:", ", ".join(" + ".join(sorted(s)) for s in smallest))
    w = simulate(20_000, 0)
    choices = [
        [],
        ["loyalty"],
        ["loyalty", "past spending"],
        ["loyalty", "region"],
        ["loyalty", "newsletter"],
        ["loyalty", "visits"],
        ["loyalty", "thanks"],
        [name for name in WORLD if name not in HIDDEN | {"coupon", "spending"}],
    ]
    print(
        f"\n{'held fixed':32}{'effect':>8}{'error':>8}{'explained':>11}   by the graph"
    )
    for fixed in choices:
        effect, error, explained = regression(w, fixed)
        name = " + ".join(fixed) if len(fixed) < 4 else "all six columns"
        print(
            f"{name or 'nothing':32}{effect:8.2f}{error:8.3f}{explained:11.0%}", end=""
        )
        print(f"   {'fair' if fair(fixed) else 'not fair'}")
