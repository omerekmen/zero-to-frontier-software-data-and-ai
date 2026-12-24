"""A tree in which smaller numbers go to the left and larger ones to the right."""

import random


class Node:
    def __init__(self, number: int) -> None:
        self.number = number
        self.left: Node | None = None
        self.right: Node | None = None


def insert(root: Node | None, number: int) -> Node:
    """Goes down until there is an empty place."""
    new = Node(number)
    if root is None:
        return new
    node = root
    while node.number != number:
        if number < node.number:
            node.left = node.left or new
            node = node.left
        else:
            node.right = node.right or new
            node = node.right
    return root


def depth(root: Node | None) -> int:
    level, count = [root] if root else [], 0
    while level:
        level = [n for node in level for n in (node.left, node.right) if n]
        count += 1
    return count


def grow(numbers: list[int]) -> Node | None:
    root = None
    for number in numbers:
        root = insert(root, number)
    return root


if __name__ == "__main__":
    numbers = list(range(5_000))
    print("5,000 numbers in order:       ", depth(grow(numbers)), "steps down")
    for seed in 1, 2, 3:
        random.Random(seed).shuffle(numbers)
        print("the same in a random order:   ", depth(grow(numbers)), "steps down")
