"""The next wish: the guest wants to see that the car is at the door."""

from states import NEXT

WITH_DOOR: dict[tuple[str, str], str] = {
    (state, button): after
    for (state, button), after in NEXT.items()
    if (state, button) != ("accepted", "start")
}
WITH_DOOR |= {
    ("accepted", "arrive"): "waiting",
    ("waiting", "start"): "driving",
    ("waiting", "cancel"): "cancelled",
}

if __name__ == "__main__":
    states = {state for state, _ in WITH_DOOR} | set(WITH_DOOR.values())
    buttons = {button for _, button in WITH_DOOR}
    print(f"{len(states)} states, {len(buttons)} buttons, {len(WITH_DOOR)} arrows")
    print(f"cells on the sheet of paper: {len(states) * len(buttons)}")
    print(f"six switches would have {2**6} combinations")
