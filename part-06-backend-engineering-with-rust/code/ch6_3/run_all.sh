#!/bin/sh
# Runs everything, in about 50 minutes. The times come from this computer, and will be others on yours.
# Arguments: Python 3.15 with pytest 9.2.0, and a folder for everything that is built.
# The folders ch6_1 and ch6_2 have to stand next to this one: the office of Rides comes from there.
# It also needs taskset, valgrind and strace, and for the other languages uv, .NET 10, Java 25 and Maven.
python=$1; out=${2:?a folder for everything that is built}
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never CARGO_TARGET_DIR="$out/rust" HOUSE_OUT="$out/stacks"
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1

(cd others && cargo fmt --check && cargo clippy -q --locked --workspace)
cd rides
cargo fmt --check
cargo clippy -q --locked --workspace --all-targets
cargo test --locked --workspace 2> /dev/null | grep "^test .*ok$" | sort > tests.out
cargo run -q --release --locked -p with_actix --example forgotten > forgotten.out
cd ..

for name in pieces talk two_readers doubtful strangers exercises; do
    "$python" $name.py > $name.out
done
DOORS="fastapi aspnet spring" "$python" -m pytest -q -p no:cacheprovider test_doors.py | sed 's/ in .*//' > tests.out
(cd stacks/python && "$HOUSE_OUT/python/bin/python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out)
(cd stacks/dotnet && dotnet run --project tests -c Release --artifacts-path "$HOUSE_OUT/dotnet" -- -noColor |
    grep Total | sed 's/, Time.*//; s/^ *//' > tests.out)
(cd stacks/java && mvn -B "-Dout=$HOUSE_OUT/java" package 2> /dev/null |
    grep "Tests run" | tail -1 | sed 's/^.INFO. //' > tests.out)

for part in packages price paths traps boxes envelopes counted small_counted no idle evening calm heavy languages small speed; do
    "$python" measure.py $part > measure.$part.out
done
