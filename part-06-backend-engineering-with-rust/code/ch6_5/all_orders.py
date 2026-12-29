"""Plays the scenes of `orders.txt` in every possible order, and this time with PostgreSQL.

    python3.15 all_orders.py          the table
    python3.15 all_orders.py every    and every single order

Each time, we ask: could this also have happened if everybody had come one after the other?
"""

import asyncio
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Self

import psycopg

from own import House, house

LEVELS = {
    "ReadCommitted": "READ COMMITTED",
    "RepeatableRead": "REPEATABLE READ",
    "Serializable": "SERIALIZABLE",
}
SQL = {
    "read": "SELECT value FROM boxes WHERE name = %s",
    "sum": "SELECT coalesce(sum(value), 0) FROM boxes WHERE name BETWEEN %s AND %s",
    "count": "SELECT count(*) FROM boxes WHERE name BETWEEN %s AND %s",
    "write": "UPDATE boxes SET value = %(1)s WHERE name = %(0)s",
    "add": "UPDATE boxes SET value = value + %(1)s WHERE name = %(0)s",
    "put": "INSERT INTO boxes VALUES (%s, %s)",
}
type Async = psycopg.AsyncConnection[tuple[object, ...]]


@dataclass
class Person:
    """Somebody, what he does, and what he tells in the end."""

    name: str
    acts: list[str]
    says: list[str]


@dataclass
class Scene:
    """A few boxes, and a few people who want something from them."""

    name: str
    boxes: list[tuple[int, int]]
    people: list[Person]


def scenes(text: str) -> Iterator[Scene]:
    """Reads the file."""
    text = "\n".join(line for line in text.splitlines() if not line.startswith("#"))
    for block in text.strip().split("\n\n"):
        name, boxes, *people = block.splitlines()
        pairs = [
            (int(key), int(value)) for key, value in re.findall(r"(\d+)=(\d+)", boxes)
        ]
        scene = Scene(name, pairs, [])
        for line in people:
            who, acts = line.strip().split(": ")
            steps = acts.split(" | ")
            says = steps.pop().split()[1:] if steps[-1].startswith("say") else []
            scene.people.append(Person(who, steps, says))
        yield scene


def total(text: str, values: dict[str, int]) -> int:
    """Something like `x+30`, `y-10` or `x+y`."""
    parts = re.findall(r"([+-]?)(\w+)", text)
    known = {word: int(word) if word.isdigit() else values[word] for _, word in parts}
    return sum(-known[word] if sign == "-" else known[word] for sign, word in parts)


def why(no: psycopg.Error) -> str:
    """PostgreSQL gives every *no* a number, and a sentence."""
    if no.sqlstate == "40001":
        return "Faster" if "concurrent" in str(no) else "NoOrder"
    return {"40P01": "Circle", "23505": "Taken"}[str(no.sqlstate)]


@dataclass
class Playing:
    """Somebody in the middle of his transaction, on a line of his own."""

    person: Person
    line: Async
    level: str
    next: int = 0
    values: dict[str, int] = field(default_factory=dict)
    asking: asyncio.Task[None] | None = None
    end: str = ""  # *done*, or the reason why he has to begin again

    @property
    def pid(self) -> int:
        """The process that works for him."""
        return self.line.info.backend_pid

    def is_busy(self) -> bool:
        """Is he still waiting for an answer?"""
        return self.asking is not None and not self.asking.done()

    def go(self) -> None:
        """The next step begins. It ends when PostgreSQL says so."""
        self.asking = asyncio.create_task(self.step())

    async def step(self) -> None:
        """One act, and after the last one, the end."""
        try:
            if self.next == 0:
                await self.line.execute(f"BEGIN ISOLATION LEVEL {self.level}".encode())
            if self.next == len(self.person.acts):
                await self.line.execute("COMMIT")
                self.end = "done"
            else:
                await self.act(self.person.acts[self.next])
                self.next += 1
        except psycopg.Error as no:
            self.end = why(no)
            await self.line.execute("ROLLBACK")

    async def act(self, act: str) -> None:
        """One act, for example `x=count 10 19` or `put 11 1 if x<2`."""
        act, _, only_if = act.partition(" if ")
        if only_if:
            left, sign, right = re.split(r"([<>])", only_if)
            first, second = total(left, self.values), total(right, self.values)
            if not (first < second if sign == "<" else first > second):
                return
        what, *words = act.split()
        into, _, what = what.rpartition("=")
        numbers = [total(word, self.values) for word in words]
        named = {str(at): number for at, number in enumerate(numbers)}
        question = SQL[what]
        asked = await self.line.execute(
            question.encode(), named if "%(" in question else numbers
        )
        if into:
            row = await asked.fetchone()
            assert row is not None
            self.values[into] = int(str(row[0]))


@dataclass
class Played:
    """What came out in the end, who had to wait, and who had to begin again."""

    boxes: list[tuple[object, ...]]
    said: list[list[int]]
    waited: set[int]
    again: list[tuple[int, str]]

    @property
    def end(self) -> tuple[str, str]:
        """What one can see from outside."""
        return str(self.boxes), str(self.said)


