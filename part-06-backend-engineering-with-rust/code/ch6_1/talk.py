"""Ana, João and a stranger write letters to Rides. Then somebody pulls the plug."""

import subprocess
from time import sleep

from house import ask, build, letter, office, send, server

FOUND = 'found 3 7 10 black umbrella\nfound 4 8 11 a "red" wallet\n'
TAPS = [
    ("Ana", "ana-17", "GET /things"),
    ("Ana", "ana-17", "POST /things/3/bring"),
    ("Ana, once more", "ana-17", "POST /things/3/bring"),
    ("Ana: João's wallet", "ana-17", "POST /things/4/bring"),
    ("Ana: no such thing", "ana-17", "POST /things/99/bring"),
    ("a stranger", "ana-18", "GET /things"),
]


def main() -> None:
    """One evening with a server, a plug that is pulled, and a worker."""
    program = build()
    with office(FOUND) as folder:
        with server(program, folder) as port:
            text = letter("GET /things", "joao-04")
            print(
                "João writes:\n\n" + text.replace("\r\n", "\n") + "and Rides answers:\n"
            )
            print(send(port, text).replace("\r\n", "\n"), "\n")
            for who, badge, line in TAPS:
                status, body = ask(port, line, badge)
                print(f"{who:20}{line:23}{status}  {body}")

        print("\nSomebody pulls the plug (kill -9), and a new server starts.\n")
        with server(program, folder) as port:
            status, body = ask(port, "POST /things/3/bring", "ana-17")
            print(f"{'Ana, once more':20}{'POST /things/3/bring':23}{status}  {body}")

        print("\nWhat stands in day.log:\n\n" + (folder / "day.log").read_text())
        with subprocess.Popen(
            [str(program), "worker", str(folder)], stdout=subprocess.DEVNULL
        ) as worker:
            mails = folder / "mails.txt"
            while not mails.exists():
                sleep(0.01)
            sleep(0.3)  # long enough to do everything twice, if it wanted to
            worker.kill()
        print("What the worker has made of it:\n\n" + mails.read_text())
        log = (folder / "server.log").read_text().splitlines()
        print("What the server has written into its log, in millionths of a second:\n")
        print("\n".join(line for line in log if "bring" in line or "things" in line))


if __name__ == "__main__":
    main()
