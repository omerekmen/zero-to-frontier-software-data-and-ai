#!/bin/bash
# Four runs of each timed program, one after another so that they do not compete for the CPU.
# Build both crates first (cargo build --release) and run python/export_for_rust.py.
# ROUNDS="2 3" repeats single rounds. PYTHON is Python 3.15, PYTHON314 the one with nutpie.
set -e
cd "$(dirname "$0")"
programs="timings samplers gp_scale many_rows"
mkdir -p runs/nutpie_run runs/probmodels-rs runs/probmodels-ext
date -u +"start %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
for r in ${ROUNDS:-1 2 3 4}; do
  for p in $programs; do
    mkdir -p runs/$p
    (cd python && "${PYTHON:-python3}" $p.py > ../runs/$p/run$r.out 2> ../runs/$p/run$r.err)
  done
  (cd python && "${PYTHON314:-python3.14}" nutpie_run.py > ../runs/nutpie_run/run$r.out 2> ../runs/nutpie_run/run$r.err)
  (cd probmodels-rs && ./target/release/probmodels-rs > ../runs/probmodels-rs/run$r.out 2>&1)
  (cd probmodels-ext && ./target/release/probmodels-ext > ../runs/probmodels-ext/run$r.out 2>&1)
  date -u +"run $r done %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
done
