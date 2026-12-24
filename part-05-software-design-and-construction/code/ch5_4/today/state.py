"""State. Free to change: what the same button does, now and later."""

NEXT = {
    ("dry", "button"): ("dry", "please fill in water"),
    ("dry", "water"): ("ready", "thank you"),
    ("ready", "button"): ("dry", "one coffee"),
    ("ready", "water"): ("ready", "it is full"),
}


def show() -> list[str]:
    state = "dry"
    lines = []
    for action in ["button", "water", "button", "button"]:
        state, answer = NEXT[state, action]
        lines.append(f"{action}: {answer}")
    return lines
