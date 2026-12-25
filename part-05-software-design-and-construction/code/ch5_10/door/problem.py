"""What went wrong, in one form for all doors (RFC 9457)."""

from .web import Answer

DOCS = "https://rides.example/problems/"


class Problem(Exception):
    def __init__(
        self,
        status: int,
        kind: str,
        title: str,
        headers: dict[str, str] | None = None,
        **more: object,
    ) -> None:
        super().__init__(title)
        self.status, self.kind, self.title = status, kind, title
        self.headers, self.more = headers or {}, more

    def answer(self) -> Answer:
        words = {
            "type": DOCS + self.kind,  # for programs, and it never changes
            "title": self.title,  # for people, and it may be translated
            "status": self.status,
            **self.more,
        }
        headers = {"Content-Type": "application/problem+json", **self.headers}
        return Answer(self.status, words, headers)
