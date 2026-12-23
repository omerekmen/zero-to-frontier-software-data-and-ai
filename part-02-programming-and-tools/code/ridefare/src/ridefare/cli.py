"""The command line: ridefare validate | train | predict."""

import argparse
import json
import sys
from pathlib import Path

from ridefare.config import load_config
from ridefare.data import load_rides, validate
from ridefare.model import FareModel
from ridefare.train import DataError, QualityError, run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ridefare")
    sub = parser.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate", help="check a rides file against the data rules")
    v.add_argument("data", type=Path)
    t = sub.add_parser("train", help="train a model from a config file")
    t.add_argument("--config", type=Path, required=True)
    t.add_argument("--seed", type=int, help="override the seed in the config")
    p = sub.add_parser("predict", help="predict one fare with a saved model")
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--city", required=True)
    p.add_argument("--km", type=float, required=True)
    args = parser.parse_args(argv)

    if args.command == "validate":
        problems = validate(load_rides(args.data))
        for problem in problems:
            print(f"FAIL {problem.rule}: {problem.rows} rows")
        print("ok" if not problems else f"{len(problems)} rules broken")
        return 1 if problems else 0
    if args.command == "train":
        overrides = {} if args.seed is None else {"seed": args.seed}
        try:
            record = run(load_config(args.config, **overrides))
        except (DataError, QualityError) as err:
            print(f"{type(err).__name__}: {err}", file=sys.stderr)
            return 1
        print(json.dumps({k: record[k] for k in ("run_id", "metrics", "data_sha256")}))
        return 0
    model = FareModel.load(args.model)
    print(f"{model.predict_one(args.city, args.km):.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
