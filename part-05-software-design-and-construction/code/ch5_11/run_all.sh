#!/bin/sh
# Runs everything. Nothing in this chapter depends on the clock.
# Arguments: Python 3.15 with pytest 9.2.0, and a folder for the compiler. It needs Rust, too.
# The tables in words/, aging/ and log/ are not made anew, see the README for this.
python=$1; out=$2
mkdir -p "$out"
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1 CARGO_TERM_COLOR=never

for name in words wishes fast sessions zoom when table first aging logs clara exercises; do
    "$python" $name.py > $name.out
done
{
    "$python" why.py
    "$python" why.py --check
    for ask in cents "map house" "--code rides/door.py"; do
        printf '\n$ python3.15 why.py %s\n' "$ask"
        # shellcheck disable=SC2086
        "$python" why.py $ask
    done
} > why.out
{ "$python" drift.py --from-memory; "$python" drift.py; } > drift.out
"$python" zoom.py Rides > rides.mmd
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out

cd cents
cargo test 2> /dev/null | grep "^test .*ok$" | sort > tests.out
cargo build -q
(cd ../refused && rustc --edition 2024 euros.rs --extern cents="$out/target/debug/libcents.rlib" \
    -o "$out/euros" 2> euros.out) # it is refused, and this is its purpose

# five copies: three in which somebody has forgotten something, and two that nobody notices
copy() { # name, the change, and a command of cargo. Each copy has its own folder for the compiler
    mkdir -p "$out/$1/src"
    cp Cargo.toml README.md "$out/$1/"
    sed "$2" src/lib.rs > "$out/$1/src/lib.rs"
    (cd "$out/$1" && CARGO_TARGET_DIR=target cargo $3 2>&1)
}
copy readme 's|{sign}{}.{:02} EUR|{sign}€{}.{:02}|' "test --doc" |
    grep -E "README.*FAILED|assertion|left:|right:" > ../refused/readme.out
copy link 's|Cents::from_euros`\]|Cents::from_text`]|' "doc --no-deps" |
    grep -A 5 "^error: unresolved" > ../refused/link.out
copy silent '/^    \/\/\//d' check | grep -A 5 "^error: missing" > ../refused/silent.out
copy number 's|compile_fail,E0308|compile_fail,E0277|' "test --doc" |
    grep "compile fail" > ../refused/number.out
copy typo '/compile_fail/,+1s|cents::Cents|cent::Cents|' "test --doc" |
    grep "compile fail" > ../refused/typo.out
cd ..

# The page of this chapter shows the result of this check, so the old result stays until the end.
# Without the old result, one block more is missing, see exercise 13.
"$python" honest.py ../../11-documenting-and-deciding.md . > "$out/honest.out" || true
cp "$out/honest.out" honest.out
