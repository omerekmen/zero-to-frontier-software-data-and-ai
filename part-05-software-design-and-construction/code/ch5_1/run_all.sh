#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs
# with times. Arguments: Python 3.15 with pytest and mypy, and a folder for the compiler.
python=$1; out=$2
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1

(cd styles && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "::" | sort > tests.out)
R="$out/target/release"
"$python" -m pytest -q -p no:cacheprovider test_styles.py | sed 's/ in .*//' > test_styles.out
for name in blackboard evening paula oscar fatma selim meter night office frozen inherit \
    exercises; do
    "$python" $name.py > $name.out
done
for name in cost forget; do
    "$python" change/$name.py > change/$name.out
done
for name in weigh answers; do
    "$R/$name" > $name.out
done
for name in sort seal forgotten; do # they must not compile
    (cd refused && rustc --edition 2024 $name.rs -o "$out/$name" 2> $name.out)
done

for round in 1 2 3 4; do
    for name in calls million belt; do
        "$python" $name.py > runs/${name}_$round.txt
    done
    "$R/speed" > runs/speed_$round.txt
done
for name in calls million belt speed; do
    cp runs/${name}_1.txt $name.out # the chapter shows the first round
done
(cd runs && "$python" ranges.py > ranges.txt)
