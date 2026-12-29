"""The office and the counter of this chapter, in Python. Nothing here knows JSON or gRPC."""

import asyncio
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import StrEnum
from pathlib import Path
from typing import NamedTuple

KEEP = 90
BUDGET = 0.5
STRANGE, CHECK = 0x5EABA99, 65_521


class Kind(StrEnum):
    """What kind of thing is it?"""

    UMBRELLA = "umbrella"
    WALLET = "wallet"
    PHONE = "phone"
    KEYS = "keys"
    CLOTHES = "clothes"
    OTHER = "other"

    @classmethod
    def of(cls, what: str) -> Kind:
        """Ben writes *black umbrella*. The last word says what it is."""
        last = what.split()[-1]
        if last in {"coat", "glove", "gloves", "hat", "jacket", "scarf"}:
            return cls.CLOTHES
        words = {"umbrella", "wallet", "phone", "keys"}
        return cls(last) if last in words else cls.OTHER


class No(Exception):
    """Why something does not work: one word for programs, and a sentence for people."""

    word, title = "", ""


class Stranger(No):
    word, title = "who-are-you", "Please show a badge that we know"


class Nothing(No):
    word, title = "nothing-here", "There is nothing here, or it is not yours"


class NotOurs(No):
    word, title = "question-is-wrong", "this bookmark is not one of ours"


class Caller(NamedTuple):
    """Somebody whose badge we know."""

    guest: int
    cents: int


class Item(NamedTuple):
    """Something that was left in a car."""

    number: int
    kind: Kind
    what: str
    found_on: date
    cents: int


class Page(NamedTuple):
    """One page of things. Whoever goes on from `seen` misses nothing."""

    items: list[Item]
    seen: int
    more: bool


class Order(NamedTuple):
    """Where shall we ring?"""

    ring: str
    floor: int | None


class Delivery(NamedTuple):
    """Something that is going home."""

    number: int
    done: bool
    cents: int
    order: Order | None


@dataclass
class Lying:
    """Something on the shelf."""

    ride: int
    day: int
    what: str
    wish: asyncio.Task[None] | None = None
    brought: bool = False
    order: Order | None = None


def bookmark(number: int) -> str:
    """It looks strange on purpose, and the last four signs are a check."""
    turned = (number << 11 | number >> 21) & 0xFFFFFFFF
    return f"{turned ^ STRANGE:08x}{(turned ^ STRANGE) % CHECK:04x}"


def number_of(mark: str | None) -> int:
    """The number in one of our bookmarks. Nobody else can make one."""
    if mark is None:
        return 0
    try:
        turned = int(mark[:8], 16) ^ STRANGE
    except ValueError:
        raise NotOurs from None
    number = (turned >> 11 | turned << 21) & 0xFFFFFFFF
    if bookmark(number) != mark:
        raise NotOurs
    return number


