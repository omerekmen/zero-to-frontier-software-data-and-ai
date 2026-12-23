#!/bin/sh
# How many machine instructions does one price need? Valgrind counts them: once for 20,000 prices,
# once for 120,000. The difference, divided by 100,000, is one price. Arguments: Python, and the
# folder with the program speeds.
test -x "$2/speeds" || { echo "build the crate first: cargo build --release"; exit 1; }
count() { valgrind --tool=callgrind --callgrind-out-file=/dev/null "$@" 2>&1 | sed -n 's/.*Collected : //p'; }
price() { few=$(count "$@" 20000); many=$(count "$@" 120000); echo $(((many - few) / 100000)); }
echo "machine code:               $(price "$2/speeds" 2)"
echo "orders for a small machine: $(price "$2/speeds" 1)"
echo "walk through the tree:      $(price "$2/speeds" 0)"
echo "Python:                     $(price "$1" speeds.py)"
