# 2.1 Programming from zero

[Contents](../README.md) · [Part II](README.md) · [2.2 Python for ML →](02-python-for-ml.md) · [Code](code/)

A program is a list of exact instructions that a computer carries out in order. This chapter teaches enough Python to write one: values and the names that point at them, decisions and loops, functions, and how to read the error message when something breaks. It ends with a 65-line program that learns the Celsius-to-Fahrenheit rule from six examples, which is machine learning in miniature.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | All of them, in order | Write, run and fix a short Python program; read a traceback; follow a training loop written in plain code |
| L2 and up | Reading errors and A first learning program | Check the habits that 2.2 builds on, and see the gradient descent of Part I 1.9 with nothing hidden |

**Prerequisites.** None. You need a computer with Python 3.11 or later, and the first layer shows how to check. The last layer uses the mean squared error from Part I 1.1; the derivatives behind it come from 1.4, but the program can be followed without them.

## [L1] What a program is

A computer does exactly what an instruction says, nothing more and nothing less. A program is a text file of instructions written in a language that people can read. Python is run by a program called the *interpreter*, which reads your file and carries out each line in turn, from top to bottom.

Under the hood, the standard interpreter, CPython, first translates the file into a compact form called *bytecode* and then runs that. You never see this step, but it explains a fact chapter [2.3](03-numpy-and-vectorization.md) builds on: every Python line costs the interpreter some bookkeeping, so a loop of a million simple lines is slow.

### Check that Python is installed

Open a terminal: Terminal on macOS, PowerShell on Windows, any shell on Linux. Type this and press Enter:

```text
python3 --version
```

