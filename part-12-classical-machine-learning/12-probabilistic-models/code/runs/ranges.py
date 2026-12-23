"""Merge the four timing runs of each program into one listing: a number that is the same
in every run is printed once, a number that varies is printed as min..max.

Run from this folder: python ranges.py > ranges.txt
"""

import re
from pathlib import Path

NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?(?:e[-+]?\d+)?")


def value(token: str) -> float:
    return float(token.replace(",", ""))


def merge(lines: list[str]) -> str:
    """One line from each run, same layout, numbers merged into ranges."""
    skeletons = {" ".join(NUMBER.sub("#", line).split()) for line in lines}
    if len(skeletons) != 1:
        raise ValueError(f"runs differ in layout: {lines}")
    columns = list(zip(*(NUMBER.findall(line) for line in lines), strict=True))
    parts = NUMBER.split(lines[-1])
    out = [parts[0]]
    for tokens, text in zip(columns, parts[1:], strict=True):
        if len(set(tokens)) == 1:
            out.append(tokens[0])
        else:
            lo = min(tokens, key=value)
            hi = max(tokens, key=value)
            out.append(f"{lo}..{hi}")
        out.append(text)
    return "".join(out)


PROGRAMS = (
    "timings",
    "samplers",
    "gp_scale",
    "many_rows",
    "nutpie_run",
    "probmodels-rs",
    "probmodels-ext",
)
for program in PROGRAMS:
    runs = sorted(Path(program).glob("run*.out"))
    if not runs:
        continue
    texts = [r.read_text().splitlines() for r in runs]
    if len({len(t) for t in texts}) != 1:
        raise ValueError(f"{program}: runs have different numbers of lines")
    print(f"== {program}: {len(runs)} runs ({', '.join(r.stem for r in runs)})")
    for row in zip(*texts, strict=True):
        print(merge(list(row)))
    print()
