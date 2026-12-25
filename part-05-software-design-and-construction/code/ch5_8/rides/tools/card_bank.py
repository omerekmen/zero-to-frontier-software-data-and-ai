"""The real bank, on the other side of the network. Its words end in this file."""

import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from ..model.money import Money
from ..needs import Refused


class CardBank:
    def __init__(self, address: str) -> None:
        self.address = address

    def charge(self, bill: int, guest: str, amount: Money) -> None:
        value, currency = str(amount).split()
        body = {"customer": guest, "amount": value, "currency": currency}
        order = Request(
            f"{self.address}/charges",
            json.dumps(body).encode(),
            {"Content-Type": "application/json", "Idempotency-Key": f"bill-{bill}"},
        )
        try:
            urlopen(order, timeout=5).close()
        except HTTPError as no:
            no.close()
            if no.code == 402:
                raise Refused(guest) from no
            raise
