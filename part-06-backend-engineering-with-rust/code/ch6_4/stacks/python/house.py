"""The house with FastAPI. The types in the first line of a handler make most of the paper.

python house.py server FOLDER PORT DAY [BANK]
"""

import asyncio
import signal
import socket
import sys
from collections.abc import AsyncIterable, AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

import uvicorn
from door import Door
from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi import Path as InAddress
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.sse import EventSourceResponse, ServerSentEvent
from letters import (
    REASONS,
    Delivery,
    FieldProblem,
    Order,
    Problem,
    Search,
    Thing,
    Things,
    mistakes,
)
from office import Caller, No, Nothing, NotOurs, Office, Stranger, bookmark, number_of
from starlette.exceptions import HTTPException

OURS = {"format": "ours"}  # only we can make such a text


def refused(status: int, *errors: FieldProblem, **headers: str) -> JSONResponse:
    """Every *no* has the same form (RFC 9457)."""
    word, title = REASONS[status]
    kind = f"https://rides.example/problems/{word}"
    problem = Problem(type=kind, title=title, status=status, errors=list(errors))
    kind = "application/problem+json"
    return JSONResponse(problem.model_dump(), status, headers, media_type=kind)


def no(*statuses: int) -> dict[int | str, dict[str, Any]]:
    """What can go wrong. FastAPI does not see it, so somebody writes it next to every handler."""
    shape = {"schema": {"$ref": "#/components/schemas/Problem"}}
    content = {"application/problem+json": shape}
    return {
        status: {"description": REASONS[status][1], "content": content}
        for status in statuses
    }


class House(FastAPI):
    """FastAPI only knows the shapes that it sees. So we add the shape of our problems."""

    def openapi(self) -> dict[str, Any]:
        paper = super().openapi()
        if "Problem" not in paper["components"]["schemas"]:
            place = "#/components/schemas/{model}"
            shape = Problem.model_json_schema(ref_template=place)
            paper["components"]["schemas"] |= shape.pop("$defs") | {"Problem": shape}
        return paper


def here(letter: Request) -> Office:
    """The office of this house."""
    office: Office = letter.app.state.office
    return office


Here = Annotated[Office, Depends(here)]
Bearer = Annotated[
    HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
]


def caller(office: Here, badge: Bearer) -> Caller:
    """Somebody whose badge we know."""
    return office.who(badge.credentials if badge else "")


def number(thing: Annotated[str, InAddress(description="Its number")]) -> int:
    """`3`, `03` and `+3` are the same number, but one thing has only one address."""
    if not (thing.isascii() and thing.isdigit()) or str(int(thing)) != thing:
        raise Nothing
    return int(thing)


def go_on(
    after: Annotated[str | None, Query(json_schema_extra=OURS)] = None,
    last_event_id: Annotated[str | None, Header(json_schema_extra=OURS)] = None,
) -> int:
    """If the line was cut, a browser says by itself where it wants to go on."""
    return number_of(last_event_id or after)


Badge = Annotated[Caller, Depends(caller)]
Number = Annotated[int, Depends(number)]


