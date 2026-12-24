"""How much do all files in a folder weigh? A folder may contain folders, and so on."""

import tempfile
from pathlib import Path

type Tree = dict[str, int | Tree]

RIDES: Tree = {  # bytes of every file
    "app": {"main.py": 5_200, "routes.py": 8_100, "tests": {"test_app.py": 6_400}},
    "data": {"cities": {"lisbon.map": 91_000, "porto.map": 47_000}},
    "README.md": 1_300,
}


def size(folder: Path) -> int:
    """All files in it, and for each folder in it the same question again."""
    total = 0
    for item in folder.iterdir():
        total += size(item) if item.is_dir() else item.stat().st_size
    return total


def size_with_a_pile(folder: Path) -> int:
    """The same without a call: a pile of folders into which we still have to look."""
    total, pile = 0, [folder]
    while pile:
        for item in pile.pop().iterdir():
            if item.is_dir():
                pile.append(item)
            else:
                total += item.stat().st_size
    return total


def make(folder: Path, tree: Tree) -> None:
    for name, content in tree.items():
        if isinstance(content, int):
            (folder / name).write_bytes(bytes(content))
        else:
            (folder / name).mkdir()
            make(folder / name, content)


def explain(folder: Path, level: int = 0) -> int:
    """The same as size, but it says what it is doing."""
    print("    " * level + f"size({folder.name})?")
    total = 0
    for item in sorted(folder.iterdir()):
        total += explain(item, level + 1) if item.is_dir() else item.stat().st_size
    print("    " * level + f"{total:,}")
    return total


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temporary:
        start = Path(temporary, "rides")
        start.mkdir()
        make(start, RIDES)
        assert explain(start) == size(start) == size_with_a_pile(start)

        print("\n1,200 folders, one inside the other, and a file at the bottom:")
        deep = Path(temporary, "deep")
        bottom = deep
        for _ in range(1_200):  # mkdir(parents=True) calls itself, so it would fail
            bottom.mkdir()
            bottom /= "a"
        bottom.write_text("Hello from the bottom")
        print("with a pile:", size_with_a_pile(deep), "bytes")
        try:
            size(deep)
        except RecursionError as error:
            print("with calls:  RecursionError,", error)
