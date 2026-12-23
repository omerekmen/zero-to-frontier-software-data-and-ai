#!/usr/bin/env bash
# Counts the floating-point instructions in each dot-product kernel of the simd program.
# A wrapper that only jumps to another function is followed to that function.
# Usage: ./asm.sh target/release/simd
bin=${1:-target/release/simd}
dump=$(objdump -d --no-show-raw-insn -C "$bin")
body_of() { echo "$dump" | awk -v f="<$1>:" 'index($0, f) {on=1; next} on && /^$/ {exit} on'; }
for name in naive lanes8 lanes32 avx2 avx512; do
  sym="simd::$name"
  for _ in 1 2 3; do  # follow up to three tail jumps
    body=$(body_of "$sym")
    target=$(echo "$body" | head -1 | grep -E "jmp +[0-9a-f]+ <" | sed -E 's/^[^<]*<(.*)>$/\1/')
    [ -z "$target" ] && break
    sym=$target
  done
  if [ -z "$(echo "$body" | grep -E "(add|mul)")" ]; then  # an indirect jump through the PLT
    case $name in
      naive) sym=ch2_8::kernels::dot_naive ;;
      avx2) sym=ch2_8::kernels::x86::dot_avx2 ;;
      avx512) sym=ch2_8::kernels::x86::dot_avx512 ;;
    esac
    body=$(body_of "$sym")
  fi
  counts=$(echo "$body" | grep -oE "\bv?(add|mul|fmadd[0-9]+)(ss|ps)\b" | sort | uniq -c | awk '{printf "%s %s, ", $2, $1}')
  regs=$(echo "$body" | grep -oE "%(x|y|z)mm" | sort | uniq -c | awk '{printf "%s %s, ", substr($2, 2), $1}')
  printf "%-12s %s| registers: %s\n" "$name" "$counts" "$regs"
done
