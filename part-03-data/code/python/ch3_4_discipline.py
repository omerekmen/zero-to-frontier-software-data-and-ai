"""Chapter 3.4, layer 3: exploring many slices finds patterns that are not there, unless you hold data back."""

import numpy as np
import polars as pl
from scipy import stats

rides = pl.read_parquet(
    "data/rides.parquet", columns=["ride_id", "city", "start", "rating"]
).drop_nulls("rating")
rng = np.random.default_rng(3)
rides = rides.with_columns(
    half=pl.Series(np.where(rng.random(rides.height) < 0.5, "explore", "confirm")),
    weekday=pl.col("start").dt.strftime("%a"),
    part_of_day=pl.when(pl.col("start").dt.hour() < 6)
    .then(pl.lit("night"))
    .when(pl.col("start").dt.hour() < 12)
    .then(pl.lit("morning"))
    .when(pl.col("start").dt.hour() < 18)
    .then(pl.lit("afternoon"))
    .otherwise(pl.lit("evening")),
)
SEGMENT = ["city", "weekday", "part_of_day"]


def segment_tests(df: pl.DataFrame) -> pl.DataFrame:
    """Mean rating of every segment, and a z-test of the difference from the overall mean."""
    overall, sd = df["rating"].mean(), df["rating"].std()
    return (
        df.group_by(SEGMENT)
        .agg(n=pl.len(), mean=pl.col("rating").mean())
        .with_columns(z=(pl.col("mean") - overall) / (sd / pl.col("n").sqrt()))  # type: ignore[operator]
        .with_columns(
            p=pl.col("z").map_batches(
                lambda z: pl.Series(2 * stats.norm.sf(np.abs(z.to_numpy())))
            )
        )
    )


explore = segment_tests(rides.filter(pl.col("half") == "explore"))
confirm = segment_tests(rides.filter(pl.col("half") == "confirm"))
k = explore.height
print(
    f"1. {rides.height:,} rated rides; the generator gave every segment the same rating distribution"
)
print(
    f"   segments (city x weekday x part of day): {k}, about {np.mean(explore['n'].to_numpy()):,.0f} explore rides each"
)
print(
    f"   'significant' at p < 0.05: {(explore['p'] < 0.05).sum()}; expected by chance alone: {0.05 * k:.1f}"
)
print(
    f"   significant after Bonferroni (p < 0.05 / {k} = {0.05 / k:.5f}): {(explore['p'] < 0.05 / k).sum()}"
)

top = (
    explore.sort("z", descending=True)
    .head(5)
    .join(confirm, on=SEGMENT, suffix="_confirm", maintain_order="left")
)
print(
    "2. the five best-rated segments in the explore half, and the same segments in the confirm half:"
)
for row in top.iter_rows(named=True):
    seg = f"{row['city']} {row['weekday']} {row['part_of_day']}"
    print(
        f"   {seg:<26} explore mean {row['mean']:.3f} (z {row['z']:+.2f}, p {row['p']:.4f})"
        f"   confirm mean {row['mean_confirm']:.3f} (z {row['z_confirm']:+.2f})"
    )
both = explore.join(confirm, on=SEGMENT, suffix="_c")
print(
    f"3. correlation of segment z-scores between the two halves: {np.corrcoef(both['z'], both['z_c'])[0, 1]:+.3f}"
)
