"""Exercise 12: a question may arrive twice, but the car comes only once."""

import json

from client import Client
from web import Answer, Request, Server

rides: list[str] = []
answers: dict[str, Answer] = {}  # what we have already said to which order


def handler(request: Request) -> Answer:
    key = request.headers.get("idempotency-key", "")
    if not key:
        return Answer(400, b"An order needs a key\n")
    if key not in answers:
        rides.append(json.loads(request.body)["to"])
        answers[key] = Answer(201, f"ride {len(rides)} to {rides[-1]}".encode())
    return answers[key]


if __name__ == "__main__":
    with Client(Server(handler).start().address) as phone:
        for key, place in (("a1", "Airport"), ("a1", "Airport"), ("b7", "Airport")):
            order = json.dumps({"to": place}).encode()
            reply = phone.ask("POST", "/rides", {"Idempotency-Key": key}, order)
            print(f"order {key}: {reply.status} {reply.body.decode()}")
    print("cars that come:", len(rides))
