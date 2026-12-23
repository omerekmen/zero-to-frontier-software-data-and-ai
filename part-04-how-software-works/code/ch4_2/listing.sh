#!/bin/sh
# Shows the machine code that the compiler of Rust writes for fare.rs. The second part needs
#   rustup target add aarch64-unknown-linux-gnu        and llvm-objdump
# Argument: a folder for the results.
out=$1; mkdir -p "$out"
show() { grep -A 20 "<$1>:" | tail -n +2 | sed '/^$/,$d'; }
rustc --edition 2024 --crate-type lib -O --emit obj -o "$out/x86.o" fare.rs
rustc --edition 2024 --crate-type lib -O --emit obj --target aarch64-unknown-linux-gnu -o "$out/arm.o" fare.rs
echo "fare, x86-64:"; objdump -d -M intel "$out/x86.o" | show fare
echo "fare, ARM64:"; "${LLVM_OBJDUMP:-llvm-objdump}" -d "$out/arm.o" | show fare
echo "sum_to_100, x86-64:"; objdump -d -M intel "$out/x86.o" | show sum_to_100
