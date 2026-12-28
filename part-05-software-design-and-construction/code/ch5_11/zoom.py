"""One description, and a picture for every distance. They cannot contradict each other.

python3.15 zoom.py             three pictures in words, and what a stranger would ask
python3.15 zoom.py Rides       one of them for Mermaid, which GitHub draws in a page
"""

import sys
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

MOST = 12  # nobody looks at a picture with more boxes than this
SHAPES = {
    "person": '(["{}"])',
    "outside": '>"{}"]',
    "system": '["{}"]',
    "box": '["{}"]',
    "room": '["{}"]',
}


class Thing(NamedTuple):
    kind: str
    name: str  # the whole way, for example Rides/Program/door
    does: str
    made_of: str

    @property
    def short(self) -> str:
        return self.name.rpartition("/")[2]


class Arrow(NamedTuple):
    start: str
    end: str
    says: str
    over: str


class Map(NamedTuple):
    things: dict[str, Thing]
    arrows: list[Arrow]


class Picture(NamedTuple):
    title: str
    things: list[Thing]
    arrows: dict[tuple[str, str], list[Arrow]]


def read(text: str) -> Map:
    things, arrows = {}, []
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        first, *rest = (part.strip() for part in line.split("|"))
        one, two = (*rest, "", "")[:2]
        if "->" in first:
            start, end = (name.strip() for name in first.split("->"))
            arrows.append(Arrow(start, end, one, two))
        else:
            kind, name = first.split(maxsplit=1)
            things[name] = Thing(kind, name, one, two)
    return Map(things, arrows)


def seen(name: str, inside: str) -> str:
    """What do we see of this thing if we stand inside of another one?

    Our own rooms, we see one by one. Of everything else, we see the largest box that we
    do not stand in.
    """
    way, here = name.split("/"), inside.split("/") if inside else []
    same = 0
    while same < min(len(way), len(here)) and way[same] == here[same]:
        same += 1
    return "/".join(way[: same + 1])


def zoom(everything: Map, inside: str = "") -> Picture:
    arrows: dict[tuple[str, str], list[Arrow]] = {}
    for arrow in everything.arrows:
        ends = seen(arrow.start, inside), seen(arrow.end, inside)
        if ends[0] != ends[1] and any(
            end.startswith(f"{inside}/" if inside else "") for end in ends
        ):
            arrows.setdefault(ends, []).append(arrow)
    names = {name for ends in arrows for name in ends}
    title = f"Inside of {inside}" if inside else "Rides, seen from far away"
    return Picture(
        title, [t for t in everything.things.values() if t.name in names], arrows
    )


def label(arrows: list[Arrow]) -> str:
    over = dict.fromkeys(arrow.over for arrow in arrows if arrow.over)
    says = arrows[0].says + (f", and {len(arrows) - 1} more" if len(arrows) > 1 else "")
    return says + (f" ({', '.join(over)})" if over else "")


def in_words(picture: Picture) -> Iterator[str]:
    yield picture.title
    for (start, end), arrows in picture.arrows.items():
        yield f"  {start.rpartition('/')[2]:14} {label(arrows)}  ->  {end.rpartition('/')[2]}"


def mermaid(picture: Picture) -> Iterator[str]:
    yield from ("---", f"title: {picture.title}", "---", "flowchart LR")
    ids = {
        thing.name: thing.name.replace("/", "_").replace(" ", "_")
        for thing in picture.things
    }
    for thing in picture.things:
        words = "<br>".join(
            filter(None, (f"<b>{thing.short}</b>", thing.does, thing.made_of))
        )
        yield f"  {ids[thing.name]}{SHAPES[thing.kind].format(words)}"
    for (start, end), arrows in picture.arrows.items():
        yield f'  {ids[start]} -->|"{label(arrows)}"| {ids[end]}'


def faults(everything: Map) -> Iterator[str]:
    """What would a stranger ask in front of these pictures?"""
    things, arrows = everything
    inner = {name.rpartition("/")[0] for name in things} - {""}
    for thing in things.values():
        if not thing.does:
            yield f"{thing.name}: what does it do?"
        if thing.kind == "box" and not thing.made_of:
            yield f"{thing.name}: what is it made of?"
        if thing.name not in inner and not any(
            thing.name in arrow[:2] for arrow in arrows
        ):
            yield f"{thing.name}: nobody talks to it"
    for arrow in arrows:
        for end in arrow[:2]:
            if end not in things:
                yield f"{arrow.start} -> {arrow.end}: what is {end}?"
            elif end in inner:
                yield f"{arrow.start} -> {arrow.end}: which room of {end}?"
        if arrow.says in ("", "uses", "calls"):
            yield f"{arrow.start} -> {arrow.end}: what for?"
    for inside in ("", *sorted(inner)):
        if (many := len(zoom(everything, inside).things)) > MOST:
            yield f"{inside or 'the first picture'}: {many} boxes, nobody will look at them"


def load() -> Map:
    return read((Path(__file__).parent / "rides.map").read_text(encoding="utf-8"))


def main(words: list[str]) -> None:
    everything = load()
    if words:
        print(*mermaid(zoom(everything, words[0])), sep="\n")
        return
    for inside in ("", "Rides", "Rides/Program"):
        print(*in_words(zoom(everything, inside)), "", sep="\n")
    print(*list(faults(everything)) or ["a stranger would have no questions"], sep="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
