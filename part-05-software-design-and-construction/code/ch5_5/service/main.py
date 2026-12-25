"""Puts everything together: python -m service.main DATABASE BANK"""

import sys
from pathlib import Path

from .bank import Bank
from .desk import Desk
from .shelf import Shelf
from .web import server


def main() -> None:
    database, bank = sys.argv[1:]
    shelf = Shelf(Path(database))
    door = server(shelf, Desk(shelf, Bank(bank)))
    print(f"http://127.0.0.1:{door.server_port}", flush=True)
    door.serve_forever()


if __name__ == "__main__":
    main()
