#!/bin/sh
# Runs everything. Nothing in this chapter depends on the clock.
# Arguments: Python 3.15 with pytest 9.2.0, and a folder for the compiler and for the real tasks.
# It needs Git and Rust, too. The tables in history/ are not made anew, see the README for this.
python=$1; out=$2
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never

for name in fourth_minute three_jobs one_line together door merge3 same_as_git morning stale \
    friday board order notes look batches people exercises; do
    "$python" $name.py > $name.out
done
"$python" estimates.py "$out/sip" > estimates.out
{
    for day in 2027-02-01 2027-03-01; do
        printf '$ python3.15 due.py %s\n' "$day"
        "$python" due.py "$day"
        printf '\n'
    done
} > due.out
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out

cd agreements
cargo fmt --check
CARGO_TARGET_DIR="$out/target" cargo clippy -q --all-targets
CARGO_TARGET_DIR="$out/target" cargo test 2> /dev/null | grep "^test .*ok$" | sort > tests.out
CARGO_TARGET_DIR="$out/target" cargo build -q
(cd ../refused && rustc --edition 2024 --crate-type lib hotel.rs -o "$out/hotel.rlib" \
    --extern prices="$out/target/debug/libprices.rlib" 2> hotel.out) # it is refused

# two copies in which somebody breaks an agreement. Each has its own folder for the compiler
copy() {
    mkdir -p "$out/$1"
    cp -R Cargo.toml Cargo.lock rust-toolchain.toml hotels prices "$out/$1/"
}
copy expect
sed 's|way.0 / 1000$|way.0 / 1000 - bonus(way)|' prices/src/lib.rs > "$out/expect/prices/src/lib.rs"
(cd "$out/expect" && CARGO_TARGET_DIR=target cargo check 2>&1) |
    grep -A 6 "^error: this" > ../refused/expect.out
copy todo
cat hotels/src/lib.rs ../refused/rooms.rs > "$out/todo/hotels/src/lib.rs"
(cd "$out/todo" && CARGO_TARGET_DIR=target cargo check -q && echo "cargo check: fine" &&
    CARGO_TARGET_DIR=target cargo clippy 2>&1 | grep -v Checking) |
    grep -A 4 "^cargo check\|^error: .todo" > ../refused/todo.out
