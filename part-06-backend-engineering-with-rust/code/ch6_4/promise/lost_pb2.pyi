from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Kind(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    KIND_UNSPECIFIED: _ClassVar[Kind]
    KIND_UMBRELLA: _ClassVar[Kind]
    KIND_WALLET: _ClassVar[Kind]
    KIND_PHONE: _ClassVar[Kind]
    KIND_KEYS: _ClassVar[Kind]
    KIND_CLOTHES: _ClassVar[Kind]
    KIND_OTHER: _ClassVar[Kind]

class State(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    STATE_UNSPECIFIED: _ClassVar[State]
    STATE_ASKED: _ClassVar[State]
    STATE_ON_ITS_WAY: _ClassVar[State]
KIND_UNSPECIFIED: Kind
KIND_UMBRELLA: Kind
KIND_WALLET: Kind
KIND_PHONE: Kind
KIND_KEYS: Kind
KIND_CLOTHES: Kind
KIND_OTHER: Kind
STATE_UNSPECIFIED: State
STATE_ASKED: State
STATE_ON_ITS_WAY: State

class ListThingsRequest(_message.Message):
    __slots__ = ("kind", "after", "limit")
    KIND_FIELD_NUMBER: _ClassVar[int]
    AFTER_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    kind: Kind
    after: str
    limit: int
    def __init__(self, kind: _Optional[_Union[Kind, str]] = ..., after: _Optional[str] = ..., limit: _Optional[int] = ...) -> None: ...

class ListThingsResponse(_message.Message):
    __slots__ = ("things", "bookmark", "more")
    THINGS_FIELD_NUMBER: _ClassVar[int]
    BOOKMARK_FIELD_NUMBER: _ClassVar[int]
    MORE_FIELD_NUMBER: _ClassVar[int]
    things: _containers.RepeatedCompositeFieldContainer[Thing]
    bookmark: str
    more: bool
    def __init__(self, things: _Optional[_Iterable[_Union[Thing, _Mapping]]] = ..., bookmark: _Optional[str] = ..., more: _Optional[bool] = ...) -> None: ...

class GetThingRequest(_message.Message):
    __slots__ = ("thing",)
    THING_FIELD_NUMBER: _ClassVar[int]
    thing: str
    def __init__(self, thing: _Optional[str] = ...) -> None: ...

class GetThingResponse(_message.Message):
    __slots__ = ("thing",)
    THING_FIELD_NUMBER: _ClassVar[int]
    thing: Thing
    def __init__(self, thing: _Optional[_Union[Thing, _Mapping]] = ...) -> None: ...

class BringThingRequest(_message.Message):
    __slots__ = ("thing", "ring", "floor")
    THING_FIELD_NUMBER: _ClassVar[int]
    RING_FIELD_NUMBER: _ClassVar[int]
    FLOOR_FIELD_NUMBER: _ClassVar[int]
    thing: str
    ring: str
    floor: int
    def __init__(self, thing: _Optional[str] = ..., ring: _Optional[str] = ..., floor: _Optional[int] = ...) -> None: ...

class BringThingResponse(_message.Message):
    __slots__ = ("delivery", "first")
    DELIVERY_FIELD_NUMBER: _ClassVar[int]
    FIRST_FIELD_NUMBER: _ClassVar[int]
    delivery: Delivery
    first: bool
    def __init__(self, delivery: _Optional[_Union[Delivery, _Mapping]] = ..., first: _Optional[bool] = ...) -> None: ...

class GetDeliveryRequest(_message.Message):
    __slots__ = ("thing",)
    THING_FIELD_NUMBER: _ClassVar[int]
    thing: str
    def __init__(self, thing: _Optional[str] = ...) -> None: ...

class GetDeliveryResponse(_message.Message):
    __slots__ = ("delivery",)
    DELIVERY_FIELD_NUMBER: _ClassVar[int]
    delivery: Delivery
    def __init__(self, delivery: _Optional[_Union[Delivery, _Mapping]] = ...) -> None: ...

class WatchThingsRequest(_message.Message):
    __slots__ = ("after",)
    AFTER_FIELD_NUMBER: _ClassVar[int]
    after: str
    def __init__(self, after: _Optional[str] = ...) -> None: ...

class WatchThingsResponse(_message.Message):
    __slots__ = ("thing", "bookmark")
    THING_FIELD_NUMBER: _ClassVar[int]
    BOOKMARK_FIELD_NUMBER: _ClassVar[int]
    thing: Thing
    bookmark: str
    def __init__(self, thing: _Optional[_Union[Thing, _Mapping]] = ..., bookmark: _Optional[str] = ...) -> None: ...

class Thing(_message.Message):
    __slots__ = ("number", "kind", "what", "found_on", "price")
    NUMBER_FIELD_NUMBER: _ClassVar[int]
    KIND_FIELD_NUMBER: _ClassVar[int]
    WHAT_FIELD_NUMBER: _ClassVar[int]
    FOUND_ON_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    number: str
    kind: Kind
    what: str
    found_on: str
    price: Price
    def __init__(self, number: _Optional[str] = ..., kind: _Optional[_Union[Kind, str]] = ..., what: _Optional[str] = ..., found_on: _Optional[str] = ..., price: _Optional[_Union[Price, _Mapping]] = ...) -> None: ...

class Delivery(_message.Message):
    __slots__ = ("thing", "state", "price", "ring", "floor")
    THING_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    RING_FIELD_NUMBER: _ClassVar[int]
    FLOOR_FIELD_NUMBER: _ClassVar[int]
    thing: str
    state: State
    price: Price
    ring: str
    floor: int
    def __init__(self, thing: _Optional[str] = ..., state: _Optional[_Union[State, str]] = ..., price: _Optional[_Union[Price, _Mapping]] = ..., ring: _Optional[str] = ..., floor: _Optional[int] = ...) -> None: ...

class Price(_message.Message):
    __slots__ = ("amount", "currency")
    AMOUNT_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_FIELD_NUMBER: _ClassVar[int]
    amount: int
    currency: str
    def __init__(self, amount: _Optional[int] = ..., currency: _Optional[str] = ...) -> None: ...
