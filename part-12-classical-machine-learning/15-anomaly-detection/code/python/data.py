"""The data of this chapter. Every file is downloaded once from GitHub and checked by its
SHA-256: taxis in New York (Numenta), animals, geysers and penguins (Rdatasets), 47 tables with
labelled anomalies (ADBench), and network connections with attacks (NSL-KDD)."""

import hashlib
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

type Array = np.ndarray

FOLDER = Path(__file__).parent / "data"
GITHUB = "https://raw.githubusercontent.com/"
RDATASETS = "vincentarelbundock/Rdatasets/master/csv/"
TABLES = "Minqi824/ADBench/main/adbench/datasets/Classical/"
SOURCES = {
    "nyc_taxi.csv": "numenta/NAB/master/data/realKnownCause/nyc_taxi.csv",
    "combined_windows.json": "numenta/NAB/master/labels/combined_windows.json",
    "Animals2.csv": RDATASETS + "robustbase/Animals2.csv",
    "faithful.csv": RDATASETS + "datasets/faithful.csv",
    "penguins.csv": RDATASETS + "palmerpenguins/penguins.csv",
    "KDDTrain+.txt": "defcom17/NSL_KDD/master/KDDTrain%2B.txt",
    "KDDTest+.txt": "defcom17/NSL_KDD/master/KDDTest%2B.txt",
}


def digests() -> dict[str, str]:
    """The first 16 digits of the SHA-256 of every file."""
    lines = Path(__file__).with_name("digests.txt").read_text().splitlines()
    return {name: digest for digest, name in (line.split(maxsplit=1) for line in lines)}


def fetch(name: str) -> Path:
    """The path of a data file; downloads it into data/ on first use."""
    path = FOLDER / name
    if not path.exists():
        FOLDER.mkdir(exist_ok=True)
        with urllib.request.urlopen(
            GITHUB + SOURCES.get(name, TABLES + name)
        ) as answer:
            path.write_bytes(answer.read())
    if hashlib.sha256(path.read_bytes()).hexdigest()[:16] != digests()[name]:
        raise ValueError(f"{path} is not the file that this chapter used")
    return path


def names() -> list[str]:
    """The 47 tables with labelled anomalies, in the order of their numbers."""
    tables = [name.removesuffix(".npz") for name in digests() if name.endswith(".npz")]
    return sorted(tables, key=lambda name: int(name.split("_")[0]))


def table(name: str, limit: int | None = 10_000) -> tuple[Array, Array]:
    """The rows of one table, and which of them are anomalies. From a large table a random
    sample with the same share of anomalies. Columns that never change are left out."""
    with np.load(fetch(name + ".npz")) as file:
        x, strange = file["X"].astype(float), file["y"].astype(bool)
    if limit is not None and len(x) > limit:
        rng, share = np.random.default_rng(0), limit / len(x)
        groups = [np.flatnonzero(strange == kind) for kind in (False, True)]
        parts = [
            rng.choice(g, max(1, round(share * len(g))), replace=False) for g in groups
        ]
        keep = np.sort(np.concatenate(parts))
        x, strange = x[keep], strange[keep]
    return x[:, x.std(0) > 1e-12], strange


def standardize(x: Array, known: Array | None = None) -> Array:
    """Every column in units of its standard deviation, away from its mean."""
    known = x if known is None else known
    spread = known.std(0)
    return (x - known.mean(0)) / np.where(spread > 0, spread, 1)


def taxis() -> pd.DataFrame:
    """Taxi passengers in New York in every half hour from July 2014 to January 2015."""
    return pd.read_csv(fetch("nyc_taxi.csv"), parse_dates=["timestamp"])


def animals() -> pd.DataFrame:
    """Body in kilograms and brain in grams of 65 species."""
    return pd.read_csv(fetch("Animals2.csv"), index_col=0)


FAMILIES = {
    "DoS": "back land neptune pod smurf teardrop apache2 udpstorm processtable worm mailbomb",
    "Probe": "satan ipsweep nmap portsweep mscan saint",
    "R2L": "guess_passwd ftp_write imap phf multihop warezmaster warezclient spy xlock xsnoop"
    " snmpguess snmpgetattack httptunnel sendmail named",
    "U2R": "buffer_overflow loadmodule rootkit perl sqlattack xterm ps",
}
COLUMNS = (
    "duration protocol service flag src_bytes dst_bytes land wrong_fragment urgent hot"
    " failed_logins logged_in compromised root_shell su_attempted roots file_creations shells"
    " access_files outbound_cmds host_login guest_login count srv_count serror_rate"
    " srv_serror_rate rerror_rate srv_rerror_rate same_srv_rate diff_srv_rate"
    " srv_diff_host_rate dst_host_count dst_host_srv_count dst_host_same_srv_rate"
    " dst_host_diff_srv_rate dst_host_same_src_port_rate dst_host_srv_diff_host_rate"
    " dst_host_serror_rate dst_host_srv_serror_rate dst_host_rerror_rate"
    " dst_host_srv_rerror_rate"
)


def connections() -> tuple[pd.DataFrame, Array, Array]:
    """Network connections: numbers only, the name of the attack (or "normal"), and its
    family. Large counts are replaced by their logarithm."""
    files = [
        pd.read_csv(fetch(name), header=None)
        for name in ("KDDTrain+.txt", "KDDTest+.txt")
    ]
    rows = pd.concat(files, ignore_index=True)
    attack = rows[41].to_numpy(str)
    x = rows.iloc[:, :41].set_axis(COLUMNS.split(), axis=1)
    x = pd.get_dummies(x, columns=["protocol", "service", "flag"]).astype(float)
    large = x.columns[x.max() > 10]
    x[large] = np.log1p(x[large])
    family = {kind: f for f, kinds in FAMILIES.items() for kind in kinds.split()}
    return x, attack, np.array([family.get(kind, "normal") for kind in attack])
