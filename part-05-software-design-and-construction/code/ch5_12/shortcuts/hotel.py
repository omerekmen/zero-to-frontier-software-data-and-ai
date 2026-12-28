"""The hotels, for the first month."""

# TODO(2027-04-01): there is a table for them in the database now. Ask Fatma.
HOTELS = {"Hotel Tejo": 14, "Pensão Lua": 6}


def rooms(name: str) -> int:
    return HOTELS[name]  # TODO: what if somebody writes it differently?
