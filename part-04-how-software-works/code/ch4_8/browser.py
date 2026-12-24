"""A real browser without a window. Chrome does what we ask it through two pipes."""

import itertools
import json
import os
import shutil
import tempfile
from base64 import b64decode
from typing import Any, Self

type Json = dict[str, Any]

CHROME = (
    os.environ.get("CHROME")
    or shutil.which("google-chrome")
    or shutil.which("chromium")
    or "chrome"
)
QUIET = [  # no window, and no visits of its own while we measure
    "--headless=new",
    "--no-sandbox",  # only because it sees nothing but our own pages
    "--no-first-run",
    "--disable-gpu",
    "--disable-extensions",
    "--disable-sync",
    "--disable-default-apps",
    "--disable-component-update",
    "--disable-background-networking",
    "--no-proxy-server",
    "--remote-debugging-pipe",
]


class Browser:
    def __init__(self, *flags: str, names: dict[str, str] | None = None) -> None:
        self.folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        rules = [f"MAP {name} {address}" for name, address in (names or {}).items()]
        rules += ["MAP * ~NOTFOUND", "EXCLUDE localhost"]  # nobody else exists
        more = [f"--host-resolver-rules={','.join(rules)}"]
        more += [f"--user-data-dir={self.folder.name}"]
        ours, theirs = os.pipe(), os.pipe()
        self.process = os.posix_spawn(
            CHROME,
            [CHROME, *QUIET, *flags, *more],
            os.environ,
            file_actions=[
                (os.POSIX_SPAWN_DUP2, ours[0], 3),  # here, Chrome reads our wishes
                (os.POSIX_SPAWN_DUP2, theirs[1], 4),  # and here, it writes its answers
                (os.POSIX_SPAWN_OPEN, 1, os.devnull, os.O_WRONLY, 0),
                (os.POSIX_SPAWN_OPEN, 2, os.devnull, os.O_WRONLY, 0),
            ],
        )
        os.close(ours[0])
        os.close(theirs[1])
        self.wishes, self.answers = os.fdopen(ours[1], "wb"), os.fdopen(theirs[0], "rb")
        self.numbers = itertools.count(1)
        self.rest = b""
        self.events: list[Json] = []

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.call("Browser.close")
        os.waitpid(self.process, 0)
        self.wishes.close()
        self.answers.close()
        self.folder.cleanup()

    def next_message(self) -> Json:
        while b"\0" not in self.rest:
            data = os.read(self.answers.fileno(), 1 << 20)
            if not data:
                raise EOFError("the browser is gone")
            self.rest += data
        message, _, self.rest = self.rest.partition(b"\0")
        result: Json = json.loads(message)
        return result

    def call(self, method: str, session: str = "", **details: Any) -> Json:
        wish: Json = {"id": next(self.numbers), "method": method, "params": details}
        if session:
            wish["sessionId"] = session
        self.wishes.write(json.dumps(wish).encode() + b"\0")
        self.wishes.flush()
        while (message := self.next_message()).get("id") != wish["id"]:
            self.events.append(message)
        if "error" in message:
            raise RuntimeError(f"{method}: {message['error']['message']}")
        result: Json = message["result"]
        return result

    def wait_for(self, event: str, session: str) -> Json:
        while True:
            for place, message in enumerate(self.events):
                if message.get("sessionId") == session and message["method"] == event:
                    del self.events[place]
                    details: Json = message["params"]
                    return details
            self.events.append(self.next_message())


class Visitor:
    """Somebody who has never been here: no memory, no cookies, no open connections."""

    def __init__(self, browser: Browser, width: int = 1100, height: int = 900) -> None:
        self.browser = browser
        context = browser.call("Target.createBrowserContext")
        self.context: str = context["browserContextId"]
        page = browser.call(
            "Target.createTarget",
            url="about:blank",
            browserContextId=self.context,
            width=width,
            height=height,
        )
        target = page["targetId"]
        session = browser.call("Target.attachToTarget", targetId=target, flatten=True)
        self.session: str = session["sessionId"]
        self.call("Page.enable")

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.browser.call("Target.disposeBrowserContext", browserContextId=self.context)

    def call(self, method: str, **details: Any) -> Json:
        return self.browser.call(method, self.session, **details)

    def open(self, address: str) -> None:
        """Opens a page, and waits until everything on it has arrived."""
        failed = self.call("Page.navigate", url=address).get("errorText")
        if failed:
            raise RuntimeError(f"{address}: {failed}")
        self.browser.wait_for("Page.loadEventFired", self.session)

    def run(self, program: str) -> Any:
        """Runs a little program on the page, and returns its result."""
        wishes = {"awaitPromise": True, "returnByValue": True}
        answer = self.call("Runtime.evaluate", expression=program, **wishes)
        if "exceptionDetails" in answer:
            raise RuntimeError(answer["exceptionDetails"]["exception"]["description"])
        return answer["result"].get("value")

    def picture(self) -> bytes:
        return b64decode(self.call("Page.captureScreenshot")["data"])
