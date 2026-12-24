"""Who decides where a line ends? A formatter in a few lines, and its trap."""

import ast

CODE = 'send(invoice(rides, "Little Museum"), to=address("office", "museum.test"), copy=True)'


def layout(node: ast.expr, width: int, indent: int = 0) -> str:
    """If it fits into the line, write one line. If not, every argument gets its own."""
    one_line = ast.unparse(node)
    if indent + len(one_line) <= width or not isinstance(node, ast.Call):
        return one_line
    names = ["" for _ in node.args] + [f"{keyword.arg}=" for keyword in node.keywords]
    values = [*node.args, *(keyword.value for keyword in node.keywords)]
    inside = indent + 4
    lines = [
        " " * inside + name + layout(value, width - len(name) - 1, inside) + ",\n"
        for name, value in zip(names, values, strict=True)
    ]
    return ast.unparse(node.func) + "(\n" + "".join(lines) + " " * indent + ")"


def parse(code: str) -> ast.expr:
    return ast.parse(code, mode="eval").body


if __name__ == "__main__":
    for width in (88, 60, 36):
        print(f"{' ' * width}| {width}")
        print(layout(parse(CODE), width))
    print()
    print(ast.unparse(ast.parse("price = 2000  # a contract, do not change it")))
