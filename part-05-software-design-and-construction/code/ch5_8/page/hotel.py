"""A month later. The hotels want the same, but as JSON, and Oscar has copied the page."""

import json
import sqlite3
from datetime import datetime, timedelta
from urllib.request import urlopen


def cancel(body: str) -> str:
    number = json.loads(body)["number"]
    db = sqlite3.connect("rides.db")
    question = "SELECT guest, asked, driver FROM requests WHERE number = ?"
    guest, asked, driver = db.execute(question, (number,)).fetchone()
    now, cents = datetime.now(), 0
    free = datetime.fromisoformat(asked) + timedelta(minutes=5)
    if driver and free < now:
        cents = 400
        urlopen("http://bank.example/pay", f"{guest}: 4.00 EUR".encode())
    db.execute("UPDATE requests SET cancelled = 1 WHERE number = ?", (number,))
    db.commit()
    db.close()
    return json.dumps({"cents": cents})
