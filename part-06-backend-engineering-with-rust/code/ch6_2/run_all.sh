#!/bin/sh
# Runs everything. The times come from this computer, and will be others on yours.
# Arguments: Python 3.15 with pytest 9.2.0, and a folder for the compiler and for the files of the day.
# The folder ch6_1 has to stand next to this one: five of its crates are used here.
python=$1; out=${2:?a folder for the compiler}
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never

cd street
export CARGO_TARGET_DIR="$out/street"
cargo fmt --check
cargo clippy -q --all-targets
cargo test 2> /dev/null | grep "^test .*ok$" | sort > tests.out
for name in crowd knocks trace sizes moved gap exercises; do
    cargo run -q --release --example $name > $name.out
done

cd ../refused # all four of them, and this is their purpose
export CARGO_TARGET_DIR="$out/refused"
for name in key borrowed carried forgotten; do
    cargo check -q --locked --bin $name 2>&1 | sed "s#/.*/tokio-1#.../tokio-1#; s#/rustc/[0-9a-f]*/#.../#" > $name.out
done

cd ../rides
export CARGO_TARGET_DIR="$out/rides"
cargo fmt --check
cargo clippy -q --locked --workspace --all-targets
cargo test --locked --workspace 2> /dev/null | grep "^test .*ok$" | sort > tests.out
for name in crowd amateur; do
    cargo run -q --release -p archive --example $name -- "$out/$name.log" > $name.out
done
for name in stops half_letter clerk locked_out heart greedy beds exercises; do
    cargo run -q --release --example $name > $name.out
done
cargo run -q --release --example burst -- "$out/burst" > burst.out

cd ..
export CARGO_TARGET_DIR="$out/python"
for name in talk strangers others exercises; do
    "$python" $name.py > $name.out
done
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out
