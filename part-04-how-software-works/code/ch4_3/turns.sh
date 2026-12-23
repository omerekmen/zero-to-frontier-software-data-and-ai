#!/bin/sh
# Programs share the core 0. The numbers say how nice each of them is to the others. Arguments: the
# folder with the programs, and a folder for the tables that say who ran when.
for nice in "0 0 0" "0 5" "0 10" "0 19"; do
    taskset -c 0 "$1/slices" $nice
    mv slices.csv "$2/slices_$(echo $nice | tr ' ' _).csv"
done
