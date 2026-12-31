#!/bin/sh
# Runs everything, in about forty minutes. The times come from this computer, and will be others on yours.
# Argument: a folder for everything that is built. The folders ch6_1 to ch6_8 have to stand next to this one,
# and also part-04-how-software-works: the curve, the browser and the web server come from there.
# It needs PostgreSQL 19 (PG_BIN says where its programs are, if they are not found), Rust 1.100, uv, .NET 10,
# Java 25 with Maven, Chrome, and Docker on Linux for Redis.
# No program talks to a house that is already there. Each one opens its own, and it is gone afterwards.
out=${1:?a folder for everything that is built}
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never CARGO_TARGET_DIR="$out/rides"
export UV_PROJECT_ENVIRONMENT="$out/python" HOUSE_OUT="$out"
uv sync -q --frozen
python="$out/python/bin/python"
older="$(cd ../ch6_6 && pwd):$(cd ../ch6_4 && pwd)"

# By hand, and without any package.
for name in digits mistakes sealed vouch scenes argon thief exercises; do
    "$python" $name.py > $name.out
done
"$python" scenes.py enough > scenes.enough.out
"$python" scenes.py late riddle exact once state > scenes.state.out
"$python" thief.py 4 c > thief.4c.out
"$python" visit.py > visit.out
(cd finger && cargo fmt --check && CARGO_TARGET_DIR="$out/finger" cargo clippy -q --locked --release -- -D warnings &&
    CARGO_TARGET_DIR="$out/finger" cargo run -q --locked --release > ../finger.out)
PYTHONPATH="$older" "$python" rows.py > rows.out

# The house.
(cd rides && cargo fmt --check && cargo clippy -q --locked --workspace --all-targets &&
    cargo build -q --locked --release --workspace --bins --examples &&
    cargo run -q --locked --release -p rights > ../rights.out &&
    cargo run -q --locked --release -p secret --example guess > ../guess.out)
"$python" ../ch6_8/board.py env PYTHONPATH="$older" "$python" evening.py "$out/rides/release/examples/price" > price.out
"$python" ../ch6_8/board.py env PYTHONPATH="$older" "$python" come_in.py chrome > come_in.out
(cd rides && cargo test -q --locked --release -p secret -p rights -p porter 2> /dev/null) | grep "^test result" |
    awk '{ fine += $4; wrong += $6 } END { print fine, "tests in the crates are fine, and", wrong, "are not" }' > tests.out
"$python" ../ch6_8/board.py "$python" -m pytest -q -p no:cacheprovider --ignore test_boxes.py | sed 's/ in .*//' >> tests.out

# The same small door in three other stacks.
"$python" boxes.py > boxes.out
"$python" -m pytest -q -p no:cacheprovider test_boxes.py | sed 's/ in .*//' >> tests.out

# We leave one line out, and see which test notices it. This alone takes a quarter of an hour.
"$python" ../ch6_8/board.py "$python" missing.py > missing.out
rm -r "$CARGO_TARGET_DIR-missing"
