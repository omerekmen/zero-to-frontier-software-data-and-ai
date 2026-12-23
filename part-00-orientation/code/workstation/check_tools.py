"""Which tools of the series does this computer have? (file: check_tools.py)"""

import re
import shutil
import socket
import subprocess

TOOLS: list[tuple[str, str, str | int]] = [
    # needed from, name, and a command that prints the version, or the port of a server
    ("now", "uv", "uv --version"),
    ("now", "Git", "git --version"),
    ("Part II", "Rust", "rustc --version"),
    ("Part VI", "Docker", "docker --version"),
    ("Part VI", "Docker Compose", "docker compose version"),
    ("Part VI", "PostgreSQL", 5432),
    ("Part VI", "Redis", 6379),
    ("Part VII", "Node.js", "node --version"),
    ("Part XIII", "NVIDIA GPU", "nvidia-smi --version"),
]


def version(command: str) -> str:
    program, *options = command.split()
    if (path := shutil.which(program)) is None:
        return "not found"
    run = subprocess.run([path, *options], check=False, capture_output=True, text=True)
    number = re.search(r"\d+(\.\d+)+", run.stdout)
    return number[0] if number else "installed, but gives no version"


def answer(port: int) -> str:
    try:
        socket.create_connection(("127.0.0.1", port), timeout=1).close()
    except OSError:
        return "not running"
    return f"running on port {port}"


for part, name, how in TOOLS:
    found = answer(how) if isinstance(how, int) else version(how)
    print(f"{part:10} {name:15} {found}")
