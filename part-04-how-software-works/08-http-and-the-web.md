# 4.8 HTTP and the web

[Contents](../README.md) · [Part IV](README.md) · [← 4.7 DNS, domains and hosting](07-dns-domains-and-hosting.md) · [4.9 Cryptography and HTTPS →](09-cryptography-and-https.md) · [Code](code/)

Maya has typed `rides.example`. Her browser has found the address (chapter [4.7](07-dns-domains-and-hosting.md)), and the connection is open. What does it say now? It says a few lines of plain text, and you could type them yourself. The language is called **HTTP**. At the end of 1990, Tim Berners-Lee had [the first server and the first browser](https://home.cern/science/computing/the-birth-of-the-web/short-history-web/) running at CERN near Geneva, and a question already began with the word `GET`, just as today.

In this chapter, you write a web server with nothing but a socket, and a real Chrome comes to visit it. You teach it to recognise its visitors, although the language itself forgets everything at once. You find out why the quickest question is the one that nobody asks. Then you speak the second version of the language by hand, compare it with the third one on a bad line, and watch how a page appears. At the end, you know why an order can arrive twice, although Ana has tapped only once.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea, what a link says, see for yourself | Explain what happens when you open a link, read an address, and understand what 404 or 503 wants to tell you |
| L2 | + Formal setup, the worked example, code | Read and write the letters of HTTP, choose the right method and status, and build a small server that recognises its visitors |
| L3 | + How it works inside, in practice, Rust | Make pages quick with a few headers, tell the three versions of HTTP apart, and decide whose page may do what |
| L4 | + The end of the Rust layer, guarantees and limits, at scale and in production | Say what HTTP promises and what it does not, and run a site through a rush, an update and a bad day |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.1 What an application is](01-what-an-application-is.md) | The tap whose messages we now read word by word | L1 |
| [4.6 Networks](06-networks.md) | Connections, ports, trips there and back, lost packets | L1 |
| [4.7 DNS](07-dns-domains-and-hosting.md), domains and hosting | How the browser has found the address | L1 |
| [2.1 Programming from zero](../part-02-programming-and-tools/01-programming-from-zero.md) and [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Code | L2 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |

The programs were run with Python 3.15.2, Rust 1.100.1 and Chrome 153 on Linux 6.18. Our own server needs no package. For one comparison, two real servers help, nginx 1.30.9 and Caddy 2.11.9. Distances and lost packets come from an artificial wire, as in chapter [4.6](06-networks.md). Times are ranges over four runs.

## [L1] The big idea

### Letters with a fixed form

Imagine an office that works only by post. You fill in a form: what you want, and a few notes about yourself. After a while, a letter comes back. At its top stands a number that says how it went. Then come a few notes, and often a document.

The web works in the same way. The browser sends a **request**, and the server answers with a **response**. This is the shortest question that a web server understands, with its answer:

```text
GET /price HTTP/1.1
Host: rides.example

HTTP/1.1 200 OK
Content-Length: 4

7.05
```

The browser always speaks first, and the server only answers. This is the whole idea of HTTP. Everything else in this chapter makes it quicker, safer or more comfortable.

Two words are often mixed up. The **internet** is the network, and it carries mail, calls and games as well. The **web** is one of its guests: all pages and applications that you reach with a link and a browser.

### One page, many questions

The first answer is only the beginning. It is a text in the language **HTML**, and it mentions other things: a stylesheet that says how everything should look, a program, some pictures. The browser asks for each of them:

![One link becomes seventeen questions. The page of Rides from this chapter · what the browser asks for, and in which order](images/08-1-one-link-becomes-seventeen-questions.png)

*The page of Rides from this chapter · what the browser asks for, and in which order*

Our page is a small one. In July 2025, [a usual home page](https://almanac.httparchive.org/en/2025/page-weight) needed about 80 questions on a computer, and it weighed 2.9 MB.

### The server forgets you at once

When the answer is on its way, the server has already forgotten you. It does not know that the next question comes from the same person. This sounds like a weakness, but it is a strength. Any of a hundred servers can take the next question, and a crash loses nothing (chapter [4.1](01-what-an-application-is.md)).

How can a shop remember your basket, then? With a trick from the cloakroom. The server gives you a ticket with a number, and the browser shows it again with every question. Your coat stays with the server. Such a ticket is called a **cookie**.

### The quickest question is the one that nobody asks

A picture that has not changed need not travel twice. So the browser has a memory for everything that it has seen, the **cache**, and the server says for each thing how long it may be kept. This saves most of the waiting. It is also the reason for a sentence that every support team knows by heart: please reload the page.

## [L1] What a link says

Everything on the web has an address, the **URL**. It looks like one word, but it consists of several parts:

![Every part of a link is for another reader. The parts of a URL · blue: the server reads this, dashed: this stays in the browser](images/08-2-every-part-of-a-link-is.png)

*The parts of a URL · blue: the server reads this, dashed: this stays in the browser*

Most links are shorter. Without a port, the browser takes 443 for `https` and 80 for `http`. The details behind the question mark are missing if there is nothing to add.

Three things are good to know:

- **The path is only a name.** It looks like a folder on a disk, and once it was one. Today, a program decides what `/search` means, and perhaps there is no such file at all.
- **The part behind `#` never leaves your browser.** It names a place on the page, and the server does not even learn that it was there.
- **An address is not a secret.** It stands in the history of the browser, in the log of the server, and in every message in which somebody shares it. So a password or a private number must never stand in an address.

Some letters cannot travel in an address. The browser writes them as numbers with a percent sign, and `São Paulo` becomes `S%C3%A3o%20Paulo`. This looks broken, but it is not.

## [L1] See for yourself

### Watch your browser at work

Every browser on a computer has a window for curious people. Open any page, and press F12 (on a Mac, Cmd + Option + I). Choose *Network*, and load the page again. Now every line is one question, and its columns tell you:

- **Status:** the number at the top of the answer.
- **Type:** a page, a stylesheet, a program, a picture.
- **Size:** how much has travelled. If it says *memory cache* or *disk cache*, nothing has travelled at all.
- **Waterfall:** when the browser asked, and how long it had to wait.

Click on a line, and you can read both letters. Then tick *Disable cache* and load the page once more. This is what somebody sees who has never been there.

### What the numbers want to tell you

| Number | The server says | What you can do |
| --- | --- | --- |
| 200 | Here it is | Enjoy it |
| 301, 302, 307, 308 | It lives somewhere else now | Nothing, your browser goes there by itself |
| 304 | You have it already, and it is still right | Nothing |
| 400 | I do not understand your question | Load the page again. If it goes on, delete the cookies of this site |
| 401 | Who are you? | Log in |
| 403 | I know who you are, but you may not | Ask the owner |
| 404 | There is nothing here | Look for a typing error, or begin at the front page |
| 429 | You ask too often | Wait a little |
| 500 | I have made a mistake | It is not your fault. Try it later, or write to them |
| 502, 503, 504 | Something behind me is broken or busy | Wait a few minutes |

The first digit is enough to know who is responsible: 2 means good, 3 means somewhere else, 4 means *you*, and 5 means *me*.

### When a page looks old

A friend tells you about the new page, and you still see yesterday’s. Then an old file lives in the memory of your browser. Load the page without this memory: with Ctrl + Shift + R, or on a Mac with Cmd + Shift + R. If this helps you, it does not help the other visitors. The owner has made a mistake with the headers, and later in this chapter you will see which one.

### What a cookie is, and what it is not

A cookie is not a program, and it cannot look into your computer. It is a short text that a site gives to your browser, and that your browser gives back to this same site. Without cookies, you would have to log in at every click.

The quarrel is about something else. Many pages contain pictures and programs of advertising companies. These companies give your browser a ticket as well, and they see it again on every other page that works with them. So they can follow you from page to page. This is why so many sites have to ask you first. Some browsers stop it on their own, and others have a switch for it in their settings.

## [L2] Formal setup

### The form of both letters

| Part | In the question | In the answer |
| --- | --- | --- |
| First line | Method, path, version: `GET /price HTTP/1.1` | Version, status, reason: `HTTP/1.1 200 OK` |
| Headers | One per line, `Name: value`. Capital letters in the name make no difference | The same |
| An empty line | The headers are over | The same |
| Body | Often none | Usually a document |

The reason behind the status is only for people, and no program should read it. Every line ends with two characters, *carriage return* and *line feed*, written `\r\n`. This is a memory of the typewriter: first the carriage goes back, then the paper moves up.

### Methods are promises

| Method | What it wants | Safe | May be repeated |
| --- | --- | --- | --- |
| `GET` | Give me this | Yes | Yes |
| `HEAD` | Give me only the headers of this | Yes | Yes |
| `QUERY` | Here is a long question, give me the answer | Yes | Yes |
| `POST` | Take this, and do something with it | No | **No** |
| `PUT` | Put this here, instead of what was there | No | Yes |
| `PATCH` | Change a part of this | No | Not promised |
| `DELETE` | Remove this | No | Yes |
| `OPTIONS` | What may I do here? | Yes | Yes |

A question is **safe** if it changes nothing. It is **idempotent** if two of them have the same effect as one. After two times `DELETE`, the thing is gone, just as after one time. After two times `POST`, two cars are coming.

`QUERY` is the youngest one, [from June 2026](https://rfc-editor.org/rfc/rfc10008.html). A `GET` has no body, so long questions had to use `POST`, although they change nothing. Not every browser and every server knows the new method yet.

Nobody enforces these promises, but everybody relies on them. In May 2005, Google published a program that made the web quicker. It loaded the links of a page before you clicked on them. Some applications had a link for *delete*, and [the program clicked on it, too](https://signalvnoise.com/archives2/google_web_accelerator_hey_not_so_fast_an_alert_for_web_app_designers). People lost their work, and nobody had touched anything. So a link must never change something. Use a button that sends a `POST`.

### The five families of answers

| Family | It means | The most important ones |
| --- | --- | --- |
| 1xx | Wait, there is more to come | 101 we speak another language from now on, 103 you will soon need these files |
| 2xx | Good | 200 here it is, 201 created, 204 done, and there is nothing to say, 206 a part of it |
| 3xx | Somewhere else | 301 and 308 for ever, 302 and 307 for now, 303 look there for the result, 304 you have it already |
| 4xx | You have made a mistake | 400 unclear, 401 who are you, 403 you may not, 404 nothing here, 405 not with this method, 409 this contradicts something, 413 too much, 422 clear, but impossible, 429 too often |
| 5xx | I have made a mistake | 500 my program has failed, 502 the server behind me talks nonsense, 503 not now, 504 the server behind me is silent |

### The headers that you meet every day

| Header | Who says it | What it says |
| --- | --- | --- |
| `Host` | The browser | Whom I want to see (chapter [4.7](07-dns-domains-and-hosting.md)) |
| `Content-Type` | Both | What kind of body this is |
| `Content-Length`, `Transfer-Encoding` | Both | Where the body ends |
| `Accept`, `Accept-Language`, `Accept-Encoding` | The browser | Which kinds, languages and ways of squeezing I understand |
| `Cache-Control`, `ETag` | The server | How long you may keep this, and which version it is |
| `If-None-Match` | The browser | I have this version. Is there a newer one? |
| `Set-Cookie`, `Cookie` | The server, then the browser | Here is a ticket. Here is my ticket |
| `Location` | The server | Look over there |
| `Origin`, `Sec-Fetch-Site` | The browser | Which page has sent me |

### What a real browser says

This is the first question of Chrome 153, word by word, as `first_question.py` has received it:

```text
GET / HTTP/1.1
Host: localhost:8000
Connection: keep-alive
sec-ch-ua: "Chromium";v="153", "Not_A Brand";v="8"
sec-ch-ua-mobile: ?0
sec-ch-ua-platform: "Linux"
Accept-Language: en-US,en;q=0.9
Upgrade-Insecure-Requests: 1
User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/153.0.0.0 Safari/537.36
Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7
Sec-Fetch-Site: none
Sec-Fetch-Mode: navigate
Sec-Fetch-User: ?1
Sec-Fetch-Dest: document
Accept-Encoding: gzip, deflate, br, zstd
```

The line `User-Agent` is a small museum. Chrome claims to be Mozilla, AppleWebKit, Gecko and Safari at the same time. In the nineties, some servers sent their good pages only to browsers whose names they knew. So every new browser added the names of the old ones, and later nobody dared to remove them. Never decide anything important by this line.

## [L2] Worked example by hand: where does a letter end?

A connection is a stream of bytes, and not a row of messages (chapter [4.6](06-networks.md)). So every letter must say itself where it ends. The program `by_hand.py` sends two questions at once, and shows every end of a line as `\r\n`:

```text
> GET /price HTTP/1.1\r\n
> Host: rides.example\r\n
> \r\n
> GET /search HTTP/1.1\r\n
> Host: rides.example\r\n
> Connection: close\r\n
> \r\n
< HTTP/1.1 200 OK\r\n
< Date: Thu, 24 Dec 2026 08:41:30 GMT\r\n
< Content-Length: 8\r\n
< \r\n
< 7.05 €HTTP/1.1 200 OK\r\n
< Date: Thu, 24 Dec 2026 08:41:30 GMT\r\n
< Connection: close\r\n
< Transfer-Encoding: chunked\r\n
< \r\n
< 1a\r\n
< We are looking for a car. \r\n
< 17\r\n
< Ben comes in 4 minutes.\r\n
< 0\r\n
< \r\n
```

The questions have no body, so they end with the empty line. The answers do it in two different ways:

![One length for the whole body, or one in front of every piece. Two answers of by_hand.py · orange: a length, blue: the body](images/08-3-one-length-for-the-whole-body.png)

*Two answers of by\_hand.py · orange: a length, blue: the body*

**With one length.** The first answer says `Content-Length: 8`. But `7.05 €` has only six characters. The length counts bytes, and the sign for the euro needs three of them. If the server said 6, the browser would take the last two bytes for the beginning of the next answer. This is a popular mistake, and it stays hidden until somebody uses a letter that is not in the English alphabet.

Look at the line with `7.05 €HTTP/1.1`. The body has no end of a line, so the next answer follows directly. Only the length keeps the two apart.

**In pieces.** Sometimes the server does not know the length yet, because it is still working. Then it sends the body in **chunks**. In front of each one stands its own length, written with the digits of the hexadecimal system: `1a` is 26, and `17` is 23. A chunk with the length 0 is the end.

Our program has sent its second question before the first answer was there. Both answers come in the order of the questions. In HTTP/1.1, this order is the only way to know which answer belongs to which question. Keep this in mind, because later it becomes a problem.

## [L2] Code: a web server without help

Chapter [4.1](01-what-an-application-is.md) used `http.server` from the library of Python. Now we do its work ourselves, in the file `web.py`.

### Read, but not for ever

At the bottom stands a small class. It collects the bytes of a connection, and hands out lines or exact amounts:

```python
    def more(self) -> None:
        self.connection.settimeout(max(0.001, self.until - time.monotonic()))
        data = self.connection.recv(65_536)
        if not data:
            raise EOFError("the other side has hung up")
        self.received += len(data)
        self.rest += data

    def line(self) -> str:
        while (end := self.rest.find(b"\r\n")) < 0 and len(self.rest) <= LONGEST_LINE:
            self.more()
        if not 0 <= end <= LONGEST_LINE:
            refuse(431, "a line is too long")
        line, self.rest = self.rest[:end], self.rest[end + 2 :]
        if b"\n" in line or b"\r" in line or b"\0" in line:
            refuse(400, "a line contains the end of another line")
        return line.decode("latin-1")

    def exactly(self, size: int) -> bytes:
        while len(self.rest) < size:
            self.more()
        part, self.rest = self.rest[:size], self.rest[size:]
        return part
```

Whatever arrives too early stays in `self.rest`. It belongs to the next letter.

With these three functions, a request is quickly read: one line, then headers until the empty line, then the body. The body deserves a closer look:

```python
def read_body(stream: Stream, headers: Headers) -> bytes:
    """There are two ways to say where a body ends. Never believe both at once."""
    length, coding = headers.get("content-length"), headers.get("transfer-encoding")
    if length is not None and coding is not None:
        refuse(400, "two ways to end: which one is true?")
    if coding is not None:
        if coding.lower() != "chunked":
            refuse(501, f"we do not know the coding {coding}")
        return b"".join(read_chunks(stream))
    if length is None:
        return b""
    if not re.fullmatch("[0-9]{1,15}", length):
        refuse(400, "this is not a length")
    if int(length) > LONGEST_BODY:
        refuse(413, "this is too much")
    return stream.exactly(int(length))
```

This function trusts nobody. It has a limit for everything, and it refuses a question that can be read in two ways. The part about Rust explains why this is so important.

### One conversation

The server gives every visitor a thread (chapter [4.5](05-concurrency.md)), and the thread does this:

```python
def talk(connection: socket.socket, number: int, handler: Handler) -> None:
    """Answers one request after the other, until one of the two has had enough."""
    stream = Stream(connection)
    last = False
    while not last:
        stream.be_patient(PATIENCE)
        method = "GET"
        try:
            request = read_request(stream)
            request.connection = number
            method = request.method
            last = request.headers.get("connection", "").lower() == "close"
            answer = ask(handler, request)
        except Refused as refusal:
            # Where does the next message begin? Nobody knows any more, so we hang up.
            last = True
            answer = Answer(refusal.status, f"{refusal}\n".encode())
        connection.settimeout(PATIENCE)
        for piece in write_answer(answer, method, last):
            connection.sendall(piece)
    hang_up(connection)
```

The loop is the reason why one connection can carry many questions. This is called **keep-alive**, and it saves a trip for every further question (chapter [4.6](06-networks.md)). The connection ends when the visitor says `Connection: close`, when somebody is silent for ten seconds, or when a question is broken.

The `handler` is the only part that knows something about Rides. It takes a request and returns an answer. Every web framework in every language is built around such a function (chapter [6.3](../part-06-backend-engineering-with-rust/03-http-service-from-scratch.md)).

### A real browser comes to visit

Start `python3.15 rides_page.py`, and open `http://localhost:8000` in your own browser. This page appears:

![The page of Rides in Chrome: a map of a small city with a river and three parks, made of twelve pictures, and below it a list of the last six rides](images/08-4-the-page-of-rides-in-chrome.png)

Like every map on the web, this one is made of small pictures, twelve of them. All 17 questions go to our program:

```python
    def __call__(self, request: Request) -> Answer:
        if request.method not in ("GET", "HEAD"):
            return Answer(405, headers=[("Allow", "GET, HEAD")])
        if request.path == "/":
            rules = [ASK_FIRST, ("ETag", self.tag)]
            if request.headers.get("if-none-match") == self.tag:
                return Answer(304, headers=rules)
            kind = ("Content-Type", "text/html; charset=utf-8")
            return Answer(200, self.page, [kind, *rules])
        if request.path == "/rides.json":
            kind = ("Content-Type", "application/json")
            return Answer(200, last_rides(6), [kind, NEVER])
        missing = Answer(404, b"There is nothing here\n")
        return self.files.get(request.path, missing)
```

The last line looks harmless, but it is a decision. The path is only a key for a dictionary. A server that opens the file with this name must be very careful, because a visitor may ask for `/../../secrets.txt`.

The command line is a visitor, too:

```text
$ curl --silent --verbose http://localhost:8000/museum
> GET /museum HTTP/1.1
> Host: localhost:8000
> User-Agent: curl/8.5.0
> Accept: */*
> 
< HTTP/1.1 404 Not Found
< Date: Thu, 24 Dec 2026 08:44:08 GMT
< Content-Length: 22
< 
There is nothing here
```

**This server is for learning, and not for strangers.** On the open internet, a server also needs encryption, a limit for the number of its visitors, and many years of experience with attacks. In chapter [4.10](10-what-a-server-is.md), a tested one stands in front of our programs.

## [L2] Code: a server that remembers you

### The cloakroom

Our server forgets every visitor after the answer. The program `ticket.py` adds a cloakroom:

```python
    def __call__(self, request: Request) -> Answer:
        ticket = cookies(request).get(NAME, "")
        match request.method, request.path:
            case "GET", "/":
                guest = self.guests.get(ticket, "stranger")
                return Answer(200, f"Hello, {guest}!".encode())
            case "POST", "/hello":
                name = parse_qs(request.body.decode()).get("name", ["nobody"])[0]
                ticket = secrets.token_urlsafe(24)  # nobody can guess it
                self.guests[ticket] = name
                return self.back_to_start(f"{ticket}; Max-Age={MONTH}")
            case "POST", "/goodbye":
                self.guests.pop(ticket, None)  # from now on, this ticket is only paper
                return self.back_to_start("; Max-Age=0")
        return Answer(404)
```

The name stays on the server, in the dictionary `guests`. The browser gets only a number. Follow Ana through a visit:

```text
> GET /
>     no cookie
< 200 Hello, stranger!
> POST /hello  name=Ana
>     no cookie
< 303
<     location: /
<     set-cookie: __Host-ticket=old9zykzs97rUZLwkmgwqeVelPdkBVv4; Max-Age=2592000; Path=/; Secure; HttpOnly; SameSite=Lax
> GET /
>     cookie: old9zy...
< 200 Hello, Ana!
> GET /
>     no cookie
< 200 Hello, stranger!
> POST /goodbye
>     cookie: old9zy...
< 303
<     location: /
<     set-cookie: __Host-ticket=; Max-Age=0; Path=/; Secure; HttpOnly; SameSite=Lax
> GET /
>     cookie: old9zy...
< 200 Hello, stranger!
```

- The fourth question comes over the same connection as the third one, but without the ticket. The server does not know Ana any more. **A connection is not a person.**
- After *goodbye*, somebody shows the old ticket once more, and it opens nothing. A logout must happen on the server. If only the browser throws the ticket away, a copy of it stays valid.
- The status 303 says: it is done, now look at the front page. So the last question of the browser is a `GET`. If Ana loads the page again, she does not send the form a second time.

### Six words that protect a ticket

Whoever has the ticket is Ana. So it needs the same care as her password:

| Part | What it prevents |
| --- | --- |
| 24 random bytes from `secrets` | Nobody can guess the ticket of another person |
| `Secure` | It travels only over encrypted connections, and nobody on the way can read it |
| `HttpOnly` | A program on the page cannot read it, not even a foreign one that has crept in |
| `SameSite=Lax` | A foreign page cannot send an order with it, as you will see later |
| `Path=/` and the beginning `__Host-` | The browser accepts such a name only with all these rules, and only from exactly this host |
| `Max-Age` | After thirty days, the browser throws it away |

How passwords are kept, and what to do with many servers and many roles, is a topic of chapter [6.9](../part-06-backend-engineering-with-rust/09-authentication-and-authorization.md).

## [L3] How it works inside: the question that nobody asks

### Two ways to save time

A browser keeps a copy of what it has seen. Two headers of the server decide what happens at the next visit:

- **Still fresh.** `Cache-Control: max-age=60` says: this is right for 60 seconds, do not ask me. The browser takes its copy, and nothing travels at all.
- **Ask first.** When the time is over, the browser asks, but it shows the mark of its copy, the `ETag`. If nothing has changed, the server answers with 304 and without a body. This costs one trip, but only a few bytes:

```text
$ curl --silent --include --header 'If-None-Match: "520c7b22"' http://localhost:8000
HTTP/1.1 304 Not Modified
Date: Thu, 24 Dec 2026 08:44:08 GMT
Cache-Control: no-cache
ETag: "520c7b22"
```

### The same by hand

The program `memory.py` is the memory of a browser in a few lines:

```python
    def get(self, path: str, headers: dict[str, str] | None = None) -> Reply:
        note = self.notes.get(path)
        if note and self.is_fresh(note):
            self.count["memory"] += 1
            return note.reply  # nothing travels at all
        headers = dict(headers or {})
        if note and "etag" in note.reply.headers:
            headers["If-None-Match"] = note.reply.headers["etag"]
        reply = self.ask(path, headers)
        if reply.status == 304 and note:
            self.count["unchanged"] += 1
            note.since = self.clock()
            return note.reply  # only a few bytes have travelled
        self.count["new"] += 1
        if self.may_keep(reply):
            self.notes[path] = Note(reply, self.clock())
        return reply
```

It visits the page of Rides four times. Between the visits, it simply turns its own clock:

```text
                    questions   unchanged   new   from memory   bytes
the first visit            17           0    17             0  73,834
a minute later              2           1     1            15     641
a month later               2           1     1            15     641
a new stylesheet            3           0     3            14   2,407
```

### The recipe for every page

The last line contains the trick that makes the web quick. The stylesheet has changed, and the browser asks for exactly this one file, and not for the other fourteen. How can it know? By the name. The server gives every file a **fingerprint**, eight signs that are calculated from its content: `style.ee1c0cda.css`. New content means a new name, and the page mentions the new name. So a file with an old name never changes, and everybody may keep it for a year.

| What | Header | Why |
| --- | --- | --- |
| The page itself | `Cache-Control: no-cache` and an `ETag` | Its address must stay the same, so the browser has to ask every time |
| All files with a fingerprint | `Cache-Control: public, max-age=31536000, immutable` | New content gets a new name |
| Personal pages | `Cache-Control: private, no-cache` | Only for this one browser |
| Secrets, and what changes every second | `Cache-Control: no-store` | Nobody should keep it at all |

Two of these words sound alike, and they are not. `no-cache` means: you may keep it, but ask before you use it. Only `no-store` means: do not keep it.

Now you also know the mistake behind the page that looks old. Somebody has given a long time to a file whose name stays the same. This mistake cannot be taken back, because nobody can reach into the browsers of all visitors.

### A real browser agrees

The program `again.py` counts what Chrome asks for, over a line of 60 ms there and back:

```text
first visit: 17 questions, 191 packets, 625 ms
again: 2 questions, 6 packets, 158 ms
    304 /
    200 /rides.json
a new stylesheet: 3 questions, 8 packets, 205 ms
    200 /
    200 /style.e552a7d2.css
    200 /rides.json
```

### One memory for many people

Between the browser and the server, there are often more memories: in the network of a company, and above all in a **CDN**, a company with computers near every reader (chapter 8.3). Such a memory keeps one copy for everybody. For a map, this is wonderful. For a page with your name on it, a single missing word is enough for a disaster:

```text
Cache-Control: max-age=60
    Ana sees: Hello Ana, you have 812 points.
    Ben sees: Hello Ana, you have 812 points.
Cache-Control: private, max-age=60
    Ana sees: Hello Ana, you have 812 points.
    Ben sees: Hello Ben, you have 812 points.
```

This has really happened. On December 25, 2015, the shop of Steam was under attack. To help, a partner switched on [other rules for its caches](https://store.steampowered.com/oldnews/19852), and these also kept the pages of people who were logged in. For about an hour and a half, visitors saw the accounts of strangers. [Some 34,000 people](https://gameinformer.com/b/news/archive/2015/12/30/valve-provides-more-information-on-steams-troubled-christmas-that-affected-34000) were affected.

So a page that knows your name needs the word `private`. And if an answer depends on a header of the question, the server must say so. With `Vary: Accept-Language`, a shared memory keeps one copy for every language.

## [L3] How it works inside: one question after the other

In HTTP/1.1, the answers come in the order of the questions. If the first answer takes two seconds, all others stand behind it, even if they are ready. This is head-of-line blocking, as in chapter [4.6](06-networks.md), but one floor higher.

So a browser does not send a second question before the first answer has arrived. Instead, it opens more connections, but at most six to the same site. This has three disadvantages:

- Every connection needs its own handshake, and with encryption one more trip (chapter [4.9](09-cryptography-and-https.md)).
- Every connection begins carefully, at the bottom of the stairs from chapter [4.6](06-networks.md), and learns nothing from the others.
- Behind the six lines, the rest still has to wait.

For many years, web developers fought against this with tricks. They glued a hundred small pictures into one large one. They put all programs into a single file. They spread their files over several names, because the browser then opened six lines to each of them. If you find such things in an old project, you now know why. Today, most of them do harm: if a single icon changes, the whole large picture has to travel again.

## [L3] How it works inside: many questions at once

### Everything gets a label

HTTP/2 came in 2015. The methods, the statuses and the headers have stayed the same, only their form on the line is new. A single connection now carries many **streams**, one for every question. Everything is cut into **frames**, and in front of each one stand nine bytes:

```python
def read_frame(stream: Stream) -> Frame:
    """Nine bytes say how long the frame is, what it is, and to which stream it belongs."""
    head = stream.exactly(9)
    size = int.from_bytes(head[:3])
    if size > LARGEST:
        raise Broken("this frame is too large")
    number = int.from_bytes(head[5:9]) & 0x7FFF_FFFF
    return Frame(head[3], head[4], number, stream.exactly(size))
```

Now the answers may be mixed, because every piece says where it belongs. The file `two.py` is a server for this language. Listen how Chrome speaks with it:

```text
< stream  0  SETTINGS           6 bytes
> stream  0  SETTINGS          24 bytes
< stream  0  SETTINGS           0 bytes
> stream  0  WINDOW_UPDATE      4 bytes
> stream  1  HEADERS          433 bytes  / (633 bytes as text)
< stream  1  HEADERS           44 bytes
< stream  1  DATA            1142 bytes
> stream  0  SETTINGS           0 bytes
> stream  3  HEADERS           99 bytes  /style.ee1c0cda.css (523 bytes as text)
< stream  3  HEADERS           41 bytes
< stream  3  DATA             400 bytes
> stream  5  HEADERS           82 bytes  /app.02b2e83c.js (540 bytes as text)
< stream  5  HEADERS           20 bytes
> stream  7  HEADERS          100 bytes  /map/0_0.a5ba38e0.png (574 bytes as text)
< stream  7  HEADERS           16 bytes
> stream  9  HEADERS           37 bytes  /map/1_0.4b7ec708.png (574 bytes as text)
< stream  9  HEADERS            8 bytes
> stream 11  HEADERS           38 bytes  /map/2_0.a4dd8d63.png (574 bytes as text)
< stream 11  HEADERS            8 bytes
...
17 requests: 9,620 bytes as text, 1,202 bytes in HTTP/2
```

Stream 0 is for the connection itself. There, both sides tell each other their limits, and how much may arrive before somebody has to wait. The questions get the odd numbers. When the question for the second picture leaves, the first picture is still on its way.

### Headers that are not said twice

In HTTP/1.1, every question for a picture has 574 bytes, and almost all of them are the same each time: the name of the browser, its languages, what it accepts. In HTTP/2, the first question needs 433 bytes, and later ones only 37.

The method is called **HPACK**. Both sides keep the same table. Whatever has been said once gets a number in this table, and the next time, only the number travels. It fits into a single byte. The first 61 entries are the same for everybody. Number 2 is `:method: GET`, for example. New texts are written in a code that gives short signs to frequent letters. For our 17 questions, this saves seven of eight bytes.

You find all of this in `hpack.py`, in less than 200 lines. It understands Chrome, and the examples of [the official document](https://www.rfc-editor.org/rfc/rfc7541) are its tests.

### All at once

The same page, the same line of 60 ms, and both versions:

![HTTP/2 asks for all pictures at once, and nobody waits for a free line. Measured with waterfall.py and Chrome 153 · 60 ms there and back, 10 Mbit/s, the middle one of nine visits](images/08-5-http-2-asks-for-all-pictures.png)

*Measured with waterfall.py and Chrome 153 · 60 ms there and back, 10 Mbit/s, the middle one of nine visits*

On the left, the pictures wait inside of the browser, first until the new lines are open, and then until one of the six is free. On the right, all of them are asked for at the same moment. They still arrive in two groups, because a new connection may only send about ten packets before it has to wait for an answer (chapter [4.6](06-networks.md)).

Over four runs, the page needed 611 to 618 ms with HTTP/1.1 and 498 to 508 ms with HTTP/2. The number of packets fell from about 220 to about 145.

### Who comes first?

If everything shares one connection, somebody has to choose the order. The browser adds a wish to every question: `priority: u=0` for the stylesheet, `u=1` for the program, and `u=2` or `u=3` for the pictures. The smaller the number, the more urgent it is. Our server always sends the most urgent answer first, so the stylesheet overtakes the pictures. Not every server is so polite, and this can make a page slower than it has to be.

## [L3] How it works inside: when a packet gets lost

### The queue moves one floor down

HTTP/2 has removed one queue, and on a bad line another one becomes visible below it. TCP knows nothing about streams. For TCP, everything is a single row of bytes, and it hands them out only in the right order (chapter [4.6](06-networks.md)). If one packet is missing, all packets behind it have to wait, although they have arrived long ago and belong to other pictures:

![TCP keeps back everything behind the gap, QUIC only one picture. Eight packets on their way to the browser, and the third one gets lost · what it may use at once, and what has to wait](images/08-6-tcp-keeps-back-everything-behind-the.png)

*Eight packets on their way to the browser, and the third one gets lost · what it may use at once, and what has to wait*

With the six connections of HTTP/1.1, a lost packet stops only one of the six. With HTTP/2, it stops the whole page.

### HTTP/3 begins one floor lower

TCP is built into every operating system, so a change takes many years. The newest version, HTTP/3 from 2022, goes another way. It runs over **QUIC**. This is a new transport on top of UDP (chapter [4.6](06-networks.md)), and it lives inside of the browser and the web server. QUIC does what TCP does: it counts packets, sends lost ones again, and is careful with the line. But four things are different:

- **It knows the streams.** If a packet of the second picture gets lost, only the second picture has to wait.
- **It begins more quickly.** TCP needs one trip for its handshake, and the encryption needs another one (chapter [4.9](09-cryptography-and-https.md)). QUIC does both in a single trip.
- **A connection has a number of its own.** It does not hang on your address. So it can survive when you leave the house, and your phone changes from Wi-Fi to the mobile network.
- **Everything is encrypted.** There is no open version of it.

How does a browser learn that a server speaks the new language? The server says so in its first answer, with `Alt-Svc: h3=":443"`, or the name servers say it with the record `HTTPS` (chapter [4.7](07-dns-domains-and-hosting.md)). Until then, the browser uses an older version.

### And in real life?

The program `versions.py` compares all three. Chrome visits a page with 48 pictures on two real servers, first over a good line, and then over one that loses 2 of 100 packets. Every dot is one visit:

![On a bad line, HTTP/3 keeps its promise with only one of the two servers. Measured with versions.py, Chrome 153, nginx 1.30.9 and Caddy 2.11.9 · 60 ms there and back, 20 Mbit/s](images/08-7-on-a-bad-line-http-3.png)

*Measured with versions.py, Chrome 153, nginx 1.30.9 and Caddy 2.11.9 · 60 ms there and back, 20 Mbit/s*

**On the good line**, every new version is quicker than the one before. The old one needs almost a second, HTTP/2 about 0.6 seconds, and HTTP/3 0.58 seconds with nginx and only 0.44 with Caddy. Caddy is so quick for two reasons. A browser that has been there before may put its question into the very first packet (chapter [4.9](09-cryptography-and-https.md)). And Caddy sends [32 packets](https://github.com/quic-go/quic-go/blob/v0.63.0/internal/congestion/cubic_sender.go) before it waits for the first answer, while nginx sends ten, as TCP does.

**On the bad line**, look at the orange dots. These visits take more than two seconds. With the old version, there are hardly any, because its six connections share the risk. With HTTP/2, there are 26 of 160, because every loss stops everything.

HTTP/3 should do better, and with Caddy it does: only one visit of 80 is late. With nginx, there are 17. Why? TCP lives in the kernel, and all servers share its brakes. With QUIC, every server has to bring its own. After a few losses, nginx becomes so careful that the last pictures only trickle in. Its authors still [call this part experimental](https://nginx.org/en/docs/http/ngx_http_v3_module.html). So the number of the version says little. The program that speaks the language is just as important.

The dots teach one more thing. On the good line, twenty visits look like one. On the bad line, the same page from the same server takes half a second in one visit, and three seconds in another. Whoever measures only once on such a line has measured luck.

### Look at the waterfall before you believe a number

Our first comparison said that HTTP/3 is slow, even on a good line. Our second one said that it is quick with nginx and slow with Caddy. Both were wrong, and both times the waterfall showed the reason: Chrome asked for only ten pictures at a time. We had forced it to speak HTTP/3 from the beginning, as no real visitor does. So it knew too little about the server, and it was careful.

Now nobody forces it. Every visitor says hello to the server twice before we start the clock. The first time, the browser hears about HTTP/3, and the second time, it tries it. With this change, HTTP/3 moved with Caddy from behind HTTP/2 to far ahead of it.

A number without a waterfall may be correct, and still answer another question than yours.

## [L3] How it works inside: a page appears

### From text to picture

A browser does not wait until everything has arrived. It reads the page from top to bottom, and builds a tree of it (chapter 7.1). But before it may draw, it needs two things. It wants all stylesheets that it has met so far, or the page would jump a moment later. And it has to run every ordinary script at once, because a script may still change the page.

How much does this matter? In `blocking.py`, the server needs two seconds for a single file. When does the visitor see something?

```text
the slow file      first picture
a script              2292 ms
a script, defer        224 ms
a script, async        224 ms
a stylesheet          2292 ms
a picture              224 ms
```

One word is the difference between two seconds and a quarter of a second:

- `defer` means: run this when the page has been read. `type="module"` does the same.
- `async` means: run this whenever it has arrived. This is good for programs that nobody waits for, such as statistics.

Think of the scripts of other companies. Many pages load a chat, a map or statistics in this way. If such a script stands in the head without one of these words, and the foreign server has a bad day, *your* page stays white, although all your own servers are healthy.

### Chains cost trips

Look at the chart once more, at the line with the list. The browser can ask for it only after the page has arrived, and after the program has arrived and run. Every link of such a chain costs one full trip. There are three remedies:

1. **Say it early.** With `<link rel="preload">`, the page names a file that will be needed later.
2. **Say it even earlier.** With the status 103, the server can send such names while it is still working on the page.
3. **Do not ask at all.** The server puts the data directly into the page (chapter 7.9).

### Squeeze what can be squeezed

In its first question, the browser has said `Accept-Encoding: gzip, deflate, br, zstd`. So the server may send its answer squeezed, and says it with `Content-Encoding`:

```text
                       as it is              gzip                      zstd
the page            3,518 bytes       722 bytes in    18 µs       721 bytes in    22 µs
500 rides, JSON    32,135 bytes     3,069 bytes in   276 µs     4,231 bytes in    65 µs
a picture, PNG      4,692 bytes     4,209 bytes in    95 µs     4,184 bytes in    37 µs
```

Text becomes five to ten times smaller. The 500 rides need two trips on a new connection. Squeezed, they fit easily into the first one. A picture hardly changes, because its format has squeezed it already. For files that never change, try `br` with its strongest setting: it works slowly, but you do it only once.

## [L3] In practice: the right answer

### Which status for which case?

| What has happened | Answer | Because |
| --- | --- | --- |
| A new ride has been ordered | 201, with `Location: /rides/812` | The visitor learns where to find it |
| You have accepted the work, but it takes a while | 202, with the address of a page that shows the progress | Nobody has to keep a connection open |
| Something was removed, and there is nothing to say | 204 | An empty page would replace the old one |
| A form in a browser was successful | 303, with the address of the next page | Loading the page again does not order again |
| The order cannot be read, or makes no sense | 400 or 422, with the reason in the body | The visitor can repair it |
| The visitor is not logged in | 401 | The browser can show the login |
| The ride belongs to somebody else | 403, or better 404 | 404 does not even tell a stranger that this ride exists |
| Somebody else was quicker, and the car is gone | 409 | Asking again without a change does not help |
| A hundred attempts in one minute | 429, with `Retry-After: 60` | Good programs wait for so long |
| You are repairing something | 503, with `Retry-After` | Search engines come back, and do not forget you |

The worst answer of all is 200 with the words “this has failed” in the body. People can read it, but no program does. Memories keep it, the watching programs see only green numbers, and the front end congratulates the visitor.

### When an address changes

A thing has moved, and the server says where. But what does the browser do with an order that goes to the old address? The program `moved.py` tries it with Chrome:

```text
status   a GET becomes          a POST with 9 bytes becomes
301      GET without a body     GET without a body
302      GET without a body     GET without a body
303      GET without a body     GET without a body
307      GET without a body     POST with 9 bytes
308      GET without a body     POST with 9 bytes
```

The two oldest statuses turn an order into a simple question, and the order gets lost. This began as a mistake of early browsers, and today it is a rule. So use 301 and 302 for pages only, and 307 and 308 for everything that receives orders. Be careful with the two that mean *for ever*, 301 and 308: browsers remember them for a long time. Try it with 302 or 307 first.

### When the server has news

In HTTP, only the browser may begin. But Maya wants to see on her map where Ben is now, and only the server knows it. There are three ways out:

- **Ask again and again**, for example every five seconds. This is simple, but most answers say that nothing has changed.
- **Never finish the answer.** The server sends its body in chunks, and it sends a new one whenever Ben has moved. This is the idea of *server-sent events*.
- **Change the language.** With the status 101, both sides leave HTTP on this connection and go on with *WebSocket*. From now on, both may speak at any time.

Chapter 6.13 builds all three.

### Four tools

- `curl --verbose` shows both letters, and `curl --head` only the headers of the answer.
- `curl --write-out '%{http_version} %{time_starttransfer} %{time_total}\n'` shows the version, and when the first and the last byte arrived.
- In the window *Network* of the browser, a right click on a line offers *Copy as cURL*. Then you can repeat exactly this question in the terminal, with all headers and tickets. (So never send such a command to somebody else.)
- The *Console* next to it says why the browser has refused something. The page itself never learns the reason.

### What you see, and what it may mean

| What you see | What it often means | What you do |
| --- | --- | --- |
| It works with `curl`, but not on the page | The browser has rules that `curl` does not know: foreign pages, tickets, its memory | Read the *Console*, and compare the headers |
| `Failed to fetch` | No answer, or an answer that the program must not read | Look into *Network*: is there a status? |
| Visitors see an old version | A file without a fingerprint may be kept too long | Repair the header, and give the file a new name |
| You are logged out at every click | The browser has refused the ticket, for example `Secure` without encryption | Look at the cookies in the tools of the browser |
| Only one person gets 400 or 431 | Too many or too large cookies | Delete them, then find out who has made them |
| 502 or 504 | The program behind the web server has crashed, or it is too slow | Read *its* log, and not that of the web server |
| The page stays white for seconds | A slow script or stylesheet in the head | `defer`, `async`, or remove it |
| Strange signs instead of ã or € | The server has not said `charset=utf-8` | Add it to `Content-Type` |

## [L3] In practice: whose page may do what?

Your browser holds tickets for many sites: your bank, your mail, Rides. At the same time, it runs programs from every page that you open. Why can the page of a museum not read your mail?

### The border

The beginning of an address, with scheme, name and port, is called the **origin**. `https://rides.example` and `https://rides.example:8443` are two different origins. For programs on a page, every browser follows the **same-origin policy**: a program may *send* questions almost everywhere, but it may *read* only the answers of its own origin.

Both halves of this rule are important. In `foreign.py`, a program on the page of `museum.test` asks the server of Rides:

```text
                              the server sees         the program gets
Rides says nothing
    GET                       GET 200                 TypeError: Failed to fetch
    POST with JSON            OPTIONS 204             TypeError: Failed to fetch
Rides allows it
    GET                       GET 200                 7.05
    POST with JSON            OPTIONS 204, POST 200   7.05
```

The first line surprises many people. The question has arrived, and the server has answered with 200. Only then does the browser step in, and it does not hand over the answer.

The second line is stricter. No ordinary form could send JSON, so the browser first asks with `OPTIONS`: would you accept such a thing from this page? This is called a **preflight**. The answer contains no permission, so the order never leaves.

The permission is a header, and the whole method is called **CORS**. With `Access-Control-Allow-Origin: https://museum.test`, Rides lets this one page read its answers. Three things are often misunderstood:

- The error appears in the browser, but it can only be repaired on the server.
- CORS does not protect the server, because `curl` does not care about it. It protects people, whose tickets lie in their browsers.
- Some servers simply repeat every origin that asks. This removes the border for the whole world.

### Which tickets travel along?

A foreign page can send you to Rides with a link, a form or a picture. Does your ticket travel with you? This depends on the word `SameSite` in the cookie. The program `travel.py` has tried all cases with Chrome:

```text
SameSite=                       Strict     Lax    None nothing
from a page of museum.test
  a link                             -     yes     yes     yes
  a form with GET                    -     yes     yes     yes
  a form with POST                   -       -     yes     yes
  a picture                          -       -     yes       -
  fetch                              -       -     yes       -
```

The third line decides about your money. If the ticket travels with a foreign `POST`, a page about museums can order a car in your name, and the server cannot see the difference. This is called **CSRF**, cross-site request forgery.

- With `Lax`, the ticket stays at home, except when you follow a link. This is the right choice for almost every login.
- With `Strict`, you even arrive as a stranger when you follow a link from a mail.
- With `None`, it always travels. Only services that live inside of other pages need this.
- If a cookie says nothing, Chrome treats it like `Lax`, but not during its first two minutes. So always say what you mean.

### A second lock

Every modern browser also says where a question begins, with `Sec-Fetch-Site`. No program on a page can change this header. Except on your own computer, it travels only over encrypted connections, which is one more reason for chapter [4.9](09-cryptography-and-https.md). A few lines in front of the server are enough to use it:

```python
def only_from_home(handler: Handler) -> Handler:
    """Refuses orders that a foreign page sends in the name of a visitor."""

    def answer(request: Request) -> Answer:
        safe = request.method in ("GET", "HEAD", "OPTIONS")
        # Programs such as curl do not send this header. They also have no foreign tickets.
        site = request.headers.get("sec-fetch-site", "none")
        if not safe and site not in ("same-origin", "none"):
            return Answer(403, b"This order comes from a foreign page")
        return handler(request)

    return answer
```

In `guard.py`, two pages send the same order to Rides, its own page and the page of the museum:

```text
a form on rides.example: Ben is on his way
a form on museum.test: This order comes from a foreign page
```

All of this helps only if a `GET` really changes nothing. So the promises of the methods are also a question of safety. Chapters 6.10 and 7.13 go on from here.

## [L3–L4] Rust: letters that cannot be wrong

The crate `letters` contains both letters of HTTP/1.1. In chapter [4.10](10-what-a-server-is.md), a complete server will grow around it. Here, we look at the question how much the compiler can know about a letter.

### Too late for a header

Web developers in every language know this error: *the headers have already been sent*. A program has begun with the body, and then it wants to add a header. In most languages, you find this out while the program is running. In Rust, it can be a mistake that does not compile.

The trick is to have two types for one answer. `Answer<W, Head>` is an answer whose headers are still open. `Answer<W, Body>` is one whose body has begun:

```rust
impl<W: Write> Answer<W, Head> {
    pub fn new(out: W, status: u16, reason: &'static str) -> Self {
        let head = format!("HTTP/1.1 {status} {reason}\r\n").into_bytes();
        Self { out, head, stage: PhantomData }
    }

    pub fn header(mut self, name: Name, value: &Value) -> Self {
        self.line(name.0, &value.0);
        self
    }
```

And this function leads from the first type to the second one:

```rust
    /// The body will come in pieces. From now on, headers are no longer possible.
    pub fn stream(mut self) -> io::Result<Answer<W, Body>> {
        self.line("Transfer-Encoding", "chunked");
        self.head.extend(b"\r\n");
        self.out.write_all(&self.head)?;
        Ok(Answer { out: self.out, head: Vec::new(), stage: PhantomData })
    }
```

The function `stream` takes the answer of the first type away, and gives back one of the second type. Only the first type has a function `header`. So this is what happens if you want one after the body has begun:

```text
error[E0599]: no method named `header` found for struct `Answer<Stdout, Body>` in the current scope
 --> too_late.rs:9:21
  |
9 |     answer = answer.header(CONTENT_TYPE, &kind);
  |                     ^^^^^^ method not found in `Answer<Stdout, Body>`
  |
  = note: the method was found for `Answer<W, letters::answer::Head>`
```

The function `end` takes the answer away as well, and gives nothing back. One more word after the end does not compile either:

```text
error[E0382]: borrow of moved value: `answer`
 --> after_the_end.rs:9:5
```

This pattern is called **typestate**: the state of a thing is a part of its type. While the program runs, it costs nothing. `Head` and `Body` are only names for the compiler, and a test makes sure that they need no memory.

There is one thing that the compiler cannot know: whether you have forgotten to call `end`. Then it can only warn you, because of the line `#[must_use]`.

### Text that is known to be clean

A visitor gives this name: `Ana`, then the end of a line, and then `Set-Cookie: admin=1`. If a server writes it into a header without looking, the visitor has added a header to our answer. So a text must be checked before it becomes a value:

```rust
impl Value {
    pub fn new(text: impl Into<String>) -> Option<Self> {
        let text = text.into();
        text.bytes().all(|byte| matches!(byte, b'\t' | b' '..=b'~')).then_some(Self(text))
    }
}
```

There is no other way to get a `Value`, and `header` accepts nothing else. So nobody can forget the check. The names of headers are even checked while the program is being compiled, because they stand in the code: `Name::new("Rides Points")` is an error of the compiler, *evaluation panicked*.

### [L4] No word for both

In front of most servers stands another one, which passes the questions on (chapter [4.10](10-what-a-server-is.md)). Imagine a question that says two things about its end: a length *and* chunks. If the first server believes the length and the second one believes the chunks, they do not agree where this question ends. Then a stranger can hide a second question inside of the first one, and the first server has never seen it. This is called **request smuggling**. It has hit many large sites, and [the standard](https://www.rfc-editor.org/rfc/rfc9112) has a section about it.

The remedy is to refuse every letter that can be read in two ways. In our crate, it cannot even be described:

```rust
/// How the body ends. There is no case for "both", so nobody can ever ask about it.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Ending {
    Length(usize),
    Chunks,
}
```

Whoever reads a question must decide for one of the two, or refuse. The tests contain a small collection of letters that sound almost right:

| What stands in the letter | What could go wrong |
| --- | --- |
| `Content-Length: 5` and `Transfer-Encoding: chunked` | Two ends |
| Two lines with `Content-Length` | One program takes the first, another one the last |
| `Content-Length: +5` | For some programs this is a number, for others it is not |
| `Name : Ana` | Does the space belong to the name? |
| A line that ends with `\n` alone | One line for one program, and two for another |

In 1980, a rule for the young internet said: be strict in what you send, and generous in what you accept. For letters from strangers, the second half has turned out to be dangerous.

### How quick is it?

|  | One question of Chrome, 634 bytes |
| --- | --- |
| Python, `http.client` | 30–44 µs |
| Python, `web.py` | 19–38 µs |
| Rust, read the question | 1.3–1.7 µs |
| Rust, write a short answer | 0.12–0.19 µs |

Is text too slow for a computer, then? No. Even the slowest reader in this table needs less than 0.05 ms, and a trip to Paris and back takes about a thousand times as long (chapter [4.6](06-networks.md)). HTTP/2 is not quicker because its frames are easier to read. It is quicker because it saves trips and bytes.

## [L4] Guarantees and limits

### What you can rely on

| Promised | Not promised |
| --- | --- |
| An answer belongs to exactly one question | That an answer comes at all |
| A `GET` asks for no change | That the server keeps this promise |
| A fresh copy was right when it left the server | That it is still right |
| 201 says that the server has accepted the order | That it has written it safely to its disk. This is up to you |
| A browser shows a ticket only to the site that has given it | That the person at the browser wanted this question |

### Asked once, arrived twice

A phone orders a ride. The server accepts the order, and then it hangs up without an answer, perhaps because it has crashed. What does the browser do? The program `twice.py` plays this scene with Chrome. The numbers in brackets are the connections on which the question arrived:

```text
GET: asked once, arrived 2 times, connections [1, 2]
    the program gets: TypeError: Failed to fetch
POST: asked once, arrived 2 times, connections [4, 6]
    the program gets: TypeError: Failed to fetch
```

The program on the page has asked once. The person has tapped once. And still, the order has arrived twice, even with `POST`. How is this possible?

The connection had already carried another answer. Servers close such lines whenever they like, and it can always happen that a question is on its way at this very moment. So Chrome believes that its question came too late, opens a new line, and sends it again. Usually, this is right and helpful. Here, it orders a second car.

You have met this problem before. Nobody can know whether the last message has arrived (chapter [4.6](06-networks.md)). HTTP cannot solve it, but your application can. Every order gets a key of its own, and the server remembers which keys it has already seen. Exercise 12 does it in a few lines, and chapter [5.10](../part-05-software-design-and-construction/10-api-design.md) makes it a part of the design.

### A visitor who never finishes

What if somebody sends one letter of the question every half second? Compare two servers. Both of them wait for two seconds:

```text
http.server, 2 s for every read:      still listens after 10 s
web.py, 2 s for the whole question:   hangs up after 2 s
```

The first one begins to count anew after every letter. A hundred such visitors occupy a hundred threads for hours, and they need almost no line for it. Some do this because their train is in a tunnel, and others do it on purpose (this attack is called *Slowloris*). So a server needs a limit for the *whole* question. A limit for the silence is not enough.

### How large may a letter be?

The standard sets no limit, but every server has one. With its usual settings, nginx refuses a header line of 9,000 bytes with 400, *Request Header Or Cookie Too Large*. This explains a strange kind of call to the support: a single customer cannot open any page, and everybody else can. Some program has collected cookie after cookie in this one browser, until its questions became too long.

### Others stand in between

Between the browser and your program, there are often a CDN, a load balancer and a web server. Each of them may answer instead of you, keep a copy, write the address into a log, or repeat a question. So write your headers for all of them, and not only for the browser. And remember that everything in this chapter travels as open text, as long as nobody encrypts it. This is the topic of chapter [4.9](09-cryptography-and-https.md).

## [L4] At scale and in production

### The last percent is the best one

A CDN answers 95 of 100 questions, and somebody works for a week until it answers 99. This sounds like a small success. But your own servers see only the rest, and the rest falls from five questions to one. Their work falls to a fifth. So always look at the questions that get through, and not at the ones that are saved.

### The minute of an update

While you bring a new version to your servers, two versions live at the same time. Somebody has loaded the page a minute ago, and only now the browser asks for a file with an *old* fingerprint. If this file is gone, the answer is 404, and the page breaks in the middle of an order. Three rules prevent this:

1. First bring the new files to all servers, and only then the new page that mentions them.
2. Keep the old files for some weeks. They cost almost nothing.
3. The new program must still understand the letters of the old page for a while (chapter [5.10](../part-05-software-design-and-construction/10-api-design.md)).

### Which version should you offer?

All three. The browser takes the newest one that works. In July 2026, [40 percent of all websites](https://w3techs.com/technologies/details/ce-http3) offered HTTP/3. But do not expect a miracle from it:

- It needs more work from the computers, because every packet passes through the program instead of the kernel. A study from 2024 found [up to 45 percent less speed](https://arxiv.org/abs/2310.09423) than with HTTP/2 on very fast lines.
- Some companies let no UDP through their firewall. The browser notices it, and goes back to HTTP/2.
- As our measurement has shown, the program that speaks the language can be more important than the language.

### When a useful feature becomes a weapon

In HTTP/2, a browser may cancel a question, for example because you have already left the page. In 2023, attackers sent questions and cancelled each of them at once, again and again. The server had always begun to work, but the limit for open questions was never reached. Google counted [398 million questions per second](https://cloud.google.com/blog/products/identity-security/how-it-works-the-novel-http2-rapid-reset-ddos-attack/), more than ever before. The attack was called *Rapid Reset*.

The remedy is simple as soon as you know it. Count the cancellations as well, and close the whole connection of somebody who cancels too often. Our `two.py` does it after 200 of them:

```python
            case Kind.RST_STREAM:  # the visitor does not want this answer any more
                self.letters.pop(frame.stream, None)
                self.unfinished.pop(frame.stream, None)
                self.cancelled += 1
                if self.cancelled > MOST_CANCELLED:
                    raise Broken("nobody needs to cancel so often")
```

The general lesson is older than the web. Limit the work that a stranger can cause, and not only the number of things that are open at the same time.

### What to watch

- **The families of statuses.** A rise of 5xx is your mistake. A sudden rise of 404 after an update means that somebody has deleted old files too early. Many 429 can be an attack, or a customer with a broken program.
- **The time until the first byte**, and not its average, but the slowest five of a hundred. Then the time until the first picture, measured in the browsers of real visitors (chapter 7.11).
- **The share of the memory.** If it falls, a header has changed, or something in the address is different for every visitor.
- **The share of the versions.** If HTTP/3 suddenly disappears, somebody has closed the door for UDP.
- **The size of the questions.** Cookies grow slowly and silently, and they travel with every single picture.

## Summary

- HTTP is a conversation in letters with a fixed form. The browser asks, the server answers, and then the server forgets.
- The first digit of the status says who is responsible: 4 means you, 5 means me.
- Methods are promises. A `GET` changes nothing, and a `POST` must not simply be repeated.
- Every letter says itself where it ends. Whoever says it in two ways is refused.
- A cookie is a ticket. The coat stays with the server, and the ticket needs the same care as a password.
- The quickest question is the one that nobody asks. Files with a fingerprint may be kept for a year, and the page itself asks first.
- A shared memory must never keep a page with your name on it. One missing word is enough for a disaster.
- HTTP/2 asks for everything at once, and HTTP/3 does not let one lost packet stop all the others. How much this brings, only a measurement can tell.
- A foreign page can send questions, but it cannot read the answers. Which tickets travel along, `SameSite` decides.
- An order can arrive twice, although somebody has tapped only once. So every order needs a key.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| HTTP, web, internet | The language of requests and responses; all that is reached with it; the network below |
| URL, origin | A complete address; its beginning, with scheme, name and port |
| Header, body | The lines that describe a letter; its content |
| Method, status | What the browser wants; a number that says how it went |
| Safe, idempotent | Changes nothing; twice has the same effect as once |
| Chunk | A piece of a body with its own length in front |
| Keep-alive | One connection carries many questions |
| Cookie, session | A ticket that the browser shows again; the visit that belongs to it |
| Cache, `ETag`, fingerprint | A memory for answers; the mark of a version; a name that is calculated from the content |
| CDN | A company with caches near every reader |
| Stream, frame | One question and its answer in HTTP/2; a labelled piece of it |
| HPACK | Headers that are not said twice |
| QUIC | The transport of HTTP/3, built on UDP, which knows the streams |
| Head-of-line blocking | One late thing stops everything behind it |
| Server-sent events, WebSocket | An answer that never ends; a language in which both may speak at any time |
| Same-origin policy, CORS, preflight | A page reads only answers of its own origin; the permission for others; the question before the question |
| CSRF | A foreign page sends an order in your name |
| Request smuggling | A question hidden in another one, because two servers read it differently |
| Typestate | The state of a thing is a part of its type |

## Exercises

1. **L1.** Look at `https://shop.rides.example:8443/search?city=Porto&max=20#map`. Which part is for the name servers, which parts does the server read, and which part never leaves the browser?
2. **L1.** Who is responsible, you or they: 404, 429, 500, 503? In which of these cases does it help to load the page again at once?
3. **L1.** You see the new page of a shop, and your colleague still sees the old one. Name two different memories that can be the reason (chapter [4.7](07-dns-domains-and-hosting.md) helps).
4. **L2.** Write down a complete answer with the body `Olá` and the right length.
5. **L2.** What does the body `6\r\nRides \r\n5\r\nworks\r\n0\r\n\r\n` say? And what should a server do if the 6 were a 5?
6. **L2.** Choose a method and a status for each case: (a) somebody looks at the last rides, (b) a ride is ordered, (c) a ride is cancelled, (d) the same ride is cancelled once more, (e) the city does not exist, (f) somebody orders without being logged in.
7. **L2.** A film stops in the middle, and the browser wants only the rest. It asks with `Range: bytes=2000-3999`. Teach our server to answer with 206 and `Content-Range: bytes 2000-3999/5507`.
8. **L3.** A page comes with `Cache-Control: max-age=60` and an `ETag`, and it never changes. The same browser needs it at the seconds 0, 30, 70, 100 and 140. What travels each time?
9. **L3.** A page mentions 31 small files. All connections are already open. How many trips does everything take with six connections of HTTP/1.1, and how many with HTTP/2?
10. **L3.** The headers of a question in HTTP/2 begin with the bytes `82 86 84`. If the first bit of a byte is 1, the rest is a number in the table. What do the three bytes say? Look into the list `KNOWN` in `hpack.py`.
11. **L3.** The page of a museum contains `<img src="https://rides.example/cancel?ride=812">`. What happens if your ticket says `SameSite=None`, and what if it says `Lax`? And which mistake has Rides made in any case?
12. **L4.** An order can arrive twice, as in `twice.py`. Write a server that sends only one car. The phone invents a key for every order, and sends it in the header `Idempotency-Key`.
13. **L4.** 2,000 questions arrive every second, and a shared memory answers 95 of 100. How many reach your server? How many, if it answers 99? And what happens in the first moment after an update that gives new names to all files?

### Answer sketches

1. `shop.rides.example` is for the name servers. The server reads the path and the details, `/search?city=Porto&max=20`, and once more the name, in the line `Host`. The part `#map` never leaves the browser.
2. 404 and 429 are for you, 500 and 503 are for them. Loading at once seldom helps. After 429, it makes things worse, and after 503, you meet a server that is already too busy.
3. The browser of your colleague, or a shared memory on the way, still keeps the old file. Or a resolver still remembers the old address, and leads your colleague to the old server.
4. The letter `á` needs two bytes, so the length is 4: `HTTP/1.1 200 OK`, `Content-Type: text/plain; charset=utf-8`, `Content-Length: 4`, an empty line, and `Olá`.
5. It says `Rides works`. With a 5, the line should end after `Rides`, but a space follows. The server refuses with 400 and hangs up, because it does not know any more where the next letter begins.
6. (a) `GET`, 200. (b) `POST`, 201. (c) `DELETE`, 204. (d) `DELETE`, 204 or 404. The effect is the same, and this is what idempotent means. (e) 422, or 400. (f) 401.
7. `ranges.py` contains a solution. It puts itself around any handler, and the parts together are the whole picture:

```text
bytes=0-1999    206  bytes 0-1999/5507
bytes=2000-3999 206  bytes 2000-3999/5507
bytes=4000-     206  bytes 4000-5506/5507
bytes=9999-     416  bytes */5507
The parts together are the whole picture: True
```

8. The page, nothing, 304, nothing, 304. Every 304 starts the clock again.
9. Seven and two. In both cases, one trip brings the page. Then six connections need six rounds for 31 files, and HTTP/2 needs one.
10. `:method: GET`, `:scheme: http` and `:path: /`, the numbers 2, 6 and 4.
11. With `None`, the ticket travels, and your ride is cancelled as soon as you open the page of the museum. With `Lax`, it does not travel with a picture. But the real mistake is that a `GET` changes something. A link in a mail would do the same, even with `Lax`.
12. `once.py` remembers its answer to every key:

```text
order a1: 201 ride 1 to Airport
order a1: 201 ride 1 to Airport
order b7: 201 ride 2 to Airport
cars that come: 2
```

13. 100, and with 99 only 20, a fifth. After the update, the memory knows none of the new names, so all 2,000 questions reach your server until it has learned them. Bring the new version to your visitors step by step, and let the shared memory ask only once for each new file.

## Interview questions

**L1. What happens when you open a link?** The browser finds the address of the name, opens a connection, and asks for the page. The page mentions more files, and the browser asks for them, too. Then it draws. What it has seen before, it takes from its memory.

**L1. What is a cookie?** A short text that a server gives to a browser, and that the browser shows again with every question to the same site. Because HTTP forgets everything, a login would not be possible without it.

**L2. What is the difference between GET and POST?** `GET` asks for something and promises to change nothing, so browsers, caches and search engines may use and repeat it freely. `POST` gives something to the server, and must not be repeated without care.

**L2. 401 or 403?** 401 means that I do not know who you are, and a login may help. 403 means that I know you, but you may not do this.

**L2. What do 502, 503 and 504 tell you?** The server in front is alive, but something behind it is not. With 502, it has received nonsense or nothing. With 503, it is too busy or under repair. With 504, it has waited too long.

**L3. How do you make a web application quick, although you release a new version every day?** All files get names with a fingerprint and may be kept for a year. The page itself always asks first and usually gets a 304. After an update, the browser loads only what has really changed.

**L3. What is the difference between no-cache and no-store?** With `no-cache`, a copy may be kept, but the browser must ask before it uses it. With `no-store`, nothing may be kept at all.

**L3. What does HTTP/2 improve, and what does it not solve?** Many questions share one connection, so nobody waits for a free line, and repeated headers cost almost nothing. But below it, there is still TCP, and one lost packet stops all streams. This is what HTTP/3 changes.

**L3. A colleague says that CORS blocks our API. What do you explain?** The browser blocks, and not our server. The answer lacks the permission for the origin of the page. We add this one origin on the server, and not every origin that asks. And it is no protection for the API, because other programs do not care about it.

**L3. How do you protect a form against orders from foreign pages?** Tickets with `SameSite=Lax`, no changes with `GET`, and a check of `Sec-Fetch-Site` or `Origin` on the server. Older applications also use a secret number in every form.

**L4. A customer has tapped once and was charged twice. How is this possible?** The answer got lost, and somebody has sent the order again: the browser, a proxy or our own program. HTTP cannot prevent this. Every order needs a key, and the server must remember which keys it has already seen.

**L4. What is request smuggling?** Two servers in a row disagree about where a question ends, so a second question can be hidden in the first one. I would refuse everything that is unclear, use the same strict reader everywhere, and prefer HTTP/2 up to the last server, because there every frame says its length only once.

**L4. The first byte arrives quickly, but the page is slow. Where do you look?** At the waterfall. I look for scripts and stylesheets that stop the first picture, for chains in which one file only leads to the next, and for files that come from other companies. Then I look at sizes, and at what a second visit still asks for.

**L4. Should we switch to HTTP/3?** Offer it next to the others, and measure with real visitors. It helps most on long ways and bad lines, if the server speaks it well. On quick lines, it can need more work from the computer, and some networks do not let it through at all.

## Further reading

- MDN Web Docs, [HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP): the best place to look up a header or a status, with examples. **L1–L3**
- Ilya Grigorik, [*High Performance Browser Networking*](https://hpbn.co/) (O’Reilly, 2013), free on the web: the chapters about HTTP explain why trips are more expensive than bytes. **L3**
- Robin Marx, [HTTP/3 From A To Z](https://www.smashingmagazine.com/2021/08/http3-core-concepts-part1/) (Smashing Magazine, 2021): three articles that also say where the new version does not help. **L3**
- Filippo Valsorda, [Cross-Site Request Forgery](https://words.filippo.io/csrf/) (2025): why one header of the browser can replace the secret numbers in every form. **L3**
- Roy Fielding, Mark Nottingham and Julian Reschke, [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110) (2022): the meaning of all methods, statuses and headers. Surprisingly easy to read. **L3**
- The same authors, [RFC 9111](https://www.rfc-editor.org/rfc/rfc9111) (2022): what a memory may keep, and for how long. **L3**
- Martin Thomson and Cory Benfield, [RFC 9113](https://www.rfc-editor.org/rfc/rfc9113) (2022): HTTP/2, frame by frame. **L4**
- Xumiao Zhang and others, [QUIC is not Quick Enough over Fast Internet](https://arxiv.org/abs/2310.09423) (2024): a careful measurement against the common opinion. **L4**
- Juho Snellman and Daniele Iamartino, [How it works: The novel HTTP/2 Rapid Reset DDoS attack](https://cloud.google.com/blog/products/identity-security/how-it-works-the-novel-http2-rapid-reset-ddos-attack/) (Google, 2023): how a useful feature became a weapon, and what helps. **L4**

Maya sees the page now. But everything in this chapter travels as open text, and whoever stands on the way can read it, and even change it. The next chapter closes the letters: cryptography and HTTPS (4.9).

---

[Contents](../README.md) · [Part IV](README.md) · [← 4.7 DNS, domains and hosting](07-dns-domains-and-hosting.md) · [4.9 Cryptography and HTTPS →](09-cryptography-and-https.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
