"""A door for whoever sits at the keyboard at night, and for tests. One line in, one line out."""

from ..needs import Board
from ..office import NO, Office, Unknown


def answer(office: Office, board: Board, line: str) -> str:
    try:
        match line.split():
            case ["ask", guest, km, *shared]:
                number, price = office.ask(guest, float(km), shared=bool(shared))
                return f"request {number} costs {price}"
            case ["accept", number, driver, minutes]:
                office.accept(int(number), int(driver), int(minutes))
                return f"driver {driver} is on his way"
            case ["get_in", number]:
                office.get_in(int(number))
                return "the guest sits in the car"
            case ["get_out", number]:
                return f"the guest pays {office.get_out(int(number))}"
            case ["cancel", number]:
                return f"this costs {office.cancel(int(number))}"
            case ["board"]:
                return "; ".join(
                    f"driver {line.driver}: {line.guests} guest, {line.money}"
                    for line in board.today()
                )
    except Unknown as number:
        return f"nobody knows request {number}"
    except NO as no:
        return f"no: {no}"
    except ValueError:
        return "?"
    return "?"
