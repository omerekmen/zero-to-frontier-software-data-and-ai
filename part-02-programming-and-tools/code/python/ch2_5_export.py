"""Chapter 2.5: a multi-panel layout, a pinned style, and files identical on every run."""

import hashlib
import io
import time
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import polars as pl
from matplotlib.figure import Figure

# 1. Defaults differ between machines: look at this one's, then pin what matters
rc = matplotlib.rcParams
print("1. this machine's defaults:", rc["font.family"], "| dpi", rc["figure.dpi"])
PINNED: dict[Any, Any] = {
    "font.family": "DejaVu Sans",  # ships with Matplotlib, so every machine has it
    "font.size": 10,
    "figure.dpi": 100,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "svg.hashsalt": "ch2-5",  # fixed ids inside SVG files
}


def text_width(text: str) -> float:
    fig = plt.figure()
    t = fig.text(0, 0, text, fontsize=12)
    fig.canvas.draw()
    width = t.get_window_extent().width / fig.dpi * 72  # in points, independent of dpi
    plt.close(fig)
    return width


label = "Daily revenue in Lisbon, Madrid and Porto"
print(f"   width of a 12-point label: {text_width(label):.1f} pt here", end="")
with plt.rc_context(PINNED):
    print(f", {text_width(label):.1f} pt in DejaVu Sans")

# 2. Data for a four-panel summary of the rides
rides = pl.read_parquet("data/rides.parquet")
daily = (
    rides.group_by(pl.col("start").dt.date().alias("day"))
    .agg(pl.col("fare_eur").sum() / 1000)
    .sort("day")
)
by_city = rides.group_by("city").len().sort("len")
fares = rides["fare_eur"].to_numpy()
pay = {
    p: rides.filter(pl.col("payment") == p)["fare_eur"].to_numpy()
    for p in ["card", "cash"]
}


def dashboard() -> Figure:
    fig, axd = plt.subplot_mosaic(
        [["trend", "trend", "city"], ["fare", "pay", "city"]],
        figsize=(10, 6),
        layout="constrained",
    )
    axd["trend"].plot(daily["day"], daily["fare_eur"])
    axd["trend"].set(title="Revenue per day", ylabel="Thousand euros", ylim=(0, None))
    locator = mdates.AutoDateLocator()
    axd["trend"].xaxis.set_major_locator(locator)
    axd["trend"].xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    axd["city"].barh(by_city["city"], by_city["len"] / 1000)
    axd["city"].set(title="Rides by city", xlabel="Thousand rides")
    axd["fare"].hist(fares, bins=[2 + 0.25 * i for i in range(73)])
    axd["fare"].set(title="Fares up to 20 euros", xlabel="Euros")
    axd["pay"].boxplot(list(pay.values()), tick_labels=list(pay), showfliers=False)
    axd["pay"].set(title="Fare by payment", ylabel="Euros")
    fig.suptitle("Rides, January to March 2026")
    return fig


def render(fmt: str, fixed: bool) -> bytes:
    """Draw the dashboard and return the file's bytes."""
    meta = {"png": None, "pdf": {"CreationDate": None}, "svg": {"Date": None}}[fmt]
    with plt.rc_context(PINNED if fixed else {}):
        fig = dashboard()
        buf = io.BytesIO()
        fig.savefig(buf, format=fmt, dpi=150, metadata=meta if fixed else None)
        plt.close(fig)
    return buf.getvalue()


# 3. Save twice, a second apart: are the two files identical?
for fmt in ["png", "pdf", "svg"]:
    for fixed in [False, True]:
        first = render(fmt, fixed)
        time.sleep(1.1)
        second = render(fmt, fixed)
        same = hashlib.sha256(first).digest() == hashlib.sha256(second).digest()
        how = "pinned" if fixed else "default"
        print(f"3. {fmt} {how:<7}: {len(first) / 1024:6.1f} KiB, identical: {same}")

# 4. A raster file stores pixels, so its size grows with dpi
with plt.rc_context(PINNED):
    fig = dashboard()
    for dpi in [100, 300]:
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=dpi)
        print(f"4. PNG at {dpi} dpi: {len(buf.getvalue()) / 1024:6.1f} KiB")
    fig.savefig("figures/ch2_5_dashboard.png", dpi=120)
    plt.close(fig)
print("   saved figures/ch2_5_dashboard.png")
