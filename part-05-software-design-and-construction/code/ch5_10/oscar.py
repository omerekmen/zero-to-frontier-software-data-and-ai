"""Oscar has eight ideas for the next version. The guard reads them before a stranger does."""

from collections import Counter
from copy import deepcopy

from compat import Guard, Json
from contract import API


def next_version(api: Json) -> Json:
    api = deepcopy(api)
    schemas = api["components"]["schemas"]
    ride, order = schemas["Ride"], schemas["Order"]
    ride["properties"]["seats"] = {"type": "integer"}
    ride["properties"]["state"]["enum"].append("in_traffic")
    ride["properties"]["price"] = {"type": "integer"}  # an object is so much to write
    ride["required"].remove("asked_at")
    order["properties"]["child_seat"] = {"type": "boolean"}
    order["properties"]["phone"] = {"type": "string"}
    order["required"].append("phone")  # so that Ben can call
    api["paths"]["/rides/{number}/cancellation"]["put"]["responses"]["204"] = {
        "description": "There is nothing to say"
    }
    del api["paths"]["/rides/{number}/cancellation"]["put"]["responses"]["200"]
    del api["paths"]["/rides"]["get"]["parameters"][1]  # who needs so many pages?
    return api


def main() -> None:
    notes = Guard(API, next_version(API)).look()
    for note in notes:
        print(f"{note.mark} {note.where}: {note.text}")
    count = Counter(note.mark for note in notes)
    print(
        f"\n{count['+']} nobody notices, {count['?']} it depends, {count['!']} not like this"
    )


if __name__ == "__main__":
    main()
