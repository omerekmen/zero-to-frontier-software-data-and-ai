#!/bin/sh
# Runs everything. The times come from this computer, and will be others on yours.
# Arguments: Python 3.15 with pytest 9.2.0, and a folder for the compiler and for the files of the day.
# real/crates_io.json is not made anew: see the README for this.
python=$1; out=${2:?a folder for the compiler}
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never CARGO_TARGET_DIR="$out/target"

for name in automat plan walls talk life exercises real/measure; do
    "$python" $name.py > $name.out
done
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out

cd rides
cargo fmt --check
cargo clippy -q --workspace --all-targets
cargo test --workspace 2> /dev/null | grep "^test .*ok$" | sort > tests.out
cargo run -q --release -p rides --example half_second -- "$out/half.log" > half_second.out
cargo run -q --release -p kept --example truck -- "$out/truck.log" > truck.out

# the evening by hand, as it stands in the chapter
rm -rf "$out/evening"
cp -R ../evening "$out/evening"
cargo build -q --release
"$out/target/release/rides" server "$out/evening" 8080 12 > "$out/server.log" &
server=$!
sleep 1
{
    curl -s -H 'authorization: Bearer ana-17' localhost:8080/things
    echo
    curl -s -X POST -H 'authorization: Bearer ana-17' localhost:8080/things/3/bring
    echo
} > by_hand.out
kill "$server"
