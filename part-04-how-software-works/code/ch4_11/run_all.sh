#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs
# with times. Arguments: Python 3.15 with pytest, and a folder for what the compiler writes.
python=$1; out=$2
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1

(cd structures && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "::" | sort > tests.out)
R="$out/target/release"
"$python" -m pytest -q -p no:cacheprovider test_structures.py | sed 's/ in .*//' > test_structures.out
"$python" guess.py 271828 > guess.out
for name in hooks search grow inside sorting soon tree city bloom seeds surprises count exercises; do
    "$python" $name.py > $name.out
done
rustc --edition 2024 changes.rs -o "$out/changes" 2> changes.out # it must not compile

for round in 1 2 3 4; do
    for name in game look near traps pieces unlucky lru; do
        "$python" $name.py > runs/${name}_$round.txt
    done
    "$python" full.py $round > runs/full_$round.txt
    for name in find costs sorts small pause wide streets; do
        "$R/$name" > runs/${name}_$round.txt
    done
done
for name in game look near traps pieces unlucky lru full find costs sorts small pause wide streets; do
    cp runs/${name}_1.txt $name.out # the chapter shows the first round
done
(cd runs && "$python" ranges.py > ranges.txt)
