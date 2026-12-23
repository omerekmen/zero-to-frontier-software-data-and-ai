import pytest

from tinyfit import fit_line


def test_recovers_an_exact_line() -> None:
    w, b = fit_line([-10.0, 0.0, 40.0], [14.0, 32.0, 104.0])
    assert w == pytest.approx(1.8)
    assert b == pytest.approx(32.0)


def test_rejects_too_few_points() -> None:
    with pytest.raises(ValueError, match="at least two"):
        fit_line([1.0], [2.0])


def test_rejects_vertical_data() -> None:
    with pytest.raises(ValueError, match="all x values are equal"):
        fit_line([3.0, 3.0], [1.0, 2.0])
