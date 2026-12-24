"""python3.15 arrows.py NAME ...: who knows whom inside of a package?"""

import ast
import importlib.util
import sys
from pathlib import Path

type Graph = dict[str, set[str]]

TESTS = {"test", "tests", "idle_test"}


def modules(folder: Path) -> dict[str, Path]:
    """The names of all modules in a package, and their files."""
    found = {}
    for file in sorted(folder.rglob("*.py")):
        inside = file.relative_to(folder.parent).with_suffix("")
        if not TESTS & set(inside.parts):
            parts = inside.parts[:-1] if inside.name == "__init__" else inside.parts
            found[".".join(parts)] = file
    return found


def later(tree: ast.Module) -> set[ast.AST]:
    """What does not run while the module is loading, or only for the type checker."""
    waiting: set[ast.AST] = set()
    for node in ast.walk(tree):
        for_types = isinstance(node, ast.If) and "TYPE_CHECKING" in ast.unparse(
            node.test
        )
        if for_types or isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            waiting.update(ast.walk(node))
    return waiting


def imports(name: str, files: dict[str, Path], loading: bool) -> set[str]:
    """Which other modules of the package does this one name in its imports?"""
    file = files[name]
    tree = ast.parse(file.read_text(encoding="utf-8"))
    package = name if file.name == "__init__.py" else name.rpartition(".")[0]
    skip = later(tree) if loading else set()
    found = set()
    for node in ast.walk(tree):
        if node in skip:
            continue
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            source = "." * node.level + (node.module or "")
            home = importlib.util.resolve_name(source, package)
            for alias in node.names:
                inner = f"{home}.{alias.name}"
                found.add(inner if inner in files else home)
    return (found & files.keys()) - {name}


def draw(folder: Path, *, loading: bool = False) -> Graph:
    files = modules(folder)
    return {name: imports(name, files, loading) for name in files}


def reach(graph: Graph, start: str) -> set[str]:
    """Everything that one can get to by following the arrows, and the start itself."""
    seen = {start}
    todo = [start]
    while todo:
        for name in graph[todo.pop()] - seen:
            seen.add(name)
            todo.append(name)
    return seen


def largest_circle(graph: Graph) -> set[str]:
    """The most modules that can all reach each other."""
    far = {name: reach(graph, name) for name in graph}
    circles = [{b for b in far[a] if a in far[b]} for a in graph]
    return max(circles, key=len)


def average_reach(graph: Graph) -> float:
    """If one module changes, which share of the program can notice it?"""
    return sum(len(reach(graph, name)) for name in graph) / len(graph) ** 2


def folder_of(name: str) -> Path:
    spec = importlib.util.find_spec(name)
    if spec is None or not spec.submodule_search_locations:
        raise SystemExit(f"{name} is not a package")
    return Path(next(iter(spec.submodule_search_locations)))


if __name__ == "__main__":
    print(f"{'':20}{'all imports':^29}{'only while loading':^29}")
    print(
        f"{'package':12}{'modules':>8}"
        + 2 * f"{'arrows':>9}{'circle':>9}{'reach':>8}   "
    )
    for name in sys.argv[1:]:
        graphs = [draw(folder_of(name), loading=loading) for loading in (False, True)]
        line = f"{name:12}{len(graphs[0]):8}"
        for graph in graphs:
            arrows = sum(map(len, graph.values()))
            circle = len(largest_circle(graph))
            line += f"{arrows:9}{circle:9}{average_reach(graph):8.1%}   "
        print(line.rstrip())
