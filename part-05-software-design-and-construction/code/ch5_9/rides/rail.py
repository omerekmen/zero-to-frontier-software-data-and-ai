"""A rail with order slips, as in a kitchen. Whoever has news hangs up a slip, and goes on.

Nobody takes a slip away. Everybody remembers the last one that he has read."""

import json
import sqlite3
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any


class Rail:
    def __init__(self, path: Path) -> None:
        self.db = sqlite3.connect(path, autocommit=True)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS slips
                (number INTEGER PRIMARY KEY, news TEXT, words TEXT) STRICT;
            CREATE TABLE IF NOT EXISTS readers
                (name TEXT PRIMARY KEY, last INTEGER) STRICT;
        """)

    def hang(self, news: str, *words: object) -> None:
        entry = "INSERT INTO slips (news, words) VALUES (?, ?)"
        self.db.execute(entry, (news, json.dumps(words)))

    def last(self, news: str) -> Any:
        question = "SELECT words FROM slips WHERE news = ? ORDER BY number DESC LIMIT 1"
        return json.loads(self.db.execute(question, (news,)).fetchone()[0])

    def unread(self, name: str) -> Iterator[tuple[int, str, Any]]:
        question = """
            SELECT number, news, words FROM slips
            WHERE number > coalesce((SELECT last FROM readers WHERE name = ?), 0)
            ORDER BY number"""
        for number, news, words in self.db.execute(question, (name,)).fetchall():
            yield number, news, json.loads(words)

    def read(self, name: str, listeners: dict[str, Callable[..., None]]) -> None:
        """First do it, and then remember that it is done. So a slip may come twice."""
        for number, news, words in self.unread(name):
            if news in listeners:
                listeners[news](*words)
            entry = "INSERT OR REPLACE INTO readers VALUES (?, ?)"
            self.db.execute(entry, (name, number))
