"""What stands in the log after one transaction? Two changes, one list, and the end."""

from own import Line, house
from year import COURIERS

TABLES = """
CREATE TABLE couriers (courier text PRIMARY KEY, carries integer NOT NULL);
CREATE TABLE deliveries (thing integer PRIMARY KEY, courier text NOT NULL, ring text NOT NULL);
INSERT INTO deliveries SELECT n, 'Rui', 'Reception' FROM generate_series(1, 150) AS n;
CREATE EXTENSION pg_walinspect;
"""
RECORDS = """
SELECT resource_manager, record_type, record_length - fpi_length, fpi_length
FROM pg_get_wal_records_info(%s, %s) WHERE resource_manager <> 'Standby'
"""


def one_delivery(line: Line, thing: int) -> None:
    """Something is on its way, and Rui has one thing more in his bag."""
    before = line.execute("SELECT pg_current_wal_insert_lsn()").fetchone()
    with line.transaction():
        line.execute("INSERT INTO deliveries VALUES (%s, 'Rui', 'Reception')", [thing])
        line.execute("UPDATE couriers SET carries = carries + 1 WHERE courier = 'Rui'")
    after = line.execute("SELECT pg_current_wal_insert_lsn()").fetchone()
    assert before is not None and after is not None
    total = 0
    for manager, kind, length, page in line.execute(RECORDS, [before[0], after[0]]):
        whole = f"+ {page:>5} for a whole page" if page else ""
        print(f"    {manager!s:<12} {kind!s:<12} {length:>4} bytes {whole}")
        total += int(str(length)) + int(str(page))
    print(f"    {total:,} bytes")


def main() -> None:
    """Twice: right after a checkpoint, and then once more."""
    with house(autovacuum="off") as server, server.line() as line:
        for statement in TABLES.strip().split(";\n"):
            line.execute(statement.rstrip(";").encode())
        for courier, _ in COURIERS:
            line.execute("INSERT INTO couriers VALUES (%s, 0)", [courier])
        line.execute("SELECT * FROM couriers, deliveries")
        line.execute("CHECKPOINT")
        print("the first one after a checkpoint")
        one_delivery(line, 151)
        print("the next one")
        one_delivery(line, 152)


if __name__ == "__main__":
    main()
