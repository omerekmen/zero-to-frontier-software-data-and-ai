"""bayesnet.py against pgmpy, on every variable of four networks. pgmpy 1.1.2 does not run
on Python 3.15, so this script needs Python 3.14."""

import warnings

import numpy as np

warnings.simplefilter("ignore")
from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination
from pgmpy.models import DiscreteBayesianNetwork

from bayesnet import load
from data import network

if __name__ == "__main__":
    for name in ("asia", "insurance", "alarm", "win95pts"):
        ours, theirs = load(name), DiscreteBayesianNetwork()
        for child, (states, parents, values) in network(name).items():
            theirs.add_node(child)
            theirs.add_edges_from((p, child) for p in parents)
            shape = [len(network(name)[p][0]) for p in parents]
            table = values.reshape(-1, len(states)).T
            theirs.add_cpds(TabularCPD(child, len(states), table, parents, shape))
        rng = np.random.default_rng(0)
        order = list(rng.permutation(sorted(ours.tables)))
        for count in (0, 3):
            seen = {n: 0 for n in order[:count]}
            ask = VariableElimination(theirs)
            gaps = []
            for target in order[count:]:
                answer = ask.query([target], seen, show_progress=False).values
                gaps.append(abs(ours.ask(target, seen) - answer).max())
            print(
                f"{name:10s} {count} seen, {len(gaps):2d} queries: gap {max(gaps):.0e}"
            )
