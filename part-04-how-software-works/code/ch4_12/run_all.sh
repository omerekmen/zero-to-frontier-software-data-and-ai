#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs
# with times. Arguments: Python 3.15 with pytest, and a folder for what the compiler writes.
python=$1; out=$2
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1

(cd ways && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "::" | sort > tests.out)
R="$out/target/release"
"$python" -m pytest -q -p no:cacheprovider test_solving.py | sed 's/ in .*//' > test_solving.out
for name in evening rules folders deep way tasks hills limits patterns together exercises; do
    "$python" $name.py > $name.out
done
for name in maps hasty; do
    "$R/$name" > $name.out
done
"$R/deep" > deep_rust.out
rustc --edition 2024 memory.rs -o "$out/memory" 2> memory.out # it must not compile

for round in 1 2 3 4; do
    for name in multiply typo cars match tour; do
        "$python" $name.py > runs/${name}_$round.txt
    done
    for name in roads tours typos; do
        "$R/$name" > runs/${name}_$round.txt
    done
done
for name in multiply typo cars match tour roads tours typos; do
    cp runs/${name}_1.txt $name.out # the chapter shows the first round
done
(cd runs && "$python" ranges.py > ranges.txt)