@dataclass
class Office:
    """Everything that is needed to give an answer."""

    folder: Path
    today: int
    bank: float
    accounts: dict[str, Caller] = field(default_factory=dict)
    guests: dict[int, int] = field(default_factory=dict)
    shelf: dict[int, Lying] = field(default_factory=dict)
    whole: int = 0
    last: int = 0
    closing: bool = False
    bell: asyncio.Event = field(default_factory=asyncio.Event)
    pen: asyncio.Lock = field(default_factory=asyncio.Lock)

    def open(self) -> None:
        """Read everything that stands in the folder."""
        for line in (self.folder / "accounts.txt").read_text().splitlines():
            badge, guest, metres = line.split(" ")
            cents = 500 + 110 * int(metres) // 1_000
            self.accounts[badge] = Caller(int(guest), cents)
        for line in (self.folder / "trips.txt").read_text().splitlines():
            ride, guest = line.split(" ")
            self.guests[int(ride)] = int(guest)
        for line in (self.folder / "day.log").read_text().splitlines():
            event, number, *rest, what = line.split(" ", 4)
            if event == "found":
                self.shelf[int(number)] = Lying(int(rest[0]), int(rest[1]), what)
            else:
                self.shelf[int(number)].brought = True
        self.whole = self.last = max(self.shelf, default=0)

    def who(self, badge: str) -> Caller:
        """Whose badge is this?"""
        if badge not in self.accounts:
            raise Stranger
        return self.accounts[badge]

    def lying(self, caller: Caller, number: int) -> Lying:
        """One of her things, or nothing."""
        it = self.shelf.get(number)
        if it is None or self.guests.get(it.ride) != caller.guest:
            raise Nothing
        if not (it.wish or it.brought or self.today - it.day < KEEP):
            raise Nothing
        return it

    def one(self, caller: Caller, number: int) -> Item:
        """One thing."""
        it = self.lying(caller, number)
        found_on = date(2026, 11, 30) + timedelta(days=it.day)
        return Item(number, Kind.of(it.what), it.what, found_on, caller.cents)

    def mine(
        self, caller: Caller, after: int, most: int, kind: Kind | None = None
    ) -> Page:
        """What she has left behind, one after the other, and no more than `most`."""
        items: list[Item] = []
        for number in range(after + 1, self.whole + 1):
            try:
                item = self.one(caller, number)
            except Nothing:
                continue
            if kind in (None, item.kind):
                if len(items) == most:
                    return Page(items, items[-1].number, more=True)
                items.append(item)
        return Page(items, max(after, self.whole), more=False)

    async def bring(
        self, caller: Caller, number: int, order: Order
    ) -> tuple[bool, Delivery]:
        """The first wish begins the work, and all others only wait for it."""
        it = self.lying(caller, number)
        first = not it.wish and not it.brought
        if first:
            it.wish = asyncio.create_task(self.work(caller, number, it))
        it.order = order
        if it.wish:
            # `wait` stops waiting, but it does not stop the work
            await asyncio.wait([it.wish], timeout=BUDGET)
        return first, self.delivery(caller, number)

    async def work(self, caller: Caller, number: int, it: Lying) -> None:
        """Ask the bank and a courier at the same time, and write it down."""
        await asyncio.gather(asyncio.sleep(self.bank), asyncio.sleep(0.09))
        await self.write(f"bring {number} {caller.guest} {caller.cents} {it.what}")
        it.brought = True

    def delivery(self, caller: Caller, number: int) -> Delivery:
        """What has become of it?"""
        it = self.lying(caller, number)
        if not it.wish and not it.brought:
            raise Nothing
        return Delivery(number, it.brought, caller.cents, it.order)

    async def find(self, ride: int, what: str) -> int:
        """Ben has found something. First it is stored, and then everybody hears of it."""
        self.last = number = self.last + 1
        await self.write(f"found {number} {ride} {self.today} {what}")
        self.shelf[number] = Lying(ride, self.today, what)
        while self.whole + 1 in self.shelf:
            self.whole += 1
        self.ring()
        return number

    async def watch(self, caller: Caller, after: int) -> AsyncIterator[Item]:
        """First what she has missed, and then everything new."""
        while not self.closing:
            bell = self.bell  # first we take the bell, and then we look
            items, after, _ = self.mine(caller, after, 20)
            for item in items:
                yield item
            if not items:
                await bell.wait()

    def ring(self) -> None:
        """Everybody who listens looks again. For the next news, there is a new bell."""
        bell, self.bell = self.bell, asyncio.Event()
        bell.set()

    async def write(self, line: str) -> None:
        """It has not happened before it is on the disk."""
        async with self.pen:
            await asyncio.to_thread(self.store, line + "\n")

    def store(self, line: str) -> None:
        with (self.folder / "day.log").open("a") as day:
            day.write(line)
            day.flush()
            os.fsync(day.fileno())

    async def quiet(self) -> None:
        """Wait until nobody works on a wish any more."""
        wishes = [it.wish for it in self.shelf.values() if it.wish]
        if wishes:
            await asyncio.wait(wishes)
