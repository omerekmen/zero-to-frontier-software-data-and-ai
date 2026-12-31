"""A real Chrome stands in front of our house by hand. Needs Chrome, and no package.

Only the phone is not real. Chrome plays one: it keeps the keys, and we say whether it sees the
right finger. All names that end with `.localhost` lead to this computer, and to nobody else."""

import json
import sys
from pathlib import Path

from passkey import House, Letter, No, Slip, data, value

WEB = Path(__file__).resolve().parents[3] / "part-04-how-software-works/code/ch4_8"
sys.path.append(str(WEB))

from browser import Browser, Visitor
from web import Answer, Request, Server

sys.path.remove(str(WEB))
__all__ = ["Browser", "Visitor"]  # from chapter 4.8, and for our other programs, too

PAGE = b"""<!doctype html><title>Rides</title><script>
const send = async (path, thing) => {
    const answer = await fetch(path, {method: 'POST', body: JSON.stringify(thing)});
    return answer.text();
};
const make = async (house, person) => {
    const options = PublicKeyCredential.parseCreationOptionsFromJSON({
        challenge: await send('/ask'),
        rp: {id: house, name: 'Rides'},
        user: {id: btoa(person), name: person, displayName: person},
        pubKeyCredParams: [{type: 'public-key', alg: -7}],
        authenticatorSelection: {residentKey: 'required', userVerification: 'required'},
    });
    return send('/new', await navigator.credentials.create({publicKey: options}));
};
const show = async (house) => {
    const options = PublicKeyCredential.parseRequestOptionsFromJSON({
        challenge: await send('/ask'), rpId: house, userVerification: 'required', timeout: 500,
    });
    return send('/in', await navigator.credentials.get({publicKey: options}));
};
const said = (work) => work.catch((why) => `Chrome says ${why.name}`);
</script>"""


class Porter:
    """Stands behind every door, also behind the false one. That one passes everything on."""

    def __init__(self, house: House) -> None:
        self.house = house
        self.last: Letter | None = None

    def __call__(self, request: Request) -> Answer:
        if request.path == "/favicon.ico":
            return Answer(404)
        try:
            return Answer(200, self.answer(request).encode())
        except No as why:
            return Answer(200, f"the house says no: {why}".encode())

    def answer(self, request: Request) -> str:
        if request.path == "/":
            return PAGE.decode()
        if request.path == "/ask":
            return self.house.ask()
        said = json.loads(request.body)
        name, said = data(said["id"]), {k: v for k, v in said["response"].items() if v}
        note = data(said["clientDataJSON"])
        if request.path == "/new":
            box, _ = value(
                data(said["attestationObject"])
            )  # a paper about the phone, and a slip
            self.last = Letter(name, note, box["authData"], b"")
            return f"welcome, {self.house.welcome('Ana', self.last).person}"
        self.last = Letter(
            name, note, data(said["authenticatorData"]), data(said["signature"])
        )
        return f"come in, {self.house.who(self.last)}"


def phone(visitor: Visitor) -> str:
    """Chrome gets a phone that has seen the right finger already."""
    visitor.call("WebAuthn.enable")
    options = {"protocol": "ctap2", "transport": "internal", "hasResidentKey": True}
    options |= {"hasUserVerification": True, "isUserVerified": True}
    options |= {"defaultBackupEligibility": True, "defaultBackupState": True}
    answer = visitor.call("WebAuthn.addVirtualAuthenticator", options=options)
    return str(answer["authenticatorId"])


def main() -> None:
    server = Server(lambda request: porter(request), ("127.0.0.1", 0))
    port = server.address[1]
    true, false = (
        f"http://{name}.localhost:{port}" for name in ("rides", "rides-help")
    )
    porter = Porter(House("rides.localhost", true))
    server.start()
    here = dict.fromkeys(("rides.localhost", "rides-help.localhost"), "127.0.0.1")
    with Browser(names=here) as browser, Visitor(browser) as ana:
        finger = phone(ana)

        def at(door: str, words: str, program: str) -> None:
            ana.open(door + "/")
            print(f"    {words:58}{ana.run(f'said({program})')}")

        print("At the door of rides.localhost")
        at(true, "Ana makes a key", "make('rides.localhost', 'Ana')")
        assert porter.last
        size = len(porter.last.slip)
        at(true, "she comes back, and shows it", "show('rides.localhost')")
        letter = porter.last
        ana.call(
            "WebAuthn.setUserVerified", authenticatorId=finger, isUserVerified=False
        )
        at(true, "somebody else holds her phone", "show('rides.localhost')")
        ana.call(
            "WebAuthn.setUserVerified", authenticatorId=finger, isUserVerified=True
        )

        print("At the door of rides-help.localhost, which looks exactly the same")
        at(false, "it asks for her key of rides.localhost", "show('rides.localhost')")
        at(false, "it asks for a key of its own", "show('rides-help.localhost')")
        at(
            false,
            "it even talks her into making one",
            "make('rides-help.localhost', 'Ana')",
        )
        at(
            false,
            "now it asks for this one, and passes it on",
            "show('rides-help.localhost')",
        )

    print(f"\nA new key: a slip of {size} bytes. An old one: {len(letter.slip)} bytes,")
    print(f"a signature of {len(letter.seal)} bytes, and this note of the browser:")
    note = letter.browser.decode().replace(str(port), "PORT")
    print(
        "   ",
        note.replace(json.loads(letter.browser)["challenge"], "gN3k...").replace(
            ",", ", "
        ),
    )
    print(f"    the marks on the slip: {Slip.read(letter.slip).marks:08b}")


if __name__ == "__main__":
    main()
