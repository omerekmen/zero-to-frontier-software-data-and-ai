"""Pattern words in the names of three standard libraries."""

import csv
from collections import Counter
from pathlib import Path

if __name__ == "__main__":
    with Path("names/found.csv").open() as file:
        rows = list(csv.DictReader(file))
    types = {row["language"]: int(row["types"]) for row in rows}
    found = Counter((row["pattern"], row["language"]) for row in rows)
    print("in the name   " + "".join(f"{language:>9}" for language in types))
    print("(all types)   " + "".join(f"{number:9,}" for number in types.values()))
    for pattern in dict.fromkeys(row["pattern"] for row in rows):
        counts = [found[pattern, language] for language in types]
        print(f"{pattern:14}" + "".join(f"{count:9}" for count in counts))
