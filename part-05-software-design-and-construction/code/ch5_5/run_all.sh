#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of what does.
# Arguments: Python 3.15 with the packages of requirements.txt, and a folder for the compiler.
# mypy is not needed. The chapters 5.2, 5.3 and 5.4 must stand next to this one.
python=$1; out=$2
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1
export HYPOTHESIS_STORAGE_DIRECTORY="$out/hypothesis"
pytest="$python -m pytest -q --no-header -p no:cacheprovider"

for name in cents game corner search borders yes patched green flaky pairs exercises \
    ten_mistakes nets; do
    "$python" $name.py > $name.out
done
$pytest test_testing.py tests | sed 's/ in .*//' > test_testing.out

# What do the tests of the older chapters run through?
for look in lines chosen; do
    for chapter in "2 test_clean.py invoice.py" "3 test_principles.py parts/*.py" \
        "4 test_patterns.py week/*.py states.py"; do
        set -f; set -- $chapter; set +f
        number=$1; tests=$2; shift 2
        [ $look = chosen ] && set -- # it finds the programs by itself
        echo "chapter 5.$number"
        "$python" $look.py ../ch5_$number $tests "$@"
    done > $look.out
done

# These tests are red on purpose.
"$python" runner.py red/round_2.py > red/runner.out
"$python" runner.py --show red/round_2.py > red/rewritten.out
for name in round_2 round_3 monkey; do
    $pytest red/$name.py 2>&1 | grep -E "^E  |passed|failed" | sed 's/ in .*//' > red/$name.out
done

(cd fair && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "^test .*ok$" | sort > tests.out)
"$out/target/release/all" > fair/all.out 2> /dev/null
(cd refused && rustc --edition 2024 typo.rs -o "$out/typo" 2> typo.out) # must not compile

for round in 1 2 3 4; do
    "$python" times.py > runs/times_$round.txt
    "$python" patient.py > runs/patient_$round.txt
    "$out/target/release/all" 2> runs/all_$round.txt > /dev/null
done
cat runs/times_1.txt > times.out # the chapter shows the first round
cat runs/patient_1.txt > patient.out
(cd runs && "$python" ranges.py > ranges.txt)
