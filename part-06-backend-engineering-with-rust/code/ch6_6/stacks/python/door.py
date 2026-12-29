"""The same questions with psycopg and with SQLAlchemy.

    python door.py PORT

Before every question the program says `ready`, and waits for a key. So somebody else can count.
"""

import sys
from collections.abc import Callable
from datetime import date

from psycopg_pool import ConnectionPool
from sqlalchemy import ForeignKey, create_engine, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
    selectinload,
)

HOTEL = 9


class Base(DeclarativeBase):
    """Everything that is a table."""


class Guest(Base):
    __tablename__ = "guests"
    guest: Mapped[int] = mapped_column(primary_key=True)
    badge: Mapped[str]
    metres: Mapped[int]


class Ride(Base):
    __tablename__ = "rides"
    ride: Mapped[int] = mapped_column(primary_key=True)
    guest: Mapped[int]


class Delivery(Base):
    __tablename__ = "deliveries"
    thing: Mapped[int] = mapped_column(ForeignKey("things.thing"), primary_key=True)
    ring: Mapped[str]


class Thing(Base):
    __tablename__ = "things"
    thing: Mapped[int] = mapped_column(primary_key=True)
    ride: Mapped[int] = mapped_column(ForeignKey("rides.ride"))
    day: Mapped[date]
    what: Mapped[str]
    delivery: Mapped[Delivery | None] = relationship()


def count(name: str, ask: Callable[[], object]) -> None:
    """Once to learn it, and then ten times for whoever counts."""
    for _ in range(10):
        ask()
    print("ready", name, flush=True)
    input()
    for _ in range(10):
        found = ask()
    print("done", found, flush=True)


def with_psycopg(address: str) -> None:
    """Plain SQL, and a box of lines."""
    with ConnectionPool(address, min_size=1, max_size=1) as lines:

        def metres() -> object:
            with lines.connection() as line:
                sql = "SELECT metres FROM guests WHERE badge = %s"
                row = line.execute(sql, ["ana-17"]).fetchone()
                return row and row[0]

        def better_year() -> int:
            sql = """SELECT thing, what, things.day, ring FROM rides
                     JOIN things USING (ride) LEFT JOIN deliveries USING (thing)
                     WHERE guest = %s ORDER BY thing"""
            with lines.connection() as line:
                return sum(row[3] is not None for row in line.execute(sql, [HOTEL]))

        count("one: psycopg", metres)
        count("year: psycopg, one question", better_year)


def with_sqlalchemy(address: str) -> None:
    """The rows are objects, and they know their neighbours."""
    engine = create_engine(address, pool_size=1, max_overflow=0)
    his = select(Thing).join(Ride, Thing.ride == Ride.ride).where(Ride.guest == HOTEL)
    his = his.order_by(Thing.thing)

    def metres() -> int:
        with Session(engine) as session:
            ana = session.scalars(select(Guest).where(Guest.badge == "ana-17")).one()
            return ana.metres

    def year() -> int:
        with Session(engine) as session:
            return sum(thing.delivery is not None for thing in session.scalars(his))

    def better_year() -> int:
        together = his.options(selectinload(Thing.delivery))
        with Session(engine) as session:
            things = session.scalars(together)
            return sum(thing.delivery is not None for thing in things)

    count("one: SQLAlchemy", metres)
    count("year: SQLAlchemy, and nobody thinks of it", year)
    count("year: SQLAlchemy, selectinload", better_year)


if __name__ == "__main__":
    where = f"rides@127.0.0.1:{sys.argv[1]}/postgres"
    with_psycopg(f"postgresql://{where}")
    with_sqlalchemy(f"postgresql+psycopg://{where}")
