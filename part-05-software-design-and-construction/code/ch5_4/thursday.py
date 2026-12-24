"""Marta has pressed the wrong button, and wants to go back."""

from week.undo import Assign, History

if __name__ == "__main__":
    history = History({7: "ben"})
    print("in the morning:", history.plan)
    history.do(Assign(8, "tiago"))
    history.do(Assign(7, "tiago"))
    print("two steps:     ", history.plan)
    history.undo()
    print("undo:          ", history.plan)
    history.undo()
    print("undo:          ", history.plan)
    history.redo()
    print("redo:          ", history.plan)
