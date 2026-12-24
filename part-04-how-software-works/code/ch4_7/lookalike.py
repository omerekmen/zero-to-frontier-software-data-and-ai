"""Names with other letters: what the screen shows, and what is really asked."""

import unicodedata

NAMES = ["münchen.example", "rides.example", "ridеs.example"]

for name in NAMES:
    print(f"{name:18}{name.encode('idna').decode():26}", end="")
    foreign = [unicodedata.name(letter) for letter in name if not letter.isascii()]
    print(", ".join(foreign) or "only the letters a to z")
print("Do the last two look the same? Are they?", NAMES[1] == NAMES[2])
