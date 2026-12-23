"""Chapter 2.5: a first chart, made with the object-oriented API and saved to a file."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw into files, never open a window
import matplotlib.pyplot as plt
from PIL import Image

# 1. Read the loss curves saved by chapter 2.1: one list of steps and losses per rate
curves: dict[str, tuple[list[int], list[float]]] = {}
with open("ch2_1_loss.csv") as f:
    for row in csv.DictReader(f):
        steps, losses = curves.setdefault(row["learning_rate"], ([], []))
        steps.append(int(row["step"]))
        losses.append(float(row["loss"]))
for rate, (steps, losses) in curves.items():
    print(
        f"1. rate {rate}: {len(steps)} logged points, last step {steps[-1]}, loss {losses[0]:g} -> {losses[-1]:.3g}"
    )

# 2. One figure, two axes side by side: the same data on a linear and a log scale
fig, (lin, log) = plt.subplots(1, 2, figsize=(9, 3.6), layout="constrained")
for rate, (steps, losses) in curves.items():
    lin.plot(steps, losses, label=f"learning rate {rate}")
    log.plot(steps, losses, label=f"learning rate {rate}")
lin.set_title("Linear scale: one curve hides the other")
log.set_title("Log scale: both curves readable")
log.set_yscale("log")
for ax in (lin, log):
    ax.set_xlabel("Gradient descent step")
    ax.set_ylabel("Mean squared error")
log.legend()
fig.suptitle("Too large a learning rate makes the loss explode")

# 3. Save, close, and check what was written
out = Path("figures/ch2_5_first.png")
fig.savefig(out, dpi=150)
plt.close(fig)
width, height = Image.open(out).size
bottom, top = log.get_ylim()
print(f"2. linear axis top {lin.get_ylim()[1]:.3g}; log axis {bottom:.0e} to {top:.0e}")
print(f"3. {out}: {width} x {height} pixels ({9 * 150} x {3.6 * 150:.0f} expected)")
