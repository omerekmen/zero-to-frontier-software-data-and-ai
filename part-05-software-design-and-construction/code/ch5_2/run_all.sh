#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs
# with times. Arguments: Python 3.15 with pytest and mypy, the program ruff, a folder for the
# compilers, and the folder of the whole guide. It also needs gcc, clang-format and Rust.
python=$1; ruff=$2; out=$3; guide=$4
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1

"$python" month.py > /dev/null # writes november.csv
(cd museum && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "::" | sort > tests.out)
R="$out/target/release"
"$python" -m pytest -q -p no:cacheprovider test_clean.py | sed 's/ in .*//' > test_clean.out
for name in which_300 measure heads jumps layout exercises; do
    "$python" $name.py > $name.out
done
"$python" lint.py old.py invoice.py > lint.out
"$python" invoice.py november.csv > invoice.out
"$python" steps/step_5_say_it.py november.csv > step_5.out 2>&1 # refuses the file
"$python" -m doctest labels.py | sed "s|$PWD/||" > labels.out # one of the examples is wrong
"$ruff" check --isolated --no-cache --output-format concise old.py > ruff.out
"$ruff" check --isolated --no-cache --output-format concise \
    --extend-select E741,ARG,ERA,PLR2004,SIM,RET old.py > ruff_more.out
"$R/invoice" november.csv > museum/invoice.out

(cd twice
    gcc -Wall gate.c -o "$out/gate" 2> gcc.out
    "$out/gate" > gate.out
    clang-format --style="{IndentWidth: 4}" gate.c > formatted.out
    rustc --edition 2024 gate.rs -o "$out/gate_rs" 2> rustc.out)
for name in units ignored; do # they must not compile
    (cd refused && rustc --edition 2024 $name.rs -o "$out/$name" 2> $name.out)
done
(cd refused && "$python" -m mypy --cache-dir "$out/mypy" units.py > units_py.out)
(cd refused && clippy-driver --edition 2024 --crate-type lib clumsy.rs --out-dir "$out" 2> clumsy.out)

for round in 1 2 3 4; do
    "$python" speed.py > runs/speed_$round.txt
    "$R/speed" > runs/rust_$round.txt
    "$python" guide.py "$guide" "$ruff" > runs/guide_$round.txt
done
for name in speed rust guide; do
    cp runs/${name}_1.txt $name.out # the chapter shows the first round
done
(cd runs && "$python" ranges.py > ranges.txt)
