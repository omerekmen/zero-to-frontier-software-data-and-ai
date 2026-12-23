"""The chapter's two small data sets, downloaded once and checked: measurements of penguins
(Gorman, Williams and Fraser, 2014; package palmerpenguins, CC0) and the places of 1,000
earthquakes near Fiji (R's data set quakes)."""

import hashlib
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

type Array = np.ndarray

GITHUB = "https://raw.githubusercontent.com/"
SOURCES = {
    "penguins.csv": (
        GITHUB + "allisonhorst/palmerpenguins/main/inst/extdata/penguins.csv",
        "f204db2c753b0937caac3cb35258562c14f073e4bbc76be24b4c51ce22767a93",
    ),
    "quakes.csv": (
        GITHUB + "vincentarelbundock/Rdatasets/master/csv/datasets/quakes.csv",
        "d674b6fb1a18dd004d44a987713f8d44b1ebe0a206f18a5f505e169c7f683926",
    ),
}
MEASUREMENTS = [
    "bill_length_mm",
    "bill_depth_mm",
    "flipper_length_mm",
    "body_mass_g",
]


def fetch(name: str) -> Path:
    """The path of a data file; downloads it into data/ on first use."""
    path = Path(__file__).parent / "data" / name
    url, digest = SOURCES[name]
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(url) as response:
            path.write_bytes(response.read())
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"{path} is not the file that this chapter used")
    return path


def standardize(x: Array) -> Array:
    """Every column with mean 0 and standard deviation 1."""
    return (x - x.mean(axis=0)) / x.std(axis=0)


def penguins() -> tuple[pd.DataFrame, Array]:
    """The 333 penguins with four measurements and a known sex, and the measurements."""
    table = pd.read_csv(fetch("penguins.csv")).dropna(ignore_index=True)
    return table, table[MEASUREMENTS].to_numpy(float)


def quakes() -> tuple[pd.DataFrame, Array]:
    """The earthquakes, and their places in km from the centre of the Earth."""
    table = pd.read_csv(fetch("quakes.csv"))
    lat, long = np.radians(table["lat"]), np.radians(table["long"])
    r = 6371.0 - table["depth"]
    place = (r * np.cos(lat) * np.cos(long), r * np.cos(lat) * np.sin(long))
    return table, np.column_stack([*place, r * np.sin(lat)])


if __name__ == "__main__":
    table, x = penguins()
    print(f"{len(x)} penguins: {table['species'].value_counts().to_dict()}")
    table, x = quakes()
    print(
        f"{len(x)} earthquakes, {table['depth'].min()} to {table['depth'].max()} km deep"
    )
