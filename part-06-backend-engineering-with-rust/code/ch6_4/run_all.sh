#!/bin/sh
# Runs everything, in about twenty minutes. The times come from this computer, and will be others on yours.
# Argument: a folder for everything that is built. The folders ch6_1, ch6_2 and ch6_3 have to stand next to
# this one, because the office and the desk of Rides come from there. The guard of chapter 5.10 is needed, too.
# It needs Rust 1.100 and uv, for the other languages .NET 10, Java 25 and Maven, and taskset.
out=${1:?a folder for everything that is built}
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never CARGO_TARGET_DIR="$out/rust" HOUSE_OUT="$out/stacks"
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 UV_PROJECT_ENVIRONMENT="$HOUSE_OUT/python"
(cd stacks/python && uv sync -q --frozen)
python="$HOUSE_OUT/python/bin/python"

(cd others && cargo fmt --check && cargo clippy -q --locked --workspace)
cd rides
cargo fmt --check
cargo clippy -q --locked --workspace --all-targets
cargo test --locked --workspace 2> /dev/null | grep "^test .*ok$" | sort > tests.out
cd ..

for name in talk pieces frames strangers readers contract changes exercises; do
    "$python" $name.py > $name.out 2> /dev/null
done
"$python" readers.py exact > readers.exact.out 2> /dev/null
"$python" contract.py fastapi aspnet spring > contract.stacks.out 2> /dev/null
LAX=1 "$python" contract.py fastapi aspnet spring > contract.lax.out 2> /dev/null
HOUSES="fastapi aspnet spring" "$python" -m pytest -q -p no:cacheprovider test_houses.py test_promise.py |
    sed 's/ in .*//' > tests.out
(cd stacks/python && "$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out)
(cd stacks/dotnet && dotnet run --project tests -c Release --artifacts-path "$HOUSE_OUT/dotnet" -- -noColor |
    grep Total | sed 's/, Time.*//; s/^ *//' > tests.out)
(cd stacks/java && mvn -B "-Dout=$HOUSE_OUT/java" package 2> /dev/null |
    grep "Tests run" | tail -1 | sed 's/^.INFO. //' > tests.out)

for part in packages signs packed work listeners asleep; do
    "$python" measure.py $part > measure.$part.out 2> /dev/null
done
