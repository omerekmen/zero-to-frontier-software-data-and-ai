"""What the answers to the exercises 3, 4 and 8 say. Needs the saved outputs of this folder."""

from pathlib import Path

import tiny


def quiet(memory: list[int], price: int) -> str:
    """Runs a program of the tiny computer, and stops it after 1,000 steps."""

    def stop_after(*words: object) -> None:
        if str(words[0]).split()[0] == "1000":
            raise TimeoutError

    tiny.print = stop_after  # type: ignore[attr-defined]
    try:
        return f"{tiny.run(memory)} steps, {memory[price]} cents"
    except TimeoutError:
        return f"still running after 1000 steps, {memory[price]} cents so far"


old = tiny.MEMORY.copy()
old[22] = 0
print("3. No kilometres:      ", quiet(old, 20))
new = [
    *(1, 26),  #  0: load the kilometres that are left
    *(5, 6),  #  2: some are left: continue at box 6
    *(6, 0),  #  4: none are left: stop
    *(1, 24),  #  6: load the price
    *(2, 25),  #  8: add the price of one kilometre
    *(3, 24),  # 10: store the price
    *(1, 26),  # 12: load the kilometres
    *(4, 27),  # 14: subtract one
    *(3, 26),  # 16: store them
    *(1, 27),  # 18: load the number one, which is never zero
    *(5, 0),  # 20: so this always goes back to box 0
    *(0, 0),  # 22: empty
    *(325, 95, 0, 1),  # 24: the price, one kilometre, the kilometres, the number one
]
for km in (0, 3):
    memory = [*new[:26], km, *new[27:]]
    print(f"   Repaired, {km} km:      ", quiet(memory, 24))

far = tiny.MEMORY.copy()
far[22] = 100
print("4. A hundred kilometres:", quiet(far, 20))

times = Path("speeds.out").read_text().splitlines()
counts = [int(line.split()[-1]) for line in Path("count.out").read_text().splitlines()]
tick = float(Path("latency.out").read_text().split()[2])
machine, python = float(times[2].split()[-2]), float(times[6].split()[-2])
print(f"8. Machine code: {counts[0]} instructions in {machine / tick:.1f} ticks")
print(f"   Python:       {counts[3]} instructions in {python / tick:.0f} ticks")
