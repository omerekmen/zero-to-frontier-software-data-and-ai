"""Chapter 2.1: a program with a bug, to practise reading a traceback."""


def average(numbers):
    total = 0
    for x in numbers:
        total = total + x
    return totl / len(numbers)  # typo: totl should be total


def report(name, scores):
    print(name, "averaged", average(scores))


report("model A", [0.91, 0.88, 0.93])
