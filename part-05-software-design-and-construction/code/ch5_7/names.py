"""How often does the same class name have several homes in the standard library of Python?"""

import ast
import sysconfig
from collections import defaultdict
from pathlib import Path

LIBRARY = Path(sysconfig.get_path("stdlib"))
LEFT_OUT = {"test", "tests", "idle_test", "site-packages", "ensurepip", "turtledemo"}


def homes() -> tuple[int, dict[str, set[str]]]:
    """For every class name, the packages in which a class has this name."""
    found: defaultdict[str, set[str]] = defaultdict(set)
    files = 0
    for path in LIBRARY.rglob("*.py"):
        parts = path.relative_to(LIBRARY).parts
        if LEFT_OUT & set(parts) or parts[0].startswith("config-"):
            continue
        files += 1
        for node in ast.walk(ast.parse(path.read_bytes())):
            if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                found[node.name].add(parts[0].removesuffix(".py"))
    return files, found


def main() -> None:
    files, found = homes()
    several = {name: sorted(where) for name, where in found.items() if len(where) > 1}
    print(
        f"{files} files, {len(found):,} class names, {len(several)} with several homes"
    )
    for name in ("Error", "Event", "Message", "Protocol", "Generator"):
        print(f"{name:9} {len(several[name])}  {' '.join(several[name])}")


if __name__ == "__main__":
    main()
