"""Which addresses ask most often? Puts this question to a large log in five ways.

Usage: python3 speeds.py LOG"""

import subprocess
import sys
import time

WAYS = {
    "sort, uniq, sort": "cut -d ' ' -f 2 {log} | sort | uniq -c | sort -rn | head -n 3",
    "the same, GNU sort": "cut -d ' ' -f 2 {log} | gnusort | uniq -c | gnusort -rn | head -n 3",
    "awk": "awk '{{ n[$2]++ }} END {{ for (a in n) print n[a], a }}' {log} | sort -rn | head -n 3",
    "Python": "python3 count.py {log}",
    "cut and tally": "cut -d ' ' -f 2 {log} | tally -n 3",
}

log = sys.argv[1]
answers = set()
for name, command in WAYS.items():
    start = time.perf_counter()
    answer = subprocess.check_output(["bash", "-c", command.format(log=log)])
    print(f"{name:20} {time.perf_counter() - start:5.2f} s")
    answers.add(" ".join(answer.decode().split()))
assert len(answers) == 1, answers
print("All five say:", *answers)
