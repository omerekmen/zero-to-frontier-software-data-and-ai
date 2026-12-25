"""The same key, the same answer."""

import json
from collections.abc import Callable
from hashlib import sha256

from .problem import Problem
from .shelf import Shelf
from .web import Answer, Question


def once(shelf: Shelf, question: Question, work: Callable[[], Answer]) -> Answer:
    """The work, and the memory that it is done, are one single step."""
    key = question.headers.get("Idempotency-Key")
    if not key:
        raise Problem(400, "key-is-missing", "Please send an Idempotency-Key")
    words = f"{question.method} {question.path} ".encode() + question.body
    fingerprint = sha256(words).hexdigest()
    with shelf.together():
        ask = "SELECT question, status, body, headers FROM keys WHERE key = ?"
        if known := shelf.db.execute(ask, (key,)).fetchone():
            before, status, body, headers = known
            if before != fingerprint:
                title = "This key belongs to another question"
                raise Problem(422, "key-is-used", title)
            return Answer(status, json.loads(body), json.loads(headers))
        answer = work()
        memory = (
            key,
            fingerprint,
            answer.status,
            json.dumps(answer.body),
            json.dumps(dict(answer.headers)),
        )
        shelf.db.execute("INSERT INTO keys VALUES (?, ?, ?, ?, ?)", memory)
        return answer
