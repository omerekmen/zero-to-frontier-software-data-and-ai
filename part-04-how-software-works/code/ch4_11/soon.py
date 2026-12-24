"""Who is next? A heap knows it at once, although it does not keep everybody in order."""


class Heap:
    """A pile of numbers in one list. Nobody is larger than the two that stand below him."""

    def __init__(self) -> None:
        self.items: list[int] = []

    def push(self, item: int) -> None:
        items, place = self.items, len(self.items)
        items.append(item)  # at the very end, and then upwards
        while place > 0 and items[place] < items[above := (place - 1) // 2]:
            items[place], items[above] = items[above], items[place]
            place = above

    def pop(self) -> int:
        items = self.items
        first, last = items[0], items.pop()
        if items:
            items[0], place = last, 0  # the last one takes his place, and then sinks
            while (below := 2 * place + 1) < len(items):
                if below + 1 < len(items) and items[below + 1] < items[below]:
                    below += 1  # the smaller one of the two
                if items[place] <= items[below]:
                    break
                items[place], items[below] = items[below], items[place]
                place = below
        return first


if __name__ == "__main__":
    heap = Heap()
    for minutes in (30, 12, 25, 8, 40, 17, 9):
        heap.push(minutes)
        print(f"{minutes:3} comes:", *heap.items)
    print("They leave as:", *(heap.pop() for _ in range(7)))
