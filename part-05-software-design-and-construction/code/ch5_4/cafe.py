"""One morning in the Cafe Padrao: all 23 patterns, and both versions must agree."""

from importlib import import_module

FAMILIES = {
    "creational": [
        "abstract_factory",
        "builder",
        "factory_method",
        "prototype",
        "singleton",
    ],
    "structural": [
        "adapter",
        "bridge",
        "composite",
        "decorator",
        "facade",
        "flyweight",
        "proxy",
    ],
    "behavioral": [
        "chain_of_responsibility",
        "command",
        "interpreter",
        "iterator",
        "mediator",
        "memento",
        "observer",
        "state",
        "strategy",
        "template_method",
        "visitor",
    ],
}
PATTERNS = [name for family in FAMILIES.values() for name in family]


def scene(version: str, name: str) -> list[str]:
    lines: list[str] = import_module(f"{version}.{name}").show()
    return lines


if __name__ == "__main__":
    for name in PATTERNS:
        lines = scene("today", name)
        if lines != scene("classic", name):
            raise SystemExit(f"{name}: the two versions do not agree")
        print(name.replace("_", " "))
        for line in lines:
            print(f"  {line}")
