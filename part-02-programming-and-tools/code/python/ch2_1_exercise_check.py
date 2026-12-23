"""Chapter 2.1: checks for the answer sketches to the exercises."""

celsius = [-10, 0, 10, 20, 30, 40]
fahrenheit = [14, 32, 50, 68, 86, 104]


def run(learning_rate, xs, steps=10000, target=None):
    """Gradient descent on F = w * x + b; stop early on divergence or target."""
    w, b, n = 0.0, 0.0, len(xs)
    loss = None
    for step in range(1, steps + 1):
        grad_w = sum(2 * ((w * x + b) - y) * x / n for x, y in zip(xs, fahrenheit))
        grad_b = sum(2 * ((w * x + b) - y) / n for x, y in zip(xs, fahrenheit))
        w = w - learning_rate * grad_w
        b = b - learning_rate * grad_b
        loss = sum(((w * x + b) - y) ** 2 for x, y in zip(xs, fahrenheit)) / n
        if loss > 1e12:
            return f"diverged at step {step}"
        if target is not None and loss < target:
            return f"loss below {target} at step {step}: w = {w:.4f}, b = {b:.4f}"
    return f"after {steps} steps: loss {loss:.3g}, w = {w:.4f}, b = {b:.4f}"


def curvatures(xs):
    """Eigenvalues of the error's curvature matrix 2 * [[mean x^2, mean x], [mean x, 1]]."""
    n = len(xs)
    a = 2 * sum(x * x for x in xs) / n
    c = 2 * sum(xs) / n
    d = 2.0
    mid = (a + d) / 2
    spread = ((a - d) ** 2 / 4 + c * c) ** 0.5
    return mid - spread, mid + spread


low, high = curvatures(celsius)
print(f"Limit: largest rate {2 / high:.5f}, curvature ratio {high / low:.0f}")

# Exercise 1
x = [1, 2]
y = x
y = y + [3]
print("1.", x, y)


# Exercise 2
def count_above(numbers, threshold):
    count = 0
    for value in numbers:
        if value > threshold:
            count = count + 1
    return count


print("2.", count_above([0.2, 0.9, 0.4, 0.95], 0.5))

# Exercise 3
print("3.", [epoch for epoch in range(1, 21) if epoch % 5 == 0])

# Exercise 4
print("4. rate 0.0019: ", run(0.0019, celsius))
print("4. rate 0.00195:", run(0.00195, celsius))

# Exercise 5
try:
    total = 0
    for value in [1, "2", 3]:
        total = total + value
except TypeError as err:
    print("5.", err)

# Exercise 6
scaled = [c / 10 for c in celsius]
low, high = curvatures(scaled)
print(f"6. inputs / 10: largest rate {2 / high:.3f}, curvature ratio {high / low:.1f}")
print("6. raw inputs, rate 0.001:", run(0.001, celsius, target=1e-6))
print("6. inputs / 10, rate 0.1: ", run(0.1, scaled, target=1e-6))


# Exercise 7
def mean(numbers):
    return sum(numbers) / len(numbers)


try:
    mean([])
except ZeroDivisionError as err:
    print("7.", type(err).__name__, err)


# Interview question on default arguments
def add_item(item, items=[]):  # noqa: B006, the bug is the point
    items.append(item)
    return items


first = add_item(1)
second = add_item(2)
print("IQ.", first, second, first is second)
