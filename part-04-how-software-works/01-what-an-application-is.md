# 4.1 What an application is

[Contents](../README.md) · [Part IV](README.md) · [4.2 How a computer runs a program →](02-how-a-computer-runs-a-program.md) · [Code](code/)

Ana taps *Request ride*, and less than a second later her phone shows a price. Chapter [0.10](../part-00-orientation/10-from-app-to-model.md) followed this tap through the whole company. This chapter stays with the first second and looks at it closely. Which programs take part? Where do they run? What do they say to each other, word by word? And what is Ana waiting for? To answer these questions, we build the smallest Rides that deserves the name: one page, one program and one file. You can run it on your computer and use it from your phone.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | Programs and applications; two programs and a conversation; one tap, there and back; what belongs on which side | Explain what an app is, what a server does, and what happens behind a button |
| L2 | + The smallest Rides; the same tap from inside; where the time goes; what is left after a crash; the shape of an application | Build, run and watch a small web application, and decide which work belongs on which side |

The L1 layers need nothing. For the L2 layers, chapters [2.1](../part-02-programming-and-tools/01-programming-from-zero.md) and [2.2](../part-02-programming-and-tools/02-python-for-ml.md) (Python) are enough. The page uses a little HTML and JavaScript, which Part VII teaches from the start. The programs were run with Python 3.15 on Linux, and they need no packages.

## [L1] Programs, processes and applications

A **program** is a file with instructions for a computer. As long as nobody starts it, it does nothing, like a recipe on a shelf. A program that is running is called a **process**: now somebody cooks from the recipe. The same recipe can be cooked in two kitchens at the same time, and the same program can run as two processes, each with its own pots. Chapter [4.3](03-operating-systems.md) looks into these kitchens.

An **application**, or app, is software that helps a person with one purpose, such as writing a letter, sending money or ordering a ride. It can be a single program. Often it is several programs that work together, and the data that they share. The app on Ana’s phone is only the part of Rides that she can see.

Applications come in many shapes. They differ in where they run, who starts them, and how a new version arrives:

| Kind | Examples | Where it runs | Who starts it | How a new version arrives |
| --- | --- | --- | --- | --- |
| Command-line program | Git, uv | Your computer | You type its name | You install it |
| Desktop application | A spreadsheet, a photo editor | Your computer | You open it | It updates itself, or you install it |
| Mobile app | The app on Ana’s phone | The phone, and computers of the company | You tap on it | Usually through an app store |
| Web application | Webmail, an online shop | The browser, and computers of the company | You open an address | The next time you load the page |
| Service | The program that computes Ana’s price | A computer in a data centre | The computer itself, when it is switched on | The team replaces it, and nobody should notice |
| Job | The nightly load of the data platform | A computer in a data centre | A clock | The team replaces it before the next night |
| Embedded software | A washing machine, the brakes of a car | A small computer inside a thing | The thing, when it is switched on | In the workshop, over the air, or never |

Some software is not an application. A **library** such as NumPy does nothing alone: programs use it. An **operating system** such as Linux, Windows, iOS or Android starts the applications and shares the machine among them.

## [L1] Two programs and a conversation

Why is one program on Ana’s phone not enough? Because Rides has many phones, and all of them must agree on one truth: which rides exist, what they cost, and who drives. So one program keeps the truth, and all the phones talk to it.

- The **client** is the program that asks. It always speaks first. Here it is the app or the browser on Ana’s phone. Its message is called a **request**.
- The **server** is the program that answers. It is started early, waits, and serves many clients at the same time. Its message is called a **response**, or simply the answer.

Think of a restaurant. The guest orders, and the kitchen cooks. The guest does not walk into the kitchen, and the kitchen does not guess what the guest would like. What both sides share is the menu: the list of what can be ordered, and how. In software, this menu is called an **API**, short for application programming interface (chapter [5.10](../part-05-software-design-and-construction/10-api-design.md)).

Three things about servers surprise many people:

1. **A server is a role, not a machine.** Every computer can be a server, also yours, as soon as a program on it waits for requests. The machines in data centres are called servers because this is all they do.
2. **One program can play both roles.** The program that answers Ana’s phone asks a database for the stored rides. For the phone it is a server, and for the database it is a client.
3. **A server cannot see who is asking.** It knows only what the message says. The message may come from the real app, from an old version of the app, or from somebody who wrote it by hand.

