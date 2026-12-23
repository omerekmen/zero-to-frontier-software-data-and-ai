"""Chapter 2.3: what one step of a Python loop costs, against NumPy's inner loop."""

import dis
import sys
import timeit

import numpy as np


def sum_squares(xs: list[float]) -> float:
    total = 0.0
    for x in xs:
        total += x * x
    return total


def empty_loop(xs: list[float]) -> None:
    for _ in xs:
        pass


# 1. The bytecode the interpreter runs for every element
loop_ops = []
inside = False
for ins in dis.get_instructions(sum_squares):
    if ins.opname == "FOR_ITER":
        inside = True
    if inside:
        loop_ops.append(ins.opname)
    if ins.opname == "JUMP_BACKWARD":
        break
print(f"1. bytecode per element ({len(loop_ops)} instructions):", " ".join(loop_ops))

# 2. Measured cost per element
n = 1_000_000
a = np.random.default_rng(0).random(n)
xs = a.tolist()


def per_element_ns(stmt: str) -> float:
    timer = timeit.Timer(stmt, globals=globals())
    return min(timer.repeat(repeat=5, number=5)) / 5 / n * 1e9


t_empty = per_element_ns("empty_loop(xs)")
t_loop = per_element_ns("sum_squares(xs)")
t_dot = per_element_ns("np.dot(a, a)")
ghz = 2.3
print(
    f"2. empty loop      {t_empty:5.2f} ns per element = {t_empty * ghz:5.1f} cycles at {ghz} GHz"
)
print(f"   sum of squares  {t_loop:5.2f} ns per element = {t_loop * ghz:5.1f} cycles")
print(f"   np.dot          {t_dot:5.2f} ns per element = {t_dot * ghz:5.2f} cycles")

# 3. Memory per element
print(
    f"3. list: 8-byte pointer + {sys.getsizeof(1.5)}-byte float object = {8 + sys.getsizeof(1.5)} bytes per number"
)
print(
    f"   array: {a.itemsize} bytes per number, side by side ({a.nbytes / 1e6:.0f} MB for {n:,})"
)
