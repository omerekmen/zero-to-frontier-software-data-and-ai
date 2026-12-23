"""Writes the data and the Python answers with which the Rust programs compare themselves."""

import numpy as np

import data
from graph import Graph, fair_sets
from smoking import columns
from trial import anytime, compare, compare_ratio, without_past

type Array = np.ndarray
FOLDER = data.FOLDER / "rust"
FOLDER.mkdir(parents=True, exist_ok=True)


def save(name: str, values: Array, kind: str) -> None:
    np.asarray(values).astype(kind).tofile(FOLDER / name)


def random_graph(nodes: int, seed: int) -> tuple[Graph, Array]:
    """Arrows from lower to higher numbers. The last but one is the cause, the last the effect."""
    rng = np.random.default_rng(seed)
    arrows = np.argwhere(np.triu(rng.random((nodes, nodes)) < 0.25, 1))
    arrows = np.unique(np.vstack([arrows, [[nodes - 2, nodes - 1]]]), axis=0)
    graph: Graph = {str(i): set() for i in range(nodes)}
    for a, b in arrows:
        graph[str(b)].add(str(a))
    return graph, arrows


if __name__ == "__main__":
    before = data.per_customer("1997-01-01", "1998-01-01")
    after = data.per_customer("1998-01-01", "1998-07-01")
    number = data.per_customer("1998-01-01", "1998-07-01", None)
    treated = np.random.default_rng(1).permutation(len(after)) < len(after) // 2
    save("customers.bin", np.column_stack([before, after, number, treated]), "<f8")
    plain = compare(after, treated)
    clean = compare(without_past(after, before), treated)
    ratio = compare_ratio(after, number, treated)
    answers = [
        plain.value,
        plain.error,
        clean.value,
        clean.error,
        ratio.value,
        ratio.error,
    ]
    answers.append(anytime(clean, len(after), 20_000))
    save("answers.bin", np.array(answers), "<f8")
    print("effects and errors:", *(f"{a:.4f}" for a in answers))

    graph, arrows = random_graph(16, 5)
    sets = fair_sets(graph, "14", "15")
    save("arrows.bin", arrows, "<f8")
    numbers = [sum(1 << int(node) for node in chosen) for chosen in sets]
    save("fair_sets.bin", np.array(sorted(numbers)), "<f8")
    print(
        f"a graph with 16 nodes and {len(arrows)} arrows has {len(sets)} smallest fair sets"
    )

    rows = data.emails()
    rows = rows[rows["mail"].isin(["women", "none"])]
    save("emails.bin", data.email_columns(rows).to_numpy(), "<f4")
    save("mailed.bin", (rows["mail"] == "women").to_numpy(), "<f4")
    save("visits.bin", rows["visit"].to_numpy(), "<f4")
    print(f"{len(rows):,} customers of the e-mail experiment")

    x, stopped, gain = data.smokers()
    wide = columns(x)
    save("smokers.bin", np.column_stack([gain, stopped, wide]), "<f8")
    print(f"{len(wide):,} smokers with {wide.shape[1]} columns")
