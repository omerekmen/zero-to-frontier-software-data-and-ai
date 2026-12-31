"""The same scenes as on paper, but with a real PostgreSQL and a real Redis."""

from psycopg import Connection, Notify

from board import Line, Redis, board, house
from scenes import CASTS, WAYS, Paper, World, all_orders

SHELF = """
    CREATE TABLE shelf (fact integer NOT NULL);
    INSERT INTO shelf VALUES (0);
    CREATE FUNCTION ring() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        PERFORM pg_notify('changed', new.fact::text);
        RETURN NULL;
    END $$;
    CREATE TRIGGER ring AFTER UPDATE ON shelf FOR EACH ROW EXECUTE FUNCTION ring();
    LISTEN changed;
"""


class Real:
    """The shelf is a table, and the note stands in Redis. Before every scene, both are empty."""

    def __init__(self, line: Line, redis: Redis) -> None:
        self.line, self.redis = line, redis
        self.heard_already: list[Notify] = []
        self.ears = 0
        line.execute("UPDATE shelf SET fact = 0 WHERE fact <> 0")
        self.catch_up(line)
        self.heard_already.clear()
        redis.ask("DEL", "note")

    def catch_up(self, line: Connection[tuple[object, ...]]) -> None:
        """Takes in every ring that has arrived."""
        self.heard_already += line.notifies(timeout=0)

    def ask(self) -> int:
        row = self.line.execute("SELECT fact FROM shelf").fetchone()
        assert row is not None
        return int(str(row[0]))

    def change(self) -> int:
        row = self.line.execute(
            "UPDATE shelf SET fact = fact + 1 RETURNING fact"
        ).fetchone()
        assert row is not None
        return int(str(row[0]))

    @staticmethod
    def told(answer: object) -> int | str | None:
        """An answer begins with `=`, and a slip with `?`."""
        text = str(answer)
        return None if answer is None else int(text[1:]) if text[0] == "=" else text

    def read(self) -> int | str | None:
        return self.told(self.redis.ask("GET", "note"))

    def write(self, answer: int) -> None:
        self.redis.ask("SET", "note", f"={answer}", "EX", "60")

    def wipe(self) -> None:
        self.redis.ask("DEL", "note")

    def read_or_slip(self, name: str) -> int | str | None:
        return self.told(
            self.redis.ask("SET", "note", f"?{name}", "NX", "GET", "PX", "3000")
        )

    def write_on_slip(self, name: str, answer: int) -> None:
        self.redis.ask("SET", "note", f"={answer}", "IFEQ", f"?{name}", "EX", "60")

    def heard(self) -> int:
        return self.ears

    def write_if_quiet(self, heard: int, answer: int) -> None:
        if self.ears == heard:
            self.write(answer)

    def rings(self) -> bool:
        self.catch_up(self.line)
        return len(self.heard_already) > 0

    def listen(self) -> None:
        self.heard_already.pop(0)
        self.ears += 1
        self.wipe()


def compare() -> None:
    """Every order once on paper and once for real. Do both end in the same way?"""
    with house() as ours, ours.line() as line, board() as notes:
        line.execute(SHELF)
        redis = notes.line()

        def new() -> World:
            return Real(line, redis)

        played = same = 0
        for way in WAYS.values():
            for cast in CASTS.values():
                pairs = zip(
                    all_orders(Paper, way, cast),
                    all_orders(new, way, cast),
                    strict=True,
                )
                for paper, real in pairs:
                    played += 1
                    same += paper == real
        print(f"\nPostgreSQL and Redis: {same} of {played} orders end as on paper")
