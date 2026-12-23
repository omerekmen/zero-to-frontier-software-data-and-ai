"""The data rules catch each kind of bad row, and pass good data."""

import polars as pl
import pytest

from ridefare.data import validate


def test_good_data_breaks_no_rule(rides: pl.DataFrame) -> None:
    assert validate(rides) == []


@pytest.mark.parametrize(
    ("column", "bad_value", "rule"),
    [
        ("city", "Lisbn", "city is one of the five"),
        ("distance_km", -1.0, "distance_km is between 0 and 200"),
        ("distance_km", None, "distance_km is between 0 and 200"),
        ("fare_eur", 1.0, "fare_eur is at least the minimum of 2.50"),
        ("payment", "crypto", "payment is card or cash"),
        ("rating", 7, "rating is empty or 1 to 5"),
    ],
)
def test_each_rule_catches_its_rows(
    rides: pl.DataFrame, column: str, bad_value: object, rule: str
) -> None:
    bad = rides.with_columns(
        pl.when(pl.int_range(pl.len()) < 3)
        .then(pl.lit(bad_value, dtype=rides.schema[column]))
        .otherwise(pl.col(column))
        .alias(column)
    )
    assert [(p.rule, p.rows) for p in validate(bad)] == [(rule, 3)]


def test_duplicate_ids_are_counted_on_every_copy(rides: pl.DataFrame) -> None:
    bad = rides.with_columns(
        pl.when(pl.col("ride_id") == 1).then(0).otherwise("ride_id").alias("ride_id")
    )
    assert [(p.rule, p.rows) for p in validate(bad)] == [("ride_id is unique", 2)]
