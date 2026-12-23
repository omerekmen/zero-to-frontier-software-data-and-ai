"""Command-line entry point: tinyfit X,Y X,Y ..."""

import argparse

from tinyfit import __version__
from tinyfit.fit import fit_line


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="tinyfit", description="Fit y = w * x + b.")
    parser.add_argument("points", nargs="+", help="points written as x,y")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    try:
        pairs = [tuple(float(v) for v in p.split(",")) for p in args.points]
        w, b = fit_line([p[0] for p in pairs], [p[1] for p in pairs])
    except (ValueError, IndexError) as err:
        parser.error(str(err))  # prints usage and the message, exits with code 2
    print(f"y = {w:.4f} * x + {b:.4f}")
