"""May we change this? The old promise against the new one, for both languages.

The guard of chapter 5.10 reads papers, but it does not look at limits. Here it learns them. And it
learns to read `lost.proto`, where the numbers are the promise, and not the names.

    python guard.py OLD_FOLDER NEW_FOLDER
"""

import json
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory

from google.protobuf.descriptor_pb2 import (
    DescriptorProto,
    FieldDescriptorProto,
    FileDescriptorSet,
)

from contract import pages
from houses import HERE, Json
from paper import follow, kinds_of

PART_5 = HERE.parents[2] / "part-05-software-design-and-construction/code/ch5_10"
OLD_GUARD = Path(os.environ.get("CH5_10", PART_5)) / "compat.py"
LOWEST, HIGHEST = ("minLength", "minimum"), ("maxLength", "maximum")
TYPES = FieldDescriptorProto.Type


def questions(paper: Json) -> Iterator[tuple[str, Json]]:
    """Every field that somebody may send to us, and the rule for it."""
    for page in pages(paper):
        for one in page.parameters:
            yield f"{page.method} {page.path}, {one['name']}", one["schema"]
        for name, rule in (
            follow(paper, page.letter or {}).get("properties", {}).items()
        ):
            yield f"{page.method} {page.path}, {name}", rule


def limits(old: Json, new: Json) -> Iterator[str]:
    """What was allowed once has to stay allowed."""
    now = dict(questions(new))
    for where, rule in questions(old):
        for before in kinds_of(old, rule):
            for after in kinds_of(new, now.get(where, {})):
                for name in LOWEST:
                    if after.get(name, 0) > before.get(name, after.get(name, 0)):
                        yield f"! {where}: {name} was {before[name]}, and now it is {after[name]}"
                for name in HIGHEST:
                    if name in after and after[name] < before.get(name, float("inf")):
                        yield f"! {where}: {name} was {before.get(name)}, and now it is {after[name]}"


def reasons(paper: Json) -> set[tuple[str, str, str]]:
    """Every *no*: on which page, with which number, and with which word."""
    found = set()
    for page in pages(paper):
        for status, answer in page.answers.items():
            for content in follow(paper, answer).get("content", {}).values():
                for shape in kinds_of(paper, content.get("schema", {})):
                    for word in (
                        shape.get("properties", {}).get("type", {}).get("enum", [])
                    ):
                        found.add(
                            (f"{page.method} {page.path}", status, word.split("/")[-1])
                        )
    return found


def refusals(old: Json, new: Json) -> Iterator[str]:
    """Programs look at the number and at the word. New ones may come, if nobody relies on the old ones."""
    before, after = reasons(old), reasons(new)
    yield from (
        f"! {where}: {status} {word} is gone"
        for where, status, word in sorted(before - after)
    )
    yield from (
        f"? {where}: {status} {word} is new"
        for where, status, word in sorted(after - before)
    )


def compiled(folder: Path) -> dict[str, DescriptorProto]:
    """All messages of a `lost.proto`, by name."""
    with TemporaryDirectory() as name:
        file = Path(name) / "lost.bin"
        call = [sys.executable, "-m", "grpc_tools.protoc", f"-I{folder}"]
        subprocess.run(
            [*call, f"--descriptor_set_out={file}", "lost.proto"], check=True
        )
        files = FileDescriptorSet.FromString(file.read_bytes())
    return {message.name: message for one in files.file for message in one.message_type}


def kind(field: FieldDescriptorProto) -> str:
    """What stands on the line under this number, and can one see that it is missing?"""
    word = field.type_name.rpartition(".")[2] or TYPES.Name(field.type)
    word = word.removeprefix("TYPE_").lower() if word.startswith("TYPE_") else word
    many = field.label == FieldDescriptorProto.LABEL_REPEATED
    return f"{'optional ' * field.proto3_optional}{'repeated ' * many}{word}"


def numbers(old: Path, new: Path) -> Iterator[str]:
    """Names may change. A number has to keep its kind, and nobody may use an old one again."""
    now = compiled(new)
    for name, message in compiled(old).items():
        fields = (
            {field.number: field for field in now[name].field} if name in now else {}
        )
        kept = {
            n for one in now[name].reserved_range for n in range(one.start, one.end)
        }
        for before in message.field:
            after = fields.get(before.number)
            where = f"{name}, number {before.number}"
            if after is None:
                if before.number not in kept:
                    yield f"! {where} ({before.name}): it is gone, and nobody has reserved the number"
            elif kind(before) != kind(after):
                yield f"! {where} ({before.name}): it was {kind(before)}, and now it is {kind(after)}"
            elif before.name != after.name:
                yield f"+ {where}: {before.name} is called {after.name} now, and nobody on the line sees it"


def look(old: Path, new: Path) -> list[str]:
    """Everything that all guards have found."""
    papers = [folder / "openapi.json" for folder in (old, new)]
    call = [sys.executable, str(OLD_GUARD), *map(str, papers)]
    first = subprocess.run(call, check=False, stdout=subprocess.PIPE, text=True).stdout
    before, after = (json.loads(paper.read_text()) for paper in papers)
    found = [*limits(before, after), *refusals(before, after), *numbers(old, new)]
    return [*first.splitlines(), *found]


if __name__ == "__main__":
    found = look(Path(sys.argv[1]), Path(sys.argv[2]))
    print("\n".join(found) or "nothing that anybody could notice")
    sys.exit(any(line.startswith("!") for line in found))
