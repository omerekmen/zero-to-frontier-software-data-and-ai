#!/bin/sh
# Runs everything: once what never changes, then four rounds of the programs with times.
# Arguments: Python 3.15 with NumPy, and a folder for what the compilers write.
python=$1; out=$2; mkdir -p "$out" runs; export CARGO_TARGET_DIR="$out/target"
unset MALLOC_MMAP_THRESHOLD_ MALLOC_TRIM_THRESHOLD_ # as on an ordinary Linux
(cd machine && cargo build -q --locked && cargo build -q --release --locked \
    && cargo test --release --locked 2>/dev/null | grep "^test " > tests.out)
R="$out/target/release"
"$python" tiny.py > tiny.out
"$python" bytecode.py > bytecode.out
sh listing.sh "$out/listing" > listing.out
"$R/formula" > formula.out
"$R/places" > places.out
"$R/places" deep > deep.out 2>&1
{ echo "debug:"; "$out/target/debug/overflow"; echo "release:"; "$R/overflow"; } > overflow.out 2>&1
sh count.sh "$python" "$R" > count.out
sh statuses.sh "$python" "$out/target" > statuses.out 2> /dev/null
"$python" -m profiling.sampling run --no-summary -l 5 slow.py > slow.out 2>&1
for round in 1 2 3 4; do
    { "$R/speeds"; "$out/target/debug/speeds"; "$python" speeds.py; } > runs/speeds_$round.txt
    (cd runs && "$R/latency" > latency_$round.txt && mv latency.csv latency_$round.csv)
    "$R/branches" > runs/branches_$round.txt
    "$R/layout" > runs/layout_$round.txt
    sh wide.sh "$out/wide" > runs/wide_$round.txt
    sh builds.sh "$python" "$out/builds" > runs/builds_$round.txt
done
for name in speeds latency branches layout wide builds; do cp runs/${name}_4.txt $name.out; done
cp runs/latency_4.csv latency.csv
(cd runs && "$python" ranges.py > ranges.txt)
"$python" exercises.py > exercises.out
for n in 9 11; do rustc --edition 2024 -O -o "$out/exercise_$n" exercise_$n.rs; done
"$out/exercise_9" > exercise_9.out
for round in 1 2 3 4; do "$out/exercise_11"; done > exercise_11.out
