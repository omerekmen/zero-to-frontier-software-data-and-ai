"""Seven servers with something wrong, and what Chrome says about each of them.

Needs Chrome, chapter 4.8, and certutil (in Ubuntu, it is in the package libnss3-tools).
The list of trusted offices is changed only for a home folder that exists for this program."""

import os
import socket
import ssl
import subprocess
import tempfile
import threading
import warnings
from pathlib import Path

from browser import Browser, Visitor

from certificate import save
from offices import Papers

ANSWER = b"HTTP/1.1 200 OK\r\nContent-Length: 7\r\nConnection: close\r\n\r\nwelcome"
CASES = {
    "nothing": Papers.new("rides.example", office="One"),
    "93 days old": Papers.new("rides.example", office="Two", age=93),
    "begins in 5 days": Papers.new("rides.example", office="Three", age=-5),
    "another name": Papers.new("museum.test", office="Four"),
    "unknown office": Papers.new("rides.example", office="Five"),
    "office in the middle missing": Papers.new("rides.example", office="Six"),
    "speaks only TLS 1.1": Papers.new("rides.example", office="Seven"),
    "speaks only HTTP": None,
}


def certutil(home: Path, *words: str) -> None:
    store = home / ".pki/nssdb"
    store.mkdir(parents=True, exist_ok=True)
    subprocess.run(["certutil", "-d", f"sql:{store}", *words], check=True)


def server(what: str, papers: Papers | None, folder: Path) -> int:
    keys = None
    if papers:
        if what == "office in the middle missing":
            papers = papers._replace(chain=papers.chain[:1])
        keys, _ = papers.for_openssl(folder)
        if what == "speaks only TLS 1.1":
            keys.set_ciphers("DEFAULT@SECLEVEL=0")
            keys.minimum_version = ssl.TLSVersion.TLSv1_1
            keys.maximum_version = ssl.TLSVersion.TLSv1_1
        if what != "unknown office":
            root = folder / "root.pem"
            save(root, [papers.root])
            certutil(folder.parent, "-A", "-t", "C,,", "-n", what, "-i", str(root))
    door = socket.create_server(("127.0.0.1", 0))
    threading.Thread(target=serve, args=(door, keys), daemon=True).start()
    port: int = door.getsockname()[1]
    return port


def serve(door: socket.socket, keys: ssl.SSLContext | None) -> None:
    while True:
        wire, _ = door.accept()
        try:
            with keys.wrap_socket(wire, server_side=True) if keys else wire as talk:
                talk.recv(4096)
                talk.sendall(ANSWER)
        except OSError:
            pass  # Chrome did not like us


def main(home: Path) -> None:
    os.environ["HOME"] = str(home)
    certutil(home, "-N", "--empty-password")
    ports = {
        what: server(what, papers, home / str(number))
        for number, (what, papers) in enumerate(CASES.items())
    }
    print("what is wrong                 Chrome says")
    with Browser(names={"rides.example": "127.0.0.1"}) as browser:
        for what, port in ports.items():
            with Visitor(browser) as visitor:
                address = f"https://rides.example:{port}/"
                answer = visitor.call("Page.navigate", url=address)
                print(f"{what:30}{answer.get('errorText', 'welcome')}")


if __name__ == "__main__":
    warnings.simplefilter("ignore", DeprecationWarning)  # we know that TLS 1.1 is old
    with tempfile.TemporaryDirectory() as home:
        main(Path(home))
