"""Opens the whole house on your computer, so that you can come in with your own finger or face.

    uv run --frozen ../ch6_8/board.py env PYTHONPATH=../ch6_6:../ch6_4 python come_in.py

Then open the address in the browser of the same computer. The digits, which would go to your phone,
stand here on the screen. With the word `chrome` at the end, a Chrome without a screen does all of
this, and we only watch it. All names that end with `.localhost` lead to this computer."""

import json
import sys
from select import select

import visit
from homes import House, digits_for, opened, shelves

NUMBER = "+351912000017"


def wait_for_you(house: House) -> None:
    print(f"Open http://rides.localhost:{house.port}/door in your browser.")
    print("With Enter, the house closes, and everything in it is gone.\n", flush=True)
    seen = 0
    while not select([sys.stdin], [], [], 0.2)[0]:
        lines = house.log.read_text().splitlines()
        for line in lines[seen:]:
            if line.startswith("to "):
                print("A message", line.partition(" | ")[0], flush=True)
        seen = len(lines)


def watch_chrome(house: House) -> None:
    here = dict.fromkeys(("rides.localhost", "rides-help.localhost"), "127.0.0.1")
    page = f"http://rides.localhost:{house.port}/door"
    with visit.Browser(names=here) as browser, visit.Visitor(browser) as ana:
        finger = visit.phone(ana)
        ana.open(page)

        def run(words: str, program: str) -> None:
            said = ana.run(f"({program}).catch((why) => `${{why.name}}`)")
            print(f"{words:40}{said if isinstance(said, str) else json.dumps(said)}")

        who = "whoAmI().then((me) => me ? `${me.role}, ${me.proof}, ${me.keys} key(s)` : 'nobody')"
        ask = f"ask('POST', '/v1/door/digits', {{phone: '{NUMBER}'}})"
        run("Who am I?", who)
        run("Please send me digits", ask)
        shows = {"digits": {"phone": NUMBER, "digits": digits_for(house, NUMBER)}}
        run("Here they are", f"ask('POST', '/v1/door/badge', {json.dumps(shows)})")
        run("Which cookies does the page see?", "Promise.resolve([document.cookie])")
        run("Please make a key", f"newKey('Chrome').then(() => {who})")
        run("I go home", "ask('DELETE', '/v1/door/badge')")
        run("Who am I?", who)
        run("I come back, and show my finger", f"comeIn().then(() => {who})")
        ana.call(
            "WebAuthn.setUserVerified", authenticatorId=finger, isUserVerified=False
        )
        run("Somebody else has my phone", "comeIn()")


def main() -> None:
    with shelves() as new, opened(new()) as house:
        if sys.argv[1:] == ["chrome"]:
            watch_chrome(house)
        else:
            wait_for_you(house)


if __name__ == "__main__":
    main()
