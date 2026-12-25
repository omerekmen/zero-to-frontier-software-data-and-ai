"""Does the code speak the language of its context? Compares its names with the dictionary."""

import ast
import re
import tomllib
from collections.abc import Iterator
from pathlib import Path

HERE = Path(__file__).parent
PAGES = tomllib.loads((HERE / "dictionary.toml").read_text())
INSTEAD: dict[str, dict[str, str]] = PAGES.pop("say_instead")
PLAIN: list[str] = PAGES.pop("every_program")["words"]
DICTIONARY: dict[str, dict[str, str]] = PAGES
IRREGULAR = {"got": "get", "taken": "take", "paid": "pay"}


def names(source: str) -> Iterator[tuple[int, str]]:
    """Everything that gets a name here: classes, functions, arguments, fields, constants."""
    for node in ast.walk(ast.parse(source)):
        match node:
            case ast.ClassDef(name) | ast.FunctionDef(name):
                yield node.lineno, name
            case ast.arg(name) | ast.Name(name, ast.Store()):
                yield node.lineno, name
            case ast.Attribute(ast.Name("self"), name, ast.Store()):
                yield node.lineno, name


def split(name: str) -> list[str]:
    """RequestAccepted and request_accepted become the same two words."""
    return re.findall(r"[a-z]+", re.sub(r"([A-Z][a-z])", r"_\1", name).lower())


def stem(word: str) -> str:
    """accepted, accepts and accept are one word. This is rough, and enough for us."""
    return IRREGULAR.get(word) or re.sub(r"(?<=\w{3})(led|ed|d|s)$", "", word)


def remarks(context: str, source: str) -> Iterator[str]:
    known = {stem(word) for entry in DICTIONARY[context] for word in entry.split()}
    for line, name in sorted(set(names(source))):
        for word in split(name):
            if stem(word) in known | {stem(plain) for plain in PLAIN}:
                continue
            instead = INSTEAD[context].get(stem(word))
            homes = [c for c in DICTIONARY if c != context and word in DICTIONARY[c]]
            hint = f"say {instead!r}" if instead else ""
            hint = hint or (f"a word of {homes[0]}" if homes else "nobody knows it")
            yield f"{context}, line {line}: {word!r} in {name}: {hint}"


OSCAR = '''
def cancel_ride(passenger, price):
    """Oscar is new in the team, and has written this for driving."""
'''


def main() -> None:
    for context in DICTIONARY:
        source = (HERE / "three" / f"{context}.py").read_text()
        found = list(remarks(context, source))
        many = len({name for _, name in names(source)})
        print(f"{context:8} {many} names, {len(found)} remarks", *found, sep="\n  ")
    print(*remarks("driving", OSCAR), sep="\n")
    entries = [word for words in DICTIONARY.values() for word in words]
    twice = sorted({word for word in entries if entries.count(word) > 1})
    print(f"{len(entries)} entries. With more than one meaning: {', '.join(twice)}")


if __name__ == "__main__":
    main()
