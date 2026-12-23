"""Chapter 3.1, layer 2: images, sound, text, time series and graphs, each turned into an array of numbers."""

import wave
from collections import Counter
from pathlib import Path

import networkx as nx
import numpy as np
import polars as pl
from sklearn.datasets import load_digits  # type: ignore[import-untyped]

# 1. An image is a grid of numbers: one per pixel, here 8 by 8 grey levels from 0 to 16
digits = load_digits()
images, labels = digits.images, digits.target
print(
    f"1. digits: array {images.shape}, {images.dtype}, values {images.min():.0f} to {images.max():.0f}"
)
print(
    f"   the first image is labelled {labels[0]}; its pixels (. is 0, + is 1 to 8, # is 9 or more):"
)
for row in images[0]:
    print("      " + "".join("#" if v >= 9 else "+" if v >= 1 else "." for v in row))
print(
    f"   as one row of features for a model: {images[0].reshape(-1).shape[0]} numbers"
)

# 2. Sound is a sequence of pressure samples; here one second of a 440 Hz tone at 8000 samples a second
RATE, FREQ, SECONDS = 8000, 440.0, 1.0
t = np.arange(int(RATE * SECONDS)) / RATE
samples = (0.5 * np.sin(2 * np.pi * FREQ * t) * 32767).astype(np.int16)
path = Path("data/tone.wav")
with wave.open(str(path), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)  # bytes per sample: 16-bit
    w.setframerate(RATE)
    w.writeframes(samples.tobytes())
with wave.open(str(path), "rb") as r:
    back = np.frombuffer(r.readframes(r.getnframes()), dtype=np.int16)
    rate = r.getframerate()
spectrum = np.abs(np.fft.rfft(back))
freqs = np.fft.rfftfreq(back.size, d=1 / rate)
print(
    f"2. tone.wav: {path.stat().st_size:,} bytes = 44-byte header + {back.size:,} samples x 2 bytes"
)
print(f"   array {back.shape}, {back.dtype}, first five samples {back[:5].tolist()}")
print(f"   strongest frequency in the spectrum: {freqs[spectrum.argmax()]:.0f} Hz")

# 3. Text becomes numbers only through a choice; the simplest is counting words (a bag of words)
docs = ["the dog bit the man", "the man bit the dog", "the man fed the dog twice"]
vocab = sorted({word for doc in docs for word in doc.split()})
counts = np.array([[Counter(doc.split())[word] for word in vocab] for doc in docs])
print(f"3. vocabulary {vocab}")
for doc, row in zip(docs, counts, strict=True):
    print(f"   {doc!r:<29} -> {row.tolist()}")
print(
    f"   first two sentences give the same vector: {bool((counts[0] == counts[1]).all())}"
)


# 4. A time series is a sequence where order is part of the data
def autocorr(x: np.ndarray, lag: int) -> float:
    """Correlation of a series with itself shifted by `lag` steps."""
    return float(np.corrcoef(x[:-lag], x[lag:])[0, 1])


flights = pl.read_csv("data/flights.csv")
passengers = flights["passengers"].to_numpy().astype(float)
# Month-to-month growth: the log makes it a percentage-like change and removes the upward trend
change = np.diff(np.log(passengers))
# Rows are the years 1949 to 1960, columns the months January to December
grid = passengers.reshape(12, 12)
busiest = Counter(flights["month"].to_numpy()[:12][grid.argmax(axis=1)])
print(
    f"4. flights: {passengers.size} months, {passengers[0]:.0f} to {passengers[-1]:.0f} thousand passengers"
)
print(f"   busiest month of each of the 12 years: {dict(busiest)}")
print(
    f"   autocorrelation of monthly growth: lag 1 {autocorr(change, 1):+.2f}, lag 6 {autocorr(change, 6):+.2f}, lag 12 {autocorr(change, 12):+.2f}"
)
rides = pl.read_parquet("data/rides.parquet", columns=["start"])
per_hour = (
    rides.group_by(pl.col("start").dt.truncate("1h"))
    .len()
    .sort("start")["len"]
    .to_numpy()
    .astype(float)
)
print(
    f"   rides per hour: {per_hour.size:,} hours, mean {per_hour.mean():.1f}, sd {per_hour.std():.1f}"
)
print(
    f"   autocorrelation of rides per hour: lag 1 {autocorr(per_hour, 1):+.2f}, lag 24 {autocorr(per_hour, 24):+.2f}, lag 168 {autocorr(per_hour, 168):+.2f}"
)

# 5. A graph is nodes and the edges between them; as numbers, an adjacency matrix or a list of edges
g = nx.karate_club_graph()
n = g.number_of_nodes()
adj = np.zeros((n, n), dtype=np.int8)
for u, v in g.edges:  # each friendship sets two cells, one for each direction
    adj[u, v] = adj[v, u] = 1
degree = adj.sum(axis=1)
print(
    f"5. karate club: {g.number_of_nodes()} members, {g.number_of_edges()} friendships"
)
print(
    f"   adjacency matrix {adj.shape}, symmetric: {bool((adj == adj.T).all())}, cells that are 1: {adj.mean():.1%}"
)
top = np.argsort(-degree)[:2]
print(
    f"   most connected members: {top.tolist()} with {degree[top].tolist()} friends; median {np.median(degree):.0f}"
)
print(
    f"   stored as a matrix: {adj.size:,} cells; as an edge list: {2 * g.number_of_edges()} numbers"
)
