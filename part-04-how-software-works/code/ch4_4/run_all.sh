#!/usr/bin/env bash
# Plays all sessions of this chapter, and writes what appears on the screen into the .out files.
# Usage: run_all.sh PYTHON FOLDER. Needs Docker, an image that was built with
# `docker build --tag linux-box .`, Python 3.15 with pytest, Rust, and Linux on an x86-64 processor.
set -euo pipefail
python=$1
folder=$2
here=$PWD
export CARGO_TARGET_DIR="$folder/target"
(cd tally && cargo build --quiet --release --locked &&
    cargo test --release --locked 2> /dev/null | grep '^test [a-z]' > tests.out)

box() { # one fresh machine for every session
    docker run --rm --init --hostname rides --volume "$here:/course:ro" \
        --volume "$folder/target/release/tally:/usr/local/bin/tally:ro" \
        --volume "$folder/target/release/naive:/usr/local/bin/naive:ro" \
        --volume "$folder/big.log:/tmp/big.log:ro" --workdir /course linux-box "$@"
}

[[ -f $folder/big.log ]] || "$python" make_log.py 3000000 > "$folder/big.log"
for session in first questions tools rights folders signals script words child disaster rescue \
    traps packages manners exercises; do
    (cd "$here" && box bash -c "cd && python3 /course/play.py /course/$session.txt") > "$session.out"
done
box bash -c 'cd && /course/strict.sh 2>&1' > strict.out
box python3 closed.py > closed.out
box shellcheck --format=gcc backup_bad.sh > shellcheck.out || true # it does find something
box shellcheck ./[!bc]*.sh backup.sh compress.sh
(cd "$folder" && "$python" -m pytest -q -p no:cacheprovider "$here/test_backup.py") |
    sed 's/ in .*//' > test_backup.out

docker compose up --detach 2> /dev/null
sleep 2
laptop() { docker compose exec -T laptop bash -c "cd && python3 /course/play.py /course/$1.txt"; }
laptop doors > doors.out
for round in 1 2 3 4; do
    laptop visits > visits.out
    grep '[0-9] seconds$' visits.out > "runs/visits_$round.txt"
    box python3 speeds.py /tmp/big.log > "runs/speeds_$round.txt"
    box python3 mixed.py > "runs/mixed_$round.txt"
done
laptop remote > remote.out # the last one, because it gives the server new keys
docker compose down 2> /dev/null
cp runs/speeds_4.txt speeds.out
cp runs/mixed_4.txt mixed.out
(cd runs && "$python" ranges.py > ranges.txt)
