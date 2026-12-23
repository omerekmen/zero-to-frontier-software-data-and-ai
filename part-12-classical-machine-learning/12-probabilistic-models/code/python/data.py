"""The chapter's data, downloaded once and checked by their SHA-256.

geyser      299 eruptions of the Old Faithful geyser in a row, August 1985 (Azzalini and
            Bowman, 1990), from the R package MASS
sp500       daily returns of the Standard and Poor's 500 index in the 1990s, from MASS
mcycle      the acceleration of a helmet in a simulated motorcycle crash (Silverman,
            1985), from MASS
baseball    18 batters after 45 turns, and over the rest of the 1970 season (Efron and
            Morris, 1975)
radon       919 radon measurements in the houses of 85 counties of Minnesota (Gelman and
            Hill, 2007)
concrete    the strength of 1,030 samples of concrete (Yeh, 1998)
diamonds    price and size of 53,940 diamonds, from the R package ggplot2
networks    Bayesian networks of the bnlearn repository, as shipped with pgmpy
schools     10,000 reference draws from the posterior of eight schools (posteriordb)
"""

import csv
import gzip
import hashlib
import io
import json
import re
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

type Array = np.ndarray

GITHUB = "https://raw.githubusercontent.com/"
R = GITHUB + "vincentarelbundock/Rdatasets/master/csv/"
PYMC = GITHUB + "pymc-devs/pymc-examples/main/examples/data/"
BIF = GITHUB + "pgmpy/pgmpy/dev/pgmpy/utils/example_models/"
DRAWS = "posterior_database/reference_posteriors/draws/draws/"
SCHOOLS = "eight_schools-eight_schools_noncentered.json"
SOURCES = {
    "geyser.csv": (R + "MASS/geyser.csv", "691381248e0418cc"),
    "sp500.csv": (R + "MASS/SP500.csv", "e41330fddbb61862"),
    "mcycle.csv": (R + "MASS/mcycle.csv", "b89a1e4eb0391a98"),
    "baseball.tsv": (PYMC + "efron-morris-75-data.tsv", "0dac760677358f8a"),
    "radon.csv": (PYMC + "radon.csv", "4101a87aa11d161b"),
    "concrete.csv": (R + "modeldata/concrete.csv", "8882c9faa0ee78ca"),
    "diamonds.csv": (R + "ggplot2/diamonds.csv", "974c2ce1c1ce2455"),
    "schools.zip": (
        GITHUB + "stan-dev/posteriordb/master/" + DRAWS + SCHOOLS + ".zip",
        "0858641e630c8771",
    ),
    "asia.bif.gz": (BIF + "asia.bif.gz", "7d5e7b8549834824"),
    "child.bif.gz": (BIF + "child.bif.gz", "2bc3236dcbdbf9c9"),
    "insurance.bif.gz": (BIF + "insurance.bif.gz", "92bcecd1b8538772"),
    "alarm.bif.gz": (BIF + "alarm.bif.gz", "f5860caa7137b581"),
    "water.bif.gz": (BIF + "water.bif.gz", "5d506713902c9ea6"),
    "mildew.bif.gz": (BIF + "mildew.bif.gz", "06f4342f1bef2eef"),
    "barley.bif.gz": (BIF + "barley.bif.gz", "b8a18fdb91701da3"),
    "hailfinder.bif.gz": (BIF + "hailfinder.bif.gz", "efa122a88c4b5505"),
    "hepar2.bif.gz": (BIF + "hepar2.bif.gz", "f98d4a65c496b79d"),
    "win95pts.bif.gz": (BIF + "win95pts.bif.gz", "a4987cf8c09d3aa0"),
    "munin1.bif.gz": (BIF + "munin1.bif.gz", "d1917abbba1064e6"),
    "andes.bif.gz": (BIF + "andes.bif.gz", "dc9cd41e8658c4fd"),
    "pigs.bif.gz": (BIF + "pigs.bif.gz", "618c72433d8814e5"),
    "link.bif.gz": (BIF + "link.bif.gz", "5d09fd46f685fed1"),
}
EFFECT = np.array([28.0, 8, -3, 7, -1, 1, 18, 12])  # eight schools (Rubin, 1981)
ERROR = np.array([15.0, 10, 16, 11, 9, 11, 10, 18])  # and their standard errors


def fetch(name: str) -> bytes:
    """A data file; downloads it into data/ on first use."""
    path = Path(__file__).parent / "data" / name
    url, digest = SOURCES[name]
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(url) as response:
            path.write_bytes(response.read())
    raw = path.read_bytes()
    if not hashlib.sha256(raw).hexdigest().startswith(digest):
        raise SystemExit(f"{path} is not the file that this chapter used")
    return raw


def table(name: str) -> list[dict[str, str]]:
    delimiter = "\t" if name.endswith(".tsv") else ","
    return list(csv.DictReader(io.StringIO(fetch(name).decode()), delimiter=delimiter))


def column(rows: list[dict[str, str]], name: str) -> Array:
    return np.array([float(row[name]) for row in rows])


def geyser() -> Array:
    """Minutes that 299 eruptions in a row lasted. Those of the night were only noted as
    short, medium or long, and are stored as 2, 3 and 4 minutes."""
    return column(table("geyser.csv"), "duration")


def returns() -> Array:
    """2,780 daily returns in percent."""
    return column(table("sp500.csv"), "dat")


