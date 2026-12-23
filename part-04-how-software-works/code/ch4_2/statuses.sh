#!/bin/sh
# Eight ways to end, and the number that a program leaves behind. Arguments: Python, and the folder
# in which cargo has built the crate machine.
python=$1; target=$2
try() { name=$1; shift; "$@" > /dev/null 2>&1; echo "$?  $name"; }
try "Python: all went well" "$python" -c "print(610)"
try "Python: a division by zero" "$python" -c "1 / 0"
try "Rust: a panic, because a number was too large" "$target/debug/overflow"
try "a program meets an instruction that it does not know" sh -c 'kill -ILL $$'
try "Rust: the stack is full" "$target/release/places" deep
try "somebody ends a program by force" sh -c 'kill -KILL $$'
try "Python reads the address 0" "$python" -c "import ctypes; ctypes.string_at(0)"
try "somebody asks a program to end" sh -c 'kill -TERM $$'
