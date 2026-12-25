#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the program with
# times. Arguments: Python 3.15 with pytest 9.2.0 and mypy, and a folder for the compiler. It
# needs Rust, too, and the chapter 5.7 must stand next to this one (the Friday, and the model).
python=$1; out=$2
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1

for name in two_doors evening rings promise plug captive crash board exercises; do
    "$python" $name.py > $name.out
done
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out

cd rings
cargo build -q --release --locked
cargo test --release --locked 2> /dev/null | grep "^test .*ok$" | sort > tests.out
"$out/target/release/outside" < ../evening.txt > evening.out
head -n 13 ../evening.out | cmp - evening.out # both languages play the same evening

cd ../refused # all four of them, and this is their purpose
for name in outwards twice; do
    rustc --edition 2024 $name.rs -o "$out/$name" 2> $name.out
done
(cd circle/model && cargo check 2>&1 | sed "s#$(cd .. && pwd)#...#g") > circle.out
cd ..
MYPYPATH=. "$python" -m mypy --strict --cache-dir "$out/mypy" refused/forgotten.py > refused/forgotten.out

for round in 1 2 3 4; do
    "$python" board.py times > runs/board_$round.txt
done
