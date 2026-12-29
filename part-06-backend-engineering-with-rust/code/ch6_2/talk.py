"""An evening with the new server: a tunnel, a slow bank, and somebody who says stop."""

import subprocess
from concurrent.futures import ThreadPoolExecutor
from signal import SIGTERM
from time import sleep

from house import NEW, OLD, ask, build, call, letter, office, server

UMBRELLA = "POST /things/3/bring"
WALLET = "POST /things/4/bring"


def show(who: str, answer: tuple[int, str, float]) -> None:
    """One line for one answer. Times are rounded, because they are never the same."""
    status, body, ms = answer
    print(f"{who:27}{status}  after {round(ms, -1):4.0f} ms  {body}")


def main() -> None:
    """Four short stories, and at the end the worker of chapter 6.1 reads the same file."""
    new, old = build(NEW), build(OLD)
    with office() as folder:
        with server(new, folder) as rides, ThreadPoolExecutor() as people:
            taps = [people.submit(ask, rides.port, UMBRELLA, "ana-17") for _ in "12"]
            for tap in sorted(taps, key=lambda tap: -tap.result()[0]):
                show("Ana, two taps at once", tap.result())
            with call(rides.port) as phone:
                phone.sendall(letter(WALLET, "joao-04"))
                sleep(0.05)
            print("João's train is in a tunnel, and the line is dead.")
            sleep(0.4)
            show("João, a little later", ask(rides.port, WALLET, "joao-04"))
        worker = subprocess.Popen([old, "worker", folder], stdout=subprocess.DEVNULL)
        sleep(0.5)
        worker.kill()
        worker.wait()
        print("\nThe worker of chapter 6.1 reads the file of the new server:")
        print((folder / "mails.txt").read_text())

    print("Now the bank needs three seconds.")
    with office() as folder, server(new, folder, "3000") as rides:
        show("Ana", ask(rides.port, UMBRELLA, "ana-17"))
        sleep(3)
        show("Ana, three seconds later", ask(rides.port, UMBRELLA, "ana-17"))

    print("\nAna taps, and 50 milliseconds later somebody says stop (SIGTERM).")
    with office() as folder, server(new, folder) as rides:
        with ThreadPoolExecutor() as people:
            ana = people.submit(ask, rides.port, UMBRELLA, "ana-17")
            sleep(0.05)
            rides.process.send_signal(SIGTERM)
            sleep(0.05)
            try:
                ask(rides.port, "GET /things", "joao-04")
            except ConnectionRefusedError:
                print("João comes too late: the door is closed.")
            show("Ana", ana.result())
            code = rides.process.wait(timeout=5)
        print(f"The server: {rides.log.read_text().splitlines()[-1]!r}, code {code}")
        print(f"The last line of day.log: {(folder / 'day.log').read_text()[-30:]!r}")


if __name__ == "__main__":
    main()
