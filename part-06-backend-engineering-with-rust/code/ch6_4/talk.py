"""The program of the hotel talks to our house, first in JSON, and then in gRPC."""

import json
import re

import grpc

from houses import House, opened
from phone import badge, phone, why
from promise import lost_pb2 as say


def ask(house: House, wish: str, letter: object = None) -> str:
    """Ask in JSON, and show both sides. The answer says where to go on."""
    answer = house.ask(wish, letter)
    print(f"> {wish}" + (f"  {json.dumps(letter)}" if letter else ""))
    text = json.dumps(answer.json(), indent=1, ensure_ascii=False)
    text = re.sub(
        r"\{\s+([^{}\[\]]{,90})\s+\}",
        lambda m: "{" + " ".join(m[1].split()) + "}",
        text,
    )
    print(f"< {answer.status} {answer.kind}\n{text}\n")
    here = answer.json()
    return str(here.get("next") or here.get("news"))


def main() -> None:
    with opened("rust") as house:
        more = ask(house, "GET /v1/things?limit=2")
        ask(house, f"GET {more.replace('limit=2', 'limit=1')}")
        ask(house, "PUT /v1/things/5/delivery", {"ring": "Reception", "floor": 0})
        ask(house, "PUT /v1/things/5/delivery", {"ring": "", "flor": 3})

        print("The same house, the same port, and the other language:\n")
        with phone(house) as lost:
            page = lost.ListThings(say.ListThingsRequest(limit=1), metadata=badge())
            print(f"> ListThings(limit=1)\n< {type(page).__name__}\n{page}")
            order = say.BringThingRequest(thing="6", ring="Reception", floor=0)
            print(
                f"> BringThing(thing='6', ring='Reception', floor=0)\n< {lost.BringThing(order, metadata=badge())}"
            )
            try:
                lost.BringThing(
                    say.BringThingRequest(thing="7", floor=41), metadata=badge()
                )
            except grpc.RpcError as no:
                print(f"> BringThing(thing='7', floor=41)\n< {why(no)}")

            print("\nNow we listen, and Ben finds something:\n")
            ask_ = say.WatchThingsRequest(after=page.bookmark)
            news = lost.WatchThings(ask_, metadata=badge())
            for _ in range(9):
                next(news)
            house.find(21, "pink umbrella")
            print(f"< {next(news)}")


if __name__ == "__main__":
    main()
