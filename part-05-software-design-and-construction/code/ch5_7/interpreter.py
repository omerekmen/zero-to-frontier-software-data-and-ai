"""An interpreter for the program in the cellar (chapter 5.6). It does not have to learn a word."""

import sys
import tempfile
from datetime import date
from pathlib import Path

from replay import replay
from three.office import Office

HERE = Path(__file__).parent
sys.path.append(str(HERE.parent / "ch5_6"))
from steps.step_9 import go


def for_the_cellar(office: Office) -> list[str]:
    """In the cellar, a ride is one line: driver;card;cents. For us, this is a trip."""
    lines = []
    for driver, trips in office.trips.items():
        for trip in trips:
            if trip.arrived:
                bills = [office.bills[request] for request in trip.arrived]
                cents = sum(bill.amount.cents for bill in bills)
                lines.append(f"{driver};card;{cents}")
    return lines


def main() -> None:
    lines = for_the_cellar(replay())
    print(f"{len(lines)} lines for the cellar: {'  '.join(lines[:3])}  ...")
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "rides.txt").write_text("\n".join(lines) + "\n")
        go(folder, date(2026, 12, 19))  # the night after our Friday
        *drivers, total = Path(folder, "bank.txt").read_text().splitlines()
    print(f"the cellar pays {len(drivers)} drivers: {total}")


if __name__ == "__main__":
    main()
