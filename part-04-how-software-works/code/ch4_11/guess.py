"""Think of a number between 1 and 1,000,000. The program finds it with 20 questions.

Usage: python guess.py, or with your number: python guess.py 271828"""

import sys

MOST = 1_000_000


def larger_than(number: int, secret: int | None) -> bool:
    question = f"Is it larger than {number:,}? "
    if secret is None:
        return input(question).lower().startswith("y")
    answer = secret > number
    print(question + ("yes" if answer else "no"))
    return answer


def guess(secret: int | None) -> tuple[int, int]:
    """The number, and how many questions were necessary."""
    low, high, questions = 1, MOST, 0
    while low < high:
        middle = (low + high) // 2
        questions += 1
        if larger_than(middle, secret):
            low = middle + 1
        else:
            high = middle
    return low, questions


if __name__ == "__main__":
    number, questions = guess(int(sys.argv[1]) if len(sys.argv) > 1 else None)
    print(f"It is {number:,}. I have asked {questions} questions.")
