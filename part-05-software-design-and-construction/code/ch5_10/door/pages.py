"""Bookmarks for long lists."""

import json
from base64 import urlsafe_b64decode, urlsafe_b64encode

from .problem import Problem


def bookmark(last: int) -> str:
    """Whoever gets it brings it back as it is. What is inside is our business."""
    return urlsafe_b64encode(json.dumps({"last": last}).encode()).decode().rstrip("=")


def find(mark: str) -> int:
    try:
        return int(json.loads(urlsafe_b64decode(mark + "=="))["last"])
    except (ValueError, LookupError, TypeError) as error:
        title = "This bookmark is not from us"
        raise Problem(400, "unknown-bookmark", title) from error
