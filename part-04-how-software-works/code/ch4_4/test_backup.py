"""Tests for backup.sh: what it must do, and above all what it must never do."""

import fcntl
import os
import subprocess
import tarfile
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("backup.sh")


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    folder = tmp_path / "all rides"  # a name with a space
    folder.mkdir()
    for name in ("one.csv", "two words.csv", "-rf"):
        (folder / name).write_text("Lisbon,610\n")
    return folder


@pytest.fixture
def target(tmp_path: Path) -> Path:
    target = tmp_path / "the archives"
    target.mkdir()
    return target


def backup(*words: Path | str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([SCRIPT, *words], capture_output=True, text=True, check=False)


def archives(target: Path) -> list[Path]:
    return sorted(target.glob("rides-*.tar.gz"))


def test_everything_is_in_the_archive(folder: Path, target: Path) -> None:
    done = backup(folder, target)
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    with tarfile.open(archives(target)[0]) as archive:
        names = set(archive.getnames())
    assert names == {".", "./one.csv", "./two words.csv", "./-rf"}


def test_the_newest_seven_stay(folder: Path, target: Path) -> None:
    (target / "somebody else.txt").write_text("not ours")
    for _ in range(9):
        assert backup(folder, target).returncode == 0
    newest = archives(target)
    assert len(newest) == 7
    assert (target / "somebody else.txt").exists()


def test_without_a_target_nothing_is_touched(folder: Path, tmp_path: Path) -> None:
    done = backup(folder, tmp_path / "not there")
    assert done.returncode == 1
    assert "No such file or directory" in done.stderr
    assert len(list(folder.iterdir())) == 3


def test_a_failure_leaves_no_archive(tmp_path: Path, target: Path) -> None:
    done = backup(tmp_path / "not there", target)
    assert done.returncode != 0
    assert os.listdir(target) == [".lock"]


def test_a_second_backup_does_not_start(folder: Path, target: Path) -> None:
    with (target / ".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        done = backup(folder, target)
    assert done.returncode == 1
    assert "another backup is running" in done.stderr
    assert not archives(target)


def test_the_words_must_be_right(folder: Path) -> None:
    done = backup(folder)
    assert (done.returncode, done.stderr) == (2, "usage: backup.sh FOLDER TARGET\n")
