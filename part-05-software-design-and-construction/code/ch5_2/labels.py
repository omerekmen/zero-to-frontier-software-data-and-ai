"""Comments that a computer can check: python3.15 -m doctest labels.py"""

FREE_SECONDS = 300


def minutes(seconds: int) -> int:
    """Every minute that has begun counts.

    >>> minutes(300)
    5
    >>> minutes(301)
    6
    """
    return -(-seconds // 60)


def is_free(seconds: int) -> bool:
    """Whoever cancels after five minutes or earlier pays nothing.

    >>> is_free(299)
    True
    >>> is_free(300)
    True
    """
    return seconds < FREE_SECONDS