## [L1] One tap, there and back

This is the whole conversation behind one tap. Time runs from top to bottom.

![The ride is stored before Ana sees the price. One tap, there and back · time runs downwards](images/01-1-the-ride-is-stored-before-ana.png)

*One tap, there and back · time runs downwards*

Follow the numbers, and notice three things.

- **The phone does not know the price.** The page only knows how to ask, and how to show the answer. All the knowledge about prices sits in the server (step 3).
- **First stored, then told.** The server answers only after the ride is safe in the database (steps 4 and 5). If the server stops one moment later, the ride still exists. The other order would promise Ana a ride that nobody remembers.
- **The arrows are not equally long.** The database is close to the server, often in the same building. The phone can be anywhere. Ana waits from step 2 to step 7, and most of this time goes into the two long arrows, as we will measure in the L2 layers.

## [L1] What belongs on which side

The part of an application that a person sees and touches is called the **front end**. It runs on the device of the user. The part that works behind it is the **back end**. It runs on computers of the company, and it includes the database.

Every task has a side where it fits better. Three questions help to find it. Must it react at once? Do other people need the same answer? And what happens if somebody cheats?

| Task | Side | Why |
| --- | --- | --- |
| Move the map under a finger | Front end | It must react at once, without asking anybody |
| Notice an empty field | Both | The front end tells Ana at once. The back end checks again, because it cannot know who is asking |
| Compute the price | Back end | It must be the same for everybody, and nobody should choose their own price |
| Choose the driver | Back end | It needs to know where all the drivers are |
| Remember the ride | Back end | It must still be there tomorrow, and on another phone |
| Remember that Ana likes a dark screen | Front end | Nobody else needs to know it |
| Keep the password of the database | Back end | Whatever is sent to the phone can be read by its owner |

The last line holds the most important rule of this chapter. **Everything on the phone belongs to the person who holds it.** The code of a web page is two clicks away, and a mobile app can be taken apart. The front end may be pretty, quick and helpful, but the back end must never trust it.

## [L2] The smallest Rides

Three files are enough for a real web application:

- `page.html` is the front end. It runs in the browser.
- `rides.py` is the back end. It runs on your computer, and it uses only what Python brings along.
- `rides.db` is the database. The back end creates this file when it starts for the first time.

This is the whole back end:

```python
"""The smallest Rides: one program that sends the page to the phone, answers its requests,
and keeps the rides in a file."""

import json
import socket
import sqlite3
import sys
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

type Data = dict[str, Any]

FARES = {"Lisbon": (325, 95), "Madrid": (350, 110), "Porto": (300, 90)}  # in cents
PAGE = Path(__file__).with_name("page.html")
FILE = Path("rides.db")
TABLE = """CREATE TABLE IF NOT EXISTS rides
           (ride INTEGER PRIMARY KEY, city TEXT, km REAL, cents INTEGER) STRICT"""


def ask(sql: str, *values: object) -> list[Data]:
    """Sends one order to the database, and returns the rows of its answer."""
    with closing(sqlite3.connect(FILE)) as database, database:
        database.row_factory = sqlite3.Row
        return [dict(row) for row in database.execute(sql, values)]


def new_ride(order: Data) -> tuple[int, Data]:
    """Checks what the phone wants, computes the price, and stores the ride."""
    match order:
        case {"city": str(city), "km": int(km) | float(km)}:
            if city in FARES and 0 < km <= 100:
                start, per_km = FARES[city]
                cents = round(start + per_km * km)
                sql = "INSERT INTO rides (city, km, cents) VALUES (?, ?, ?) RETURNING *"
                return 201, ask(sql, city, km, cents)[0]
    return 422, {"error": "Rides cannot offer this ride"}


class Door(BaseHTTPRequestHandler):
    """Everything that comes from outside passes here."""

    protocol_version = "HTTP/1.1"
    wbufsize = -1  # every answer leaves in one piece (chapter 0.10)
    answered = 0  # since the program started

    def do_GET(self) -> None:
        match self.path:
            case "/":
                self.answer(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            case "/rides":
                rides = ask("SELECT * FROM rides ORDER BY ride DESC LIMIT 5")
                self.answer(200, {"rides": rides, "answered": Door.answered + 1})
            case _:
                self.answer(404, {"error": "There is nothing here"})

    def do_POST(self) -> None:
        order = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        match self.path:
            case "/rides":
                self.answer(*new_ride(order))
            case _:
                self.answer(404, {"error": "There is nothing here"})

    def answer(
        self, status: int, body: Data | bytes, kind: str = "application/json"
    ) -> None:
        Door.answered += 1  # chapter 4.5 finds a mistake in this line
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def my_address() -> str:
    """The address of this computer in its own network."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect(("192.0.2.1", 9))  # this kind of connection sends nothing
        return str(probe.getsockname()[0])


if __name__ == "__main__":
    wifi = "wifi" in sys.argv  # also for the other devices in the same network?
    ask(TABLE)
    server = ThreadingHTTPServer(("" if wifi else "localhost", 8000), Door)
    print(f"Rides is open at http://{my_address() if wifi else 'localhost'}:8000")
    server.serve_forever()
```

