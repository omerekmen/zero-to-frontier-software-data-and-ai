"""The office of chapter 6.2, in Python: who may have what, and one piece of work for every wish."""

import asyncio
import os
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

KEEP = 90
BUDGET = 0.5


class No(Enum):
    """Why somebody does not get what he wants: a number for the machine, and words for people."""

    DOUBTFUL = 400, "I cannot read this"
    NO_JSON = 400, "this is no JSON"
    STRANGER = 401, "who are you?"
    NOTHING = 404, "nothing here"
    METHOD = 405, "this is not possible here"
    LATE = 408, "this takes too long"
    TOO_LONG = 413, "this is too long"
    KIND = 415, "please send JSON"
    WRONG = 422, "where shall we ring?"


class Refused(Exception):
    """The office, or the door, says no."""

    def __init__(self, no: No) -> None:
        super().__init__(no.value[1])
        self.no = no


def euros(cents: int) -> str:
    """720 becomes 7.20 euros."""
    return f"{cents // 100}.{cents % 100:02} euros"


@dataclass
class Lying:
    """Something on the shelf. Perhaps somebody is already bringing it home."""

    ride: int
    day: int
    what: str
    wish: asyncio.Task[str] | None = None
    brought: str | None = None
    photo: bytes | None = None


@dataclass
class Office:
    """Everything that is needed to give an answer."""

    folder: Path
    today: int
    bank: float
    accounts: dict[str, tuple[int, int]] = field(default_factory=dict)
    guests: dict[int, int] = field(default_factory=dict)
    shelf: dict[int, Lying] = field(default_factory=dict)
    pen: asyncio.Lock = field(default_factory=asyncio.Lock)

    def open(self) -> None:
        """Read everything that stands in the folder."""
        for line in (self.folder / "accounts.txt").read_text().splitlines():
            badge, guest, metres = line.split(" ")
            self.accounts[badge] = int(guest), 500 + 110 * int(metres) // 1_000
        for line in (self.folder / "trips.txt").read_text().splitlines():
            ride, guest = line.split(" ")
            self.guests[int(ride)] = int(guest)
        for line in (self.folder / "day.log").read_text().splitlines():
            event, number, *rest, what = line.split(" ", 4)
            if event == "found":
                self.shelf[int(number)] = Lying(int(rest[0]), int(rest[1]), what)
            else:
                self.shelf[int(number)].brought = euros(int(rest[1]))

    def mine(self, badge: str) -> dict[int, Lying]:
        """Everything of this guest that we have found."""
        if badge not in self.accounts:
            raise Refused(No.STRANGER)
        guest, _ = self.accounts[badge]
        return {
            thing: lying
            for thing, lying in self.shelf.items()
            if self.guests.get(lying.ride) == guest
            and (lying.wish or lying.brought or self.today - lying.day < KEEP)
        }

    def one(self, badge: str, thing: int) -> Lying:
        """One of her things."""
        mine = self.mine(badge)
        if thing not in mine:
            raise Refused(No.NOTHING)
        return mine[thing]

    async def bring(self, badge: str, thing: int) -> tuple[int, str, str]:
        """The first tap begins the work, and all others only wait for it."""
        lying = self.one(badge, thing)
        if lying.brought:
            return 200, lying.what, lying.brought
        first = lying.wish is None
        if lying.wish is None:
            lying.wish = asyncio.create_task(self.work(badge, thing, lying))
        try:
            home = await asyncio.wait_for(asyncio.shield(lying.wish), BUDGET)
        except TimeoutError:
            return 202, lying.what, ""
        return 201 if first else 200, lying.what, home

    async def work(self, badge: str, thing: int, lying: Lying) -> str:
        """Ask the bank and a courier at the same time, and write it down. Nobody can stop this."""
        guest, cents = self.accounts[badge]
        await asyncio.gather(asyncio.sleep(self.bank), asyncio.sleep(0.09))
        async with self.pen:
            await asyncio.to_thread(
                self.store, f"bring {thing} {guest} {cents} {lying.what}\n"
            )
        return euros(cents)

    def store(self, line: str) -> None:
        """It has not happened before it is on the disk."""
        with (self.folder / "day.log").open("a") as day:
            day.write(line)
            day.flush()
            os.fsync(day.fileno())

    async def quiet(self) -> None:
        """Wait until nobody works on a wish any more."""
        await asyncio.gather(
            *(lying.wish for lying in self.shelf.values() if lying.wish)
        )
