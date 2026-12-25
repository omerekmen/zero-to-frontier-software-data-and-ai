"""Two strangers may share a car. What did this wish change? Compares `before/` with `three/`."""

from difflib import ndiff
from pathlib import Path

HERE = Path(__file__).parent


def main() -> None:
    print("             lines  gone  new")
    for name in ("booking", "driving", "office", "billing"):
        after = (HERE / "three" / f"{name}.py").read_text().splitlines()
        old = HERE / "before" / f"{name}.py"
        before = old.read_text().splitlines() if old.exists() else after
        lines = [line for line in ndiff(before, after) if "import" not in line]
        gone, new = (sum(line[:2] == sign for line in lines) for sign in ("- ", "+ "))
        print(f"{name:12} {len(before):5} {gone:5} {new:4}")


if __name__ == "__main__":
    main()
