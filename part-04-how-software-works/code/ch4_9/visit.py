"""A real Chrome visits a server in which everything is made by hand, from the key to the
page. Needs Chrome, and the server of chapter 4.8.

python visit.py FOLDER writes the root certificate into this folder, and keeps running at
https://localhost:8443 for curl, openssl or your own browser."""

import sys
import time
from pathlib import Path

import two
from browser import Browser, Visitor
from rides_page import Page
from web import Answer, Request, Server

from offices import OurTls, Papers


class Counting(Page):
    questions = 0

    def __call__(self, request: Request) -> Answer:
        self.questions += 1
        return super().__call__(request)


def open_server(papers: Papers, page: Page, port: int, *languages: str) -> Server:
    server = Server(page, ("127.0.0.1", port), keys=OurTls(papers, *languages))  # type: ignore[arg-type]
    server.languages["h2"] = two.talk
    return server


def main() -> None:
    papers = Papers.new("rides.example")
    trust = f"--ignore-certificate-errors-spki-list={papers.fingerprint()}"
    with Browser(trust, names={"rides.example": "127.0.0.1"}) as browser:
        for languages in (("http/1.1",), ("h2", "http/1.1")):
            page = Counting()
            server = open_server(papers, page, 0, *languages).start()
            with Visitor(browser) as visitor:
                visitor.call("Network.enable")
                visitor.open(f"https://rides.example:{server.address[1]}/")
                time.sleep(1)
                answer = browser.wait_for("Network.responseReceived", visitor.session)
                details = answer["response"]["securityDetails"]
                secure = visitor.run("window.isSecureContext && location.protocol")
            print(
                f"{page.questions} questions over {answer['response']['protocol']}, {secure}"
            )
            for name in (
                "protocol",
                "keyExchangeGroup",
                "cipher",
                "subjectName",
                "issuer",
            ):
                print(f"    {name:18}{details[name]}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        main()
    else:
        papers = Papers.new("rides.example", "localhost")
        papers.save(Path(sys.argv[1]))
        print("Rides is open at https://localhost:8443", flush=True)
        open_server(papers, Page(), 8443, "h2", "http/1.1").serve()
