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