The front end is a page with a form. Its first half describes what Ana sees: a list of cities, a field for the kilometres and a button. Its second half is a small program that runs in her browser:

```html
<script type="module">
  const [form, output, list, small] =
    ["form", "output", "ul", "small"].map((name) => document.querySelector(name));
  const euros = (cents) => `${(cents / 100).toFixed(2)} €`;

  async function show() {
    const { rides, answered } = await (await fetch("/rides")).json();
    list.replaceChildren(...rides.map((r) => {
      const line = document.createElement("li");
      line.textContent = `${r.city}, ${r.km} km, ${euros(r.cents)}`;
      return line;
    }));
    small.textContent = `The server has answered ${answered} requests since it started.`;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault(); // stay on this page
    const order = { city: form.city.value, km: form.km.valueAsNumber };
    try {
      const answer = await fetch("/rides", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(order),
      });
      const ride = await answer.json();
      output.value = answer.ok ? `Your ride costs ${euros(ride.cents)}.` : ride.error;
      await show();
    } catch {
      output.value = "Rides does not answer. Please try again.";
    }
  });
  show();
</script>
```

Copy the folder `ch4_1` from the code of this part, and start the server:

```bash
cd ch4_1
uv run --no-project --python 3.15 python rides.py
```

Open `http://localhost:8000` in your browser. **localhost** is the name that every computer has for itself. Then stop the server with Ctrl+C and start it again with the word `wifi` at the end of the command. Now it prints another address, and every phone in your network can open it. Do this only in a network that you trust, because everybody in it can order rides now.

![The page of the smallest Rides on a phone: before the tap an empty list, after the tap the price of 7.24 euros and one ride in the list](images/01-2-the.png)

Look at the number of requests at the bottom. One visit and one tap make five: the page, the list, the ride, and the list again. The fifth one comes from the browser itself. It looks for `/favicon.ico`, the small picture for its tab, and gets the status 404, because this Rides has none.

Read the code next to the page, and look for these ideas:

- **The server waits.** `serve_forever` does what its name says. When a message comes, the `Door` looks at its method (`GET` or `POST`) and its path, and decides which function answers.
- **The menu has three dishes.** `GET /` brings the page, `GET /rides` brings the last five rides, and `POST /rides` orders a new one. This is the whole API. Everything else gets the famous status 404.
- **The front end comes from the back end.** Nothing was installed on the phone. The page and its little program travel to the phone with the first answer. This is what makes it a web application, and it is why a new version reaches everybody the next time they load the page.
- **The server computes the price**, in whole cents, because a computer cannot store most decimal fractions exactly (chapter [1.12](../part-01-mathematical-foundations/12-numerical-computing.md)). The page only turns 724 into “7.24 €”.
- **The database is a file.** SQLite is a library that runs inside `rides.py`. In the real Rides, PostgreSQL takes its place, a server of its own (chapter [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md)).

