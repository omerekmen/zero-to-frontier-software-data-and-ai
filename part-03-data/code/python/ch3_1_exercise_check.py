"""Chapter 3.1: computes the answers that the exercise sketches quote."""

import unicodedata
from datetime import datetime

import numpy as np
import polars as pl
from sklearn.datasets import load_digits  # type: ignore[import-untyped]

flights = pl.read_csv("data/flights.csv")
penguins = pl.read_csv("data/penguins.csv")

# L1.1 Kinds of the flights columns
print(
    "L1.1", {c: (str(flights[c].dtype), flights[c].n_unique()) for c in flights.columns}
)
print(
    "     months in file order:",
    flights["month"].unique(maintain_order=True).to_list()[:3],
    "...",
)
print(
    "     months sorted as text:",
    sorted(flights["month"].unique().to_list())[:3],
    "...",
)

# L1.2 Two calculations from the list that do make sense
mass = {
    k: round(v)
    for k, v in penguins.group_by("species")
    .agg(pl.col("body_mass_g").mean())
    .iter_rows()
}
print(
    "L1.2 mean body mass (g):",
    dict(sorted(mass.items())),
    f"Gentoo / Adelie = {mass['Gentoo'] / mass['Adelie']:.2f}",
)
starts = pl.read_parquet("data/rides.parquet", columns=["start"])["start"]
print(f"     mean start time: {starts.mean()!s}")

# L1.3 Missing values in penguins
print("L1.3", dict(zip(penguins.columns, penguins.null_count().row(0), strict=True)))
print(f"     complete rows: {penguins.drop_nulls().height} of {penguins.height}")

# L2.4 Closest pair of mean digit images
digits = load_digits()
means = np.array([digits.images[digits.target == k].mean(axis=0) for k in range(10)])
dist = np.linalg.norm(means[:, None] - means[None, :], axis=(2, 3))
np.fill_diagonal(dist, np.inf)
i, j = np.unravel_index(dist.argmin(), dist.shape)
far_i, far_j = np.unravel_index(np.where(np.isinf(dist), -1, dist).argmax(), dist.shape)
print(
    f"L2.4 closest mean images: {i} and {j} (distance {dist[i, j]:.1f}); farthest: {far_i} and {far_j} ({dist[far_i, far_j]:.1f})"
)

# L2.5 Two tones in half a second
rate = 8000
t = np.arange(rate // 2) / rate
mix = 0.4 * np.sin(2 * np.pi * 440 * t) + 0.2 * np.sin(2 * np.pi * 660 * t)
samples = (mix * 32767).astype(np.int16)
spec = np.abs(np.fft.rfft(samples))
freqs = np.fft.rfftfreq(samples.size, d=1 / rate)
top = np.sort(freqs[np.argsort(spec)[-2:]])
print(
    f"L2.5 {samples.size} samples, bin width {freqs[1]:.0f} Hz, two largest peaks at {top.tolist()} Hz"
)
print(
    f"     peak heights 440 : 660 = {spec[freqs == 440][0] / spec[freqs == 660][0]:.2f}"
)

# L2.6 Start times as seconds after the first day, in a 4-byte integer
ORIGIN = datetime(2026, 1, 1)  # the start column has no time zone either
rides = pl.read_parquet("data/rides.parquet", columns=["start"]).with_columns(
    packed=(pl.col("start") - ORIGIN).dt.total_seconds().cast(pl.UInt32),
    whole=pl.col("start").dt.truncate("1s"),
)
rides = rides.with_columns(back=pl.lit(ORIGIN) + pl.duration(seconds=pl.col("packed")))
packed = rides["packed"]
largest = int(packed.to_numpy().max())
back, whole = rides["back"], rides["whole"]
print(f"L2.6 largest offset {largest:,} s; UInt32 limit {2**32 - 1:,}")
print(
    f"     {rides['start'].estimated_size() / 1e6:.1f} MB as Datetime, {packed.estimated_size() / 1e6:.1f} MB as UInt32"
)
print(
    f"     all restored to the second: {(back == whole).all()}; starts with fractions of a second: {(rides['start'] != whole).sum()}"
)


# L2.7 Comparing text the way a reader would
def same_text(a: str, b: str) -> bool:
    """Equal after composing accents (NFC) and removing case differences (casefold)."""
    return (
        unicodedata.normalize("NFC", a).casefold()
        == unicodedata.normalize("NFC", b).casefold()
    )


cases = [
    ("Café", unicodedata.normalize("NFD", "café"), True),
    ("CAFÉ", "café", True),
    ("Straße", "STRASSE", True),
    ("cafe", "café", False),
]
print("L2.7", [(a, b, same_text(a, b) == want) for a, b, want in cases])
