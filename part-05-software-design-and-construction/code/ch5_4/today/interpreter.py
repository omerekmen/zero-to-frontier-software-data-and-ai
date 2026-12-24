"""Interpreter. Free to change: the sentences of a small language."""

type Sentence = int | tuple[int, str, Sentence] | tuple[Sentence, str, Sentence]

MENU = {14: 750, 7: 850}


def cents(sentence: Sentence) -> int:
    match sentence:
        case int(number):
            return MENU[number]
        case int(times), "x", right:
            return times * cents(right)
        case left, "+", right:
            return cents(left) + cents(right)
    raise ValueError(f"what is {sentence}?")


def show() -> list[str]:
    return [f"2 x 14 + 7 costs {cents(((2, 'x', 14), '+', 7)) / 100:.2f} euros"]
