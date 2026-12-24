"""python3.15 -m parts.main FOLDER receipt 4711 ana@example.test ben@rides.test city 7"""

import sys
from pathlib import Path

from parts import drivers, month, office, receipt
from parts.mail import Mail
from parts.ride import Ride
from parts.tariff import price_of
from parts.text_shelf import TextShelf


def main(folder: Path, command: str, *words: str) -> None:
    shelf = TextShelf(folder / "rides.txt")
    post = Mail(folder / "post.txt")
    match command, words:
        case "receipt", (number, guest, driver, kind, km):
            ride = Ride(int(number), guest, driver, price_of(kind, int(km)))
            receipt.finish(ride, shelf, post)
        case "month", (customer,):
            month.statement(customer, shelf, post)
        case "driver", (name,):
            drivers.earnings(name, shelf, post)
        case "office", ():
            office.tax_due(shelf, post)
        case _:
            raise SystemExit("commands: receipt, month, driver, office")


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:])
