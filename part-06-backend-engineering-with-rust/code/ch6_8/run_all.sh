#!/bin/sh
# Runs everything, in about half an hour. The times come from this computer, and will be others on yours.
# Argument: a folder for everything that is built. The folders ch6_1 to ch6_7 have to stand next to this one,
# because the house of Rides, its shelf and its cloakroom come from there.
# It needs PostgreSQL 19 (PG_BIN says where its programs are, if they are not found), Rust 1.100 and uv, and
# Docker on Linux for Redis. It fetches 38 megabytes: one million real questions to a cache of Twitter.
# No program talks to a database that is already there. Each one makes its own, and it is gone afterwards.
out=${1:?a folder for everything that is built}
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never CARGO_TARGET_DIR="$out/rides"
export UV_PROJECT_ENVIRONMENT="$out/python" STREAMS="$out/streams"
uv sync -q --frozen
python="$out/python/bin/python"

"$python" trace.py "$STREAMS"
"$python" full.py "$STREAMS" > full.out
"$python" scenes.py real > scenes.out
for name in hotel old forget cars clusters town exercises; do
    "$python" $name.py > $name.out
done

(cd rides && cargo fmt --check && cargo clippy -q --locked --workspace --all-targets &&
    cargo build -q --locked --release --workspace --bins --examples)
"$python" ../ch6_6/shelf.py "$python" board.py sh -c '
    cd rides
    cargo run -q --locked --release --example room "$STREAMS/twitter.txt" "$STREAMS/guests.txt" > room.out
    for name in gone price patience rush cold bell; do
        cargo run -q --locked --release --example $name > $name.out
    done'
"$python" ../ch6_6/shelf.py "$python" board.py sh -c '
    cd rides && cargo test --locked --workspace -- --include-ignored 2> /dev/null' |
    grep "^test .*ok$" | sort > rides/tests.out
"$python" board.py "$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out

# We leave something out, and see which test notices it. This alone takes ten minutes.
"$python" ../ch6_6/shelf.py "$python" board.py "$python" missing.py > missing.out
rm -r "$CARGO_TARGET_DIR-missing"