It works, but it is a toy. The Python documentation itself [warns](https://docs.python.org/3.15/library/http.server.html) that `http.server` is not made for production. This is what a real application adds, and where this series teaches it:

| What is missing | Why it matters | Chapter |
| --- | --- | --- |
| A name, such as rides.example | Nobody remembers an address made of numbers | 4.7 |
| Encryption | Everybody on the way can read and change the messages | 4.9 |
| A server for thousands of phones | One slow phone should not block the others | 4.10, 6.3 |
| A key for every tap | A request that is sent twice should not order two cars | 5.10 |
| A database for several programs | Reports, backups and a second server need the rides, too | [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md) |
| Accounts | At the moment, everybody sees everybody’s rides | [6.9](../part-06-backend-engineering-with-rust/09-authentication-and-authorization.md) |
| A watchman | Somebody must notice when the server stops at night | 9.9 |

## [L2] The same tap from inside

What do the two programs say to each other, word by word? The program `between.py` stands in the middle and prints everything that passes:

```python
"""Stands between the phone and the server, and prints every message that passes.

Start rides.py first, then this program, and open http://localhost:8001 in the browser."""

import contextlib
import socket
import threading


def pass_on(source: socket.socket, target: socket.socket, arrow: str) -> None:
    """Carries everything from one side to the other, and shows it on the way."""
    while data := source.recv(65536):
        for line in data.decode(errors="replace").splitlines():
            print(arrow, line)
        print(flush=True)
        target.sendall(data)
    with contextlib.suppress(OSError):  # the other side may have left before
        target.shutdown(socket.SHUT_WR)


with socket.create_server(("localhost", 8001)) as door:
    while True:
        phone, _ = door.accept()
        server = socket.create_connection(("localhost", 8000))
        for one, other, arrow in ((phone, server, ">"), (server, phone, "<")):
            threading.Thread(target=pass_on, args=(one, other, arrow)).start()
```

This is one tap: first the request of the browser, then the answer of the server. The browser sends 16 lines like the ones in the middle, and 11 of them are left out here:

```text
> POST /rides HTTP/1.1
> Host: localhost:8001
> Content-Length: 26
> User-Agent: Mozilla/5.0 (X11; Linux x86_64) … HeadlessChrome/153.0.0.0 …
> Content-Type: application/json
> Accept-Language: en-US,en;q=0.9
> 
> {"city":"Lisbon","km":4.2}

< HTTP/1.1 201 Created
< Server: BaseHTTP Python/3.15.2
< Date: Wed, 23 Dec 2026 14:41:12 GMT
< Content-Type: application/json
< Content-Length: 54
< 
< {"ride": 1, "city": "Lisbon", "km": 4.2, "cents": 724}
```

Both messages are plain text, and both have the same three parts:

- **The first line** says what this is about. The request names the method, the path and the version of the language that both sides speak: HTTP (chapter [4.8](08-http-and-the-web.md)). The answer gives a **status**. Numbers from 200 mean that all is well, numbers from 400 that something is wrong with the request, and numbers from 500 that the server has failed.
- **The headers** describe the message, one per line. The browser adds most of them without asking: which browser it is, which languages the user reads, how long the content is.
- **The body** is the content, after an empty line. Here it is **JSON**, a simple way to write data as text.

The ride is now in the database. Python can look into the file, too:

```bash
python -m sqlite3 rides.db "SELECT * FROM rides"
```

```text
(1, 'Lisbon', 4.2, 724)
```

The experiment teaches two rules that no web application can ignore.

**Everybody on the way can read along.** `between.py` needed no password and no trick. The Wi-Fi of a café stands at exactly the same place, and it could even change the price. Encryption closes this gap (chapter [4.9](09-cryptography-and-https.md)).

**Nobody has to use the page.** A request is only text, so anybody can write one. The program `curl` sends requests from the command line. Here are four of them, with the answers and their status:

```bash
# The page would never send these orders. But nobody has to use the page.
url=http://localhost:8000/rides
curl --silent --write-out '  %{http_code}\n' --json '{"city": "Lisbon", "km": 4.2}' $url
curl --silent --write-out '  %{http_code}\n' --json '{"city": "Lisbon", "km": 4.2, "cents": 1}' $url
curl --silent --write-out '  %{http_code}\n' --json '{"city": "Lisbon", "km": -50}' $url
curl --silent --write-out '  %{http_code}\n' --json '{"city": "Paris", "km": 4.2}' $url
```

```text
{"ride": 1, "city": "Lisbon", "km": 4.2, "cents": 724}  201
{"ride": 2, "city": "Lisbon", "km": 4.2, "cents": 724}  201
{"error": "Rides cannot offer this ride"}  422
{"error": "Rides cannot offer this ride"}  422
```

The first order is honest. The second one tries to set its own price, and the server does not even look at it. The third one asks for minus 50 kilometres. The field on the page does not allow this, but `curl` does not know the page. Without the check in the server, the price would be 325 − 50 × 95 = −4,425 cents, and Rides would owe the passenger 44.25 euros. So the page checks for comfort, and the server checks for safety.

## [L2] Where the time goes

On your own computer, the price appears at once. Elsewhere it can take half a second, with the same program. The reason is the distance.

The program `far.py` measures it. It builds two computers that exist only inside your computer, and a wire of any length between them. Then it does what the page does: it opens the page, and it requests a ride. The lengths are real. Microsoft [publishes](https://learn.microsoft.com/en-us/azure/networking/azure-network-latency) how long a message travels between its data centres and back, and these are the values from Madrid, of July 2026. You need not run the program yourself, because it wants Linux and the rights of the administrator.

```text
                 there and back by
server in          light   network   open the page   request a ride
Same building       0 ms      0 ms          0.9 ms           1.3 ms
Paris              10 ms     20 ms         63.9 ms          44.7 ms
Virginia           62 ms     81 ms        246.9 ms         166.6 ms
São Paulo          84 ms    183 ms        553.3 ms         370.9 ms
Sydney            177 ms    255 ms        769.6 ms         515.3 ms
```

![The same tap: 1 ms next door, half a second from Sydney. What the phone waits for · a phone in Madrid, and the server in five places](images/01-3-the-same-tap-1-ms-next.png)

*What the phone waits for · a phone in Madrid, and the server in five places*

The table shows the last of four runs. The other three differ from it by 1.3 ms at most.

Count the pieces of the bars. To open the page, three messages travel to the server and back: one to make the connection, one for the page, and one for the list of rides. That is three times the full distance. To request a ride takes two trips: one for the ride, and one for the new list.

- **The program hardly matters.** In the same building, the ride and the list together take 1.3 to 1.6 ms. That is all the work of the server and the database. Everything else is travel.
- **A faster computer does not help.** In a glass fibre, light covers about 200,000 kilometres per second. For Sydney and back it needs 177 ms, and nothing is faster than light. Real cables take detours, and the devices along the way add a little.
- **Shorter trips help.** Large applications put copies of their pages, and sometimes of their servers, near their users (chapters [4.7](07-dns-domains-and-hosting.md) and 8.3).
- **Fewer trips help as well.** The second trip of a tap only fetches the list again, although the first answer already contains the new ride. Exercise 5 saves this trip, and the time for a tap falls by half.

For a real phone, more is added: the mobile network, the search for the address of the server (chapter [4.7](07-dns-domains-and-hosting.md)), and the start of an encrypted connection (chapter [4.9](09-cryptography-and-https.md)). Chapter [4.6](06-networks.md) explains what happens on the wire.

## [L2] What is left when a program stops

Programs stop. There is a mistake in the code, a power cut, or simply a new version. What does Rides still know afterwards? The program `stop.py` starts the server, orders three rides, and then kills the server without a warning. A moment later it starts the server again.

```text
The server starts:   rides stored: 0, requests answered: 1
A tap:               ride 1
A tap:               ride 2
A tap:               ride 3
Before the crash:    rides stored: 3, requests answered: 5
A tap in the dark:   no answer: [Errno 111] Connection refused
The server is back:  rides stored: 3, requests answered: 1
```

The rides are still there, but the server has forgotten how many requests it has answered. Everything that a program must remember to go on is called its **state**. The counter lived in the memory of the process, and it died with the process. The rides are in a file on the disk, and a file does not need a running program.

Three lessons follow from this small experiment:

- **Important state belongs into a database.** A program that keeps no state of its own is called **stateless**. You can stop it, replace it by a new version, or start ten copies of it, and no ride is lost. This is why the back end of a real application is almost always made this way (chapters 6.16 and 8.2).
- **The front end must expect silence.** Between the crash and the new start, the phone gets no answer at all, not even a message about an error. Without the `catch` in `page.html`, Ana would tap and see nothing.
- **“Please try again” is not always safe.** If the server stops after it has stored the ride and before it has answered, Ana sees an error although her ride exists. When she taps again, she orders a second one. The phone cannot tell the two cases apart. The remedy is a key for every tap (chapter [0.10](../part-00-orientation/10-from-app-to-model.md)).

## [L2] The shape of an application

The back end does not care who is asking. So one back end can serve many front ends: a web page, a mobile app, a command such as `curl`, or the server of another company. Which front end do you build first?

| Question | Web application | Mobile app | Desktop application | Command-line program |
| --- | --- | --- | --- | --- |
| How do people get it? | They open a link | They install it from a store | They install it | They install it |
| When does everybody have the new version? | The next time they load the page | After weeks; some people never update | After weeks; some people never update | When they update it themselves |
| Does it work without a network? | Only if it is built for it | Only if it is built for it, but this is easier | Usually | Usually |
| What can it use on the device? | Camera and position, if the user agrees, but not everything | Everything that the system allows | Files, large screens, the full power of the machine | Files, and other programs |
| How many versions do you build? | One for all devices | One for each system, or one with a shared framework | One for each system, or one with a shared framework | Often one |
| Good for | Shops, office work, first versions of almost everything | What people do every day and on the way | Heavy work with films, drawings or music | Developers, and work that runs by itself |

The borders are open. A web application can be installed like an app, and many desktop applications are web pages in a window of their own (chapter 7.14). Rides starts with two web applications: Part VII builds the app of the riders with React and the app of the drivers with Svelte.

The second line of the table is the expensive one. When people install an application, old versions of it live on for months or years, and they all keep sending requests to the same server. So an API may grow, but it must not break what older clients expect from it (chapter [5.10](../part-05-software-design-and-construction/10-api-design.md)).

## Summary

- An application is software with a purpose. Behind most of them stand several programs and the data that they share.
- The client asks, and the server answers. Both words name a role, not a machine, and one program can play both.
- The front end is quick and close to the user. The back end keeps the truth, the money and the secrets, and it checks everything itself.
- What a phone waits for is mostly distance. Fewer and shorter trips help more than a faster program.
- What is only in memory disappears with the process. What must last belongs into a database.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| Program, process | A file with instructions; the same program while it is running |
| Application | Software that helps a person with one purpose |
| Client, server | The program that asks; the program that waits and answers |
| Request, response | The message of the client; the answer of the server |
| API | The list of what a program offers to other programs, and how to ask for it |
| Front end, back end | The part that the user sees; the part that works behind it |
| Header, body | The lines that describe a message; its content |
| Status | A number that says how a request ended, such as 201 or 404 |
| JSON | A simple way to write data as text |
| localhost | The name of every computer for itself |
| State, stateless | What a program must remember to go on; a program that keeps nothing of it itself |

## Exercises

1. **L1.** Switch your phone to flight mode and open three apps. What still works? What does this tell you about the place where their programs and their data are?
2. **L1.** “The server is down,” says a friend. Name three different things that may have happened.
3. **L1.** Front end, back end or both? (a) Sort the rides on the screen by price. (b) Decide whether a voucher is still valid. (c) Show a turning wheel while Ana waits. (d) Refuse a password that is too short.
4. **L2.** Open the page in two windows, and order a ride in one of them. When does the other window show it? Why does the server not simply tell it?
5. **L2.** Change `page.html` so that a tap needs one trip instead of two. What does the page no longer notice?
6. **L2.** Send something that is not JSON: `curl --data hello http://localhost:8000/rides`. What does `curl` say, and what does the server print? Repair the server, so that it answers with the status 400.
7. **L2.** Send `{"city": "Lisbon", "km": true}`. Explain the answer, and refuse such an order.
8. **L2.** Start `rides.py` twice at the same time. What happens, and what does this tell you about the number 8000?

### Answer sketches

The answers to 5 to 8 were tried out. The output for 6 to 8 is in `exercises.out`.

1. What works has its program and its data on the phone, such as the camera or downloaded music. An app that opens but stays empty has its front end on the phone and its data elsewhere. A web page that you have never opened shows nothing at all.
2. The program has stopped, or its computer is switched off. The network between you and the server is broken. The name of the server is not found. Or the server works, but it is so busy that it answers too late. From outside, all of this looks the same.
3. (a) Front end. (b) Back end. (c) Front end. (d) Both: quickly on the page, and safely in the server.
4. Only when it asks again, for example after a tap of its own. The client always speaks first, and the server only answers. The page could ask every few seconds, or it could keep a connection open for news (chapter 6.13).
5. If the answer is a ride, put it on top of the list, and remove the sixth line. This replaces `await show()`:

   ```javascript
   const line = document.createElement("li");
   line.textContent = `${ride.city}, ${ride.km} km, ${euros(ride.cents)}`;
   list.prepend(line);
   list.children[5]?.remove();
   ```

   Seven taps now make seven requests instead of fourteen. The page no longer notices rides from other windows, and the number of answered requests stands still.
6. `curl` reports an empty reply, because the server closes the connection without a word. The server prints a long error that ends with `JSONDecodeError`. It keeps running, because only the thread of this one request has ended. Put `json.loads` into a `try`, and answer with 400 and a short explanation when it fails.
7. The server sells a ride of one kilometre for 4.20 euros. In Python, `True` counts as the number 1. Add `if not isinstance(km, bool)` to the `case`. A language with stricter types, such as Rust, refuses this order without extra work.
8. The second program stops with *Address already in use*. The number 8000 is a **port**, like the number of a door in a large building: behind each door, only one program can wait (chapter [4.6](06-networks.md)).

## Interview questions

**L1. What is the difference between a program, a process and an application?** A program is a file with instructions. A process is a program that is running, with its own memory; the same program can run as several processes. An application is software that helps a person with a purpose. It often consists of several programs, their data, and a part that the person sees.

**L1. What are the front end and the back end of an application?** The front end runs on the device of the user: it shows things, reacts to taps, and sends requests. The back end runs on computers of the company: it checks the requests, applies the rules, and stores the data. The user controls the front end, so only the back end can be trusted.

**L2. The page already checks every field. Why must the server check again?** Because a request does not have to come from the page. Anybody can write one by hand, an old version of the app may send one, and somebody on the way may have changed it. The check on the page is there for comfort, the check in the server for safety.

**L2. A user taps a button, and nothing happens. How do you find the part that is broken?** Follow the request. The developer tools of the browser show whether it was sent; if not, the mistake is in the page. If it was sent, look at the status. A number from 400 points to the request, a number from 500 to the server and its log. If no answer came at all, check whether the server runs and can be reached. Finally look into the database: was the work done, and only the answer lost?

**L2. What is a stateless service, and why do teams want one?** A service that keeps nothing important in its own memory between two requests. Its state is in a database. So it can be stopped, replaced or copied at any time, and every copy can answer every request.

**L2. A page opens in 60 ms in Paris and in 800 ms in Sydney. What do you do?** Count the trips first, because every trip costs the full distance. Then save trips: combine requests, keep connections open, and send with each answer what the page needs next. Then shorten the trips with copies near the users. The time of the server itself comes last, because it is the same in both cities.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | MDN Web Docs, [*How the web works*](https://developer.mozilla.org/en-US/docs/Learn_web_development/Getting_started/Web_standards/How_the_web_works) | The same conversation in other words, with names, addresses and packets |
| L2 | Alex Gaynor and others, [*What happens when…*](https://github.com/alex/what-happens-when) | Everything between typing an address and seeing the page, in great detail |
| L2 | Python documentation, [*http.server*](https://docs.python.org/3.15/library/http.server.html) and [*sqlite3*](https://docs.python.org/3.15/library/sqlite3.html) | The two modules on which `rides.py` stands |
| L2–L3 | Adam Wiggins, [*The Twelve-Factor App*, factor VI: Processes](https://12factor.net/processes) | Why the programs of an application should keep no state of their own |
| L3 | Ilya Grigorik, [*High Performance Browser Networking*](https://hpbn.co/primer-on-latency-and-bandwidth/) (O’Reilly, 2013), chapter 1 | Why the distance, and not the width of the line, decides how fast a page feels |

The next chapter leaves the network for a while and looks into the machine: what happens inside a computer while a program such as `rides.py` runs (4.2).

---

[Contents](../README.md) · [Part IV](README.md) · [4.2 How a computer runs a program →](02-how-a-computer-runs-a-program.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
