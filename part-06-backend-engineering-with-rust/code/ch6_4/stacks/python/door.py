"""The second door, for programs that speak gRPC. It has a port of its own."""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import suppress
from functools import wraps
from typing import Any, NoReturn

import grpc
from google.protobuf.any_pb2 import Any as Packed
from google.rpc.error_details_pb2 import BadRequest, ErrorInfo
from google.rpc.status_pb2 import Status
from grpc_status.rpc_status import to_status
from letters import REASONS, FieldProblem, Order, Search, mistakes
from office import (
    Delivery,
    Item,
    Kind,
    No,
    Nothing,
    NotOurs,
    Office,
    Stranger,
    bookmark,
    number_of,
)
from pydantic import ValidationError

from promise import lost_pb2 as say
from promise.lost_pb2_grpc import (
    LostThingsServicer,
    add_LostThingsServicer_to_server,
)

type Talk = grpc.aio.ServicerContext[Any, Any]
KINDS: dict[Kind, say.Kind] = {kind: getattr(say, f"KIND_{kind.name}") for kind in Kind}


async def refuse(
    talk: Talk, code: grpc.StatusCode, why: str, *wrong: FieldProblem
) -> NoReturn:
    """One of sixteen numbers, and our own words go along."""
    word, title = next(words for words in REASONS.values() if words[0] == why)
    info = ErrorInfo(reason=word.replace("-", "_").upper(), domain="rides.example")
    details: list[Any] = [info]
    if wrong:
        fields = [
            BadRequest.FieldViolation(
                field=one.field, description=one.problem, reason=one.code.upper()
            )
            for one in wrong
        ]
        details.append(BadRequest(field_violations=fields))
    packed = [Packed() for _ in details]
    for one, detail in zip(packed, details, strict=True):
        one.Pack(detail)
    number = code.value[0]
    await talk.abort_with_status(
        to_status(Status(code=number, message=title, details=packed))
    )
    raise AssertionError("nobody comes here")


async def sorry(talk: Talk, why: No | ValidationError) -> NoReturn:
    """The number of gRPC for every *no*."""
    match why:
        case Stranger():
            await refuse(talk, grpc.StatusCode.UNAUTHENTICATED, Stranger.word)
        case Nothing():
            await refuse(talk, grpc.StatusCode.NOT_FOUND, Nothing.word)
        case NotOurs():
            wrong = [FieldProblem(field="after", code="not_ours", problem=why.title)]
        case ValidationError():
            wrong = mistakes(why)
        case _:
            raise why
    await refuse(talk, grpc.StatusCode.INVALID_ARGUMENT, NotOurs.word, *wrong)


def polite[Q, A](
    ask: Callable[[Door, Q, Talk], Awaitable[A]],
) -> Callable[[Door, Q, Talk], Awaitable[A]]:
    """A handler may raise what it wants. Here, it becomes an answer."""

    @wraps(ask)
    async def asked(self: Door, question: Q, talk: Talk) -> A:
        try:
            return await ask(self, question, talk)
        except (No, ValidationError) as why:
            await sorry(talk, why)

    return asked


def badge(talk: Talk) -> str:
    """The same field as in the first door."""
    field = dict(talk.invocation_metadata() or ()).get("authorization", "")
    return str(field).removeprefix("Bearer ")


def number(text: str) -> int:
    """One thing has only one number, and `03` is not `3`."""
    if not (text.isascii() and text.isdigit()) or str(int(text)) != text:
        raise Nothing
    return int(text)


def thing(item: Item) -> say.Thing:
    """From the words of the office into the numbers of the promise."""
    return say.Thing(
        number=str(item.number),
        kind=KINDS[item.kind],
        what=item.what,
        found_on=item.found_on.isoformat(),
        price=say.Price(amount=item.cents, currency="EUR"),
    )


def delivery(it: Delivery) -> say.Delivery:
    """If nobody has said a floor, we do not say one either."""
    return say.Delivery(
        thing=str(it.number),
        state=say.STATE_ON_ITS_WAY if it.done else say.STATE_ASKED,
        price=say.Price(amount=it.cents, currency="EUR"),
        ring=it.order.ring if it.order else None,
        floor=it.order.floor if it.order else None,
    )


class Door(LostThingsServicer):
    """The class above comes from the promise. Here, we fill it."""

    def __init__(self, office: Office) -> None:
        self.office = office

    async def open(self) -> int:
        """Only here, because it wants to live in the same loop as everything else."""
        longest = [("grpc.max_receive_message_length", 4 * 1024)]
        self.server = grpc.aio.server(options=longest)
        add_LostThingsServicer_to_server(self, self.server)  # type: ignore[no-untyped-call]
        port = self.server.add_insecure_port("127.0.0.1:0")
        await self.server.start()
        print(f"gRPC at 127.0.0.1:{port}", flush=True)
        return port

    async def close(self) -> None:
        await self.server.stop(1)

    @polite
    async def ListThings(
        self, question: say.ListThingsRequest, talk: Talk
    ) -> say.ListThingsResponse:
        who = self.office.who(badge(talk))
        given: dict[str, Any] = {
            name: getattr(question, name)
            for name in ("kind", "after", "limit")
            if question.HasField(name)
        }
        if given.get(
            "kind"
        ):  # a number that we do not know is not the same as no number
            known = {number: kind for kind, number in KINDS.items()}
            given["kind"] = known.get(given["kind"], "?")
        elif "kind" in given:
            del given["kind"]
        search = Search(**given)
        after = number_of(search.after)
        page = self.office.mine(who, after, search.limit, search.kind)
        return say.ListThingsResponse(
            things=map(thing, page.items), bookmark=bookmark(page.seen), more=page.more
        )

    @polite
    async def GetThing(
        self, question: say.GetThingRequest, talk: Talk
    ) -> say.GetThingResponse:
        who = self.office.who(badge(talk))
        return say.GetThingResponse(
            thing=thing(self.office.one(who, number(question.thing)))
        )

    @polite
    async def BringThing(
        self, question: say.BringThingRequest, talk: Talk
    ) -> say.BringThingResponse:
        who = self.office.who(badge(talk))
        which = number(question.thing)
        floor = question.floor if question.HasField("floor") else None
        order = Order(ring=question.ring, floor=floor).of()
        first, it = await self.office.bring(who, which, order)
        return say.BringThingResponse(delivery=delivery(it), first=first)

    @polite
    async def GetDelivery(
        self, question: say.GetDeliveryRequest, talk: Talk
    ) -> say.GetDeliveryResponse:
        who = self.office.who(badge(talk))
        it = self.office.delivery(who, number(question.thing))
        return say.GetDeliveryResponse(delivery=delivery(it))

    async def WatchThings(
        self, question: say.WatchThingsRequest, talk: Talk
    ) -> AsyncIterator[say.WatchThingsResponse]:
        try:
            who = self.office.who(badge(talk))
            after = question.after if question.HasField("after") else None
            since = number_of(after)
        except No as why:
            await sorry(talk, why)
        async for item in self.office.watch(who, since):
            yield say.WatchThingsResponse(
                thing=thing(item), bookmark=bookmark(item.number)
            )
        with suppress(grpc.aio.AbortError):
            await talk.abort(grpc.StatusCode.UNAVAILABLE, "we close now")
