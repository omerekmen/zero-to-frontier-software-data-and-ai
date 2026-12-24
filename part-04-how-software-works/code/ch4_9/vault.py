# /// script
# requires-python = ">=3.15"
# dependencies = ["cryptography==51.0.1"]
# [tool.uv]
# exclude-newer = "14 days"
# ///
"""Receipts under lock, and a safe that changes its key without touching them.

For real data, take a library that many eyes have checked. Run it with uv run vault.py."""

import secrets
from typing import NamedTuple

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def close(key: bytes, text: bytes, beside: str) -> bytes:
    nonce = secrets.token_bytes(12)
    return nonce + AESGCM(key).encrypt(nonce, text, beside.encode())


def open_again(key: bytes, letter: bytes, beside: str) -> bytes:
    return AESGCM(key).decrypt(letter[:12], letter[12:], beside.encode())


class Safe:
    """Stands for the key service of a cloud. Its own keys never leave it."""

    def __init__(self) -> None:
        self.keys = [secrets.token_bytes(32)]
        self.log: list[str] = []

    def change_key(self) -> None:
        self.keys.append(secrets.token_bytes(32))

    def close(self, key: bytes, owner: str) -> bytes:
        return bytes([len(self.keys) - 1]) + close(self.keys[-1], key, owner)

    def open_again(self, closed: bytes, owner: str, reason: str) -> bytes:
        self.log.append(f"{owner}: {reason}")
        return open_again(self.keys[closed[0]], closed[1:], owner)


class Receipt(NamedTuple):
    owner: str
    closed_key: bytes  # only the safe can open it
    letter: bytes


def write(safe: Safe, owner: str, text: bytes) -> Receipt:
    key = secrets.token_bytes(32)  # a new one for every receipt
    return Receipt(owner, safe.close(key, owner), close(key, text, owner))


def read(safe: Safe, receipt: Receipt, reason: str) -> bytes:
    key = safe.open_again(receipt.closed_key, receipt.owner, reason)
    return open_again(key, receipt.letter, receipt.owner)


if __name__ == "__main__":
    safe = Safe()
    text = b"Airport to Museum, 7.05 euros. " * 64
    drawer = [write(safe, f"visitor {number}", text) for number in range(10_000)]
    print(f"{len(drawer):,} receipts: {sum(len(one.letter) for one in drawer):,} bytes")

    safe.change_key()
    for place, one in enumerate(drawer):
        key = safe.open_again(one.closed_key, one.owner, "new key")
        drawer[place] = one._replace(closed_key=safe.close(key, one.owner))
    print(
        f"a new key for the safe: {sum(len(one.closed_key) for one in drawer):,} bytes"
    )
    safe.keys[0] = b""  # nobody needs the old one any more

    print("receipt 17:", read(safe, drawer[17], "a question to support")[:30].decode())
    try:
        read(
            safe, drawer[17]._replace(owner="visitor 18"), "somebody has mixed them up"
        )
    except InvalidTag:
        print("the same receipt in the drawer of visitor 18: it does not open")
    print("the log of the safe:", *safe.log[-2:], sep="\n    ")
