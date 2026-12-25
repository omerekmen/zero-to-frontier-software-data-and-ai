"""A door for programs: the phones of the drivers, and the hotels. JSON comes in and goes out."""

import json

from ..office import NO, Office, Unknown
from .web import Answer, Question


def answer(office: Office, question: Question) -> Answer:
    try:
        said = json.loads(question.body or "{}")
        match question.path.split("/")[2:]:
            case ["requests"]:
                number, price = office.ask(
                    said["guest"], said["km"], shared=said.get("shared", False)
                )
                return say(201, request=number, cents=price.cents)
            case ["requests", number, "accept"]:
                office.accept(int(number), said["driver"], said["minutes"])
                return say(200)
            case ["requests", number, "get_in"]:
                office.get_in(int(number))
                return say(200)
            case ["requests", number, "get_out"]:
                return say(200, cents=office.get_out(int(number)).cents)
            case ["requests", number, "cancel"]:
                return say(200, cents=office.cancel(int(number)).cents)
    except KeyError, ValueError, TypeError:
        return say(400, problem="this question is not complete")
    except Unknown as number:
        return say(404, problem=f"nobody knows request {number}")
    except NO as no:
        return say(409, problem=str(no))
    return say(404, problem="there is nothing here")


def say(status: int, **words: object) -> Answer:
    return Answer(status, "application/json", json.dumps(words))
