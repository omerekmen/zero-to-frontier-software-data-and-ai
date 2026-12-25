"""The rule against the program of the third round. It is red on purpose."""

from hypothesis import given, settings
from hypothesis import strategies as st

from split.round_3 import split


@settings(derandomize=True, database=None)
@given(cents=st.integers(0, 20_000), people=st.integers(1, 50))
def test_a_bill_is_split_fairly(cents: int, people: int) -> None:
    parts = split(cents, people)
    assert sum(parts) == cents
    assert max(parts) - min(parts) <= 1
