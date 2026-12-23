#!/usr/bin/env bash
# Compiles each program in errors/ against the crate's release dependencies; each must fail.
# Run from rust/ch2_8. Where Cargo keeps compiled libraries is internal to Cargo (Cargo 1.100
# changed it), so the script asks Cargo for the paths instead of assuming target/release/deps.
flags=$(cargo build --release --message-format=json 2>/dev/null | python3 -c '
import json, os, sys
dirs, ext = set(), []
for line in sys.stdin:
    m = json.loads(line)
    if m.get("reason") != "compiler-artifact":
        continue
    for f in m["filenames"]:
        if f.endswith((".rlib", ".so")):  # .so: proc-macro crates such as paste
            dirs.add(os.path.dirname(f))
            name = m["target"]["name"]
            if name in ("ndarray", "nalgebra", "rayon") and f.endswith(".rlib"):
                ext.append("--extern " + name + "=" + f)
print(" ".join(["-L dependency=" + d for d in sorted(dirs)] + ext))
')
for f in errors/e*.rs; do
  echo "== $f"
  # shellcheck disable=SC2086  # $flags is a list of separate arguments
  rustc --edition 2024 --crate-type bin $flags -o /tmp/ch2_8_error "$f" 2>&1 && echo "UNEXPECTED: compiled"
done
