"""The smallest and the largest value of four rounds, for every program with times."""

from pathlib import Path


def rows(name: str) -> dict[str, list[list[float]]]:
    """For every line with times: one list of numbers for each round."""
    found: dict[str, list[list[float]]] = {}
    for round_ in range(1, 5):
        lines = Path(f"{name}_{round_}.txt").read_text().splitlines()
        for line in lines[1:]:
            label, numbers = line[:14].strip(), line[14:].split()[:-1]
            found.setdefault(label, []).append([float(number) for number in numbers])
    return found


if __name__ == "__main__":
    print("nanoseconds for one price, with 0, 1, 2, 4 and 8 boxes")
    for name in ["python", "rust"]:
        for label, rounds in rows(name).items():
            columns = zip(*rounds, strict=True)
            ranges = [f"{min(times):g}-{max(times):g}" for times in columns]
            print(f"{label:14}" + "".join(f"{text:>14}" for text in ranges))
    print("nanoseconds for one box more")
    for name in ["python", "rust"]:
        for label, rounds in rows(name).items():
            each = [(times[-1] - times[0]) / 8 for times in rounds]
            print(f"{label:14}{f'{min(each):.2f}-{max(each):.2f}':>14}")
