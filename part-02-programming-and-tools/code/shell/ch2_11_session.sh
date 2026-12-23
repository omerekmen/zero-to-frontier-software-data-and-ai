#!/usr/bin/env bash
# Chapter 2.11: the ridefare command line on the real data. Run from the ridefare directory.
set -u
step() { echo "\$ $*"; "$@"; echo "(exit code $?)"; }
rm -rf runs
step uv run ridefare validate ../python/data/rides.csv
step uv run ridefare validate ../python/data/rides_corrupt.csv
step uv run ridefare train --config configs/base.toml
step uv run ridefare train --config configs/base.toml
step uv run ridefare train --config configs/base.toml --seed 1
run=$(ls -t runs | tail -1)
step uv run ridefare predict --model "runs/$run/model.json" --city Madrid --km 10
echo "\$ cat runs/$run/run.json"
cat "runs/$run/run.json"
