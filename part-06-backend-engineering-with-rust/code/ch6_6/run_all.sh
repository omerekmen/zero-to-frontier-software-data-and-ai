#!/bin/sh
# Runs everything, in about ten minutes. The times come from this computer, and will be others on yours.
# Argument: a folder for everything that is built. The folders ch6_1 to ch6_5 have to stand next to this one,
# because the house of Rides and its shelf come from there.
# It needs PostgreSQL 19 (PG_BIN says where its programs are, if they are not found), Rust 1.100 and uv,
# and for the other languages .NET 10, Java 25 and Maven.
# No program talks to a database that is already there. Each one makes its own, and it is gone afterwards.
out=${1:?a folder for everything that is built}
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never CARGO_TARGET_DIR="$out/rides" HOUSE_OUT="$out/stacks"
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 UV_PROJECT_ENVIRONMENT="$out/python"
uv sync -q --frozen
python="$out/python/bin/python"

(cd rides && cargo fmt --check && cargo clippy -q --locked --all-targets &&
    cargo build -q --locked --release --bins --examples)
"$python" shelf.py sh -c '
    cd rides
    cargo run -q --locked --release --example hotel far > hotel.far.out
    for name in signs hotel open middle trust size rush hold bells orders exercises; do
        cargo run -q --locked --release --example $name > $name.out
    done'
"$python" shelf.py sh -c 'cd rides && cargo test --locked -- --include-ignored 2> /dev/null' |
    grep "^test .*ok$" | sort > rides/tests.out
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out
for name in rails wish exercises; do
    "$python" $name.py > $name.out
done
"$python" stacks.py python dotnet java > stacks.out 2> /dev/null

export CARGO_TARGET_DIR="$out/orms"
(cd orms && cargo fmt --check && cargo clippy -q --locked --all-targets)
"$python" shelf.py sh -c 'cd orms && cargo run -q --locked --release --example count > count.out'
"$python" mistakes.py > mistakes.out
