#!/bin/bash
# Runs every script once and saves its output, then four rounds of the timed programs, one
# after another so that they do not compete for the CPU. PYTHON is Python 3.15.
# STEPS="python" or STEPS="timings" runs one half; ROUNDS="2 3" repeats single rounds.
set -e
cd "$(dirname "$0")"
PYTHON=${PYTHON:-python3}
SCRIPTS="first_picture worked_example animals borders checks tables sample_size scaling labels
  attacks drift flood fraud stream columns reasons rare_groups depth nu promised beyond lucky
  exercises_check for_rust"
if [[ "${STEPS:-python timings}" == *python* ]]; then
  for script in ${ONLY:-$SCRIPTS}; do
    (cd python && "$PYTHON" "$script.py" > "$script.out" 2> "$script.err")
    echo "$script done"
  done
fi
if [[ "${STEPS:-python timings}" == *timings* ]]; then
  (cd anomaly-rs && cargo build --release --quiet)
  # The same program without the vector instructions of this machine:
  (cd anomaly-rs && RUSTFLAGS="" CARGO_TARGET_DIR=target_plain cargo build --release --quiet)
  (cd anomaly-ext && cargo build --release --quiet)
  mkdir -p runs/timings runs/anomaly-rs runs/plain runs/anomaly-ext
  date -u +"start %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
  for r in ${ROUNDS:-1 2 3 4}; do
    (cd python && "$PYTHON" timings.py > ../runs/timings/run$r.out 2> ../runs/timings/run$r.err)
    (cd anomaly-rs && ./target/release/anomaly-rs > ../runs/anomaly-rs/run$r.out)
    (cd anomaly-rs && ./target_plain/release/anomaly-rs > ../runs/plain/run$r.out)
    (cd anomaly-ext && ./target/release/anomaly-ext > ../runs/anomaly-ext/run$r.out)
    date -u +"run $r done %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
  done
fi
