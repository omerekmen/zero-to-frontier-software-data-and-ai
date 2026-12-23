"""The chapter's data, downloaded once and checked by their SHA-256.

nile      the yearly flow of the river Nile, 1871 to 1970, from R
air       airline passengers per month, 1949 to 1960, from R (Box and Jenkins)
seatbelts car drivers killed or badly hurt in Great Britain per month, 1969 to 1984, from R
m3        the 3,003 series of the M3 forecasting competition, from the R package Mcomp
hourly    414 hourly series of the M4 competition
demand    half-hourly electricity demand of the Australian state of Victoria, with the
          temperature and the holidays, 2012 to 2014, from the R package tsibbledata
parts     the monthly demand for 2,674 spare parts, from the R package expsmooth
tourism   overnight trips to 76 regions of Australia for four purposes, per quarter
"""

import hashlib
import urllib.request
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import rdata

type Array = np.ndarray

GITHUB = "https://raw.githubusercontent.com/"
R = GITHUB + "vincentarelbundock/Rdatasets/master/csv/datasets/"
M4 = GITHUB + "Mcompetitions/M4-methods/master/Dataset/"
SOURCES = {
    "Nile.csv": (R + "Nile.csv", "d0452bea38c61e79"),
    "AirPassengers.csv": (R + "AirPassengers.csv", "bdb98adbd418a6de"),
    "Seatbelts.csv": (R + "Seatbelts.csv", "61f8faf2aba26fc8"),
    "M3.rda": (GITHUB + "robjhyndman/Mcomp/master/data/M3.rda", "e2693e75fc0fc07d"),
    "Hourly-train.csv": (M4 + "Train/Hourly-train.csv", "ea59b7783573c490"),
    "Hourly-test.csv": (M4 + "Test/Hourly-test.csv", "71a57fccb15e534d"),
    "vic_elec.rda": (
        GITHUB + "cran/tsibbledata/HEAD/data/vic_elec.rda",
        "82e38b6532879f88",
    ),
    "carparts.rda": (
        GITHUB + "robjhyndman/expsmooth/master/data/carparts.rda",
        "81f1d1f1785278e3",
    ),
    "tourism.rda": (
        GITHUB + "tidyverts/tsibble/main/data/tourism.rda",
        "79262e8ee3beae8c",
    ),
}


@dataclass
class Series:
    """What was known, what came next, and the length of the season."""

    name: str
    past: Array
    future: Array
    season: int


def fetch(name: str) -> Path:
    """The path of a data file; downloads it into data/ on first use."""
    path = Path(__file__).parent / "data" / name
    url, digest = SOURCES[name]
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(url) as response:
            path.write_bytes(response.read())
    if hashlib.sha256(path.read_bytes()).hexdigest()[:16] != digest:
        raise ValueError(f"{path} is not the file that this chapter used")
    return path


def read_r(name: str) -> dict:
    """The objects in an R data file. Time series arrive as plain arrays."""
    parsed = rdata.parser.parse_file(fetch(name))
    classes = {**rdata.conversion.DEFAULT_CLASS_MAP, "ts": lambda x, _: np.asarray(x)}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return rdata.conversion.convert(parsed, classes)


def nile() -> tuple[Array, Array]:
    table = pd.read_csv(fetch("Nile.csv"))
    return table["time"].to_numpy(), table["value"].to_numpy(float)


def air() -> Array:
    return pd.read_csv(fetch("AirPassengers.csv"))["value"].to_numpy(float)


def seatbelts() -> pd.DataFrame:
    return pd.read_csv(fetch("Seatbelts.csv")).drop(columns="rownames")


def m3(period: str) -> list[Series]:
    """The series of one period: YEARLY, QUARTERLY, MONTHLY or OTHER."""
    season = {"YEARLY": 1, "QUARTERLY": 4, "MONTHLY": 12, "OTHER": 1}[period]
    series = read_r("M3.rda")["M3"].items()
    return [
        Series(str(name), np.asarray(s["x"], float), np.asarray(s["xx"], float), season)
        for name, s in series
        if s["period"][0] == period
    ]


def hourly() -> list[Series]:
    past = pd.read_csv(fetch("Hourly-train.csv"), index_col=0)
    future = pd.read_csv(fetch("Hourly-test.csv"), index_col=0)
    rows = zip(past.index, past.to_numpy(float), future.loc[past.index].to_numpy(float))
    return [Series(name, x[~np.isnan(x)], after, 24) for name, x, after in rows]


def demand() -> pd.DataFrame:
    """Megawatts, degrees Celsius and holidays, every half hour, with the local time."""
    table = read_r("vic_elec.rda")["vic_elec"]
    utc = pd.to_datetime(table["Time"], unit="s", utc=True)
    return pd.DataFrame(
        {
            "megawatts": table["Demand"].to_numpy(float),
            "celsius": table["Temperature"].to_numpy(float),
            "holiday": table["Holiday"].to_numpy(bool),
        },
        index=pd.DatetimeIndex(utc).tz_convert("Australia/Melbourne"),
    )


def parts() -> Array:
    """One row per part, one column per month; missing months are NaN."""
    return read_r("carparts.rda")["carparts"].T.astype(float)


def tourism() -> tuple[pd.DataFrame, Array]:
    """State, region and purpose of 304 series, and their 80 quarters in thousands."""
    table = read_r("tourism.rda")["tourism"]
    wide = table.pivot_table(
        index=["State", "Region", "Purpose"], columns="Quarter", values="Trips"
    )
    return wide.index.to_frame(index=False), wide.to_numpy(float)


if __name__ == "__main__":
    years, flow = nile()
    print(f"nile      {len(flow)} years, {years[0]:.0f} to {years[-1]:.0f}")
    print(f"air       {len(air())} months")
    print(f"seatbelts {len(seatbelts())} months")
    for kind in ("YEARLY", "QUARTERLY", "MONTHLY", "OTHER"):
        group = m3(kind)
        lengths = [len(s.past) for s in group]
        print(
            f"m3        {len(group):5,d} {kind.lower():9s} series, {min(lengths)} to "
            f"{max(lengths)} values, {len(group[0].future)} to forecast"
        )
    group = hourly()
    lengths = [len(s.past) for s in group]
    print(
        f"hourly    {len(group)} series, {min(lengths)} to {max(lengths)} values, "
        f"{len(group[0].future)} to forecast"
    )
    load = demand()
    print(
        f"demand    {len(load):,} half hours from {load.index[0]:%Y-%m-%d} to "
        f"{load.index[-1]:%Y-%m-%d}, {load['holiday'].sum() // 48} holidays"
    )
    use = parts()
    print(
        f"parts     {len(use):,} parts, {use.shape[1]} months, "
        f"{np.nanmean(use == 0):.0%} of the values are 0"
    )
    labels, trips = tourism()
    print(
        f"tourism   {len(labels)} series, {trips.shape[1]} quarters, "
        f"{labels['Region'].nunique()} regions, {labels['State'].nunique()} states"
    )
