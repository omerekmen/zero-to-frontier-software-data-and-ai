"""What does the lock cost in bytes and in work? Both sides are in this program (OpenSSL)."""

import ssl
import tempfile
import time
from pathlib import Path

from offices import Papers

ROUNDS = 400


class Side:
    """One end of a connection without a wire. It counts its bytes and its working time."""

    def __init__(
        self, context: ssl.SSLContext, server: bool, old: ssl.SSLSession | None = None
    ) -> None:
        self.inbox, self.outbox = ssl.MemoryBIO(), ssl.MemoryBIO()
        name = None if server else "rides.example"
        self.talk = context.wrap_bio(self.inbox, self.outbox, server, name, old)
        self.sent = 0
        self.work = 0.0

    def step(self, news: bytes) -> bytes:
        self.inbox.write(news)
        begin = time.perf_counter()
        try:
            self.talk.do_handshake()
        except ssl.SSLWantReadError:
            pass  # it is the turn of the other side
        self.work += time.perf_counter() - begin
        answer = self.outbox.read()
        self.sent += len(answer)
        return answer


def shake_hands(
    keys: ssl.SSLContext, trust: ssl.SSLContext, old: ssl.SSLSession | None = None
) -> tuple[Side, Side]:
    server, visitor = Side(keys, True), Side(trust, False, old)
    question = visitor.step(b"")
    answer = server.step(question)
    visitor.inbox.write(server.step(visitor.step(answer)))  # tickets for the next time
    return server, visitor


def write(papers: Papers, folder: Path, cipher: str, size: int) -> float:
    """How many seconds does one letter of this size take?"""
    keys, trust = papers.for_openssl(folder)
    trust.set_ciphersuites(cipher)
    server, _ = shake_hands(keys, trust)
    assert (server.talk.cipher() or [""])[0] == cipher
    letter, times = bytes(size), []
    for _ in range(20):
        begin = time.perf_counter()
        for _ in range(500):
            server.talk.write(letter)
            server.outbox.read()
        times.append((time.perf_counter() - begin) / 500)
    return min(times)  # all others were disturbed by something


def main(folder: Path) -> None:
    papers = Papers.new("rides.example")
    print("                          bytes there   bytes back   server    visitor")
    for name, group, known in (
        ("X25519", "X25519", False),
        ("X25519MLKEM768", "X25519MLKEM768", False),
        ("the same, known visitor", "X25519MLKEM768", True),
    ):
        keys, trust = papers.for_openssl(folder)
        for context in (keys, trust):
            context.set_groups(group)
        old = None
        if known:
            server, visitor = shake_hands(keys, trust)
            server.talk.write(b"7.05")
            visitor.inbox.write(server.outbox.read())
            visitor.talk.read()  # the visitor finds the tickets on the way to the text
            old = visitor.talk.session
        pairs = [shake_hands(keys, trust, old) for _ in range(ROUNDS)]
        server, visitor = pairs[-1]
        assert server.talk.session_reused == known
        times = [min(pair[i].work for pair in pairs) * 1e6 for i in (0, 1)]
        print(
            f"{name:26}{visitor.sent:11,}{server.sent:13,}{times[0]:7.0f} µs{times[1]:8.0f} µs"
        )

    print("\nand then, for every second of work of one processor core:")
    for cipher in ("TLS_AES_128_GCM_SHA256", "TLS_CHACHA20_POLY1305_SHA256"):
        size = 16_384
        speed = size / write(papers, folder, cipher, size) / 1e9
        print(f"    {cipher:30}{speed:5.1f} GB")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        main(Path(folder))
