"""python3.15 -I read.py SOURCE shop.csv: which part of the shop reads which field of `Order`?

It only sees places where the variable is called `order`, such as `order.total`.
"""

import ast
import csv
import sys
from collections import Counter
from pathlib import Path

HOME = ("order", "models.py")


def fields(file: Path) -> list[str]:
    """The fields of the class `Order`, as they stand in the program."""
    tree = ast.parse(file.read_text())
    order = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "Order"
    )
    found = []
    for node in order.body:
        match node:
            case (
                ast.Assign(targets=[ast.Name(name)], value=ast.Call(func=kind))
                | ast.AnnAssign(target=ast.Name(name), value=ast.Call(func=kind))
            ) if ast.unparse(kind).endswith(("Field", "ForeignKey")):
                found.append(name)
    return found


def part_of(file: Path) -> str:
    """graphql/order/... belongs to the screens of orders, tax/... to the taxes."""
    if file.parts[0] == "graphql" and len(file.parts) > 2:
        return "/".join(file.parts[:2])
    return file.parts[0]


def main() -> None:
    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    names = fields(source.joinpath(*HOME))
    count: Counter[tuple[str, str]] = Counter()
    for path in source.rglob("*.py"):
        file = path.relative_to(source)
        if {"tests", "migrations"} & set(file.parts) or file.parts == HOME:
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            match node:
                case (
                    ast.Attribute(value=ast.Name("order"), attr=name)
                    | ast.Attribute(value=ast.Attribute(attr="order"), attr=name)
                ):
                    name = name if name in names else name.removesuffix("_id")
                    if name in names:
                        count[part_of(file), name] += 1
    with target.open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(("part", "field", "places"))
        writer.writerows(("(class)", name, 1) for name in names)
        writer.writerows((*key, places) for key, places in sorted(count.items()))


if __name__ == "__main__":
    main()
