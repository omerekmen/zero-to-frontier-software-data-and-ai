"""Takes the money. The bank wants to hear euros, as a text such as 9.90."""

import json
from urllib.request import Request, urlopen


class Bank:
    def __init__(self, address: str) -> None:
        self.address = address

    def charge(self, card: str, cents: int) -> None:
        letter = {"card": card, "amount": f"{cents // 100}.{cents % 100:02}"}
        request = Request(f"{self.address}/charges", json.dumps(letter).encode())
        urlopen(request, timeout=5).close()
