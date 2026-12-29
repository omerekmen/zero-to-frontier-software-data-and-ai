"""Two letters on one line, and everything that comes back, sign by sign.

python talk.py [DOOR]
"""

import sys

from doors import NOTE, Phone, letter, office
from ways import open_door


def wishes(count: int = len(NOTE)) -> bytes:
    """She wants her umbrella, and then she looks at the list. She has counted her note herself."""
    note = letter(
        "POST /things/3/bring", "ana-17", NOTE, content_type="application/json"
    )
    right, wrong = (
        f"content-length: {len(NOTE)}".encode(),
        f"content-length: {count}".encode(),
    )
    return note.replace(right, wrong) + letter(
        "GET /things", "ana-17", connection="close"
    )


def main(name: str) -> None:
    """Write both letters in one go, and read until the server hangs up."""
    with office() as folder, open_door(name, folder) as door, Phone(door.port) as phone:
        print(wishes().decode().replace("\r\n", "\n") + "-" * 40)
        phone.write(wishes())
        while phone.more():
            pass
        print(phone.table.decode().replace("\r\n", "\n") + "\n" + "-" * 40)
    for count in (25, 26, 27):
        with (
            office() as folder,
            open_door(name, folder) as door,
            Phone(door.port) as phone,
        ):
            phone.write(wishes(count))
            says = []
            for _ in range(2):
                answer = phone.read()
                words = answer.json()
                why = (
                    words["error"]
                    if isinstance(words, dict) and "error" in words
                    else "yes"
                )
                says.append(f"{answer.status} {why}")
        print(f"she counts {count}: {says[0]:<22} and then {says[1]}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "by_hand")
