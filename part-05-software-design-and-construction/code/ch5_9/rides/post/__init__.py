"""Letters to the guests. This is the front door."""

import sqlite3
from pathlib import Path


class Post:
    def __init__(self, path: Path) -> None:
        self.db = sqlite3.connect(path, autocommit=True)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS letters"
            " (ride INTEGER PRIMARY KEY, guest TEXT, text TEXT) STRICT"
        )

    def thank(self, ride: int, guest: str, cents: int) -> None:
        """One letter for each ride, even if somebody asks twice."""
        text = f"Thank you, {guest}! Your ride has cost {cents / 100:.2f} EUR."
        entry = "INSERT INTO letters VALUES (?, ?, ?) ON CONFLICT DO NOTHING"
        self.db.execute(entry, (ride, guest, text))
