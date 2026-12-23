#!/bin/bash
# Four runs of each timed program, one after another so that they do not compete for the CPU.
# Build both crates first (cargo build --release). ROUNDS="2 3" repeats single rounds.
# PYTHON is Python 3.15, PYTHON314 the one with implicit.
set -e
cd "$(dirname "$0")"
mkdir -p runs/timings runs/timings_implicit runs/recommend-rs runs/recommend-ext
date -u +"start %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
for r in ${ROUNDS:-1 2 3 4}; do
  (cd python && "${PYTHON:-python3}" timings.py > ../runs/timings/run$r.out 2> ../runs/timings/run$r.err)
  (cd python && "${PYTHON314:-python3.14}" timings_implicit.py > ../runs/timings_implicit/run$r.out 2> ../runs/timings_implicit/run$r.err)
  (cd recommend-rs && ./target/release/recommend-rs > ../runs/recommend-rs/run$r.out 2>&1)
  (cd recommend-ext && ./target/release/recommend-ext > ../runs/recommend-ext/run$r.out 2>&1)
  date -u +"run $r done %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
done
