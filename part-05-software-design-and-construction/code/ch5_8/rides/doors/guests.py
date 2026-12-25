"""A door for people with a browser. In comes a form, and out goes a page."""

from html import escape
from urllib.parse import parse_qsl

from ..model.money import Money
from ..office import NO, Office, Unknown
from .web import Answer, Question


def answer(office: Office, question: Question) -> Answer:
    """The controller: it reads the question, and asks the office."""
    form = dict(parse_qsl(question.body))
    try:
        match question.method, question.path:
            case "GET", "/":
                return start_page()
            case "POST", "/ask":
                guest, km = form["guest"], float(form["km"])
                number, price = office.ask(guest, km, shared="shared" in form)
                return offer_page(guest, number, price)
            case "POST", "/cancel":
                number = int(form["number"])
                return goodbye_page(office.cancel(number))
    except KeyError, ValueError:
        return page(400, "Something is missing", "<p>Please look at the form.</p>")
    except Unknown as number:
        return page(404, f"We do not know request {number}", "")
    except NO as no:
        return page(409, "This is not possible", f"<p>{escape(str(no))}</p>")
    return page(404, "There is nothing here", "")


# The views: they get a value, and make a page of it.


def start_page() -> Answer:
    return page(
        200,
        "Where do you want to go?",
        '<form method="post" action="/ask">'
        '<input name="guest"><input name="km"><button>Ask for a car</button></form>',
    )


def offer_page(guest: str, number: int, price: Money) -> Answer:
    return page(
        200,
        f"A car for {escape(guest)}",
        f"<p>Your price: <b>{euros(price)}</b></p>"
        '<form method="post" action="/cancel">'
        f'<button name="number" value="{number}">I have changed my mind</button></form>',
    )


def goodbye_page(price: Money) -> Answer:
    text = f"It costs {euros(price)}." if price != Money(0) else "It costs nothing."
    return page(200, "Next time, perhaps", f"<p>{text}</p>")


def euros(amount: Money) -> str:
    return str(amount).replace(" EUR", " €")


def page(status: int, title: str, inside: str) -> Answer:
    return Answer(status, "text/html", f"<h1>{title}</h1>{inside}")
