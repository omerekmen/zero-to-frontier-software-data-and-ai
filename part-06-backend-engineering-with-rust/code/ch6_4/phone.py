"""The other language: a line to a house that speaks gRPC."""

from collections.abc import Iterator
from contextlib import contextmanager

import grpc
from google.rpc.error_details_pb2 import BadRequest, ErrorInfo
from grpc_status.rpc_status import from_call

from houses import HOTEL, House
from promise.lost_pb2_grpc import LostThingsStub

DIRECT = (("grpc.enable_http_proxy", 0),)


@contextmanager
def phone(house: House) -> Iterator[LostThingsStub]:
    """Everything that stands in the promise is a function here."""
    with grpc.insecure_channel(f"127.0.0.1:{house.second_port}", DIRECT) as line:
        yield LostThingsStub(line)  # type: ignore[no-untyped-call]


def badge(name: str = HOTEL) -> tuple[tuple[str, str], ...]:
    """Every question shows it."""
    return (("authorization", f"Bearer {name}"),)


def why(no: grpc.RpcError) -> tuple[str, str, list[tuple[str, str]]]:
    """The number of gRPC, our own word, and what is wrong with every field."""
    word, wrong = "", list[tuple[str, str]]()
    assert isinstance(no, grpc.Call)
    status = from_call(no)
    for packed in status.details if status else ():
        info, bad = ErrorInfo(), BadRequest()
        if packed.Unpack(info):
            word = info.reason
        elif packed.Unpack(bad):
            wrong = [(one.field, one.reason) for one in bad.field_violations]
    return no.code().name, word, wrong
