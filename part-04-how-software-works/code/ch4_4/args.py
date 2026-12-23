"""Prints the words that the shell has handed over, one pair of brackets for each."""

import sys

print(len(sys.argv) - 1, *(f"[{word}]" for word in sys.argv[1:]))
