"""One line of a bill, for new phones and for old ones."""


def metres(way: float) -> int:
    # TODO(2027-02-15): old phones still send kilometres. Then take this away.
    return round(way * 1000) if way < 100 else round(way)
