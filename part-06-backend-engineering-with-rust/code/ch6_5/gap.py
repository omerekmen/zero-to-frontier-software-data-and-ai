"""Everything with a larger number than last time: who is never seen?

A number is handed out when somebody begins to write. But others can only see it when he has ended.
"""

import threading
import time
from concurrent.futures import ThreadPoolExecutor

from own import House, Line, house

NEWS, WRITERS = 4_000, 8
TABLE = """
CREATE TABLE news (
    number  bigint PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    written xid8   NOT NULL DEFAULT pg_current_xact_id(),
    what    text   NOT NULL
)
"""
BY_NUMBER = "SELECT number, 0 FROM news WHERE number > %s ORDER BY number"
# Only what is older than everybody who is still writing. There, nothing can come any more.
BY_WRITER = """
SELECT number, written::text::bigint FROM news
WHERE (written, number) > (%s::text::xid8, %s)
  AND written < pg_snapshot_xmin(pg_current_snapshot())
ORDER BY written, number
"""


def by_hand(server: House) -> None:
    """Three pieces of news. The second one takes a little longer."""
    write = "INSERT INTO news (what) VALUES (%s) RETURNING number"
    with server.line() as rui, server.line() as ines, server.line() as nuno:
        nuno.execute(TABLE)
        rui.execute(write, ["a hat"])
        rui.execute("BEGIN")
        print("Rui gets number", *(rui.execute(write, ["a scarf"]).fetchone() or ()))
        print(
            "Inês gets number",
            *(ines.execute(write, ["a glove"]).fetchone() or ()),
            "and ends",
        )
        seen = [row[0] for row in nuno.execute(BY_NUMBER, [0])]
        print("Nuno sees", seen, "and his bookmark is", seen[-1])
        rui.execute("COMMIT")
        print(
            "Rui ends. Is there anything after",
            f"{seen[-1]}?",
            nuno.execute(BY_NUMBER, [seen[-1]]).fetchall(),
        )
        nuno.execute("DROP TABLE news")


def write(server: House, share: int) -> None:
    """Writes some news, one after the other."""
    with server.line() as line:
        for n in range(share):
            line.execute("INSERT INTO news (what) VALUES (%s)", [f"thing {n}"])


def follow(line: Line, done: threading.Event, by_writer: bool) -> set[int]:
    """Asks again and again for everything after the bookmark."""
    seen: set[int] = set()
    number = writer = 0
    while True:
        last_time = done.is_set()
        if by_writer:
            rows = line.execute(BY_WRITER, [str(writer), number]).fetchall()
        else:
            rows = line.execute(BY_NUMBER, [number]).fetchall()
        for row in rows:
            number, writer = int(str(row[0])), int(str(row[1]))
            seen.add(number)
        if last_time:
            return seen
        time.sleep(0.001)


def main() -> None:
    """First by hand, and then with eight people who write at the same time."""
    with house() as server:
        by_hand(server)
        print(
            f"\n{NEWS:,} pieces of news from {WRITERS} writers, and somebody who asks all the time"
        )
        for name, by_writer in (
            ("larger number", False),
            ("nobody older is writing", True),
        ):
            done = threading.Event()
            with server.line() as line, ThreadPoolExecutor(WRITERS + 1) as pool:
                line.execute(TABLE)
                reader = pool.submit(follow, line, done, by_writer)
                writers = [
                    pool.submit(write, server, NEWS // WRITERS) for _ in range(WRITERS)
                ]
                for writer in writers:
                    writer.result()
                done.set()
                seen = reader.result()
                line.execute("DROP TABLE news")
            print(f"    {name:<24} {len(seen):>5} seen, {NEWS - len(seen):>4} never")


if __name__ == "__main__":
    main()
