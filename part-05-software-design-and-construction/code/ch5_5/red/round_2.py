"""The third example against the program of the second round. One test is red on purpose."""

from split.round_2 import split


def test_two_people() -> None:
    assert split(10, 2) == [5, 5]


def test_three_people() -> None:
    assert split(9, 3) == [3, 3, 3]


def test_one_cent_is_left() -> None:
    assert split(10, 3) == [4, 3, 3]
