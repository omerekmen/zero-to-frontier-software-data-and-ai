"""The first weekend. Everything that happens when a guest changes her mind stands here."""

import sqlite3
from datetime import datetime, timedelta
from urllib.parse import parse_qsl
from urllib.request import urlopen


def cancel(body: str) -> str:
    number = dict(parse_qsl(body))["number"]
    db = sqlite3.connect("rides.db")
    question = "SELECT guest, asked, promised FROM requests WHERE number = ?"
    guest, asked, promised = db.execute(question, (number,)).fetchone()
    now, cents = datetime.now(), 0
    free = datetime.fromisoformat(asked) + timedelta(minutes=5)
    too_late = datetime.fromisoformat(promised or asked) + timedelta(minutes=10)
    if promised and free < now <= too_late:
        cents = 400
        urlopen("http://bank.example/pay", f"{guest}: 4.00 EUR".encode())
    db.execute("UPDATE requests SET cancelled = 1 WHERE number = ?", (number,))
    db.commit()
    db.close()
    return f"<h1>Next time, perhaps</h1><p>It costs {cents / 100:.2f} €.</p>"
