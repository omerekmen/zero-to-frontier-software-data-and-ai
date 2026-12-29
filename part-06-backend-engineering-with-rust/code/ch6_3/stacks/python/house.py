"""The house with FastAPI. What a handler needs stands in its first line, and FastAPI brings it.

python house.py server FOLDER PORT DAY [BANK]
"""

import signal
import socket
import sys
from asyncio import timeout
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from time import perf_counter
from typing import Annotated

import uvicorn
from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from office import No, Office, Refused, euros
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.exceptions import HTTPException
from starlette.requests import ClientDisconnect
from starlette.types import ASGIApp, Message, Receive, Scope, Send

LETTER = 10  # seconds
LONGEST_PHOTO = 2 * 1024 * 1024
LONGEST_NOTE = 4 * 1024
LOOK = ["GET", "HEAD"]


class Note(BaseModel):
    """Where does the courier ring?"""

    model_config = ConfigDict(extra="forbid", strict=True)
    ring: Annotated[str, Field(min_length=1, max_length=40, pattern=r"\S")]
    floor: Annotated[int, Field(ge=-128, le=127)] | None = None


async def rest(letter: Request, longest: int) -> bytes:
    """The rest of the letter, if it is not longer than this."""
    if int(letter.headers.get("content-length", 0)) > longest:
        raise Refused(No.TOO_LONG)
    signs = bytearray()
    try:
        async with timeout(LETTER):
            async for piece in letter.stream():
                signs += piece
                if len(signs) > longest:
                    raise Refused(No.TOO_LONG)
    except TimeoutError:
        raise Refused(No.LATE) from None
    except ClientDisconnect:  # half a letter is no letter
        raise Refused(No.DOUBTFUL) from None
    return bytes(signs)


async def note(letter: Request) -> Note:
    """FastAPI can do this by itself, but then a wrong kind, no JSON and a wrong field are all 422."""
    kind = letter.headers.get("content-type", "").partition(";")[0].strip().lower()
    body = await rest(letter, LONGEST_NOTE)
    if kind != "application/json":
        raise Refused(No.KIND)
    try:
        return Note.model_validate_json(body)
    except ValidationError as why:
        broken = any(error["type"] == "json_invalid" for error in why.errors())
        raise Refused(No.NO_JSON if broken else No.WRONG) from None


def badge(letter: Request) -> str:
    """The badge, or an empty word."""
    field = letter.headers.get("authorization", "")
    return field.removeprefix("Bearer ").strip() if field.startswith("Bearer ") else ""


def number(thing: str) -> int:
    """The number in the path. If it is no number, there is nothing here."""
    if not (thing.isascii() and thing.isdigit()):
        raise Refused(No.NOTHING)
    return int(thing)


Badge = Annotated[str, Depends(badge)]
Number = Annotated[int, Depends(number)]


class Envelope:
    """Lies around everything else: exactly one house, and a clock."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        begin = perf_counter()

        async def stamped(message: Message) -> None:
            if message["type"] == "http.response.start":
                took = f"desk;dur={(perf_counter() - begin) * 1e3:.2f}"
                message["headers"] = [
                    *message["headers"],
                    (b"server-timing", took.encode()),
                ]
            await send(message)

        if scope["type"] != "http":
            await self.app(scope, receive, send)
        elif sum(name == b"host" for name, _ in scope["headers"]) != 1:
            await sorry(No.DOUBTFUL)(scope, receive, stamped)
        else:
            await self.app(scope, receive, stamped)


def sorry(no: No, headers: dict[str, str] | None = None) -> JSONResponse:
    """Every *no* is an answer in our own words."""
    status, words = no.value
    return JSONResponse({"error": words}, status, headers)


def build(office: Office) -> FastAPI:
    """Which desk is for which wish?"""

    @asynccontextmanager
    async def evening(_: FastAPI) -> AsyncIterator[None]:
        office.open()
        yield
        await office.quiet()

    house = FastAPI(lifespan=evening, openapi_url=None)
    house.add_middleware(Envelope)

    @house.exception_handler(Refused)
    async def refused(_: Request, why: Refused) -> JSONResponse:
        return sorry(why.no)

    @house.exception_handler(HTTPException)
    async def from_the_router(_: Request, why: HTTPException) -> JSONResponse:
        return sorry(No.METHOD if why.status_code == 405 else No.NOTHING, why.headers)

    @house.api_route("/health", methods=LOOK)
    async def health() -> dict[str, bool]:
        return {"ok": True}

    @house.api_route("/things", methods=LOOK)
    async def things(badge: Badge) -> list[dict[str, int | str]]:
        mine = office.mine(badge)
        home = euros(office.accounts[badge][1])
        return [
            {"thing": thing, "what": it.what, "home": home}
            for thing, it in mine.items()
        ]

    @house.post("/things/{thing}/bring")
    async def bring(
        badge: Badge, thing: Number, _: Annotated[Note, Depends(note)]
    ) -> JSONResponse:
        status, what, home = await office.bring(badge, thing)
        if status == 202:
            return JSONResponse({"we are": "still working on it"}, status)
        return JSONResponse({"on its way": what, "home": home}, status)

    @house.api_route("/things/{thing}/photo", methods=[*LOOK, "PUT"])
    async def photo(badge: Badge, thing: Number, letter: Request) -> Response:
        lying = office.one(badge, thing)  # before we read two million signs
        if letter.method == "PUT":
            lying.photo = await rest(letter, LONGEST_PHOTO)
            return Response(status_code=204)
        if lying.photo is None:
            raise Refused(No.NOTHING)
        return Response(lying.photo, media_type="image/jpeg")

    return house


class Server(uvicorn.Server):
    """uvicorn, but it says when the door is open."""

    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets)
        for door in sockets or []:
            print(f"open at 127.0.0.1:{door.getsockname()[1]}", flush=True)


def main() -> None:
    """Open the office and the door."""
    _, folder, port, day, *bank = sys.argv[1:]
    office = Office(Path(folder), int(day), int(bank[0] if bank else 250) / 1e3)
    door = socket.create_server(("127.0.0.1", int(port)), backlog=1_024)
    signal.signal(
        signal.SIGTERM, lambda *_: sys.exit()
    )  # uvicorn sends it to us again at the end
    config = uvicorn.Config(
        build(office),
        log_level="warning",
        timeout_graceful_shutdown=5,
        server_header=False,
    )
    Server(config).run(sockets=[door])


if __name__ == "__main__":
    main()
