"""Which of the five tests notices which of the seven mistakes?"""

from collections.abc import Callable
from pathlib import Path

from mutants import mutants

TESTS = {
    "A": ((60, 0), 0),
    "B": ((600, 0), 400),
    "C": ((300, 10), 0),
    "D": ((301, 10), 400),
    "E": ((301, 11), 0),
}


def notices(program: str) -> dict[str, bool]:
    names: dict[str, Callable[..., int]] = {}
    exec(program, names)  # noqa: S102 - our own program
    return {test: names["fee"](*args) != want for test, (args, want) in TESTS.items()}


def main() -> None:
    source = Path("fee.py").read_text()
    assert not any(notices(source).values())
    print(f"{'':12}{' '.join(TESTS)}")
    seen = []
    for mutant in mutants(source):
        found = notices(mutant.program)
        seen.append({test for test, red in found.items() if red})
        print(f"{mutant!s:12}{' '.join('x' if red else '.' for red in found.values())}")
    for tests in ("AB", "CDE"):
        noticed = sum(bool(s & set(tests)) for s in seen)
        print(f"{' and '.join(tests)} notice {noticed} of {len(seen)}")


if __name__ == "__main__":
    main()
