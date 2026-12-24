"""How long are our passports still good? Looks at them as a visitor does.

python watch.py HOST:PORT ... asks real servers. Without arguments, it asks three of ours."""

import contextlib
import socket
import ssl
import sys
import tempfile
import threading
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from offices import Papers


def look(host: str, port: int, name: str, trust: ssl.SSLContext) -> str:
    try:
        with (
            socket.create_connection((host, port), timeout=5) as wire,
            trust.wrap_socket(wire, server_hostname=name) as talk,
        ):
            passport = talk.getpeercert() or {}
    except ssl.SSLCertVerificationError as error:
        return f"ALARM: {error.verify_message}"
    except OSError as error:
        return f"ALARM: {error}"
    begins, ends = (
        datetime.fromtimestamp(ssl.cert_time_to_seconds(str(passport[key])), UTC)
        for key in ("notBefore", "notAfter")
    )
    left, whole = (ends - datetime.now(UTC)).days, (ends - begins).days
    result = f"{left} of {whole} days left"
    return result if left > whole / 3 else f"{result}. Why has nobody renewed it?"


def answer(door: ssl.SSLSocket) -> None:
    with contextlib.suppress(OSError):  # the visitor may not like our passport
        door.accept()


def ours(folder: Path) -> Iterator[tuple[str, int, str]]:
    """Three servers: one is fine, one was forgotten, and one is too late."""
    known = ""
    for name, age in (("rides", 20), ("api", 81), ("old", 93)):
        papers = Papers.new(f"{name}.example", office=name.title(), age=age)
        papers.save(folder)
        known += (folder / "root.pem").read_text()
        keys = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        keys.load_cert_chain(folder / "chain.pem", folder / "key.pem")
        door = keys.wrap_socket(
            socket.create_server(("127.0.0.1", 0)), server_side=True
        )
        threading.Thread(target=answer, args=(door,), daemon=True).start()
        yield "127.0.0.1", door.getsockname()[1], f"{name}.example"
    (folder / "root.pem").write_text(known)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as place:
        if servers := [argument.partition(":") for argument in sys.argv[1:]]:
            trust = ssl.create_default_context()
            for host, _, port in servers:
                print(f"{host:20}{look(host, int(port or 443), host, trust)}")
        else:
            doors = list(ours(Path(place)))
            trust = ssl.create_default_context(cafile=Path(place, "root.pem"))
            for host, number, name in doors:
                print(f"{name:20}{look(host, number, name, trust)}")
