"""What does somebody pay who cancels too late? How much must you read to find it?"""

import ast
from collections import deque
from pathlib import Path

from measure import functions, in_mind, length

HERE = Path(__file__).parent
QUESTIONS = {
    "old": ("old.py", "calc", 300),
    "finished": ("invoice.py", "total", "CANCELLATION_FEE"),
    "crumbs": ("crumbs.py", "total", "CANCELLATION_FEE"),
}


def words(function: ast.FunctionDef) -> set[object]:
    """All names and numbers that stand in a function."""
    found: set[object] = set()
    for node in ast.walk(function):
        if isinstance(node, ast.Name):
            found.add(node.id)
        elif isinstance(node, ast.Attribute):
            found.add(node.attr)
        elif isinstance(node, ast.Constant):
            found.add(node.value)
    return found


def way(tree: ast.Module, start: str, goal: object) -> list[ast.FunctionDef]:
    """The shortest way from function to function, until one of them contains the answer."""
    by_name = {function.name: function for function in functions(tree)}
    queue = deque([[by_name[start]]])
    seen = {start}
    while queue:
        path = queue.popleft()
        here = words(path[-1])
        if goal in here:
            return path
        for name in sorted(by_name.keys() & here - seen):
            seen.add(name)
            queue.append([*path, by_name[name]])
    raise ValueError(f"no way leads from {start} to {goal}")


if __name__ == "__main__":
    print("           functions  longest  in mind  to open  lines to read")
    for name, (file, start, goal) in QUESTIONS.items():
        tree = ast.parse((HERE / file).read_text())
        everything = functions(tree)
        path = way(tree, start, goal)
        print(
            f"{name:10}{len(everything):10}{max(map(length, everything)):9}"
            f"{max(max(in_mind(function)) for function in everything):9}{len(path):9}"
            f"{sum(map(length, path)):15}   {' > '.join(function.name for function in path)}"
        )
