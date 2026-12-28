"""Letters to the guests."""

SENT: list[tuple[str, str]] = []


def tell(guest: str, words: str) -> None:
    SENT.append((guest, words))