class Stage:
    """Three lines for the people, and one for somebody who watches."""

    def __init__(self, lines: list[Async]) -> None:
        self.watcher, *self.lines = lines

    @classmethod
    async def build(cls, server: House) -> Self:
        """Opens the lines."""
        where = {"host": str(server.folder), "user": "rides", "dbname": "postgres"}
        lines = [
            await psycopg.AsyncConnection.connect(**where, autocommit=True)  # type: ignore[arg-type]
            for _ in range(4)
        ]
        await lines[0].execute(
            "CREATE TABLE boxes (name integer PRIMARY KEY, value bigint)"
        )
        return cls(lines)

    async def settle(self, people: list[Playing]) -> set[int]:
        """Waits until everybody has his answer, or waits for somebody who is not asking."""
        new: set[int] = set()
        while busy := {one.pid: who for who, one in enumerate(people) if one.is_busy()}:
            asked = await self.watcher.execute(
                "SELECT pid, pg_blocking_pids(pid) FROM unnest(%s::integer[]) AS pid",
                [list(busy)],
            )
            blockers = [set(others) for _, others in await asked.fetchall()]  # type: ignore[call-overload]
            if all(others and not busy.keys() & others for others in blockers):
                new = set(busy.values())
                # PostgreSQL looks for circles only once, and he shall have done it already
                await asyncio.sleep(0.008)
                if all(one.is_busy() for one in map(people.__getitem__, new)):
                    break
            await asyncio.sleep(0)
        return new

    async def play(self, scene: Scene, level: str, order: tuple[int, ...]) -> Played:
        """One scene, in one order."""
        await self.watcher.execute("TRUNCATE boxes")
        for box in scene.boxes:
            await self.watcher.execute("INSERT INTO boxes VALUES (%s, %s)", box)
        people = [
            Playing(person, line, level)
            for person, line in zip(scene.people, self.lines, strict=False)
        ]
        waited: set[int] = set()
        again: list[tuple[int, str]] = []
        turns = list(order)
        while turns or any(not one.end for one in people):
            who = (
                turns.pop(0) if turns else [one.end == "" for one in people].index(True)
            )
            if (
                not turns
            ):  # whoever had to wait has missed his turns, and does them in the end
                free = [
                    n
                    for n, one in enumerate(people)
                    if not one.end and not one.is_busy()
                ]
                turns = [*free]
            if not people[who].end and not people[who].is_busy():
                people[who].go()
                waited |= await self.settle(people)
            refused = [n for n, one in enumerate(people) if one.end not in ("", "done")]
            again += [(n, people[n].end) for n in refused if n not in dict(again)]
        for who, _ in again:  # when all others have gone, he begins again
            people[who] = Playing(scene.people[who], self.lines[who], level)
            while not people[who].end:
                people[who].go()
                await self.settle(people)
        asked = await self.watcher.execute(
            "SELECT name, value FROM boxes ORDER BY name"
        )
        said = [[total(word, one.values) for word in one.person.says] for one in people]
        return Played(await asked.fetchall(), said, waited, again)


def orders(left: tuple[int, ...]) -> Iterator[tuple[int, ...]]:
    """Every order in which the steps can follow each other. Nobody can overtake himself."""
    if not any(left):
        yield ()
    for who, steps in enumerate(left):
        if steps:
            for rest in orders((*left[:who], steps - 1, *left[who + 1 :])):
                yield who, *rest


def show(scene: Scene, order: tuple[int, ...], played: Played, right: bool) -> str:
    """The same words as in the small database, so that a test can compare them."""
    line = "".join(scene.people[who].name[0] for who in order) + " "
    line += " ".join(f"{name}={value}" for name, value in played.boxes)
    for person, said in zip(scene.people, played.said, strict=True):
        line += f", {person.name} says {' '.join(map(str, said))}" if said else ""
    line += "".join(
        f", {scene.people[who].name} waits" for who in sorted(played.waited)
    )
    line += "".join(
        f", {scene.people[who].name} again: {no}" for who, no in played.again
    )
    return line + ("" if right else ", WRONG")


async def main(server: House, every: bool) -> None:
    """All scenes, all levels, all orders."""
    stage = await Stage.build(server)
    print(f"{'':<44} {'orders':>6}   ReadCommitted  RepeatableRead  Serializable")
    print(f"{'':<44} {'':>6}  {'  wrong  again' * 3}")
    for scene in scenes((Path(__file__).parent / "orders.txt").read_text()):
        steps = tuple(len(person.acts) + 1 for person in scene.people)
        whole = [
            tuple(who for who in one for _ in range(steps[who]))
            for one in orders((1,) * len(steps))
        ]
        right = {
            (await stage.play(scene, "READ COMMITTED", order)).end for order in whole
        }
        counts, lines = "", []
        for name, level in LEVELS.items():
            wrong = again = 0
            for order in orders(steps):
                played = await stage.play(scene, level, order)
                wrong += played.end not in right
                again += bool(played.again)
                lines.append(
                    f"{name} {show(scene, order, played, played.end in right)}"
                )
            counts += f" {wrong:>6} {again:>6}"
        print(f"{scene.name:<44} {len(list(orders(steps))):>6}  {counts}", flush=True)
        if every:
            print("\n".join(lines))
    for line in [stage.watcher, *stage.lines]:
        await line.close()


if __name__ == "__main__":
    with house(
        deadlock_timeout="4ms", synchronous_commit="off", log_lock_waits="off"
    ) as server:
        asyncio.run(main(server, "every" in sys.argv))
