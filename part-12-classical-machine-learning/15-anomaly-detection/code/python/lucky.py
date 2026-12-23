"""How to look good with random numbers. In a common way to count, one hit inside a window of
strange values makes the whole window count as found."""

import json

import numpy as np

import data

type Array = np.ndarray


def f1(alarm: Array, strange: Array) -> float:
    """The harmonic mean of the share of right alarms and the share of found values."""
    return float(2 * (alarm & strange).sum() / (alarm.sum() + strange.sum()))


def adjusted(alarm: Array, windows: list[tuple[int, int]]) -> Array:
    """After "point adjustment": a window with one alarm is alarmed from start to end."""
    alarm = alarm.copy()
    for start, end in windows:
        alarm[start : end + 1] |= alarm[start : end + 1].any()
    return alarm


time = data.taxis()["timestamp"]
listed = json.loads(data.fetch("combined_windows.json").read_text())
windows = [
    (int(time.searchsorted(a)), int(time.searchsorted(b)))
    for a, b in np.array(listed["realKnownCause/nyc_taxi.csv"], "datetime64[ns]")
]
strange = np.zeros(len(time), bool)
for start, end in windows:
    strange[start : end + 1] = True
print(
    f"{len(windows)} windows, {strange.sum():,} of {len(time):,} values ({strange.mean():.1%})"
)
rng = np.random.default_rng(0)
plain, lucky = [], []
for _ in range(200):
    score = rng.random(len(time))
    alarms = [score > 1 - share for share in (0.003, 0.01, 0.03, 0.1, 0.3, 1)]
    plain.append([f1(alarm, strange) for alarm in alarms])
    lucky.append([f1(adjusted(alarm, windows), strange) for alarm in alarms])
print("mean F1 of random numbers over 200 runs")
print("share of alarms     0.3%     1%     3%    10%    30%   100%")
for name, values in (("value by value", plain), ("point adjustment", lucky)):
    print(f"{name:16}" + "".join(f"{value:7.2f}" for value in np.mean(values, axis=0)))
