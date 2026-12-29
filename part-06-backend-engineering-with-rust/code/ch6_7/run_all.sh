#!/bin/sh
# Runs everything, in about five minutes. The times come from this computer, and will be others on yours.
# Argument: a folder for everything that is built. The folder ch6_5 has to stand next to this one,
# because the year of Rides comes from there.
# It needs PostgreSQL 19 (PG_BIN says where its programs are, if they are not found), Rust 1.100 and uv.
# With the word `others` behind the folder, it also asks Redis, MongoDB, Cassandra and Neo4j. For them it
# needs Docker on Linux, four minutes more, and 3.3 gigabytes of room for their images.
# No program talks to a database that is already there. Each one makes its own, and it is gone afterwards.
out=${1:?a folder for everything that is built}
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never CARGO_TARGET_DIR="$out/shelves"
export UV_PROJECT_ENVIRONMENT="$out/python"
uv sync -q --frozen
python="$out/python/bin/python"

"$python" notes.py "$out/notes"
"$python" rings.py "$out/notes/uses.txt"
(
    cd shelves
    cargo fmt --check && cargo clippy -q --locked --all-targets
    cargo test --locked 2> /dev/null | grep "^test .*ok$" | sort > tests.out
    for name in coats trails queue curves useless; do
        cargo run -q --locked --release --example $name > $name.out
    done
    cargo run -q --locked --release --example guests "$out/notes" > guests.out
    cargo run -q --locked --release --example ring "$out/notes/uses.txt" > ring.out
)
for name in notes cards search folders trails clock two_truths six exercises; do
    "$python" $name.py > $name.out
done
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out

if [ "$2" = others ]; then
    for name in cloakroom rings; do
        "$python" $name.py > $name.out
    done
    "$python" folders.py mongo > folders.js.out
    "$python" trails.py cassandra > trails.cql.out
fi