On Windows the command may be `python` or `py` instead. You should see a line such as `Python 3.15.2`. If you see an error or a version older than 3.11, install a current one from [python.org/downloads](https://www.python.org/downloads/), which listed Python 3.15.2 as the latest release on the date of this chapter. The listings here were tested on 3.13.18 and print identical output on 3.11.15 and 3.14.6.

### Two ways to run Python

**The interactive shell.** Type `python3` on its own. The prompt changes to `>>>`, and each line you type runs as soon as you press Enter, with its result printed below:

```text
>>> 2 + 3
5
>>> "ml" * 3
'mlmlml'
>>> len("machine learning")
16
```

The shell is for trying one idea at a time. Since Python 3.13 it colours its output, lets you edit several lines at once, and leaves when you type `exit`.

**A script.** Real programs live in files. Put this one line in a file named `hello.py`:

```python
print("Hello, machine learning")
```

Then run it from the terminal, in the folder where the file is:

```text
python3 hello.py
```

The terminal shows `Hello, machine learning`. `print` is a built-in function that writes its inputs to the screen, separated by spaces, followed by a new line. Anything after a `#` on a line is a *comment*: the interpreter skips it, and people read it.

## [L1] Values, types and names

Every piece of data in a program is a *value*, and every value has a *type*, which decides what you can do with it. Seven types cover almost everything in this chapter; `type(v)` tells you which one a value has.

| Type | Holds | Example | Typical ML use |
| --- | --- | --- | --- |
| `int` | Whole numbers of any size | `42`, `2 ** 100` | Counts, indices, epochs |
| `float` | Decimal numbers, about 16 significant digits | `3.5`, `1e-4` | Weights, losses, learning rates |
| `str` | Text | `"hello"` | Labels, file paths, tokens |
| `bool` | `True` or `False` | `3 > 2` | Flags, results of comparisons |
| `NoneType` | The single value `None`, meaning nothing here | `None` | A setting left unset |
| `list` | An ordered sequence you can change | `[1, 2, 3]` | Rows of a dataset, a history of losses |
| `dict` | A lookup table from keys to values | `{"lr": 0.01}` | Settings, word counts |

### Arithmetic

`/` always gives a float, so `7 / 2` is `3.5`. `//` divides and rounds down (`7 // 2` is `3`), `%` gives the remainder (`7 % 2` is `1`), and `**` raises to a power. Python integers never overflow: `2 ** 100` prints all 31 digits exactly.

Floats are approximate. `0.1 + 0.2` prints `0.30000000000000004`, so `0.1 + 0.2 == 0.3` is `False`. The cause is that 0.1 has no exact binary form (Part I 1.12). Compare floats with a tolerance instead, as in `abs(a - b) < 1e-9` or `math.isclose(a, b)`.

### Names point at values

`=` does not copy a value into a box called `a`. It attaches the name `a` to a value that lives somewhere in memory, and several names can be attached to one value.

```python
a = [1, 2]
b = a        # a second name for the same list
c = [1, 2]   # a different list with equal contents
b.append(3)  # change the list through the name b
```

![Assignment attaches a name to a value; it never copies the value. Names and values at the end of section 3 of ch2_1_basics.py](images/01-1-assignment-attaches-a-name-to-a.png)

*Names and values at the end of section 3 of ch2\_1\_basics.py*

After these lines `a` is `[1, 2, 3]` as well, because `a` and `b` name one list. Two operators tell the cases apart: `==` asks whether two values have equal contents, and `is` asks whether two names point at the same value.

Numbers and strings can never be changed in place; they are *immutable*. `y = y + 1` builds a new number and moves the name `y` to it, so `x` keeps naming 10. Lists and dictionaries are *mutable*, and changing one through any name changes it for all its names. The same idea returns in 2.3, where slicing a NumPy array gives a second view of the same memory rather than a copy.

### Indexing

Lists count from 0: `scores[0]` is the first item and `scores[-1]` the last. A slice such as `scores[1:3]` takes items 1 and 2, stopping before 3. A dictionary is indexed by key, as in `settings["lr"]`. Asking for a position or key that does not exist raises an error, which the Reading errors layer shows how to read.

## [L1] Control flow

A program runs from top to bottom unless a statement says otherwise. Three statements say otherwise: `if` chooses between blocks, and `for` and `while` repeat one.

### if: choose

```python
if score >= 0.9:
    label = "excellent"
elif score >= 0.7:
    label = "good"
else:
    label = "needs work"
```

Python tests each condition in turn and runs the block under the first one that is `True`; `else` catches everything left. A colon ends each condition, and the indented lines below it form its block. Indentation is part of the language, not decoration: the convention is four spaces per level, and a line indented inconsistently raises `IndentationError`.

Conditions are built from comparisons (`==`, `!=`, `<`, `<=`, `>`, `>=`) joined with `and`, `or` and `not`. Note that `=` gives a name to a value while `==` compares two values.

### for: repeat over a collection

`for score in [0.95, 0.72, 0.40]:` runs its block three times, with `score` naming each item in turn; the script prints excellent, good and needs work. `range(n)` produces the whole numbers 0 to n − 1, so `for epoch in range(3):` runs with `epoch` equal to 0, 1 and 2. Every training loop in this series is a `for` loop over epochs or batches.

### while: repeat until a condition fails

```python
total = 0
n = 0
while total < 100:
    n = n + 1
    total = total + n
```

The block repeats as long as `total < 100` holds and stops at n = 14, where the total first reaches 105. A `while` loop whose condition never turns `False` runs forever; press Ctrl-C in the terminal to stop it.

Two statements change a loop from inside: `break` leaves it at once, and `continue` skips to the next round. The learning program at the end of this chapter uses `break` to stop when its error grows out of control.

## [L1] Functions

A *function* gives a name to a piece of work, so it is written once and used many times.

```python
def mean(numbers):
    """Return the average of a non-empty list of numbers."""
    return sum(numbers) / len(numbers)
```

- `def` starts the definition, `mean` is the function's name, and `numbers` is its *parameter*: a name attached to whatever value the caller passes in.
- The text in triple quotes is a *docstring*. `help(mean)` prints it, so it is where you say what the function does.
- `return` hands a value back and ends the call. A function that never reaches a `return` gives back `None`.

The call `mean([2, 4, 9])` attaches `numbers` to the list `[2, 4, 9]`, runs the body and gives back `5.0`. Functions are built from other functions:

```python
def mse(predictions, targets):
    """Return the mean squared error between two equal-length lists."""
    squared_errors = []
    for p, t in zip(predictions, targets):
        squared_errors.append((p - t) ** 2)
    return mean(squared_errors)
```

`zip` walks two lists side by side, pairing first with first and second with second. `mse([1, 2, 3], [1, 2, 5])` squares the mistakes 0, 0 and 2 and averages them: 4 / 3 = 1.333…, the mean squared error of Part I 1.1.

Names created inside a function, here `squared_errors`, `p` and `t`, exist only while the call runs; they are *local*. A function can read names defined outside it, but assigning to a name inside a function creates a new local name. The safe habit is to pass everything a function needs as parameters and get everything it produces back through `return`.

A parameter can have a default, as in `def train(learning_rate, steps, report_at, log_file=None)` in the learning program below; a caller who leaves `log_file` out gets `None`. A caller can also name the arguments, as in `train(learning_rate=0.001, steps=100, report_at={100})`, which makes a long call easier to read.

### Built-in functions you will use every day

| Function | Does | Example → result |
| --- | --- | --- |
| `len` | Counts items | `len([4, 8, 15])` → `3` |
| `sum`, `min`, `max` | Adds, finds the smallest or largest | `max([0.2, 0.9, 0.4])` → `0.9` |
| `abs`, `round` | Absolute value, rounding | `round(3.14159, 2)` → `3.14` |
| `sorted` | Returns a sorted copy | `sorted([3, 1, 2])` → `[1, 2, 3]` |
| `enumerate` | Pairs each item with its position | `enumerate(["cat", "dog"])` → `(0, 'cat')`, `(1, 'dog')` |
| `zip` | Pairs items of two sequences | `zip([1, 2], ["a", "b"])` → `(1, 'a')`, `(2, 'b')` |
| `int`, `float`, `str` | Convert between types | `float("1e-3")` → `0.001` |
| `type`, `help` | Inspect a value | `type(3.5)` → `<class 'float'>` |

## [L1] Reading errors

When Python cannot carry out a line, it stops and prints a *traceback*: the error, where it happened, and the chain of calls that led there. Beginners tend to skip it; experienced programmers read it first, because it usually names the bug. Here is a 15-line program with a typo, `ch2_1_traceback.py`:

```python
"""Chapter 2.1: a program with a bug, to practise reading a traceback."""


def average(numbers):
    total = 0
    for x in numbers:
        total = total + x
    return totl / len(numbers)  # typo: totl should be total


def report(name, scores):
    print(name, "averaged", average(scores))


report("model A", [0.91, 0.88, 0.93])
```

Running it prints this and stops (the paths show where the file sat on the test machine):

```text
Traceback (most recent call last):
  File "/home/claude/part2/python/ch2_1_traceback.py", line 15, in <module>
    report("model A", [0.91, 0.88, 0.93])
    ~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/claude/part2/python/ch2_1_traceback.py", line 12, in report
    print(name, "averaged", average(scores))
                            ~~~~~~~^^^^^^^^
  File "/home/claude/part2/python/ch2_1_traceback.py", line 8, in average
    return totl / len(numbers)  # typo: totl should be total
           ^^^^
NameError: name 'totl' is not defined. Did you mean: 'total'?
```

### Reading it

1. **Start at the last line.** It gives the error's type, `NameError`, and its message. Here Python even suggests the fix, `total`.
2. **Then read the frames.** Each `File …, line …, in …` entry is one call that was running. “Most recent call last” means the list runs from the outermost call down to the line that failed: line 15 called `report`, line 12 inside `report` called `average`, and line 8 inside `average` failed.
3. **Look at the markers.** The `^^^^` under `totl` points at the exact expression that failed. Python 3.11 and later print these markers; Python 3.10 shows only the line.
4. **Fix the deepest line that is your own code.** In longer programs the last frames are often inside a library; the bug is usually in the last frame that belongs to you, where you passed the library something it could not use.

### The errors you will meet most

The last section of `ch2_1_basics.py` triggers seven of these on purpose, catches each with `try` and `except`, and prints its message; the `NameError` comes from the program above. The table quotes those printed messages.

| Error | Usual cause | Message Python prints | First thing to check |
| --- | --- | --- | --- |
| `NameError` | A misspelled name, or one used before it is assigned | `name 'totl' is not defined` | Spelling, and whether the assignment ran first |
| `TypeError` | An operation on the wrong type | `can only concatenate str (not "int") to str` | `type()` of each value involved |
| `ValueError` | The right type with an unusable value | `invalid literal for int() with base 10: 'three'` | What the value actually contains |
| `IndexError` | A position past the end of a list | `list index out of range` | `len()` of the list; positions start at 0 |
| `KeyError` | A dictionary key that is not there | `'epochs'` | Spelling of the key; `d.get(key, default)` avoids the error |
| `ZeroDivisionError` | Dividing by zero | `division by zero` | Where the divisor came from, such as an empty list |
| `AttributeError` | A method or field the value does not have | `'list' object has no attribute 'lenght'` | Spelling, and the value's type |
| `IndentationError` | A line indented out of step with its block | `unexpected indent` | Spaces at the start of the line named |

When the message is not enough, add `print(...)` lines just before the failing line to see the values involved, or `assert` a condition you believe is true, such as `assert len(numbers) > 0`. An `assert` that fails stops the program at the first point where your belief is wrong, which is closer to the bug than wherever the damage finally shows.

## [L1] Python

The script `ch2_1_basics.py` runs every example in this chapter except the learning program, in the order the layers present them. Save it and run `python3 ch2_1_basics.py`, then change a line and run it again to see what moves.

```python
"""Chapter 2.1: values, names, control flow and functions in plain Python."""

# 1. Every value has a type
print("1. Values and types")
for value in [42, 3.5, "hello", True, None, [1, 2, 3], {"lr": 0.01}]:
    print(f"   {value!r:>13} is a {type(value).__name__}")

# 2. Arithmetic, including two surprises
print("2. Arithmetic")
print("   7 / 2    =", 7 / 2)
print("   7 // 2   =", 7 // 2)
print("   7 % 2    =", 7 % 2)
print("   2 ** 10  =", 2**10)
print("   2 ** 100 =", 2**100)
print("   0.1 + 0.2 =", 0.1 + 0.2)
print("   0.1 + 0.2 == 0.3:", 0.1 + 0.2 == 0.3)
print("   abs((0.1 + 0.2) - 0.3) < 1e-9:", abs((0.1 + 0.2) - 0.3) < 1e-9)

# 3. A name points at a value; it is not a box that holds one
print("3. Names and values")
a = [1, 2]
b = a  # b is a second name for the same list
c = [1, 2]  # c is a different list that happens to be equal
b.append(3)
print("   a =", a, " b =", b, " c =", c)
print("   a == c:", a == c, "  a is b:", a is b, "  a is c:", a is c)
x = 10
y = x
y = y + 1  # builds a new number 11 and moves the name y to it
print("   x =", x, " y =", y)

# 4. Control flow: choose with if, repeat with for and while
print("4. Control flow")
for score in [0.95, 0.72, 0.40]:
    if score >= 0.9:
        label = "excellent"
    elif score >= 0.7:
        label = "good"
    else:
        label = "needs work"
    print(f"   score {score:.2f}: {label}")

total = 0
n = 0
while total < 100:
    n = n + 1
    total = total + n
print(f"   1 + 2 + ... + {n} = {total}, the first such sum to reach 100")


# 5. Functions: name a piece of work once, use it many times
def mean(numbers):
    """Return the average of a non-empty list of numbers."""
    return sum(numbers) / len(numbers)


def mse(predictions, targets):
    """Return the mean squared error between two equal-length lists."""
    squared_errors = []
    for p, t in zip(predictions, targets):
        squared_errors.append((p - t) ** 2)
    return mean(squared_errors)


print("5. Functions")
print("   mean([2, 4, 9]) =", mean([2, 4, 9]))
print("   mse([1, 2, 3], [1, 2, 5]) =", mse([1, 2, 3], [1, 2, 5]))

# 6. Errors: catch one, read its type and message, carry on
print("6. Errors")
try:
    ratio = 1 / 0
except ZeroDivisionError as err:
    print("   ZeroDivisionError:", err)
scores = [10, 20, 30]
try:
    fourth = scores[3]
except IndexError as err:
    print("   IndexError:", err)
settings = {"lr": 0.01}
try:
    epochs = settings["epochs"]
except KeyError as err:
    print("   KeyError:", err)
try:
    text = "3" + 4
except TypeError as err:
    print("   TypeError:", err)
try:
    number = int("three")
except ValueError as err:
    print("   ValueError:", err)
try:
    size = scores.lenght
except AttributeError as err:
    print("   AttributeError:", err)
try:
    compile("if True:\n    x = 1\n      y = 2\n", "demo", "exec")
except IndentationError as err:
    print("   IndentationError:", err.msg)
```

Output:

```text
1. Values and types
              42 is a int
             3.5 is a float
         'hello' is a str
            True is a bool
            None is a NoneType
       [1, 2, 3] is a list
    {'lr': 0.01} is a dict
2. Arithmetic
   7 / 2    = 3.5
   7 // 2   = 3
   7 % 2    = 1
   2 ** 10  = 1024
   2 ** 100 = 1267650600228229401496703205376
   0.1 + 0.2 = 0.30000000000000004
   0.1 + 0.2 == 0.3: False
   abs((0.1 + 0.2) - 0.3) < 1e-9: True
3. Names and values
   a = [1, 2, 3]  b = [1, 2, 3]  c = [1, 2]
   a == c: False   a is b: True   a is c: False
   x = 10  y = 11
4. Control flow
   score 0.95: excellent
   score 0.72: good
   score 0.40: needs work
   1 + 2 + ... + 14 = 105, the first such sum to reach 100
5. Functions
   mean([2, 4, 9]) = 5.0
   mse([1, 2, 3], [1, 2, 5]) = 1.3333333333333333
6. Errors
   ZeroDivisionError: division by zero
   IndexError: list index out of range
   KeyError: 'epochs'
   TypeError: can only concatenate str (not "int") to str
   ValueError: invalid literal for int() with base 10: 'three'
   AttributeError: 'list' object has no attribute 'lenght'
   IndentationError: unexpected indent
```

**Reading it.** Section 1 prints each value with `!r`, which shows strings in quotes, so `'hello'` the string cannot be mistaken for a name. Section 2 holds the two arithmetic facts most worth remembering: `/` always gives a float, and float sums carry tiny errors, so only the comparison with a tolerance prints `True`. In section 3, `a == c` is `False` only because the list named by `a` and `b` grew to `[1, 2, 3]`; before the `append` the two lists were equal but still separate. Section 6 never stops the program, because each `try` block catches its own error; without them the first error would end the run with a traceback. The last error comes from `compile`, which checks a string of code without running it, because a file with bad indentation cannot even start, so it could never catch its own mistake.

## [L1] A first learning program

Everything so far is enough to write a program that learns. The task: convert Celsius to Fahrenheit without being told the rule. The program sees six example pairs and guesses that F = w × C + b for some numbers w and b, the model's two *parameters*. It starts from w = 0 and b = 0, which predicts 0 °F for everything and has a mean squared error of 4,426.

Then it repeats one move. For each parameter it works out the *gradient*: how fast the error grows if that parameter grows a little. It moves each parameter a small step the other way, downhill, and the *learning rate* sets the size of the step. This is gradient descent from Part I 1.9, written out with nothing but lists, loops and functions.

```python
"""Chapter 2.1: a first learning program in plain Python.

The program is shown six temperatures in Celsius and the same temperatures in
Fahrenheit. It is not told the conversion rule. It guesses F = w * C + b, starts
from w = 0 and b = 0, and improves the guess by gradient descent.
"""

celsius = [-10, 0, 10, 20, 30, 40]
fahrenheit = [14, 32, 50, 68, 86, 104]


def predict(w, b, xs):
    """Apply the guess F = w * C + b to every input."""
    return [w * x + b for x in xs]


def mse(predictions, targets):
    """Mean squared error: the average of the squared mistakes."""
    total = 0.0
    for p, t in zip(predictions, targets):
        total = total + (p - t) ** 2
    return total / len(targets)


def gradients(w, b, xs, ys):
    """How fast the error grows as w or b grows (see Part I, 1.4)."""
    n = len(xs)
    grad_w = 0.0
    grad_b = 0.0
    for x, y in zip(xs, ys):
        error = (w * x + b) - y
        grad_w = grad_w + 2 * error * x / n
        grad_b = grad_b + 2 * error / n
    return grad_w, grad_b


def train(learning_rate, steps, report_at, log_file=None):
    """Run gradient descent, print progress and log the loss to a file."""
    w, b = 0.0, 0.0
    for step in range(steps + 1):
        if step > 0:  # step 0 is the starting guess, before any update
            grad_w, grad_b = gradients(w, b, celsius, fahrenheit)
            w = w - learning_rate * grad_w
            b = b - learning_rate * grad_b
        loss = mse(predict(w, b, celsius), fahrenheit)
        exploding = loss > 1e12
        # Keep the log small: every step at first, then every 50th step.
        if log_file is not None and (step < 20 or step % 50 == 0 or exploding):
            log_file.write(f"{learning_rate},{step},{loss:.6g}\n")
        if step in report_at:
            print(f"   step {step:>6}: loss {loss:14.6g}   w = {w:9.5f}   b = {b:9.5f}")
        if exploding:
            print(f"   step {step:>6}: loss {loss:14.6g}   too large, stopping")
            break
    return w, b


with open("ch2_1_loss.csv", "w") as log:
    log.write("learning_rate,step,loss\n")
    print("Learning rate 0.001")
    w, b = train(0.001, 10000, {0, 1, 10, 100, 1000, 2000, 5000, 10000}, log)
    print(f"   learned rule: F = {w:.4f} * C + {b:.4f}")
    print(f"   37 C is {w * 37 + b:.2f} F (the exact answer is 98.60)")
    print("Learning rate 0.002")
    train(0.002, 10000, {0, 1, 2, 3, 10, 50, 100}, log)
```

Output (the whole run takes about 0.03 seconds on the test machine):

```text
Learning rate 0.001
   step      0: loss           4426   w =   0.00000   b =   0.00000
   step      1: loss        578.413   w =   2.82000   b =   0.11800
   step     10: loss        562.365   w =   2.71733   b =   0.43755
   step    100: loss        458.969   w =   2.62872   b =   3.48633
   step   1000: loss         60.177   w =   2.10008   b =  21.67531
   step   2000: loss        6.29564   w =   1.89706   b =  28.66050
   step   5000: loss     0.00720885   w =   1.80328   b =  31.88700
   step  10000: loss    9.03461e-08   w =   1.80001   b =  31.99960
   learned rule: F = 1.8000 * C + 31.9996
   37 C is 98.60 F (the exact answer is 98.60)
Learning rate 0.002
   step      0: loss           4426   w =   0.00000   b =   0.00000
   step      1: loss         4968.3   w =   5.64000   b =   0.23600
   step      2: loss        5587.71   w =  -0.39016   b =   0.13266
   step      3: loss        6295.15   w =   6.04821   b =   0.39153
   step     10: loss        15014.6   w =  -2.57968   b =   0.63854
   step     50: loss    2.88028e+06   w = -71.96655   b =   1.32011
   step    100: loss    2.15368e+09   w = -2037.40504   b = -52.75596
   step    147: loss    1.08285e+12   too large, stopping
```

![Learning rate 0.001 takes the error from 4,426 to 9.0e-8; 0.002 blows up. ch2_1_loss.csv, written by ch2_1_first_model.py · every step to 19, then every 50th](images/01-2-learning-rate-0-001-takes-the.png)

*ch2\_1\_loss.csv, written by ch2\_1\_first\_model.py · every step to 19, then every 50th*

**Reading it.** After 10,000 steps the program has found F = 1.8000 × C + 31.9996, the textbook rule F = 1.8 × C + 32 to within 0.0004, and it converts 37 °C to 98.60 °F. Three things in the output carry over to every model in this series.

- **Training is the loop.** Predict, measure the error, compute gradients, update, repeat. PyTorch in 2.6 runs the same loop, but computes the gradients for you (automatic differentiation, Part I 1.6) and works on whole arrays at once (2.3) instead of Python lists.
- **Some parameters learn much faster than others.** The first step cuts the error from 4,426 to 578 by fixing most of w. Then the error barely moves for 100 steps while b creeps from 0.1 to 3.5, and at step 2,000 b is still 3.3 short of 32. The inputs run from −10 to 40, so a nudge to w moves the predictions far more than the same nudge to b; the problem is *badly conditioned*, with curvatures 917 times apart (Part I 1.9). Rescaling the inputs, a routine step in 2.3 and Part XII, removes most of the gap.
- **Too large a step makes things worse.** At learning rate 0.002 every step overshoots further than the last: w swings between positive and negative values, and the error passes 10¹² by step 147. For this data any rate above 2 divided by the largest curvature, about 0.00193 as ch2\_1\_exercise\_check.py computes, diverges, so 0.001 is safe and 0.002 is not.

## Summary

- A program is a file of exact instructions; the Python interpreter carries them out from top to bottom. The interactive shell is for trying one line, a script for anything you want to keep.
- Every value has a type. `int` never overflows, `float` is approximate, so compare floats with a tolerance rather than `==`.
- `=` attaches a name to a value. Two names can point at one list, and a change made through either shows through both; numbers and strings cannot be changed in place.
- `if` chooses, `for` repeats over a collection, `while` repeats until a condition fails. Indentation marks the blocks.
- A function takes inputs through parameters and gives a result through `return`; names made inside it are local.
- A traceback is read from the bottom: the last line names the error, and the deepest frame in your own code is usually where to fix it.
- Training a model is a loop: predict, measure the error, compute gradients, step downhill. The learning rate must be small enough or the loop diverges.

## Cheat sheet

| Task | Python |
| --- | --- |
| Run a script | `python3 file.py` |
| Print values | `print("loss", loss)`, or `print(f"loss {loss:.4f}")` |
| Integer division, remainder, power | `7 // 2`, `7 % 2`, `2 ** 10` |
| Compare floats safely | `math.isclose(a, b)` or `abs(a - b) < 1e-9` |
| Same contents, same object | `a == b`, `a is b` |
| Choose | `if …:` / `elif …:` / `else:` |
| Repeat n times | `for i in range(n):` |
| Repeat over two lists together | `for x, y in zip(xs, ys):` |
| Repeat while a condition holds | `while condition:`; leave with `break` |
| Define a function | `def name(param, option=None):` … `return value` |
| First and last items, a slice | `xs[0]`, `xs[-1]`, `xs[1:3]` |
| Dictionary lookup with a fallback | `settings.get("lr", 0.001)` |
| Catch an error | `try:` … `except ValueError as err:` |
| Check a belief | `assert len(xs) > 0` |

## Exercises

1. **L1.** Predict what this prints, then run it: `x = [1, 2]`, `y = x`, `y = y + [3]`, `print(x)`. How does the answer change if the third line is `y.append(3)`?
2. **L1.** Write `count_above(numbers, threshold)`, which returns how many values in a list are greater than `threshold`. Check that `count_above([0.2, 0.9, 0.4, 0.95], 0.5)` gives 2.
3. **L1.** Write a loop over the epochs 1 to 20 that prints only every fifth epoch.
4. **L1.** In the learning program, change the learning rate to 0.0019, then to 0.00195. Before running, decide which one converges, using the limit in Reading it.
5. **L1.** A version of `average` stops with `TypeError: unsupported operand type(s) for +: 'int' and 'str'` on the line `total = total + x`. What is probably wrong with the input list, and what are two ways to fix it?
6. **L1.** Change the learning program to learn from the inputs divided by 10, `[c / 10 for c in celsius]`, with a learning rate of 0.1. How many steps does it now need to get the error below 0.000001, and what value of w does it learn?
7. **L1.** What does `mean([])` do? Change `mean` so that an empty list raises an error with a message that says what went wrong.

**Answer sketches.** Each number below is printed by `ch2_1_exercise_check.py`.

1. It prints `[1, 2]`. `y + [3]` builds a new list and moves `y` to it, so `x` still names the old one. With `y.append(3)` the shared list changes and `x` shows `[1, 2, 3]`.
2. Start a counter at 0, loop over the list, and add 1 whenever `value > threshold`; return the counter. It returns 2.
3. `for epoch in range(1, 21):` with `if epoch % 5 == 0: print(epoch)` prints 5, 10, 15 and 20.
4. 0.0019 is just under the limit of about 0.00193, so it converges, and faster than 0.001: after 10,000 steps the error is 1.33 × 10⁻¹⁶ and the rule is F = 1.8000 × C + 32.0000. 0.00195 is just over the limit and diverges at step 585.
5. The list holds a string, such as `"2"` among numbers. Fix the data where it is read in, or convert each item with `float(x)` before adding.
6. Scaling brings the two curvatures within a factor of 11 of each other instead of 917, so a much larger rate is safe. With inputs divided by 10 and rate 0.1 the error drops below 0.000001 at step 90, against step 8,936 for the raw inputs at rate 0.001. It learns w = 18.0004, because each input is now a tenth as large.
7. It raises `ZeroDivisionError: division by zero`, which hides the real problem. Add `if len(numbers) == 0: raise ValueError("mean() of an empty list")` as the first line of the body.

## Interview questions

**L1. What is the difference between `==` and `is`?** `==` compares contents and `is` compares identity. Two separate lists `[1, 2]` are `==` but not `is`; two names for one list are both. Use `is` only for `None` checks, as in `if x is None`.

**L1. Why is `0.1 + 0.2 == 0.3` false in Python?** Floats are stored in binary, where 0.1, 0.2 and 0.3 have no exact form, so each is rounded and the sum lands one rounding step away from the stored 0.3. The fix is a tolerance, such as `math.isclose`, not a different language: the same happens in C, Java and JavaScript.

**L1. What is the difference between a list and a tuple?** Both are ordered sequences, but a tuple cannot be changed after it is made. Tuples suit fixed groups such as the `(x, y)` pairs that `zip` produces, and because they are immutable they can be dictionary keys; lists suit collections that grow.

**L2. What is wrong with `def add_item(item, items=[])`?** The default list is created once, when the function is defined, and every call that omits `items` shares it. `ch2_1_exercise_check.py` calls it twice and gets `[1, 2]` both times, the same list. Use `items=None` and create a new list inside the function.

**L2. Why does gradient descent diverge when the learning rate is too high?** Each step overshoots the minimum by more than it started from, so the error grows every step. On a quadratic error the step is stable only when the learning rate is below 2 divided by the largest curvature; for the temperature data that is about 0.00193, which is why 0.002 explodes.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | [Python Tutor](https://pythontutor.com/) | Steps through your code in the browser and draws names, values and calls as it goes, exactly the picture in this chapter |
| L1 | [Think Python, 3rd edition](https://allendowney.github.io/ThinkPython/), Allen B. Downey | A free book for people who have never programmed, written as notebooks you can run in Colab without installing anything |
| L1 | [CS50's Introduction to Programming with Python](https://cs50.harvard.edu/python/) | Harvard's free ten-week course, from functions and loops to tests, libraries and files |
| L1–L2 | [Facts and myths about Python names and values](https://nedbatchelder.com/text/names.html), Ned Batchelder | The clearest account of assignment as naming, and of the bugs that come from forgetting it |
| L1–L2 | [The Python Tutorial](https://docs.python.org/3/tutorial/) | The official tour of the language; it is written for programmers new to Python, so read it after this chapter |

---

[Contents](../README.md) · [Part II](README.md) · [2.2 Python for ML →](02-python-for-ml.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
