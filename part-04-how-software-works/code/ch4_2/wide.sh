#!/bin/sh
# One program, built twice: for every x86-64 processor, and only for those that know the larger
# registers of about 2013 and later. Argument: a folder for the results.
out=$1; mkdir -p "$out"
for level in x86-64 x86-64-v3; do
    rustc --edition 2024 -O -C target-cpu=$level -o "$out/$level" wide.rs
    printf '%-12s%s\n' $level "$("$out/$level")"
done
