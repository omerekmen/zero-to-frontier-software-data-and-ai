#!/bin/sh
# Runs everything. Nothing in this chapter depends on the clock.
# Arguments: Python 3.15 with pytest 9.2.0 and mypy 2.4.1, and a folder for the compiler, for the broken
# programs, and for the two tables of METR. The tables in history/ are not made anew, see the README for this.
python=$1; out=$2
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never

(cd sieves && "$python" break_it.py "$out/broken" && "$python" held.py > held.out)
for name in exam loop gate stranger names desk who steps worth hidden exercises; do
    "$python" $name.py > $name.out
done
for name in long_tasks sixteen drafts; do
    "$python" $name.py "$out/metr" > $name.out
done
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out

cd keys
cargo fmt --check
CARGO_TARGET_DIR="$out/target" cargo clippy -q --all-targets
CARGO_TARGET_DIR="$out/target" cargo test 2> /dev/null | grep "^test .*ok$" | sort > tests.out
CARGO_TARGET_DIR="$out/target" cargo build -q
cd ../refused
for name in thief twice; do # both are refused
    rustc --edition 2024 $name.rs -o "$out/$name" --extern keys="$out/target/debug/libkeys.rlib" 2> $name.out
done

# a copy with a new wish, and without a rule for it
mkdir -p "$out/mail"
cp -R ../keys/Cargo.toml ../keys/rust-toolchain.toml ../keys/src "$out/mail/"
sed 's|^    Run(String),|    Run(String),\n    /// Send a mail.\n    Mail(String),|' ../keys/src/lib.rs \
    > "$out/mail/src/lib.rs"
(cd "$out/mail" && CARGO_TARGET_DIR=target cargo check 2>&1) | grep -A 5 "^error\[E0004\]" | head -6 > mail.out
