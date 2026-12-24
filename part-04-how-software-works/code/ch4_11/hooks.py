"""A hash table of our own. The number of the ride says on which hook a thing hangs."""

from collections.abc import Iterator

type Thing = tuple[int, str]


class Hooks:
    def __init__(self, size: int = 10) -> None:
        self.hooks: list[Thing | None] = [None] * size
        self.count = 0

    def way(self, key: int) -> Iterator[int]:
        """The hook that belongs to this key, and then the next ones, in a circle."""
        first = hash(key) % len(self.hooks)
        yield from range(first, len(self.hooks))
        yield from range(first)

    def find(self, key: int) -> int:
        """The hook on which this key hangs, or the first empty one on its way."""
        for place in self.way(key):
            thing = self.hooks[place]
            if thing is None or thing[0] == key:
                return place
        raise AssertionError("one hook is always empty")

    def __getitem__(self, key: int) -> str:
        thing = self.hooks[self.find(key)]
        if thing is None:
            raise KeyError(key)
        return thing[1]

    def __setitem__(self, key: int, value: str) -> None:
        if 3 * (self.count + 1) > 2 * len(self.hooks):
            self.grow()
        place = self.find(key)
        self.count += self.hooks[place] is None
        self.hooks[place] = (key, value)

    def grow(self) -> None:
        """Everything moves to a new wall with twice as many hooks."""
        old, self.hooks = self.hooks, [None] * (2 * len(self.hooks))
        for thing in old:
            if thing:
                self.hooks[self.find(thing[0])] = thing

    def __delitem__(self, key: int) -> None:
        place = self.find(key)
        if self.hooks[place] is None:
            raise KeyError(key)
        self.hooks[place] = None
        self.count -= 1
        # Those behind it may hang there only because this hook was taken.
        while thing := self.hooks[place := (place + 1) % len(self.hooks)]:
            self.hooks[place] = None
            self.hooks[self.find(thing[0])] = thing


THINGS = {
    4711: "umbrella",
    4718: "phone",
    4721: "hat",
    4732: "keys",
    4739: "book",
    4748: "scarf",
}


def show(table: Hooks) -> None:
    for place, thing in enumerate(table.hooks):
        if thing:
            print(f"  hook {place:2}: {thing[0]} {thing[1]}")


if __name__ == "__main__":
    table = Hooks()
    for number, name in THINGS.items():
        way = list(table.way(number))
        looks = way.index(table.find(number)) + 1
        print(number, f"{name:9}", " -> ".join(f"hook {hook}" for hook in way[:looks]))
        table[number] = name
    print("The seventh thing needs a larger wall:")
    table[4755] = "gloves"
    show(table)
