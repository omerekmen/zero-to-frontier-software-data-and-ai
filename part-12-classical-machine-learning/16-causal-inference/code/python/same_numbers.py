"""Three worlds with exactly the same data. A pill does nothing in the first, helps in the
second and harms in the third. No analysis of the data can tell which world is ours."""

from dataclasses import dataclass


@dataclass(frozen=True)
class World:
    """Half of the people are careful. How often do the two kinds take the pill, and how often
    are they well with it and without it? First the careful, then the others."""

    takes: tuple[float, float]
    well_with: tuple[float, float]
    well_without: tuple[float, float]

    def table(self) -> dict[str, float]:
        """What one sees: the shares of the four kinds of people."""
        rows = list(zip(self.takes, self.well_with, self.well_without, strict=True))
        return {
            "pill, well": sum(t * a for t, a, _ in rows) / 2,
            "pill, ill": sum(t * (1 - a) for t, a, _ in rows) / 2,
            "no pill, well": sum((1 - t) * b for t, _, b in rows) / 2,
            "no pill, ill": sum((1 - t) * (1 - b) for t, _, b in rows) / 2,
        }

    def effect(self) -> float:
        """What one wants to know: everybody takes the pill, compared with nobody."""
        return (sum(self.well_with) - sum(self.well_without)) / 2


worlds = {
    "nothing": World((0.8, 0.2), (0.9, 0.4), (0.9, 0.4)),
    "helps": World((0.5, 0.5), (0.8, 0.8), (0.5, 0.5)),
    "harms": World((0.9, 0.1), (0.85, 0.35), (0.95, 0.45)),
}
print(f"{'':16}" + "".join(f"{name:>10}" for name in worlds))
for key in worlds["nothing"].table():
    print(f"{key:16}" + "".join(f"{w.table()[key]:10.3f}" for w in worlds.values()))
print(f"{'effect':16}" + "".join(f"{w.effect():+10.0%}" for w in worlds.values()))

seen = worlds["nothing"].table()
took = seen["pill, well"] + seen["pill, ill"]
low = seen["pill, well"] - (seen["no pill, well"] + took)
high = seen["pill, well"] + (1 - took) - seen["no pill, well"]
print(f"without any assumption the effect lies between {low:+.0%} and {high:+.0%}")
