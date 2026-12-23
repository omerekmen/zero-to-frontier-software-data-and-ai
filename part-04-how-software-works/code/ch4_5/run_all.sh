#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs with
# times. Arguments: Python 3.15 with pytest, the free-threaded Python 3.15, and a folder for what
# the compiler writes. Needs Linux, Rust and two cores, and takes about 15 minutes.
python=$1; free=$2; out=$3; mkdir -p "$out"; export CARGO_TARGET_DIR="$out/target"
ulimit -n 20000 # so many connections may be open
(cd threads && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "::" | sort > tests.out)
R="$out/target/release"
"$python" -m pytest -q -p no:cacheprovider test_dispatch.py | sed 's/ in .*//' > test_dispatch.out
"$python" orders.py > orders.out
"$python" exercises.py > exercises.out
"$python" limits.py > limits.out
"$python" loop.py > loop.out
"$python" provoke.py > provoke.out
"$python" swap.py careful > swap_careful.out
sh stuck.sh "$python" > stuck.out 2>&1
sh tree.sh "$python" > tree.out 2>&1
rm -rf "$out/exercise" && cp -r threads "$out/exercise" # the answer of exercise 10
(cd "$out/exercise" && patch -s -p0 < "$OLDPWD/exercise_10.patch" &&
    CARGO_TARGET_DIR="$out/target_10" cargo build -q --release --locked)
rustc --edition 2024 refused.rs -o "$out/refused" 2> refused.out
for round in 1 2 3 4; do
    for name in lost visits jobs; do
        "$python" $name.py > runs/${name}_$round.txt
        "$free" $name.py > runs/${name}_free_$round.txt
    done
    for name in dispatch together heartbeat two_servers; do
        "$python" $name.py > runs/${name}_$round.txt
    done
    "$python" compare.py "$R/visitors" > runs/compare_$round.txt
    "$free" compare.py "$R/visitors" > runs/compare_free_$round.txt
    "$out/target_10/release/locks" > runs/exercise_10_$round.txt
    for name in counters locks reorder allowed pool_size rush crowd; do
        "$R/$name" > runs/${name}_$round.txt
    done
done
for name in lost lost_free visits visits_free jobs jobs_free dispatch together heartbeat \
    two_servers compare compare_free counters locks reorder allowed crowd exercise_10; do
    cp runs/${name}_4.txt $name.out
done
cp runs/pool_size_4.txt pool_size.csv
cp runs/rush_4.txt rush.csv
(cd runs && "$python" ranges.py > ranges.txt)
