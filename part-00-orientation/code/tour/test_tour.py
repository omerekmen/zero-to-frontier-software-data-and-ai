"""Promises that the stack keeps. Run them with: uv run pytest"""

from pathlib import Path

import duckdb
import pytest

import pipeline
from service import Service
from tour import ORDER


def count(service: Service, table: str) -> int:
    return service.db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def test_a_double_tap_makes_one_ride(tmp_path: Path) -> None:
    service = Service(tmp_path)
    first, second = service.request("ana-1", ORDER), service.request("ana-1", ORDER)
    assert (first[0], second[0]) == (201, 200)
    assert first[1] == second[1]
    assert count(service, "rides") == count(service, "outbox") == 1


def test_a_ride_is_never_stored_without_its_event(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_: object) -> None:
        raise OSError("the disk is full")

    service = Service(tmp_path)
    monkeypatch.setattr(service, "publish", broken)
    with pytest.raises(OSError, match="full"):
        service.request("ana-1", ORDER)
    assert count(service, "rides") == 0


def test_events_that_come_twice_count_once(tmp_path: Path) -> None:
    service = Service(tmp_path)
    log = tmp_path / "events.jsonl"
    _, ride = service.request("ana-1", ORDER)
    service.finish(ride["ride"], 15.7)
    assert pipeline.relay(service.db, log, crash=True) == 2
    assert pipeline.relay(service.db, log) == 2
    assert pipeline.relay(service.db, log) == 0
    assert len(log.read_text().splitlines()) == 4
    assert len(pipeline.receipts(log)) == 1
    warehouse = duckdb.connect()
    for _ in range(2):  # the job of the night may run twice as well
        assert pipeline.load(log, tmp_path / "lake", warehouse) == []
        assert warehouse.execute("SELECT count(*) FROM fact_ride").fetchall() == [(1,)]
