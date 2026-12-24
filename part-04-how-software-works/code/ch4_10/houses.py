"""One door, and behind it two copies of Rides and a museum. Uses the ports 8000 to 8003."""

from client import Client
from web import Request

from front import Address, Front, rewrite
from restart import DOOR, end, start, wait_until_ready

HOUSES: dict[str, list[Address]] = {
    "rides.example": [("127.0.0.1", 8001), ("127.0.0.1", 8002)],
    "museum.test": [("127.0.0.1", 8003)],
}


def visit(name: str) -> None:
    with Client(DOOR, name) as visitor:
        reply = visitor.ask("GET", "/who")
    text = reply.body.decode().split("\n")[0]
    print(f"  {name:14}->  {text if reply.status == 200 else f'{reply.status} {text}'}")


if __name__ == "__main__":
    question = {
        "host": "rides.example",
        "accept": "*/*",
        "connection": "keep-alive",
        "x-forwarded-for": "8.8.8.8",
    }
    request = Request("GET", "/price", "city=Lisbon&km=6.4", question)
    print("What the app gets, if somebody at 203.0.113.9 claims to be 8.8.8.8:")
    for line in rewrite(request, "203.0.113.9").decode().splitlines()[:-1]:
        print("  " + line)
    ports = (("Rides, copy 1", 8001), ("Rides, copy 2", 8002), ("the museum", 8003))
    one, two, museum = [wait_until_ready(start(name, port)) for name, port in ports]
    Front(HOUSES, DOOR).start()
    print("Who answers?")
    for name in ("rides.example", "rides.example", "museum.test", "cafe.example"):
        visit(name)
    end(one)
    print("The first copy of Rides has ended:")
    visit("rides.example")
    visit("rides.example")
    end(two)
    print("And now the second one:")
    visit("rides.example")
    visit("museum.test")
    end(museum)
