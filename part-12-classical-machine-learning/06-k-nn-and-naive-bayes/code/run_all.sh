#!/bin/bash
# Four runs of each timed program, one after another so they do not compete for the CPU.
set -e
cd "$(dirname "$0")"
mkdir -p runs/timings runs/knnnb-rs runs/knnnb-ext
date -u +"start %Y-%m-%dT%H:%M:%SZ" > runs/log.txt
for r in 1 2 3 4; do
  (cd python && "${PYTHON:-python3}" timings.py > ../runs/timings/run$r.out 2>&1)
  (cd knnnb-rs && ./target/release/knnnb-rs > ../runs/knnnb-rs/run$r.out 2>&1)
  (cd knnnb-ext && ./target/release/knnnb-ext > ../runs/knnnb-ext/run$r.out 2>&1)
  date -u +"run $r done %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
done
