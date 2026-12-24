#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs
# with times. Arguments: Python 3.15 with pytest 9.2.0 and mypy, and a folder for the compiler.
python=$1; out=$2
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1

for name in monkey door monday boxes wednesday thursday friday cafe traps shared count names \
    powers share back hooks server exercises; do
    "$python" $name.py > $name.out
done
"$python" -m pytest -q -p no:cacheprovider test_patterns.py | sed 's/ in .*//' > test_patterns.out
(cd patterns && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "::" | sort > tests.out)
R="$out/target/release"
"$R/cafe" | cmp - cafe.out # both languages play the same scenes

cd refused
"$python" -m mypy --strict --cache-dir "$out/mypy" typo.py > typo.out
for name in early_pay twice two_pens; do # they must not compile
    rustc --edition 2024 $name.rs -o "$out/$name" 2> $name.out
done
cd ..

for round in 1 2 3 4; do
    "$python" layers.py > runs/python_$round.txt
    "$R/layers" > runs/rust_$round.txt
done
cat runs/python_1.txt > layers.out # the chapter shows the first round
tail -n 2 runs/rust_1.txt >> layers.out
(cd runs && "$python" ranges.py > ranges.txt)
