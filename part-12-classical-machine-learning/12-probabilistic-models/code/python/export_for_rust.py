"""Writes the data and the reference answers for the Rust crates into for_rust/."""

from pathlib import Path

import numpy as np

from bayesnet import load
from data import EFFECT, ERROR, concrete, diamonds, geyser, returns, schools
from gp import evidence, fit
from hmm import NormalHMM, best_path, smooth
from hmm import fit as fit_hmm
from radon_model import COUNTY, FLOOR, URANIUM, Y

type Array = np.ndarray

FOLDER = Path(__file__).parent / "for_rust"


def write(name: str, table: Array) -> None:
    np.savetxt(FOLDER / f"{name}.csv", np.atleast_2d(table), "%.17g", ",")


def write_network(name: str) -> None:
    """One line per variable (states; parents; table), three observations, and the
    probability of the first state of every other variable."""
    net = load(name)
    index = {variable: i for i, variable in enumerate(net.tables)}
    lines = []
    for variable, table in net.tables.items():
        parents = ",".join(str(index[p]) for p in table.names[:-1])
        values = ",".join(f"{v:.17g}" for v in table.values.ravel())
        lines.append(f"{net.size[variable]};{parents};{values}")
    (FOLDER / f"{name}.txt").write_text("\n".join(lines) + "\n")
    names = list(net.tables)
    rng = np.random.default_rng(1)
    seen = {n: 0 for n in rng.choice(sorted(names), 3, replace=False)}
    write(f"{name}_seen", np.array([[index[n], s] for n, s in seen.items()]))
    rows = [(index[n], net.ask(n, seen)[0]) for n in names if n not in seen]
    write(f"{name}_answers", np.array(rows))


if __name__ == "__main__":
    FOLDER.mkdir(exist_ok=True)
    for name in ("asia", "alarm", "hailfinder", "andes", "pigs"):
        write_network(name)

    x = geyser()
    begin = NormalHMM(
        np.array([0.5, 0.5]), np.full((2, 2), 0.5), np.array([2.0, 4.0]), np.ones(2)
    )
    model, total = fit_hmm(x, begin)
    log_b = model.log_b(x)
    write("geyser", x[:, None])
    write(
        "geyser_model", np.column_stack([model.start, model.move, model.mean, model.sd])
    )
    p = smooth(model.start, model.move, log_b)[0]
    path = best_path(model.start, model.move, log_b)
    write("geyser_states", np.column_stack([p, path]))
    write("returns", returns()[:, None])

    raw, strength, names = concrete()
    order = np.random.default_rng(0).permutation(len(raw))
    a, b = order[:300], order[300:]
    centre, spread = raw[a].mean(0), raw[a].std(0)
    y = (strength[a] - strength[a].mean()) / strength[a].std()
    gp = fit((raw[a] - centre) / spread, y)
    write("concrete", np.column_stack([y, gp.x]))
    write("concrete_new", (raw[b] - centre) / spread)
    rest = (strength[b] - strength[a].mean()) / strength[a].std()
    write("concrete_truth", rest[:, None])
    write("concrete_answers", np.column_stack(gp.predict((raw[b] - centre) / spread)))
    at = gp.settings + 0.3
    value, slope = evidence(at, gp.x, y)
    write("concrete_settings", np.stack([gp.settings, at, slope]))
    write("concrete_evidence", np.array([evidence(gp.settings, gp.x, y)[0], value]))

    x, y = diamonds()
    rows = np.random.default_rng(0).permutation(len(y))[:8_000]
    x, y = x[rows], y[rows]
    table = np.column_stack([y, x])
    write("diamonds", (table - table.mean(0)) / table.std(0))
    print(f"concrete: evidence {evidence(gp.settings, gp.x, gp.y)[0]:.3f}")

    write("houses", np.column_stack([COUNTY, FLOOR, Y]))
    write("uranium", URANIUM[:, None])
    reference = schools()
    write("schools", np.column_stack([EFFECT, ERROR]))
    log_tau = np.log(reference[:, 9])
    summary = np.column_stack([reference, log_tau])
    write("schools_answers", np.stack([summary.mean(0), summary.std(0)]))
    print("files:", len(list(FOLDER.iterdir())))
