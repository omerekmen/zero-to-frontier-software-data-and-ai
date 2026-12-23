"""Chapter 2.5: what a figure is made of, and the coordinate systems it uses."""

from collections import Counter
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

x = np.linspace(0, 10, 50)
fig, ax = plt.subplots(figsize=(6, 4), dpi=100, layout="constrained")
ax.plot(x, np.sqrt(x), label="sqrt(x)")
ax.scatter(x[::5], np.sqrt(x[::5]) + 0.3, color="C1", label="samples")
ax.set(title="A small figure", xlabel="x", ylabel="y")
ax.legend(loc="lower right")
fig.canvas.draw()  # lay everything out, as saving would

# 1. Everything on the page is an Artist, in a tree rooted at the Figure
print("1. figure children:", [type(c).__name__ for c in fig.get_children()])
kinds = Counter(type(c).__name__ for c in ax.get_children())
print("   axes children:", dict(sorted(kinds.items())))
labels = [t.get_text() for t in ax.get_xticklabels()]
print("   x tick labels:", labels)

# 2. Four coordinate systems, all mapped to display pixels by transforms
point = ax.transData.transform((5, np.sqrt(5)))
corner = ax.transAxes.transform((1, 1))
middle = fig.transFigure.transform((0.5, 0.5))
print(f"2. data (5, 2.24) -> pixel {point.round(1)}")
print(f"   axes (1, 1), the top-right of the plot area -> pixel {corner.round(1)}")
print(f"   figure (0.5, 0.5), the page centre -> pixel {middle.round(1)}")
back = ax.transData.inverted().transform(point)
print(f"   and back to data: {back.round(3)}")

# 3. Size is set in inches; dpi turns inches into pixels, and fonts are in points
for dpi in (72, 150, 300):
    w, h = fig.get_size_inches() * dpi
    print(
        f"3. dpi {dpi:>3}: {w:.0f} x {h:.0f} pixels; 10-point text is {10 * dpi / 72:.1f} px tall"
    )

# 4. Label the parts on the figure itself and save it
note: dict[str, Any] = {
    "fontsize": 9,
    "color": "0.3",
    "arrowprops": {"arrowstyle": "->", "color": "0.5"},
}
fig.text(0.01, 0.96, "Figure: the whole page", fontsize=9, color="0.3")
ax.text(
    0.3, 0.12, "Axes: one plot area", transform=ax.transAxes, fontsize=9, color="0.3"
)
ax.annotate("Line2D", (7, np.sqrt(7)), xytext=(7.4, 1.7), **note)
ax.annotate("PathCollection", (2.04, 1.73), xytext=(0.1, 2.75), **note)
ticks = ax.get_xaxis_transform()  # x in data units, y in axes units
ax.annotate(
    "tick label", (4.12, -0.015), (5.2, 0.06), xycoords=ticks, textcoords=ticks, **note
)
fig.savefig("figures/ch2_5_anatomy.png", dpi=150)
plt.close(fig)
print("4. saved figures/ch2_5_anatomy.png")