def motorcycle() -> tuple[Array, Array]:
    """Milliseconds after the impact, and the acceleration of the helmet in g."""
    rows = table("mcycle.csv")
    return column(rows, "times"), column(rows, "accel")


def baseball() -> tuple[list[str], Array, Array]:
    """Names, hits in the first 45 turns, and the average over the rest of the season."""
    rows = table("baseball.tsv")
    names = [f"{row['FirstName']} {row['LastName']}" for row in rows]
    return names, column(rows, "Hits").astype(int), column(rows, "RemainingAverage")


def radon() -> tuple[Array, Array, Array, Array]:
    """County (0 to 84), floor of the measurement (0 basement, 1 first floor) and the
    logarithm of the radon of 919 houses; the logarithm of the uranium of 85 counties."""
    rows = table("radon.csv")
    county = column(rows, "county_code").astype(int)
    uranium = np.zeros(county.max() + 1)
    uranium[county] = np.log(column(rows, "Uppm"))
    return county, column(rows, "floor"), column(rows, "log_radon"), uranium


def concrete() -> tuple[Array, Array, list[str]]:
    """Seven ingredients and the age of 1,030 samples, and their strength in MPa."""
    rows = table("concrete.csv")
    names = [
        name for name in rows[0] if name not in ("rownames", "compressive_strength")
    ]
    x = np.column_stack([column(rows, name) for name in names])
    return x, column(rows, "compressive_strength"), names


def diamonds() -> tuple[Array, Array]:
    """Nine features of 53,920 diamonds and the logarithm of the price; 20 diamonds with
    a length of zero are left out."""
    grades = {
        "cut": ["Fair", "Good", "Very Good", "Premium", "Ideal"],
        "color": list("JIHGFED"),
        "clarity": ["I1", "SI2", "SI1", "VS2", "VS1", "VVS2", "VVS1", "IF"],
    }
    rows = table("diamonds.csv")
    names = ("carat", "depth", "table", "x", "y", "z")
    x = [column(rows, name) for name in names]
    x += [np.array([g.index(row[k]) for row in rows], float) for k, g in grades.items()]
    good = (x[3] > 0) & (x[4] > 0) & (x[5] > 0)
    return np.column_stack(x)[good], np.log(column(rows, "price"))[good]


def schools() -> Array:
    """10,000 reference draws of the effects of eight schools, their mean and spread."""
    with zipfile.ZipFile(io.BytesIO(fetch("schools.zip"))) as archive:
        chains = json.loads(archive.read(SCHOOLS))
    names = [f"theta[{i}]" for i in range(1, 9)] + ["mu", "tau"]
    return np.column_stack(
        [np.concatenate([c[name] for c in chains]) for name in names]
    )


type Bif = dict[str, tuple[list[str], list[str], Array]]


def network(name: str) -> Bif:
    """For every variable its states, its parents and its table, one axis per parent and
    the last axis for the variable itself."""
    text = gzip.decompress(fetch(f"{name}.bif.gz")).decode()
    states = {
        found[1]: [s.strip() for s in found[2].split(",")]
        for found in re.finditer(r"variable (\S+) \{[^{]*\{([^}]*)\}", text)
    }
    result: Bif = {}
    for found in re.finditer(
        r"probability \( ([^)]*?) \) \{(.*?)\n\}", text, re.DOTALL
    ):
        child, _, rest = (part.strip() for part in found[1].partition("|"))
        parents = [p.strip() for p in rest.split(",")] if rest else []
        values = np.zeros([len(states[v]) for v in (*parents, child)])
        for row in re.finditer(r"(?:\(([^)]*)\)|table) ([^;]*);", found[2]):
            given = [s.strip() for s in row[1].split(",")] if row[1] else []
            index = tuple(
                states[p].index(s) for p, s in zip(parents, given, strict=True)
            )
            values[index] = [float(v) for v in row[2].split(",")]
        result[child] = states[child], parents, values
    return result


if __name__ == "__main__":
    minutes = geyser()
    print(
        f"geyser    {len(minutes)} eruptions, {np.isin(minutes, [2, 3, 4]).sum()} of them"
    )
    print("          stored as exactly 2, 3 or 4 minutes")
    print(
        f"sp500     {len(returns()):,} days, standard deviation {returns().std():.3f}%"
    )
    print(f"mcycle    {len(motorcycle()[0])} measurements")
    print(f"baseball  {len(baseball()[0])} batters")
    houses = np.bincount(radon()[0])
    print(
        f"radon     {houses.sum()} houses in {len(houses)} counties, {houses.min()} to"
    )
    print(
        f"          {houses.max()} houses each, {(houses <= 3).sum()} counties with 1 to 3"
    )
    print(
        f"concrete  {concrete()[0].shape[0]:,} samples, {concrete()[0].shape[1]} features"
    )
    print(
        f"diamonds  {diamonds()[0].shape[0]:,} stones, {diamonds()[0].shape[1]} features"
    )
    print(f"schools   {len(schools()):,} reference draws")
    for net in [name[:-7] for name in SOURCES if name.endswith(".bif.gz")]:
        model = network(net)
        free = sum((t.shape[-1] - 1) * t[..., 0].size for _, _, t in model.values())
        size = sum(np.log10(len(states)) for states, _, _ in model.values())
        gap = max(abs(t.sum(-1) - 1).max() for _, _, t in model.values())
        print(
            f"{net:10s}{len(model):4d} variables, {free:7,} free probabilities, "
            f"10^{size:.0f} joint states, rows add up to 1 within {gap:.0e}"
        )
