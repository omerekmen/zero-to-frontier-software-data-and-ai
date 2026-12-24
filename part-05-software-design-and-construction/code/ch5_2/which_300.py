"""The fee for cancelling rises from 3 to 4 euros. But the old program contains 300 twice."""

from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

HERE = Path(__file__).parent
FIRST = ("> 300", "> 400")
SECOND = ("x2 = 300", "x2 = 400")


def last_line(*changes: tuple[str, str]) -> str:
    """Changes a copy of the old program, and runs it on the month of the museum."""
    source = (HERE / "old.py").read_text()
    for before, after in changes:
        assert source.count(before) == 1
        source = source.replace(before, after)
    with TemporaryDirectory() as folder:
        copy = Path(folder, "copy.py")
        copy.write_text(source)
        calc = run_path(str(copy))["calc"]
    text: str = calc((HERE / "november.csv").read_text().split("\n"))
    return text.split("\n")[-2]


if __name__ == "__main__":
    print("which 300 becomes 400?")
    print("  none           ", last_line())
    print("  the first one  ", last_line(FIRST))
    print("  the second one ", last_line(SECOND))
    print("  both           ", last_line(FIRST, SECOND))
