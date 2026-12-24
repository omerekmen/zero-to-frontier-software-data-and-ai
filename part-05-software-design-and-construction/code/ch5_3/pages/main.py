"""python3.15 -m pages.main FOLDER receipt 4711 ana@example.test ben@rides.test city 7"""

import sys
from pathlib import Path

from pages import drivers, month, office, receipt


def main(folder: Path, command: str, *words: str) -> None:
    match command, words:
        case "receipt", (number, guest, driver, kind, km):
            receipt.finish(folder, int(number), guest, driver, kind, int(km))
        case "month", (customer,):
            month.statement(folder, customer)
        case "driver", (name,):
            drivers.earnings(folder, name)
        case "office", ():
            office.tax_due(folder)
        case _:
            raise SystemExit("commands: receipt, month, driver, office")


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:])
