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
