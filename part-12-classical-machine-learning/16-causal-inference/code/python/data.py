"""The data of this chapter. Every file is downloaded once from GitHub and checked by its
SHA-256: a job programme with a lottery and a survey, smokers, elections and cholera
(Rdatasets), an e-mail experiment (Hillstrom), and the orders of a record shop (CDNOW)."""

import hashlib
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

type Array = np.ndarray

FOLDER = Path(__file__).parent / "data"
GITHUB = "https://raw.githubusercontent.com/"
RDATASETS = "vincentarelbundock/Rdatasets/master/csv/causaldata/"
SOURCES = {
    "hillstrom.csv": "nharrison917/Hillstrom_analysis/master/Kevin_Hillstrom_MineThatData"
    "_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv",
    "CDNOW_master.txt": "CamDavidsonPilon/lifetimes/master/lifetimes/datasets/CDNOW_master.txt",
}


def digests() -> dict[str, str]:
    """The first 16 digits of the SHA-256 of every file."""
    lines = Path(__file__).with_name("digests.txt").read_text().splitlines()
    return {name: digest for digest, name in (line.split() for line in lines)}


def fetch(name: str) -> Path:
    """The path of a data file; downloads it into data/ on first use."""
    path = FOLDER / name
    if not path.exists():
        FOLDER.mkdir(exist_ok=True)
        address = GITHUB + SOURCES.get(name, RDATASETS + name)
        with urllib.request.urlopen(address) as answer:
            path.write_bytes(answer.read())
    if hashlib.sha256(path.read_bytes()).hexdigest()[:16] != digests()[name]:
        raise ValueError(f"{path} is not the file that this chapter used")
    return path


PEOPLE = ["age", "educ", "black", "hisp", "marr", "nodegree", "re74", "re75"]


def programme() -> pd.DataFrame:
    """Men who took part in a job programme, men who drew the losing lot, and men from a
    survey of the whole population. re74, re75 and re78 are their earnings in dollars."""
    lottery = pd.read_csv(fetch("nsw_mixtape.csv"))
    survey = pd.read_csv(fetch("cps_mixtape.csv"))
    lottery["group"] = np.where(lottery["treat"] == 1, "programme", "losing lot")
    survey["group"] = "survey"
    both = pd.concat([lottery, survey], ignore_index=True)
    return both[["group", *PEOPLE, "re78"]].astype({"re74": float, "re75": float})


def smokers() -> tuple[pd.DataFrame, Array, Array]:
    """1,566 smokers of 1971: what was known about them then, whether they had stopped by
    1982, and the weight they had gained in kilograms."""
    rows = pd.read_csv(fetch("nhefs_complete.csv"))
    names = {
        "sex": "woman",
        "race": "black",
        "age": "age",
        "wt71": "weight",
        "smokeintensity": "cigarettes",
        "smokeyrs": "years smoked",
        "education": "education",
        "exercise": "little exercise",
        "active": "inactive",
    }
    x = rows[list(names)].rename(columns=names).astype(float)
    return x, rows["qsmk"].to_numpy(bool), rows["wt82_71"].to_numpy(float)


def emails() -> pd.DataFrame:
    """64,000 customers of a shop. A lottery gave them an e-mail about men's clothes, one
    about women's clothes, or none. Two weeks later: visit, conversion, spend."""
    rows = pd.read_csv(fetch("hillstrom.csv"))
    mails = {"Mens E-Mail": "men", "Womens E-Mail": "women", "No E-Mail": "none"}
    rows["mail"] = rows["segment"].map(mails)
    rows["bought"] = np.select(
        [(rows["mens"] == 1) & (rows["womens"] == 1), rows["mens"] == 1],
        ["both", "men's"],
        "women's",
    )
    return rows


def email_columns(rows: pd.DataFrame) -> pd.DataFrame:
    """What the shop knew about its customers before the e-mail, as numbers."""
    x = rows[["recency", "mens", "womens", "newbie"]].astype(float)
    x["log_history"] = np.log(rows["history"])
    x["both"] = x["mens"] * x["womens"]
    for column in ("channel", "zip_code"):
        for value in sorted(rows[column].unique())[1:]:
            x[value.lower()] = (rows[column] == value).astype(float)
    return x


def orders() -> pd.DataFrame:
    """69,659 orders of 23,570 customers of an online record shop, all new in early 1997."""
    names = ["customer", "date", "cds", "dollars"]
    rows = pd.read_csv(
        fetch("CDNOW_master.txt"),
        sep=r"\s+",
        header=0,
        names=names,
        dtype={"date": str},
    )
    rows["date"] = pd.to_datetime(rows["date"], format="%Y%m%d")
    return rows


def per_customer(start: str, end: str, column: str | None = "dollars") -> Array:
    """The sum of a column for every customer from one day until before another, 0 without an
    order. Without a column, the number of orders."""
    rows = orders()
    customers = np.arange(1, rows["customer"].max() + 1)
    chosen = rows[(rows["date"] >= start) & (rows["date"] < end)].groupby("customer")
    found = chosen.size() if column is None else chosen[column].sum()
    return found.reindex(customers, fill_value=0).to_numpy(float)


def elections() -> pd.DataFrame:
    """Elections to the US House of Representatives, 1948 to 1990: the share of the
    Democrats in a district now, and in the election before."""
    rows = pd.read_csv(fetch("close_elections_lmb.csv"))
    rows = rows[["lagdemvoteshare", "demvoteshare"]].dropna()
    rows.columns = ["before", "now"]
    return rows[rows["before"].between(0.05, 0.95)].reset_index(drop=True)


def cholera() -> pd.DataFrame:
    """Deaths from cholera per 10,000 people in London (John Snow, 1855)."""
    return pd.read_csv(fetch("snow.csv"))
