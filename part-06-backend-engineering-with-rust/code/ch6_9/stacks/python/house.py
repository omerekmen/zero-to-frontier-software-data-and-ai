"""The small door with FastAPI. Here, nothing is in the box: no people, no sessions, no passwords. We
take one package for Argon2id and one for passkeys, and everything else is ours.

    uv run --frozen house.py PORT

With `AS_IT_COMES=1`, we leave out what we have added to the settings of the packages."""

import json
import os
import secrets
import sys
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Annotated, Any

import uvicorn
import webauthn
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Body, Depends, FastAPI, HTTPException, Request, Response
from webauthn.helpers.exceptions import WebAuthnException
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

SITE, NAME, SHIFT = "https://rides.example", "rides.example", 12 * 3600
OURS = "AS_IT_COMES" not in os.environ
FINGER = (
    UserVerificationRequirement.REQUIRED
    if OURS
    else UserVerificationRequirement.PREFERRED
)

app = FastAPI()
stirrer = PasswordHasher()
nobody = stirrer.hash(secrets.token_hex())


@dataclass
class Person:
    name: str
    role: str
    kept: str
    handle: bytes = field(default_factory=lambda: secrets.token_bytes(16))


@dataclass
class Key:
    person: Person
    half: bytes
    count: int


people: dict[str, Person] = {}
keys: dict[bytes, Key] = {}
badges: dict[bytes, tuple[Person, float]] = {}
questions: dict[bytes, tuple[bytes, float]] = {}


def give[T](
    response: Response, name: str, drawer: dict[bytes, T], what: T, seconds: int
) -> None:
    """A new word for this browser. We only keep the seal of it."""
    word = secrets.token_urlsafe(32)
    drawer[sha256(word.encode()).digest()] = what
    response.set_cookie(
        name, word, max_age=seconds, secure=True, httponly=True, samesite="lax"
    )


def seal(request: Request, name: str) -> bytes:
    return sha256(request.cookies.get(name, "").encode()).digest()


def who(request: Request) -> Person:
    person, until = badges.get(seal(request, "__Host-badge"), (None, 0.0))
    if person is None or time.time() > until:
        raise HTTPException(401)
    return person


def manager(person: Annotated[Person, Depends(who)]) -> Person:
    if person.role != "manager":
        raise HTTPException(403)
    return person


type Me = Annotated[Person, Depends(who)]
type Letter = Annotated[dict[str, Any], Body()]


@app.middleware("http")
async def only_from_our_own_pages(
    request: Request, go_on: Callable[[Request], Awaitable[Response]]
) -> Response:
    strange = request.headers.get("origin", SITE) != SITE
    if OURS and strange and request.method not in ("GET", "HEAD"):
        return Response(status_code=403)
    return await go_on(request)


@app.post("/register", status_code=204)
def register(name: Annotated[str, Body()], password: Annotated[str, Body()]) -> None:
    if name in people or (OURS and len(password) < 15):
        raise HTTPException(422)
    role = "reception" if people else "manager"  # the first one is the manager
    people[name] = Person(name, role, stirrer.hash(password))


@app.post("/login", status_code=204)
def login(
    response: Response, name: Annotated[str, Body()], password: Annotated[str, Body()]
) -> None:
    person = people.get(name)
    if person is None and not OURS:
        raise HTTPException(401)
    try:
        stirrer.verify(person.kept if person else nobody, password)
    except VerificationError:
        raise HTTPException(401) from None
    if person is None:
        raise HTTPException(401)
    if stirrer.check_needs_rehash(person.kept):
        person.kept = stirrer.hash(password)
    give(response, "__Host-badge", badges, (person, time.time() + SHIFT), SHIFT)


@app.get("/me")
def me(person: Me) -> dict[str, str]:
    return {"name": person.name, "role": person.role}


@app.get("/colleagues")
def colleagues(_: Annotated[Person, Depends(manager)]) -> list[str]:
    return sorted(people)


@app.post("/logout", status_code=204)
def logout(request: Request) -> None:
    badges.pop(seal(request, "__Host-badge"), None)


def answered(request: Request) -> bytes:
    """Every question has one answer."""
    question, until = questions.pop(seal(request, "__Host-question"), (b"", 0.0))
    if time.time() > until:
        raise HTTPException(401)
    return question


@app.post("/passkey/new/question")
def new_question(person: Me, response: Response) -> Any:
    options = webauthn.generate_registration_options(
        rp_id=NAME,
        rp_name="Rides",
        user_id=person.handle,
        user_name=person.name,
        authenticator_selection=AuthenticatorSelectionCriteria(
            resident_key=ResidentKeyRequirement.REQUIRED, user_verification=FINGER
        ),
    )
    give(
        response,
        "__Host-question",
        questions,
        (options.challenge, time.time() + 300),
        300,
    )
    return json.loads(webauthn.options_to_json(options))


@app.post("/passkey/new", status_code=204)
def new_key(person: Me, request: Request, made: Letter) -> None:
    question = answered(request)
    try:
        key = webauthn.verify_registration_response(
            credential=made,
            expected_challenge=question,
            expected_rp_id=NAME,
            expected_origin=SITE,
            require_user_verification=OURS,
        )
    except WebAuthnException:
        raise HTTPException(401) from None
    if key.credential_id in keys:
        raise HTTPException(401)
    keys[key.credential_id] = Key(person, key.credential_public_key, key.sign_count)


@app.post("/passkey/question")
def question(response: Response) -> Any:
    options = webauthn.generate_authentication_options(
        rp_id=NAME, user_verification=FINGER
    )
    give(
        response,
        "__Host-question",
        questions,
        (options.challenge, time.time() + 300),
        300,
    )
    return json.loads(webauthn.options_to_json(options))


@app.post("/passkey", status_code=204)
def with_key(request: Request, response: Response, signed: Letter) -> None:
    question = answered(request)
    key = keys.get(webauthn.base64url_to_bytes(str(signed.get("id", ""))))
    if key is None:
        raise HTTPException(401)
    try:
        done = webauthn.verify_authentication_response(
            credential=signed,
            expected_challenge=question,
            expected_rp_id=NAME,
            expected_origin=SITE,
            credential_public_key=key.half,
            credential_current_sign_count=key.count,
            require_user_verification=OURS,
        )
    except WebAuthnException:
        raise HTTPException(401) from None
    key.count = done.new_sign_count
    give(response, "__Host-badge", badges, (key.person, time.time() + SHIFT), SHIFT)


@app.get("/kept")
def kept() -> dict[str, str]:
    """Only for our experiment: what does this house keep of a password?"""
    return {person.name: person.kept for person in people.values()}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
