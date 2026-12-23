"""The command line, called as a function: what users type, end to end."""

from pathlib import Path

import pytest

from ridefare.cli import main


def write_config(tmp_path: Path, data: Path, max_test_rmse: float = 0.6) -> Path:
    path = tmp_path / "configs" / "run.toml"
    path.parent.mkdir()
    path.write_text(
        f'data = "{data}"\nseed = 0\ntest_fraction = 0.2\n'
        f'max_test_rmse = {max_test_rmse}\nout_dir = "runs"\n'
    )
    return path


def test_validate_train_predict(
    tmp_path: Path, rides_csv: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["validate", str(rides_csv)]) == 0
    assert capsys.readouterr().out == "ok\n"
    assert main(["train", "--config", str(write_config(tmp_path, rides_csv))]) == 0
    run_id = capsys.readouterr().out.split('"run_id": "')[1][:12]
    model = tmp_path / "runs" / run_id / "model.json"
    assert main(["predict", "--model", str(model), "--city", "Madrid", "--km", "10"]) == 0
    assert float(capsys.readouterr().out) == pytest.approx(14.5, abs=0.2)


def test_failures_give_exit_code_1(
    tmp_path: Path, rides_csv: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["train", "--config", str(write_config(tmp_path, rides_csv, 0.1))]) == 1
    assert "QualityError" in capsys.readouterr().err
    bad = tmp_path / "bad.csv"
    bad.write_text(rides_csv.read_text().replace(",Porto,", ",Oporto,"))
    assert main(["validate", str(bad)]) == 1
    assert "FAIL city is one of the five" in capsys.readouterr().out
