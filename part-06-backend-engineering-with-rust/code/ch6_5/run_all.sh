#!/bin/sh
# Runs everything, in about five minutes. The times come from this computer, and will be others on yours.
# Argument: a folder for everything that is built.
# It needs PostgreSQL 19 (PG_BIN says where its programs are, if they are not found), Rust 1.100 and uv.
# No program talks to a database that is already there. Each one makes its own, and it is gone afterwards.
out=${1:?a folder for everything that is built}
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never CARGO_TARGET_DIR="$out/small"
export UV_PROJECT_ENVIRONMENT="$out/python"
uv sync -q --frozen
python="$out/python/bin/python"

cd small
cargo fmt --check
cargo clippy -q --locked --all-targets
cargo test --locked --release 2> /dev/null | grep "^test .*ok$" | sort > tests.out
for name in tree stops orders; do
    cargo run -q --locked --release --example $name > $name.out
done
cargo run -q --locked --release --example orders ../orders.exercises.txt > orders.exercises.out
cargo run -q --locked --release --example orders ../orders.txt every |
    grep "^ReadCommitted" | head -20 > orders.two.out
cd ..

for name in walk clara algebra written versions fractions guesses lists crash promise waiting gap all_orders exercises; do
    "$python" $name.py > $name.out
done
"$python" plans.py whole > plans.out
"$python" own.py < first.sql > first.out 2>&1
"$python" own.py < tree.sql > tree.out 2>&1
"$python" own.py < busy.sql > busy.out 2>&1
"$python" own.py < more.sql > more.out 2>&1
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out
