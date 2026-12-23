#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs with
# times. Arguments: Python 3.15 with pytest, and a folder for what the compiler writes. Needs
# Linux, Rust, ping, traceroute, netcat, tcpdump and the rights of the administrator.
# Takes about 20 minutes.
python=$1; out=$2; mkdir -p "$out" /run/netns /etc/netns; export CARGO_TARGET_DIR="$out/target"

# Every experiment has its own list of computers, so several of them can run side by side.
apart() {
    unshare --mount --net sh -c 'mount -t tmpfs none /run/netns &&
        mount -t tmpfs none /etc/netns && exec "$@"' sh "$python" "$@"
}

(cd postcards && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "::" | sort > tests.out)
R="$out/target/release"
"$python" -m pytest -q -p no:cacheprovider test_internet.py | sed 's/ in .*//' > test_internet.out
for name in subnets glued packet exercises; do "$python" $name.py > $name.out; done
"$R/windows" > windows.out
"$R/patience" > patience.out
rm -rf "$out/exercise" && cp -r postcards "$out/exercise" # the answer of exercise 10
(cd "$out/exercise" && patch -s -p0 < "$OLDPWD/exercise_10.patch" &&
    CARGO_TARGET_DIR="$out/target_10" cargo build -q --release --locked)
"$out/target_10/release/patience" > patience_10.out
for name in neighbours home stolen tools; do apart $name.py > $name.out; done

for round in 1 2 3 4; do # these two mostly wait
    apart cut.py > runs/cut_$round.txt &
    apart doors.py > runs/doors_$round.txt &
done
for round in 1 2 3 4; do
    for name in look ten visit stairs too_large ports lossy; do
        apart $name.py > runs/${name}_$round.txt
    done
    apart trace_all.py > runs/trace_$round.txt
    apart by_post.py "$R/post" > runs/by_post_$round.txt
    for name in stall unread; do "$python" $name.py > runs/${name}_$round.txt; done
    "$R/routes" > runs/routes_$round.txt
done
wait
for name in trace ten visit doors stairs lossy stall by_post too_large cut unread ports \
    routes; do
    cp runs/${name}_1.txt $name.out # the chapter shows the first round
done
cp runs/look_2.txt look.out # and here the second one
(cd runs && "$python" ranges.py > ranges.txt)
