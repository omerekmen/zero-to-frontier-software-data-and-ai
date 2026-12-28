"""The loop around the model. Every coding agent has one. This one is only smaller than the others."""

import re
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from helper import passing

# a piece of what is said, in the form that real models use, too
type Part = dict[str, Any]
type Message = dict[str, Any]
type Model = Callable[[list[Message]], list[Part]]
type Tools = dict[str, Callable[..., str]]


def work(model: Model, tools: Tools, task: str, most: int = 12) -> list[Message]:
    talk: list[Message] = [{"role": "user", "content": task}]
    for _ in range(most):
        answer = model(talk)  # it reads everything, and from the very beginning
        talk.append({"role": "assistant", "content": answer})
        wishes = [part for part in answer if part["type"] == "tool_use"]
        if not wishes:  # it does not want anything any more
            return talk
        talk.append({"role": "user", "content": [do(wish, tools) for wish in wishes]})
    return talk  # it has had enough tries


def do(wish: Part, tools: Tools) -> Part:
    """The model can only say what it would like. Here, something really happens."""
    tool = tools.get(wish["name"])
    said = tool(**wish["input"]) if tool else f"there is no tool called {wish['name']}"
    return {"type": "tool_result", "tool_use_id": wish["id"], "content": said}


def helper(talk: list[Message]) -> list[Part]:
    """Plays the model. It cannot read the task. It only understands what the tests say."""
    said = [part["content"] for message in talk[2::2] for part in message["content"]]
    if said and said[-1] == "all tests are green":
        return [{"type": "text", "text": "I have finished. All tests are green."}]
    number = f"wish_{len(said) + 1}"
    if said and said[-1] == "written":
        return [{"type": "tool_use", "id": number, "name": "test", "input": {}}]
    red = re.findall(r"(\d+) minutes should cost (\d+)", " ".join(said))
    _, text = passing({int(minutes): int(cents) for minutes, cents in red})[0]
    return [
        {"type": "tool_use", "id": number, "name": "write", "input": {"program": text}}
    ]


CHECK = """from fee import fee
for minutes, cents in [(0, 0), (3, 0), (4, 30), (10, 210)]:
    if fee(minutes) != cents:
        print(f"red: {minutes} minutes should cost {cents}, and not {fee(minutes)}")
        break
else:
    print("all tests are green")
"""


def workshop(folder: Path) -> Tools:
    """Two tools, and one folder in which they work."""
    (folder / "check.py").write_text(CHECK)

    def write(program: str) -> str:
        (folder / "fee.py").write_text(
            f"def fee(m: int) -> int:\n    return {program}\n"
        )
        return "written"

    def test() -> str:
        done = subprocess.run(
            [sys.executable, "-B", "check.py"],
            cwd=folder,
            capture_output=True,
            text=True,
            check=False,
        )
        return done.stdout.strip()

    return {"write": write, "test": test}


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        talk = work(
            helper, workshop(Path(folder)), "Three minutes of waiting are free ..."
        )
    for answer, reply in zip(talk[1::2], [*talk[2::2], None], strict=True):
        part = answer["content"][0]
        if part["type"] == "text":
            print(f"it says:   {part['text']}")
        elif reply:
            wish = " ".join([part["name"], *part["input"].values()])
            print(f"it wants:  {wish:36} it hears: {reply['content'][0]['content']}")


if __name__ == "__main__":
    main()
