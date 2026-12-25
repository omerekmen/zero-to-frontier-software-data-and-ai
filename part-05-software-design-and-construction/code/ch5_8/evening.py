"""One evening, played three times: in the memory, with a database, and through the network."""

import json
import tempfile
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from rides.doors import console
from rides.doors.web import server
from rides.main import doors
from rides.office import Office
from rides.tools.memory_shelf import MemoryShelf
from rides.tools.paper_bank import PaperBank
from rides.tools.sqlite_shelf import SqliteShelf

SCRIPT = Path(__file__).with_name("evening.txt")


class ToyClock:
    """It only goes on when somebody tells it to."""

    def __init__(self) -> None:
        self.time = datetime(2026, 12, 18, 22)

    def __call__(self) -> datetime:
        return self.time

    def set(self, text: str) -> None:
        hour, minute = map(int, text.split(":"))
        self.time = self.time.replace(hour=hour, minute=minute)


def lines(clock: ToyClock) -> Iterator[str]:
    for line in SCRIPT.read_text().splitlines():
        time, wish = line.split(maxsplit=1)
        clock.set(time)
        yield wish


def at_the_keyboard(shelf: MemoryShelf | SqliteShelf, bank: PaperBank) -> list[str]:
    clock = ToyClock()
    office = Office(shelf, bank, clock)
    return [console.answer(office, shelf, wish) for wish in lines(clock)]


def send(address: str, body: str) -> str:
    try:
        with urlopen(address, body.encode()) as answer:
            return str(answer.read().decode())
    except HTTPError as no:
        return f"{no.code} {no.read().decode()}"


def through_the_network(path: Path, bank: PaperBank) -> list[str]:
    """Ana and Dana use the web page, Carl asks through his hotel, and the drivers have phones."""
    clock = ToyClock()
    web = server(doors(path, bank, clock))
    Thread(target=web.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{web.server_port}"
    heard = []
    for wish in lines(clock):
        match wish.split():
            case ["ask", "carl", km, *_]:
                body = json.dumps({"guest": "carl", "km": float(km), "shared": True})
                heard.append(send(f"{address}/api/requests", body))
            case ["ask", guest, km, *shared]:
                form = {"guest": guest, "km": km} | dict.fromkeys(shared, "yes")
                heard.append(send(f"{address}/ask", urlencode(form)))
            case ["accept", number, driver, minutes]:
                body = json.dumps({"driver": int(driver), "minutes": int(minutes)})
                heard.append(send(f"{address}/api/requests/{number}/accept", body))
            case [what, number]:
                heard.append(send(f"{address}/api/requests/{number}/{what}", "{}"))
    web.shutdown()
    web.server_close()
    return heard


def main() -> None:
    memory, bank = MemoryShelf(), PaperBank()
    said = at_the_keyboard(memory, bank)
    for wish, answer in zip(SCRIPT.read_text().splitlines(), said, strict=True):
        print(f"{wish:30} {answer}")

    with tempfile.TemporaryDirectory() as folder:
        shelf, second = SqliteShelf(Path(folder) / "one.db"), PaperBank()
        print("\nwith a database")
        print("  the same answers: ", at_the_keyboard(shelf, second) == said)
        print("  the same payments:", second.paid == bank.paid)
        shelf.close()

        path, third = Path(folder) / "two.db", PaperBank()
        print("through the network")
        for answer in through_the_network(path, third)[:6]:
            print(f"  {answer.split('<form')[0]}")
        shelf = SqliteShelf(path)
        print("  the same payments:", third.paid == bank.paid)
        print("  the same board:   ", shelf.today() == memory.today())
        shelf.close()


if __name__ == "__main__":
    main()
