"""Argon2id by hand (RFC 9106): how to make a password hard to guess with a lot of paper.

python3.15 argon.py

The cook fills a book with pages. Every new page is stirred out of the page before it, and of an
old page. Which one? Only the page before it knows. So the whole book has to lie on the table."""

import time
from collections.abc import Iterator
from hashlib import blake2b

WORDS = 128  # a page has 1,024 bytes: 128 numbers of 64 bits
ALL, HALF = 2**64 - 1, 2**32 - 1

type Page = list[int]


def turned(number: int, by: int) -> int:
    return (number >> by | number << (64 - by)) & ALL


def four(page: Page, a: int, b: int, c: int, d: int) -> None:
    """Four numbers stir each other. The multiplication takes its time, also on a thief's chip."""
    for one, two in ((32, 24), (16, 63)):
        page[a] = page[a] + page[b] + 2 * (page[a] & HALF) * (page[b] & HALF) & ALL
        page[d] = turned(page[d] ^ page[a], one)
        page[c] = page[c] + page[d] + 2 * (page[c] & HALF) * (page[d] & HALF) & ALL
        page[b] = turned(page[b] ^ page[c], two)


def sixteen(page: Page, at: list[int]) -> None:
    for i in range(4):
        four(page, at[i], at[4 + i], at[8 + i], at[12 + i])
    for i in range(4):
        four(
            page, at[i], at[4 + (i + 1) % 4], at[8 + (i + 2) % 4], at[12 + (i + 3) % 4]
        )


def stir(one: Page, two: Page) -> Page:
    """Two pages in, one page out. First we stir the lines, and then the columns."""
    both = [x ^ y for x, y in zip(one, two, strict=True)]
    new = both.copy()
    for line in range(0, WORDS, 16):
        sixteen(new, [*range(line, line + 16)])
    for column in range(0, 16, 2):
        sixteen(
            new, [line + column + k for line in range(0, WORDS, 16) for k in (0, 1)]
        )
    return [x ^ y for x, y in zip(both, new, strict=True)]


def long(text: bytes, size: int) -> bytes:
    """As many bytes as we want (H')."""
    text = size.to_bytes(4, "little") + text
    if size <= 64:
        return blake2b(text, digest_size=size).digest()
    out, last = b"", blake2b(text).digest()
    while size - len(out) > 64:
        out += last[:32]
        last = blake2b(last, digest_size=min(64, size - len(out))).digest()
    return out + last


def page(text: bytes) -> Page:
    return [int.from_bytes(text[i : i + 8], "little") for i in range(0, 1024, 8)]


class Book:
    def __init__(self, room: int, times: int, lanes: int = 1) -> None:
        self.times, self.lanes = times, lanes
        self.part = room // (4 * lanes)  # each lane has four parts
        self.length = 4 * self.part
        self.pages: list[list[Page]] = []
        self.looks: list[tuple[int, int]] = []  # which page needed which old one?

    def blind(self, now: int, lane: int, part: int) -> Iterator[int]:
        """Half of the first time, the choice does not depend on the password. Otherwise somebody
        on the same machine could see from the times which pages we take."""
        head = [now, lane, part, self.lanes * self.length, self.times, 2]
        for count in range(1, self.part // WORDS + 2):
            page = [*head, count] + [0] * (WORDS - 7)
            yield from stir([0] * WORDS, stir([0] * WORDS, page))

    def old(self, now: int, lane: int, part: int, i: int, dice: int) -> tuple[int, int]:
        """Which old page? The younger ones are taken more often."""
        other = lane if now == part == 0 else (dice >> 32) % self.lanes
        done = (3 if now else part) * self.part
        if other == lane:
            done += i - 1
        elif i == 0:
            done -= 1
        back = done * ((dice & HALF) ** 2 >> 32) >> 32
        start = (part + 1) * self.part if now else 0
        return other, (start + done - 1 - back) % self.length

    def fill(self, begin: bytes) -> None:
        def first(at: int, lane: int) -> Page:
            place = at.to_bytes(4, "little") + lane.to_bytes(4, "little")
            return page(long(begin + place, 1024))

        self.pages = [[first(0, lane), first(1, lane)] for lane in range(self.lanes)]
        for pages in self.pages:
            pages += [[0] * WORDS] * (self.length - 2)
        for now in range(self.times):
            for part in range(4):
                for lane in range(self.lanes):
                    self.write(now, part, lane)

    def write(self, now: int, part: int, lane: int) -> None:
        mine = self.pages[lane]
        blind = [*self.blind(now, lane, part)] if now == 0 and part < 2 else []
        for i in range(2 if now == part == 0 else 0, self.part):
            at = part * self.part + i
            dice = blind[i] if blind else mine[at - 1][0]
            other, there = self.old(now, lane, part, i, dice)
            self.looks.append((at, there))
            new = stir(mine[at - 1], self.pages[other][there])
            mine[at] = [x ^ y for x, y in zip(new, mine[at], strict=True)]


def argon2id(
    password: bytes,
    salt: bytes,
    room: int,  # so many pages, each of them 1 KiB
    times: int,
    lanes: int = 1,
    *,
    size: int = 32,
    pepper: bytes = b"",
    more: bytes = b"",
) -> tuple[bytes, Book]:
    """What we may write into our table, and the book that was needed for it."""
    begin = b"".join(n.to_bytes(4, "little") for n in (lanes, size, room, times, 19, 2))
    for text in (password, salt, pepper, more):
        begin += len(text).to_bytes(4, "little") + text
    book = Book(room, times, lanes)
    book.fill(blake2b(begin).digest())
    last = [0] * WORDS
    for lane in book.pages:
        last = [x ^ y for x, y in zip(last, lane[-1], strict=True)]
    return long(b"".join(n.to_bytes(8, "little") for n in last), size), book


def work(looks: list[tuple[int, int]], every: int) -> float:
    """A thief keeps only every second page, or every third one. He has to stir a missing page
    again, whenever he needs it, and also the pages out of which it was made. How many pages does
    he stir for one page of the book?"""
    again: dict[int, int] = {}  # what one missing page costs
    total = 0
    for at, there in looks:
        needs = 1 + again.get(there, 0)
        total += needs
        if at % every:
            again[at] = needs + again.get(at - 1, 0)
    return total / len(looks)


def main() -> None:
    room = 1024
    start = time.perf_counter()
    seal, book = argon2id(b"sunshine", b"a salt for Clara", room, 1)
    print(
        f"a book of {room:,} pages: {time.perf_counter() - start:.1f} seconds by hand"
    )
    print("what we keep:", seal.hex()[:32], "...\n")
    print(
        "the thief keeps            pages that he has to stir for each page of the book"
    )
    for every in range(1, 7):
        name = "every page" if every == 1 else f"one page out of {every}"
        print(f"{name:27}{work(book.looks, every):,.1f}")


if __name__ == "__main__":
    main()