def build(office: Office, second: Door | None = None) -> FastAPI:
    """Which desk is for which wish? The second door opens and closes with the first one."""

    @asynccontextmanager
    async def evening(_: FastAPI) -> AsyncIterator[None]:
        office.open()
        if second:
            await second.open()
        yield
        if second:
            await second.close()
        await office.quiet()

    house = House(
        title="Rides, lost and found",
        version="1.0.0",
        lifespan=evening,
        openapi_url="/v1/openapi.json",
    )
    house.state.office = office

    @house.exception_handler(No)
    async def from_the_office(_: Request, why: No) -> JSONResponse:
        match why:
            case Stranger():
                return refused(401, **{"WWW-Authenticate": "Bearer"})
            case NotOurs():
                wrong = FieldProblem(field="after", code="not_ours", problem=why.title)
                return refused(422, wrong)
        return refused(404)

    @house.exception_handler(HTTPException)
    async def from_the_router(_: Request, why: HTTPException) -> JSONResponse:
        known = why.status_code if why.status_code in REASONS else 400
        return refused(known, **(why.headers or {}))

    @house.exception_handler(RequestValidationError)
    async def wrong(letter: Request, why: RequestValidationError) -> JSONResponse:
        """FastAPI says 422 to everything, even if it cannot read a word."""
        kind = letter.headers.get("content-type", "").partition(";")[0].strip()
        if letter.method == "PUT" and kind.lower() != "application/json":
            return refused(415)
        if any(error["type"] == "json_invalid" for error in why.errors()):
            return refused(400)
        return refused(422, *mistakes(why))

    @house.get("/v1/things", operation_id="listThings", responses=no(401, 422))
    async def things(
        office: Here, who: Badge, search: Annotated[Search, Query()]
    ) -> Things:
        after = number_of(search.after)
        page = office.mine(who, after, search.limit, search.kind)
        return Things.of(page, search)

    @house.get("/v1/things/{thing}", operation_id="getThing", responses=no(401, 404))
    async def one(office: Here, who: Badge, thing: Number) -> Thing:
        return Thing.of(office.one(who, thing))

    @house.put(
        "/v1/things/{thing}/delivery",
        operation_id="bringThing",
        response_model=Delivery,
        responses={
            201: {"model": Delivery, "description": "You are the first one who asks"},
            202: {"model": Delivery, "description": "We are still working on it"},
            **no(400, 401, 404, 415, 422),
        },
    )
    async def bring(
        office: Here, who: Badge, thing: Number, order: Order
    ) -> JSONResponse:
        first, delivery = await office.bring(who, thing, order.of())
        status = (201 if first else 200) if delivery.done else 202
        return JSONResponse(Delivery.of(delivery).model_dump(), status)

    @house.get(
        "/v1/things/{thing}/delivery",
        operation_id="getDelivery",
        responses=no(401, 404),
    )
    async def delivery(office: Here, who: Badge, thing: Number) -> Delivery:
        return Delivery.of(office.delivery(who, thing))

    @house.get(
        "/v1/news",
        operation_id="watchThings",
        response_class=EventSourceResponse,
        responses=no(401, 422),
    )
    async def news(
        office: Here, who: Badge, since: Annotated[int, Depends(go_on)]
    ) -> AsyncIterable[ServerSentEvent]:
        async for item in office.watch(who, since):
            mark = bookmark(item.number)
            yield ServerSentEvent(data=Thing.of(item), event="thing", id=mark)

    return house


class Server(uvicorn.Server):
    """uvicorn, but it says when the door is open, and it listens to the keys."""

    def __init__(self, config: uvicorn.Config, office: Office) -> None:
        super().__init__(config)
        self.office = office

    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets)
        self.keys = asyncio.create_task(self.listen_to_the_keys())
        for door in sockets or []:
            print(f"open at 127.0.0.1:{door.getsockname()[1]}", flush=True)

    async def listen_to_the_keys(self) -> None:
        """Ben calls, and somebody types it in."""
        keys = asyncio.StreamReader()
        await asyncio.get_running_loop().connect_read_pipe(
            lambda: asyncio.StreamReaderProtocol(keys), sys.stdin
        )
        async for line in keys:
            ride, _, what = line.decode().strip().partition(" ")
            await self.office.find(int(ride), what)

    async def shutdown(self, sockets: list[socket.socket] | None = None) -> None:
        """First, everybody who listens goes home. Otherwise we would wait for him for ever."""
        self.office.closing = True
        self.office.ring()
        await super().shutdown(sockets)


def main() -> None:
    """Open the office and both doors."""
    _, folder, port, day, *bank = sys.argv[1:]
    office = Office(Path(folder), int(day), int(bank[0] if bank else 250) / 1e3)
    door = socket.create_server(("127.0.0.1", int(port)), backlog=1_024)
    signal.signal(
        signal.SIGTERM, lambda *_: sys.exit()
    )  # uvicorn sends it to us again at the end
    config = uvicorn.Config(
        build(office, Door(office)),
        log_level="warning",
        timeout_graceful_shutdown=5,
        server_header=False,
    )
    Server(config, office).run(sockets=[door])


if __name__ == "__main__":
    main()
