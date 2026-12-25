"""Marta's books. The table `bills` belongs to billing, and to nobody else."""

import sqlite3
from pathlib import Path


class Books:
    def __init__(self, path: Path) -> None:
        self.db = sqlite3.connect(path, autocommit=True)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS bills"
            " (ride INTEGER PRIMARY KEY, guest TEXT, cents INTEGER) STRICT"
        )

    def add(self, ride: int, guest: str, cents: int) -> None:
        entry = "INSERT INTO bills VALUES (?, ?, ?) ON CONFLICT DO NOTHING"
        self.db.execute(entry, (ride, guest, cents))
