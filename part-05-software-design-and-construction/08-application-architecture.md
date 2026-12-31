# 5.8 Application architecture

[Contents](../README.md) · [Part V](README.md) · [← 5.7 Domain-driven design](07-domain-driven-design.md) · [5.9 Architectural styles →](09-architectural-styles.md) · [Code](code/)

In 1977, a museum opened in the middle of Paris, and many people thought that it was not ready yet. The pipes were on the outside. So were the cables, the lifts and the stairs. Some called it *the refinery*, and others [*Notre-Dame of the Pipes*](https://www.centrepompidou.fr/en/pompidou-plus/magazine/article/architectural-secrets-the-pipes-of-the-centre-pompidou). And every pipe [has a colour](https://www.centrepompidou.fr/en/collection/our-building): blue for air, green for water, yellow for electricity, and red where people go up.

This was not a joke. A museum has to change all the time. Today, it needs one large hall, and in three months, it needs twenty small rooms. If there are pipes in the walls, every change meets one of them. In this house, everything technical [stands outside](https://www.centrepompidou.fr/en/centre-pompidou-is-transforming-itself/an-iconic-architecture), and the floors inside are free:

![The same house twice. Where do the pipes go? Two drawings of a house with four floors. On the left, coloured pipes run through all the rooms. On the right, the same pipes stand outside at the wall, and every floor is empty](images/08-1-the-same-house-twice-where-do.png)

*Two drawings of a house with four floors. On the left, coloured pipes run through all the rooms. On the right, the same pipes stand outside at the wall, and every floor is empty*

Since September 2025, the Centre Pompidou has been closed. Until 2030, [the glass, the heating and the cooling](https://www.architecturalrecord.com/articles/16980-pariss-centre-pompidou-to-close-in-september-2025-for-a-major-revamp) are being replaced. After almost fifty years, the technology has become old. This is quite normal. Stewart Brand has looked at many houses, and [their parts grow old at different speeds](https://en.wikipedia.org/wiki/Shearing_layers). The walls that carry everything last for 30 to 300 years. Pipes, cables and lifts last for 7 to 15. And many houses are pulled down far too early, because their old pipes are stuck too deep in the walls.

It is the same with programs. At the end of the last chapter, the model of Rides was clean, and nobody could use it. It needs a web page, a database and a bank. These are the pipes. They grow old faster than everything else, and they love to run straight through the middle.

Where you put them is called the **application architecture**. One question will come back in every section: ***would this rule still be there without a computer?*** If the answer is yes, it belongs inside. If it is no, you are looking at a pipe.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L3 | The big idea, see for yourself, formal setup, by hand, code | Say for every line whether it belongs inside or outside, and build a small application in which the web page, the database and the bank only touch the edge |
| L4 | + How it works inside, in practice, Rust, guarantees and limits | Keep the data right when the power fails in the middle, plug everything together with and without a container, let a program guard the borders, and separate asking from changing |
| L5 | + Which house for which company? | Choose an architecture that fits the task, name its price, and lead an old program there in small steps |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [5.1 Programming paradigms](01-programming-paradigms.md) | The core and the shell | L3 |
| [5.3 Design principles](03-design-principles.md) | A socket in the wall, and an arrow that turns round | L3 |
| [5.5 Testing software](05-testing-software.md) | Stand-ins for a bank and a database | L3 |
| [5.7 Domain-driven design](07-domain-driven-design.md) | The model of Rides, boxes and shelves | L3 |
| [4.8 HTTP and the web](../part-04-how-software-works/08-http-and-the-web.md) | Methods, paths, and numbers such as 404 | L3 |
| [3.2 Getting and storing data](../part-03-data/02-getting-and-storing-data.md) | SQL with a `JOIN` | L4 |
| [4.5 Concurrency](../part-04-how-software-works/05-concurrency.md) | Two people at the same moment | L4 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Traits, closures and `Result` | L4 |

This chapter begins with L3. If you do not know the model of Rides yet, read chapter [5.7](07-domain-driven-design.md) up to L3 first.

The programs were run with Python 3.15.2, pytest 9.2.0 and Rust 1.100.1 on Linux, on a virtual machine with two cores. Only one picture in this chapter shows times, and for this picture, every program was run four times. Nothing else depends on the clock.

## [L3] The big idea

### The play does not know the theatre

Do you remember Lena’s theatre group from chapter [5.5](05-testing-software.md)? After *Hamlet*, they now want to play *Macbeth*. This play begins with a line that nobody speaks. It is a wish to the stage: *Thunder and lightning*.

How do you make thunder? Shakespeare does not say it. In a large theatre, somebody shakes a sheet of metal. In a small one, somebody presses a key on a laptop. And at the rehearsal in the kitchen, the baker simply says *boom*, and the witches go on. For the play, all three are the same.

So the play does not know the theatre. But the theatre knows the play. It has read the book, and it builds what is written there. The knowledge goes in one direction only.

How useful this is, one man had to learn in London in 1709. John Dennis had written a play, and for this play, he had invented a new way to make thunder. The play failed, and after a few nights, it was gone. Soon after this, he was sitting in the same theatre, in *Macbeth*, and what he heard was his own thunder. [The story goes](https://quoteinvestigator.com/2015/12/23/thunder/) that he jumped up and cried: *They will not let my play run, but they steal my thunder!* People still say this today.

We can understand his anger. But look at it with the eyes of an engineer. A machine that was built for one play fitted into another one at once, because a play only asks for *thunder*.

### Inside, around it, and outside

An application is built in the same way. It has three rings:

1. **The model** is the play. Here live the rules of Rides. They would be the same with a telephone and a sheet of paper.
2. **The office** around it is the plan of the evening. Who does what, and in which order? *Take the request from the shelf, ask it, write the bill, call the bank.*
3. **Outside** is the theatre: the web page, the database, the bank, the clock.

| In the theatre | In a program |
| --- | --- |
| The play | The model, with all the rules |
| The plan of the evening | The office: what somebody can ask for, step by step |
| *Thunder and lightning* | A **port**. It says what we need, and not how |
| A sheet of metal, a laptop, the baker who says *boom* | An **adapter**. This is one way to do it |
| The entrance for the audience, and the one for the actors | Doors: a page for people, JSON for other programs |
| The technician who plugs everything in before the evening | `main.py` |

### One rule

All of this only works if everybody keeps to one rule. **Whoever stands outside may know what is inside. Whoever stands inside does not know what is outside.** Robert Martin calls it [the dependency rule](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html).

He also has a simple test for the innermost ring. A real rule of a company would earn or save money [even if people carried it out by hand](https://www.oreilly.com/library/view/clean-architecture-a/9780134494272/ch20.xhtml). *Whoever cancels late pays four euros* is such a rule. Fifty years ago, somebody would have written it on a card next to the telephone. *The answer to an unknown request is 404* is not a rule of Rides. It is a pipe.

## [L3] See for yourself

### The first weekend

Imagine that Lena has no model, no office and no chapter [5.7](07-domain-driven-design.md). She has one weekend. This is what happens when a guest changes her mind (`page/page.py`):

```python
def cancel(body: str) -> str:
    number = dict(parse_qsl(body))["number"]
    db = sqlite3.connect("rides.db")
    question = "SELECT guest, asked, promised FROM requests WHERE number = ?"
    guest, asked, promised = db.execute(question, (number,)).fetchone()
    now, cents = datetime.now(), 0
    free = datetime.fromisoformat(asked) + timedelta(minutes=5)
    too_late = datetime.fromisoformat(promised or asked) + timedelta(minutes=10)
    if promised and free < now <= too_late:
        cents = 400
        urlopen("http://bank.example/pay", f"{guest}: 4.00 EUR".encode())
    db.execute("UPDATE requests SET cancelled = 1 WHERE number = ?", (number,))
    db.commit()
    db.close()
    return f"<h1>Next time, perhaps</h1><p>It costs {cents / 100:.2f} €.</p>"
```

This is short, it works, and it was ready on Sunday evening. For a first weekend, there is nothing wrong with it. But count how many different things this one function knows:

| What it knows | Where you see it |
| --- | --- |
| The rules of Rides | 5 minutes, 10 minutes, 400 cents |
| The web page | `parse_qsl`, `<h1>`, the sign € |
| The database | `SELECT`, `UPDATE`, the name `rides.db`, and the names of the columns |
| The clock | `datetime.now()` |
| The bank | Its address, and how it wants to hear an amount |

If one of the five changes, somebody has to open this function, and find the way between the other four. ***Would this rule still be there without a computer?*** Only the first row says yes. The other four are pipes.

### A second door

Nuno stands at the night desk of a hotel. He orders cars for his guests with a program of his own, and a program does not want a web page. It wants JSON. So Oscar copies the function into `page/hotel.py`, and writes `json.dumps` where the `<h1>` was. After half an hour, it works.

A week later, Maya decides something new. If the driver is more than ten minutes late, nobody has to pay for a cancelled car. Lena writes this into the page. Nobody thinks of the copy.

The program `two_doors.py` cancels the same car at the same moment, at both doors. Look at the left half of its table first:

```text
                                  one page, one copy   two doors, one office
she changes her mind                 page    hotel       guests   hotels
after 3 minutes                      0.00     0.00         0.00     0.00
after 8 minutes                      4.00     4.00         4.00     4.00
the driver is 11 minutes late        0.00     4.00         0.00     0.00
```

In the last row, two guests do exactly the same. One of them pays nothing, and the other one pays four euros. There is no error, and no warning. One day, two guests will sit in the same bar and compare their bills.

The right half is the program that we build in this chapter. It has two doors as well. But there is only one office behind them, and only one place that knows the rule.

### How do you test five minutes?

Look at what `two_doors.py` had to do for the left half. To test one single rule, it needs a folder, a database with a row in it, a false clock and a false network:

```python
        with (
            patch(f"{module}.datetime", wraps=datetime) as clock,
            patch(f"{module}.urlopen"),
        ):
            clock.now.return_value = now
            answer = cancel(body)
```

For the right half, four lines are enough. The clock is an argument, and the shelf and the bank are made of paper:

```python
    times = iter([TAP, TAP, now])
    office = Office(MemoryShelf(), PaperBank(), lambda: next(times))
    office.ask("ana", 4.2)
    office.accept(1, driver=8, minutes=9)
```

If it is hard to test a rule, the program wants to tell you something. Usually it is this: there is a pipe in the living room.

## [L3] Formal setup

### The words

| Word | Meaning | At Rides |
| --- | --- | --- |
| **Model**, or domain | The rules | `model/` |
| **Office**, or application | The steps. For everything that somebody can wish for, there is one method | `office.py` |
| **Use case** | One such wish, from the beginning to the end | *A guest cancels*: `office.cancel(7)` |
| **Port** | An agreement. It belongs to the inside, and speaks its language | `needs.py` |
| **Adapter** | It translates between the inside and one piece of technology | Every file in `doors/` and in `tools/` |
| **Door** | An adapter through which somebody comes to us. In books, it is called *driving* or *primary* | `guests.py`, `machines.py` |
| **Tool** | An adapter with which we go to somebody. In books, it is called *driven* or *secondary* | `sqlite_shelf.py`, `card_bank.py` |
| **Composition root** | The only place where everything is plugged together | `main.py` |

(So the *driver* in such a book is not Ben. It is whoever starts something.)

### The rings

![Rides once more: technology outside, rules inside. In the middle stands the office, and in it the model and the file needs.py. On the left are three doors, on the right three tools, and all their arrows point to the middle. Below lies main.py, which knows everybody](images/08-2-rides-once-more-technology-outside-rules.png)

*In the middle stands the office, and in it the model and the file needs.py. On the left are three doors, on the right three tools, and all their arrows point to the middle. Below lies main.py, which knows everybody*

Every file stands in a ring, and every ring has a number: 0 for the model, 1 for the needs, 2 for the office, 3 for doors and tools, and 4 for `main.py`. As in chapter [5.3](03-design-principles.md), an arrow goes from the one who knows to the one who is known. In Python, it is an `import`. If r is the number of the ring, the whole rule fits into one line:

```math
a \rightarrow b \quad\text{only if}\quad r(b) \le r(a)
```

Files in the same ring may know each other. There is one exception that this formula does not show. Doors and tools stand in the same ring, but they should not know each other, either. A page that calls the database directly has found a way around the office, and around all the rules.

### The call and the knowledge

This is the point at which many people get stuck. The office has to save something, so it calls the database. Does the office know the database now?

![The call goes out. The knowledge points in. Five columns: guests.py, office.py, the model, sqlite_shelf.py and card_bank.py. Blue calls go from the office to the shelf and to the bank, so to the right. The black arrows below point from the shelf and from the bank to the office, so to the left](images/08-3-the-call-goes-out-the-knowledge.png)

*Five columns: guests.py, office.py, the model, sqlite\_shelf.py and card\_bank.py. Blue calls go from the office to the shelf and to the bank, so to the right. The black arrows below point from the shelf and from the bank to the office, so to the left*

No. Look at the blue arrow to `sqlite_shelf.py`, and then at the black one below. They point in opposite directions. The office calls *a shelf*. This word stands in `needs.py`, and `needs.py` belongs to the inside. That there is SQLite behind it, only `main.py` knows.

This is the socket in the wall from chapter [5.3](03-design-principles.md). Wherever a call has to go out, you put a socket there, and the arrow of knowledge turns round. **Calls may go in both directions. Knowledge only goes inwards.**

### Layers and rings

Many programs are built in **layers**, one above the other. At the top stands the page, below it the rules, and at the bottom the database. Everybody only knows the one below. This is already much better than `page.py`. Compare the two pictures:

```text
layers:   page  →  rules  →  database
rings:    page  →  rules  ←  database
```

Only one arrow is different, but it is the one that counts. In layers, the most important part of the program stands on the part that grows old. In rings, nothing stands under the rules.

Several people have drawn this picture, and each of them gave it a name. In 2005, Alistair Cockburn called it [**hexagonal architecture**](https://alistair.cockburn.us/hexagonal-architecture/), or *ports and adapters*. (The number six means nothing. He only needed enough sides for all the plugs.) In 2008, Jeffrey Palermo called it [**onion architecture**](<https://en.wikipedia.org/wiki/Hexagonal_architecture_(software)>). In 2012, Robert Martin compared several such drawings, and called what they have in common [**clean architecture**](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html). They have different numbers of rings, and different words for them. The rule is the same.

## [L3] Worked example by hand

### Nine sentences and four drawers

Lena has written nine sentences on slips of paper. Take a pencil, and put each of them into one of four drawers: *model*, *office*, *door* or *tool*. The question of this chapter will help you. Would this still be there without a computer?

1. Whoever cancels late pays four euros.
2. A price looks like this: *5.07 €*.
3. First we write the bill, and only then, we ask the bank.
4. The bank wants to hear the amount as a text, with a point and two digits after it.
5. There are never more guests in the car than seats.
6. If nobody knows a request, the answer is 404.
7. Every night, we collect the money for all bills that are still open.
8. A driver has only one trip at a time.
9. While one program is writing, the others have to wait.

| Sentences | Drawer | Why |
| --- | --- | --- |
| 1 and 5 | Model | On a card next to the telephone, they would say the same |
| 3 and 7 | Office | They say in which order things happen. The rules themselves do not care |
| 2 and 6 | Door | Another door says the same in another way |
| 4 and 9 | Tool | Another bank or another database wants something else |
| 8 | Two drawers | See below |

Number 8 is a real rule of Rides, so it belongs inside. But you know from chapter [5.7](07-domain-driven-design.md) that a single trip cannot guard it. So the office looks for the open trip of a driver before it begins a new one. And if two offices are running at the same moment, the database is the second guard, with a `UNIQUE INDEX`. This is all right. The inside knows the rule, and the outside only helps.

### Four euros on their way

Now follow one single amount through the program. Ana has cancelled too late, and has to pay four euros. What does this amount look like in which file?

| File | What it says there |
| --- | --- |
| `model/billing.py` | `Money(400)` |
| `doors/guests.py` | `4.00 €` |
| `doors/machines.py` | `{"cents": 400}` |
| `doors/console.py` | `4.00 EUR` |
| `tools/packing.py` | `"cents": 400`, somewhere in a long text for the database |
| `tools/card_bank.py` | `"amount": "4.00", "currency": "EUR"` |

Outside, everybody speaks as people do in his country. Inside, there is only `Money(400)`. If the bank wants a comma tomorrow, one line changes in one file, and Ana’s page does not notice it. This is all that an adapter is for: **it keeps a foreign way of speaking in one single place.**

## [L3] Code: an office in the middle

### The floor plan

```text
rides/
  model/      money.py  booking.py  driving.py  billing.py
  needs.py    a shelf, a bank, a clock
  office.py   ask, accept, get_in, get_out, cancel
  doors/      web.py  guests.py  machines.py  console.py
  tools/      sqlite_shelf.py  packing.py  memory_shelf.py  card_bank.py  paper_bank.py
  main.py     plugs everything together
```

The four files of the model come from chapter [5.7](07-domain-driven-design.md). Nobody has changed a single letter in them, and a test makes sure of it. The play is the same. Only now, it gets a theatre.

### What do we need?

We begin with the wishes to the stage (`needs.py`):

```python
class Bank(Protocol):
    def charge(self, bill: int, guest: str, amount: Money) -> None:
        """The bank knows the card of the guest. It takes the money for a bill only once."""
```

It says *bill*, *guest* and *amount*. It does not say *POST*, *JSON* or *key*. This is how you recognise a good port: Marta could read it.

The shelf has four drawers, for requests, guests, trips and bills. And each of them only has to do what a dictionary can do:

```python
class Drawer[Box](Protocol):
    """A dictionary would do. So would a table in a database."""

    def __len__(self) -> int: ...
    def __contains__(self, number: object, /) -> bool: ...
    def __getitem__(self, number: int, /) -> Box: ...
    def __setitem__(self, number: int, box: Box, /) -> None: ...
```

The clock is the shortest port of all. It is a function that gives you the time, and in a test, it says what you want.

### One method for every wish

Ben takes a request, and promises to be there in nine minutes. This is the whole use case (`office.py`):

```python
    def accept(self, number: int, driver: int, minutes: int) -> None:
        """A driver takes a request, and says when he will be there."""
        promised = self.now() + timedelta(minutes=minutes)
        with self.shelf as boxes:
            self.tell(self.request(number, boxes).accept(driver, promised), boxes)
```

Fetch, ask, tell. Nearly every method of the office looks like this. It takes the request out of its drawer. It asks the model with `accept`. And it carries the news to the trip with `tell`, which you know from the last chapter. It does not decide anything.

Where does it put the request back? The word `with` does this. When the block ends, everything that somebody has taken out goes back to the shelf. If something goes wrong inside of the block, nothing goes back. (You will see in L4 how this works.)

### Four lines have disappeared

In the last chapter, one thing was unpleasant. A driver had accepted a request, and then the car said no, because a guest did not want to share it. So the office had to open the request again:

```python
                try:
                    self.trip_of(driver, shared=shared).take(request, shared=shared)
                except driving.NotPossible:
                    self.requests[request].reopen()
                    raise
```

In the new office, nobody has to repair anything. The car says no inside of the `with`, and so nothing goes back to the shelf. There, the request has never been accepted.

### A whole evening

The file `evening.txt` is a script. In every line, there is a time and a wish. The door `console.py` reads the wishes, and here is what it answers:

```text
22:04 ask ana 4.2 shared       request 1 costs 5.07 EUR
22:05 ask carl 7.0 shared      request 2 costs 6.93 EUR
22:06 accept 1 8 9             driver 8 is on his way
22:06 accept 2 8 9             driver 8 is on his way
22:07 ask dana 3.0             request 3 costs 6.10 EUR
22:08 accept 3 8 6             no: somebody does not want to share the car
22:09 accept 3 17 5            driver 17 is on his way
22:13 get_in 1                 the guest sits in the car
22:14 get_in 3                 the guest sits in the car
22:16 cancel 2                 this costs 4.00 EUR
22:23 get_out 3                the guest pays 6.10 EUR
22:24 get_out 1                the guest pays 5.07 EUR
22:30 board                    driver 8: 1 guest, 5.07 EUR; driver 17: 1 guest, 6.10 EUR
```

Ana and Carl share Ben’s car, as in the last chapter. At 22:08, Ben would like to take Dana, too. The car says no. A minute later, another driver can take her request, as if nothing had happened. And nothing has happened.

## [L3] Code: doors and tools

### Two rooms behind a door

A door has two jobs. It has to understand what somebody wants, and it has to say the answer in a way that this somebody likes. So behind a good door, there are two rooms. This is the first one (`doors/guests.py`):

```python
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
```

And this is the second one. It gets a value, and makes a page of it:

```python
def goodbye_page(price: Money) -> Answer:
    text = f"It costs {euros(price)}." if price != Money(0) else "It costs nothing."
    return page(200, "Next time, perhaps", f"<p>{text}</p>")
```

The two rooms have names, and they are much older than the web. In 1979, Trygve Reenskaug from Norway was a guest at Xerox PARC, a famous laboratory in California, and there, he [wrote down an idea](https://duo.uio.no/handle/10852/9621) for people who have to work with a large and complicated set of data. The **model** is the thing itself. A **view** shows it. A **controller** listens to what the person wants. Together, this is **model-view-controller**, or **MVC**.

Many web frameworks use these three words today. But be careful here. In many programs, *model* has come to mean *a row in the database*, and then nobody knows where the rules should live. So they move into the controllers, and Oscar begins to copy. For us, the controller and the views are the two rooms behind *one* door. Everything that has to be right for every door stands further inside.

### The second door

Now Nuno and his hotel. What was half an hour of copying is two lines in `doors/machines.py`:

```python
            case ["requests", number, "cancel"]:
                return say(200, cents=office.cancel(int(number)).cents)
```

No minutes, no four euros, no database. Even if somebody wanted to, there is no rule here that he could forget.

### Two shelves and two banks

On the other side stand the tools. The shelf for the rehearsal is very small (`tools/memory_shelf.py`):

```python
    def __enter__(self) -> Dictionaries:
        self.copy = deepcopy(self.kept)
        return self.copy
```

It gives you a copy of everything, and only if nothing goes wrong, the copy becomes the new shelf. The large one, `tools/sqlite_shelf.py`, does the same with a real database. You will see it in L4.

The bank for the rehearsal writes every payment on a piece of paper. The real one has to translate (`tools/card_bank.py`):

```python
    def charge(self, bill: int, guest: str, amount: Money) -> None:
        value, currency = str(amount).split()
        body = {"customer": guest, "amount": value, "currency": currency}
        order = Request(
            f"{self.address}/charges",
            json.dumps(body).encode(),
            {"Content-Type": "application/json", "Idempotency-Key": f"bill-{bill}"},
        )
```

This bank says *customer*, and we say *guest*. This bank wants a text with a point, and we have cents. If a card is empty, this bank says 402, and the adapter makes `Refused` of it, which is our own word. Not one of these foreign words gets any further into the house.

### The technician

Somebody has to plug everything together before the evening begins. This is `main.py`, and it is the only file that knows all the others:

```python
def main(path: str, bank: str, port: str = "8000") -> None:
    plugged = doors(Path(path), CardBank(bank), datetime.now)
    server(plugged, int(port)).serve_forever()
```

Nothing is decided here, and there is no rule. So one single test is enough for this file: start the whole program, order one car, and see whether the light goes on.

### One evening, three theatres

Now the best part. `evening.py` plays the evening from the last section three times. The office and the model are always the same. Only the things around them change:

|  | Door | Shelf | Clock and bank | What is different at the end |
| --- | --- | --- | --- | --- |
| Rehearsal | The keyboard | A copy in the memory | Toys |  |
| Second time | The keyboard | A database in a file | Toys | Nothing. All 13 answers and all payments are the same |
| Third time | A web server. Ana and Dana use the page, and Carl and the drivers use JSON | A database in a file | Toys | Payments and board are the same. Only the words are different |

These are the first answers that come back through the network:

```text
  <h1>A car for ana</h1><p>Your price: <b>5.07 €</b></p>
  {"request": 2, "cents": 693}
  {}
  {}
  <h1>A car for dana</h1><p>Your price: <b>6.10 €</b></p>
  409 {"problem": "somebody does not want to share the car"}
```

The last line is the same no as at the keyboard. The door has only put a number in front of it, because this is how one says no on the web.

## [L4] How it works inside: all or nothing

### Everything or nothing

When Ana gets out, two things have to change: her trip is over, and there is a new bill. If only one of them arrives in the database, the books are wrong. So whatever happens inside of one `with` is kept together, or forgotten together. Such a bundle is called a **unit of work**.

Here is how the shelf does it (`tools/sqlite_shelf.py`). At the beginning, it closes the door behind it. At the end, there are only two ways out:

```python
        try:
            if error is None:
                for table in ("requests", "guests", "trips", "bills"):
                    getattr(self.tables, table).put_back()
                self.db.execute("COMMIT")
        finally:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
```

`COMMIT` means: *keep it*. `ROLLBACK` means: *it has never happened*. If the program dies in the middle, nobody says either of the two words. Then the database counts this as a no when it opens the next time.

### A drawer that remembers

The office never says *save this trip*. It takes the trip out of the drawer, and the trip changes. How does the shelf know that there is something to save?

It has written down what it gave away. For every box, it knows how the box looked at that moment (`self.before`), and in whose hands it is now (`self.out`). At the end, it compares the two:

```python
    def put_back(self) -> None:
        """Only what has changed."""
        texts = {number: packing.pack(box) for number, box in self.out.items()}
        self.db.executemany(
            f"INSERT INTO {self.name} VALUES (?, ?)"
            " ON CONFLICT (number) DO UPDATE SET box = excluded.box",
            [new for new in texts.items() if new[1] != self.before.get(new[0])],
        )
```

The large libraries for databases have such a memory, too, for example SQLAlchemy in Python and Hibernate in Java. There, it is called a *session*. If you have ever wondered how they find out what you have changed: this is the whole trick.

### The bank is not on the shelf

Now comes the hard part. The bank belongs to somebody else. What it has taken, it has taken, and no `ROLLBACK` in our database will bring it back. So where do you put the call to the bank?

There are two simple ways. The first one saves after every step. The second one puts everything into one large `with`, together with the bank. The program `crash.py` tries both of them, and pulls the plug after every step. Then the light goes on again. Ben’s phone has not heard an answer, and so he taps *Ana gets out* once more:

![Pull the plug after every step. What happens to Ana’s money? Three rows of steps with a mark between them for a power cut. Step by step, three of five marks are bad: nobody writes a bill, nobody collects the money, she has paid and the bill says no. All in one, one of three is bad: she pays twice. Paper, bank, paper: all four are good](images/08-4-pull-the-plug-after-every-step.png)

*Three rows of steps with a mark between them for a power cut. Step by step, three of five marks are bad: nobody writes a bill, nobody collects the money, she has paid and the bill says no. All in one, one of three is bad: she pays twice. Paper, bank, paper: all four are good*

Look at the second row. It looks so safe, because everything is in one piece. But the bank has taken the money, and then our database forgets the evening. It does not know that anybody has paid. So Ana pays twice, and this is the worst of all the errors in this picture.

### Paper, bank, paper

The third way is old, and good offices worked like this before there were computers. **First write down what you are going to do. Then do it. Then write down that it is done.** If somebody has to go home in the middle, the next one finds the paper, and goes on:

```python
    def collect(self, number: int) -> None:
        """First the paper, then the bank, then the paper again."""
        with self.shelf as boxes:
            guest, bill = boxes.guests[number], boxes.bills[number]
        if bill.is_paid:
            return
        try:
            self.bank.charge(number, guest, bill.amount)
        except Refused:
            return  # the bill stays open, and Marta will see it
        with self.shelf as boxes:
            boxes.bills[number].pay(0)
```

There is one gap left. The power can fail after the bank, and before the stamp. Then the paper still says *open*, and the office will ask the bank once more. Nobody can close this gap from our side. So the bank has to help. We always send the number of the bill with the money, and if the bank has seen this number before, it takes nothing. Now the call is **idempotent**, as you know it from chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md): asking twice is the same as asking once. Such a number is called an **idempotency key**. Before you choose a bank, read whether it knows this, and for how long it remembers.

And if Ben never taps again? Then a small job in the night looks for everything that is still open:

```python
    def collect_the_rest(self) -> None:
        """After a power cut, and once in every night."""
        with self.shelf as boxes:
            unpaid = boxes.unpaid()
        for number in unpaid:
            self.collect(number)
```

This pattern is worth more than all the rings in this chapter. It works for payments, for emails, and for every message to another program. In chapter 6.12, it grows into the *transactional outbox*.

## [L4] How it works inside: who plugs everything in?

### By hand

You know this from chapter [5.3](03-design-principles.md): nobody fetches his own tools, somebody hands them over. This is **dependency injection**. For the office, it is a single line: `Office(shelf, bank, now)`. The place where this happens is called the [**composition root**](https://blog.ploeh.dk/2011/07/28/CompositionRoot/). There should be only one of them, as close to the start of the program as possible.

And if somebody forgets a plug? In `refused/forgotten.py`, there is no bank. mypy finds it before anybody has started the program:

```text
refused/forgotten.py:8: error: Missing positional argument "bank" in call to "Office"  [call-arg]
```

### With a machine

A large program does not have ten parts, but three hundred, and many of them need each other. For this, there are machines, and they are called **containers**. (They have nothing to do with Docker.) You only tell them who offers what. But how do they know what a class needs? They read its type hints. This is the heart of our own small container (`plug.py`):

```python
        maker = self.makers[need]
        self.log.append(f"{'  ' * len(path)}{need.__name__}: {maker.__name__}")
        start = vars(maker)["__init__"] if isinstance(maker, type) else maker
        hints = get_type_hints(start)
        hints.pop("return", None)
        parts = {name: self.build(one, (*path, need)) for name, one in hints.items()}
        return maker(**parts)
```

To build a thing, first build everything that it needs. Lena asks for an office, and she gets all of this:

```text
Office: Office
  Shelf: open_shelf
    Settings: settings
  Bank: call_the_bank
    Settings: settings
  Clock: clock
```

This is comfortable, and it has a price. Before Lena has offered a bank, the container says:

```text
at the first guest: Office needs Bank, and nobody offers it
```

The same mistake, but now it comes much later. mypy cannot help any more, because the plugs go in while the program is running. So if you use a container, let it build everything once at the start, and not when the first guest is waiting.

Do you need one? If your framework already has one, use it. ASP.NET Core in C# and Spring in Java are built around one, and FastAPI in Python has a small one. Otherwise, do it by hand for as long as you can read `main.py` from the top to the bottom. In both cases, one rule is important: **only the edge knows the container.** If the office itself asks a container for its bank, nobody can see from outside what the office needs. Then you have not opened the cupboard. You have only bought a larger one.

### How long does it live?

Look at the tree once more. `Settings` was built twice. For settings, nobody cares. For a connection to the database, it is the most important question of all. There are three answers:

| How long? | For example | Its name in many containers |
| --- | --- | --- |
| As long as the program | Settings, the clock, the address of the bank | *singleton* |
| As long as one question | The shelf, and the office that holds it | *scoped* |
| Always a new one | Small things without a memory | *transient* |

What happens if a connection lives too long? In `captive.py`, Ana and Carl ask at the same moment, and both of them write through one single connection. Carl has no money on his card:

![Two guests, and one connection. Both orders end badly. Two panels with four rows each. If the bank answers Ana first, the COMMIT for Ana also keeps Carl, and the ROLLBACK for Carl changes nothing. If it answers Carl first, the ROLLBACK for Carl also throws Ana away, and the COMMIT for Ana keeps nothing](images/08-5-two-guests-and-one-connection-both.png)

*Two panels with four rows each. If the bank answers Ana first, the COMMIT for Ana also keeps Carl, and the ROLLBACK for Carl changes nothing. If it answers Carl first, the ROLLBACK for Carl also throws Ana away, and the COMMIT for Ana keeps nothing*

A `COMMIT` does not belong to a guest. It belongs to the connection. So the yes to Ana also keeps what Carl has written. And the no to Carl also throws away what Ana has written. In a test with only one guest, everything is green.

If every guest has a connection of his own, the database looks after it. Carl has to wait for a moment, and at the end, only Ana is in the book. That is why `main.py` opens a new shelf for every question:

```python
        def door(question: Question) -> Answer:
            with closing(SqliteShelf(path)) as shelf:  # a new one for every question
                return answer(Office(shelf, bank, now), question)
```

With a container, the same accident happens in a quieter way. Something that lives long holds something that should live only for a short time, and so the second one never dies. Mark Seemann calls this a [**captive dependency**](https://blog.ploeh.dk/2014/06/02/captive-dependency/). ASP.NET Core looks for it while you are developing, and [stops with an error](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/service-lifetimes). The rule behind it is simple: **nobody may hold on to something that should live shorter than he does.**

(In a large database, it takes some time to open a connection. So there, one keeps a box of open ones, and everybody takes one out and puts it back. This is a *pool*, and you will build one in chapter [6.6](../part-06-backend-engineering-with-rust/06-data-access-in-rust.md).)

## [L4] How it works inside: a guard for the arrows

### A rule that a program can read

One Friday evening, Oscar needs a number, and he needs it quickly. He writes `import sqlite3` into the model. It works, and nobody notices anything. After two years, there are fifty such lines, and the pipes are back in the living room.

A rule in a document does not help against this. So Lena writes it down in such a way that a program can read it (`rings.toml`):

```toml
[knows]
main = ["doors", "tools", "office", "needs", "model"]
doors = ["office", "needs", "model"]
tools = ["needs", "model"]
office = ["needs", "model"]
needs = ["model"]
model = []
```

This list is a little stricter than our formula. A tool does not need the office, so it may not know it.

But a pipe does not have to be a file of our own. `sqlite3` comes with Python. So there is a second part. It says which libraries the inner rings may use:

```toml
[library]
office = ["datetime"]
needs = ["collections", "dataclasses", "datetime", "types", "typing"]
model = ["dataclasses", "datetime", "typing"]
```

The guard reads every file as a tree, as you know it from chapter [5.6](06-refactoring-and-legacy-code.md). It finds each `import`, and looks it up (`rings.py`):

```python
        if arrow.is_ours:
            allowed = here == there or there in rules["knows"][here]
        else:
            allowed = there in rules["library"].get(here, [there])
```

In Rides, there are 44 arrows, and none of them is against the rules. Then the program tries two shortcuts that Oscar could have taken:

```text
  model/billing.py, line 1: model must not know sqlite3
  office.py, line 1: office must not know tools
```

This runs together with the tests, so Oscar hears it after one minute, and not after two years. You do not have to write such a guard yourself. For Python, there is *import-linter*, and for Java, there is *ArchUnit*. In Rust, the compiler does it, as you will see below.

### Who notices a change?

An arrow is also a road for changes. If a file changes, everybody who knows it may have to change, too, and then everybody who knows these. `rings.py` walks along the arrows in the opposite direction, and counts:

| If this file changes | So many of the 16 files may notice it |
| --- | --- |
| `model/money.py` | 14 |
| `needs.py` | 10 |
| `office.py` | 5 |
| `doors/guests.py` | 2 |
| `tools/sqlite_shelf.py` | 2 |
| `main.py` | 1 |

(The file itself is counted, too.) A change in a door reaches the door and `main.py`, and there it ends. A change in the model may reach nearly everybody. This is just what we want. Pages, databases and banks grow old quickly, and now they stand where it does not hurt.

But do the rules of Rides not change as well? Of course they do. Maya decides something new every month. Look at what changes, though. Usually, it is a number, or two lines inside of a function. The others do not see this. They only see names and arguments, and these change much less often.

### A promise by Django

Django is one of the most popular web frameworks for Python. Its documentation [makes a promise](https://docs.djangoproject.com/en/dev/misc/design-philosophies/): the layers should not know about each other *“unless absolutely necessary”*. The database layer knows nothing about how data are shown, and the template system knows nothing about web requests.

What is *absolutely necessary*, no program can say. But a program can count. We have fetched Django 6.1.4, opened it like a book without starting it, and looked for every arrow that the promise does not allow:

![Eight files of 150 know more than the promise allows. A square for every file. In the group django/db, 4 of 123 squares are orange, and in the group django/template, 4 of 27](images/08-6-eight-files-of-150-know-more.png)

*A square for every file. In the group django/db, 4 of 123 squares are orange, and in the group django/template, 4 of 27*

This is a good result. 142 of 150 files keep the promise. And the other eight have their reasons. In Django, a field in the database can also make the field for the web page. So you describe a phone number only once, and get both. Many people love Django for exactly this. But it is an arrow from the database to the page.

So a framework that saves you work has to cut through the layers somewhere. This is not bad. It is bad if nobody knows about it. **A rule with eight known exceptions is worth much more than a rule that nobody counts.**

## [L4] How it works inside: a board on the wall

### Maya’s screen

On the wall next to Maya’s desk hangs a screen. It shows what every driver has done today. For the Friday that you know from chapter [5.7](07-domain-driven-design.md), it looks like this:

```text
driver  guests       money
     1       6   45.99 EUR
     2      12  118.88 EUR
     3       6   61.87 EUR
... and 85 more
```

Lena’s first idea is to ask the office. It takes every trip from the shelf, looks up the bills, and adds the money. This gives the right answer. But when she counts, she finds that it asks the database 1,987 questions, one for each trip and for each bill.

And what is the model doing all this time? Nothing. Its job is to guard rules, and as long as you only ask, no rule can break.

### Two ways through the house

So from now on, there are two ways. Whoever wants to **change** something goes through the office and the model. Whoever only wants to **know** something goes straight to the database, with one single question. This is the port:

```python
class Board(Protocol):
    """It answers questions, and never changes anything."""

    def today(self) -> list[Line]: ...
```

And this is the question behind it (`tools/sqlite_shelf.py`). Our boxes are stored as JSON, and `->>` takes one field out of a box:

```sql
SELECT request.box ->> 'driver', count(*), sum(bill.box ->> 'cents')
FROM bills bill JOIN requests request USING (number)
WHERE bill.box ->> 'reason' = 'a trip'
GROUP BY 1 ORDER BY 1
```

The idea has a name that is much longer than the idea: **command query responsibility segregation**, or **CQRS**. A *command* changes something, and a *query* only asks. Martin Fowler [described it in 2011](https://www.martinfowler.com/bliki/CQRS.html), and he had heard it from Greg Young.

### A board that is always ready

There is a third way. You can also do the work at the moment when something *happens*, and not when somebody asks. In `board.py`, there is a small table that already looks like the screen. Whenever a new bill arrives, the database itself adds one guest and the money to the right line. The job is done by a **trigger**, which is a small program inside of the database. After this, asking means only reading:

![Three ways to fill the same screen. A bar for each of the three ways on a scale of milliseconds. Through the model, it takes 14.7 to 24.0 milliseconds, with one question 1.5 to 2.4, and with a table of its own 0.07 to 0.13](images/08-7-three-ways-to-fill-the-same.png)

*A bar for each of the three ways on a scale of milliseconds. Through the model, it takes 14.7 to 24.0 milliseconds, with one question 1.5 to 2.4, and with a table of its own 0.07 to 0.13*

All three show exactly the same board. For one screen, even the slowest is fast enough, and nobody would notice the difference. But our database lives in the same program. If it stood on another computer, and every question needed half a millisecond on its way, the first way would take a whole second.

The third way is the fastest, and it has a price. Now two places know the same thing, and somebody has to keep them together. In our program, the trigger does this in the same transaction, so both of them are always right. In large systems, the board is often filled a moment later, and then it can be two seconds behind. Maya does not mind. Ana, who has just paid and does not see her bill, does mind.

### How far should you go?

| Step | What you do | When |
| --- | --- | --- |
| 1 | Lists and screens ask the database directly. The tables stay as they are | Nearly always. It costs almost nothing |
| 2 | A table of its own for a screen | If step 1 is too slow, and you have measured it |
| 3 | Two databases, with messages between them | Seldom. This is the subject of chapter 8.10 |

Many people mean step 3 when they say CQRS. Fowler himself warns against it: *“for most systems CQRS adds risky complexity”*. And Greg Young says that it is [not an architecture for a whole system](<https://learn.microsoft.com/en-us/previous-versions/msp-n-p/jj591573(v=pandp.10)>), but something for a single part of it. Step 1, on the other hand, is not brave at all. You have done it since chapter [3.2](../part-03-data/02-getting-and-storing-data.md). Now it only has a place of its own, and a promise: this way never changes anything.

## [L4] In practice

### Which folders?

There are two ways to sort the files. You can sort them by ring, as we do: `model`, `doors`, `tools`. Or you can sort them by subject: `booking`, `driving`, `billing`, and each of them has its own small rings inside.

For a program with sixteen files, the rings are enough. If it grows, sort by subject first. Whoever opens the folder for the first time should see that this is a company with cars, and not that it uses a database. And if somebody changes something about bills, he should find everything in one place.

### Errors change their language at the border

At 22:08, a car says no. Inside, this is a `NotPossible` with a short sentence, and nothing else. What becomes of it, every door decides for itself:

| What has happened | Inside | On the page | For programs | At the keyboard |
| --- | --- | --- | --- | --- |
| A rule says no | `NotPossible` | 409, and a friendly page | 409, `{"problem": …}` | `no: …` |
| Nobody knows the number | `Unknown` | 404 | 404 | `nobody knows request 7` |
| The form is not complete | The office never hears of it | 400 | 400 | `?` |
| The card is empty | `Refused`. The bill stays open | Nothing special | Nothing special | Nothing special |
| The database is gone | Nobody catches this | 500 | 500 | The program stops |

Look at the last row. An error of the technology is nothing that a guest can do something about. So do not catch it in ten places. Let it fly up to the outermost edge. There, it goes into the log, somebody gets a message, and the guest reads: *Please try again.* (Our toy server is too small for this and simply hangs up. A real framework answers with 500.)

And look at the second column. There is no 409 in it. If a number from the web appears in the model, a pipe has come through the wall.

### Where do you check what?

The same word, *check*, means four different things:

| Where | The question | Example |
| --- | --- | --- |
| Door | Can I read this at all? | *Is this a number? Is something missing?* |
| Office | Does it exist, and may this person do it? | *Do we know request 7?* Who may do what is the subject of chapter [6.9](../part-06-backend-engineering-with-rust/09-authentication-and-authorization.md) |
| Model | Is it allowed, here and now? | *Is there still a seat in the car?* |
| Database | The last guard, if everybody else has slept | *Only one open trip for each driver* |

Do not leave out the third one because the page has already checked it. There will be another door.

### Which things deserve a socket?

Not every library needs a port. It is worth its price if one of these sentences is true:

- **A test wants something else there.** The clock, and random numbers.
- **It belongs to somebody else.** The bank, the maps, the weather.
- **Nobody can take it back.** An email, a payment, a printed letter.
- **It is slow, or has to be started first.** The database.

`json` and `math` need no port, and your own `Money` does not need one, either. If there is only one plug, and no test ever pulls it out, you have only bought a longer cable.

The same is true for the rings. If a method of the office does nothing but call the shelf, leave it out. In our program, the keyboard asks the `Board` directly, and there is no `office.today()` in between.

### From the page to the rings

Most programs do not begin with rings. They begin like `page.py`, and that is fine. How do you get from there to here? Not with a new program (chapter [5.6](06-refactoring-and-legacy-code.md)), but in small steps, and after every one of them, everything works:

1. **Spread a net.** Write down what the page answers today, for twenty different cases.
2. **Take out the clock.** `now` becomes an argument.
3. **Take out the rule.** `fee(asked, promised, now)` knows no SQL and no `<h1>`. This is the first piece of your model.
4. **Give the SQL names.** `find_request(7)` and `save(request)` are the beginning of a shelf.
5. **Look at what is left in the middle.** Fetch, ask, tell, call the bank: this is the use case. Give it a name, and a place in the office.
6. **What is left now is a door.** Only at this point, build a second one for Nuno.

You may stop after every step. After the third, you already have the best part of it.

### What goes wrong

| Mistake | How you notice it | What helps |
| --- | --- | --- |
| **Rings made of names.** The folders are called *domain* and *infrastructure*, but the arrows go in all directions | Nobody can test a rule without a database | A guard such as `rings.py` |
| **An office full of rules** | There is an `if` with a five in it | Move it into the model |
| **A clever door** | The page knows something that the other door does not know | One rule, one place, and a test through both doors |
| **A port in the shape of the tool.** It has a method `execute(sql)` | Marta cannot read it | Say what you need, in the words of the company |
| **The words of the bank inside** | `customer_id` and `status_402` in the office | Translate them in the adapter |
| **Twelve files for one button** | For every new field, you open all of them, and most of them only pass it on | Fewer rings |

## [L4] Rust: Cargo as a guard

### A crate for every ring

In Python, a program has to read the arrows. In Rust, Cargo does it for us. Every ring becomes a crate of its own, and a crate can only use what stands on the list in its `Cargo.toml`. The list of the office has a single line:

```toml
[dependencies]
model = { path = "../model" }
```

And in the file of the model, there is only a remark:

```toml
# There is no list of dependencies. The model knows nobody.
```

Now a bill wants to save itself, and calls the shelf. This is the answer of the compiler:

```text
error[E0432]: unresolved import `outside`
 --> outwards.rs:2:5
  |
2 | use outside::MemoryShelf;
  |     ^^^^^^^ use of unresolved module or unlinked crate `outside`
```

Oscar is clever, and writes the tools into the list of the model. But the tools need the model, too. This is a circle, and Cargo does not build circles:

```text
error: cyclic package dependency: package `model v0.1.0 (.../model)` depends on itself. Cycle:
package `model v0.1.0 (.../model)`
    ... which satisfies path dependency `model` of package `tools v0.1.0 (.../tools)`
    ... which satisfies path dependency `tools` of package `model v0.1.0 (.../model)`
```

One hole is left. The model could still put a library for databases on its list, because this library does not know us, and so there is no circle. But then there is a new line in a file that should not have any, and you see this in every review.

### All or nothing, with a question mark

In Python, the shelf hands out its boxes in a `with`. In Rust, we turn this round. The office brings a piece of work, and the shelf does it (`office/src/needs.rs`):

```rust
    fn work<T>(&mut self, job: impl FnOnce(&mut Boxes) -> Result<T, No>) -> Result<T, No>;
```

The `job` is a function that gets the boxes, and gives back either an answer or a no. This is all that the shelf in the memory needs:

```rust
    fn work<T>(&mut self, job: impl FnOnce(&mut Boxes) -> Result<T, No>) -> Result<T, No> {
        let mut copy = self.kept.clone();
        let answer = job(&mut copy)?; // with an error, we leave here, and the copy is forgotten
        self.kept = copy;
        Ok(answer)
    }
```

The whole trick is one question mark. And this is how a use case looks from the other side (`office/src/lib.rs`):

```rust
    pub fn accept(&mut self, id: RequestId, driver: DriverId, minutes: u32) -> Result<(), No> {
        let promised = (self.now)() + minutes;
        self.shelf.work(|boxes| {
            let news = request(boxes, id)?.accept(driver, promised)?;
            tell(boxes, &News::Accepted(news))
        })
    }
```

Fetch, ask, tell, as before. In the middle line, there are two question marks: nobody may know the request, or the model may say no. After both, the shelf looks as if nothing had happened.

### Done means done

Some libraries choose another form. You begin a piece of work, and at the end, you say `keep`. In Python, nothing stops you from writing something after the end, and it is lost without a word. In Rust, `keep(self)` *takes* the work, and then you do not have it any more:

```text
error[E0382]: borrow of moved value: `work`
  --> twice.rs:21:5
   |
18 |     let mut work = Work { lines: vec![] };
   |         -------- move occurs because `work` has type `Work`, which does not implement the `Copy` trait
19 |     work.write("the trip");
20 |     work.keep();
   |          ------ `work` moved due to this method call
21 |     work.write("the bill");
   |     ^^^^ value borrowed here after move
```

You will meet both forms in chapter [6.6](../part-06-backend-engineering-with-rust/06-data-access-in-rust.md). The library Diesel wants a function, as our shelf does. The library sqlx gives you a transaction, and its `commit` takes it away again.

### What it costs

- **The boxes had to learn something.** The model comes from chapter [5.7](07-domain-driven-design.md). But the office wants to know the driver of a request, so there is one more method. And because our shelf makes copies, every box now has `Clone`.
- **Closed boxes are hard to store.** In Python, `packing.py` simply looks inside. In Rust, the fields are private, and this is good. So for a real database, a box has to write itself into a second, open struct, and it must be possible to build it again from this struct. The old name for this is *memento*.
- **You choose the plugs when you build.** `Office<S, B, C>` is made for one kind of shelf. Nothing can be forgotten, and it is fast. But because `work` has a `T` of its own, there is no `dyn Shelf`. If you want to choose the shelf while the program is running, you need an `enum` with all the shelves that you know.

Both programs read the same `evening.txt`, and give the same 13 answers, letter by letter. `run_all.sh` compares them.

## [L4] Guarantees and limits

### What the arrows guarantee

If no arrow points outwards, nothing that you change outside can break anything inside. This is not a hope. You can prove it in three lines.

Let r(a) be the ring of the file a. Our rule says that along an arrow, the number of the ring never becomes larger. So it does not become larger on a longer way, either:

```math
a \rightarrow \dots \rightarrow c \quad\Rightarrow\quad r(a) \ge r(c)
```

If c changes, only those files can notice it from which a way leads to c. All of them stand in the same ring as c, or further outside. You have seen the numbers above: 14 files for the model, and 2 for a door.

But read the small print. *Notice* means here: names, arguments, imports. It is a sentence about text, and not about time. If the bank needs three seconds for an answer, Ana waits for three seconds, and no ring protects her.

### Plus instead of times

Rides has three doors, two shelves and two banks. If every door talks to every shelf and every bank in its own way, there are 3 · 2 · 2 = 12 combinations, and each of them can have its own mistake. With an office in the middle, every part only has to fit one socket. So there are 3 + 2 + 2 = 7 exams:

```math
d \cdot s \cdot b \quad\text{becomes}\quad d + s + b
```

This is only true if the exam is the same for all plugs of one kind. In our tests, every sentence about a shelf runs twice, once with the memory and once with the database. If a third shelf comes, it gets the same exam, and nobody writes a new test (chapter [5.5](05-testing-software.md)).

### Where the wall is thin

A port hides how something works. It cannot hide everything:

- **Time.** In the memory, `boxes.trips[17]` costs nothing. In the database, it is a question. A harmless loop became 1,987 questions in this way.
- **Other people.** Read the promise of the shelf in `needs.py` once more: everything is kept together, or forgotten together. It does not say what happens if two people work at the same moment. But `ask` counts the requests, and takes the next number. With SQLite, this is safe, because our shelf lets in only one at a time. With PostgreSQL in its usual setting, two guests could count to the same number, and one of them would get an error.
- **New ways to fail.** A dictionary is never full, and nobody ever pulls out its cable.

The second point is the most important one. **A port only promises what its author has thought of.** If the office needs more than that, write it into the port, and write a test for it. How two people can work at the same time without counting to the same number is the subject of chapter [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md).

### Does anybody ever change the database?

Many books give this reason for the rings: *then you can replace the database at any time*. How often does this happen? Camila Paiva and others have looked at [the history of 362 popular programs in Java](https://arxiv.org/html/2605.06817). In 67 of them, a database had been replaced at least once. So it happens, but it is not what fills your week.

The better reasons are smaller, and you meet them all the time. There is a second door. There is a test that takes a moment and not a minute. And there are the services of other people, and these really do change. In 2020, a team at Netflix [had to move](https://netflixtechblog.com/ready-for-changes-with-hexagonal-architecture-b315ec967749) from one source of data to another one. Because there was a port in between, it took them two hours: a new adapter, and one changed line. And all of their tests, about 3,000, ran in 100 seconds.

### What is known, and what is not

Two studies are close to our question. In 2015, Ehsan Kouroshfar and others found that [changes across the borders of modules](https://seal.ics.uci.edu/publications/2015MSR.pdf) go together with more errors than changes inside of them. In 2019, Ran Mo and others looked at 19 large programs. [Files that break such rules](https://www.cs.drexel.edu/~yc349/papers/2019/tse2019.pdf) have more errors there, and are changed more often.

Both of them show that two things appear *together*. Perhaps the wrong arrows make the errors. Perhaps difficult tasks lead to both. We have not found a study in which two teams build the same program, one with rings and one without. So if somebody promises you a number, such as *thirty per cent fewer errors*, ask him where it comes from.

## [L5] Which house for which company?

### What do the rings cost?

Let us weigh our own program. These are its 701 lines, sorted by ring:

![One line in five is about Rides. One bar for all 701 lines of the program: doors 147, office 90, needs 52, model 141, tools 247, main 24](images/08-8-one-line-in-five-is-about.png)

*One bar for all 701 lines of the program: doors 147, office 90, needs 52, model 141, tools 247, main 24*

141 lines are rules. This is one in five, and Rides is a program that is full of rules. The others are doors, tools and steps. You need most of them in every house, because somebody has to talk to the web and to the database. But the 52 lines of `needs.py` and the 24 of `main.py` are only there because of the rings. This is about one line in nine, and it is the smaller part of the price. The larger part is in the heads: for every line, somebody has to know where it belongs.

Is it worth it? If you imagine a program that only saves forms and shows them again, the blue part in the middle is nearly empty. Then you have built a wall around nothing.

### Four houses

| House | What it looks like | Good for | Its price |
| --- | --- | --- | --- |
| **One script for each task** | A function reads, calculates and writes. It is `page.py`, with the rule and the clock taken out | A weekend, a small tool, a job in the night | With the second door, somebody copies |
| **Layers** | Page, rules, database, one above the other | Most programs in an office. Everybody knows them, and most frameworks help you with them | The rules know the database. A test of a rule needs one, too |
| **Rings** | As in this chapter | Many rules, more than one door, services of other people, and ten years to live | More files, and somebody has to guard the arrows |
| **Rings, and a second way for questions** | With a board that asks the database directly | The same, and many lists and screens | Two ways, and everybody has to know which one to take |

You do not choose one house for the whole company. In chapter [5.7](07-domain-driven-design.md), we sorted the parts of Rides: some of them make it special, some only have to be there, and some you can buy. The price of a ride and the seats in a car deserve rings. The list of parking spaces is a script with two forms, and that is all it needs. And for the bookkeeping, Marta has bought a program.

### When to move

Two signs say that your house has too few rings:

- The same rule stands in two places, or somebody asks: *and does the app do this, too?*
- To test a rule, you need a database, and so nobody tests it.

And two signs say that it has too many:

- For one new field, you open eight files, and in six of them, you only pass it on.
- There are twenty ports with one plug each, and no test has ever pulled one out.

Moving is not expensive if you have taken care of one thing from the beginning: **keep the rules in functions that know no pipe.** Everything else can come later. If the rules are stuck in the SQL and in the page, every move is a new building.

### When the framework has already decided

In Django, a model *is* a row in a table. It knows how to save itself. This is another idea than ours, and for many programs, it is a very good one. If you fight against your framework, you lose twice: all of its comfort, and your own time. There are two honest ways:

1. **Go along with it.** Write the rules as methods of its models, or as functions next to them, and never into the page. For most programs, this is enough.
2. **Give one part a heart of its own.** The price of a ride gets classes that do not know Django, and behind the shelf, Django saves them. Do this only for the part that is really full of rules, because now somebody has to translate at the shelf.

What does not work is the way in between, where every class is half a row and half a rule.

### A colleague who never gets tired

More and more code is written by assistants (chapter [5.13](13-ai-assisted-software-development.md)). They are fast, and they like to take the shortest way. If the database is easy to reach from the model, sooner or later one of them will do it. You can write *please do not do this* into a document, and hope that it will be read.

Or you give them `rings.toml`. The guard runs after every change, and says in a single line what is wrong and where. Most assistants can repair this themselves. The same is true for people, by the way. A rule that answers within a second is learned much faster than one that comes in a review three days later.

## Summary

- The parts of a program grow old at different speeds. Put what grows old quickly where you can reach it, and not into the middle of what has to last.
- Ask for every line: *would this rule still be there without a computer?* If it would, it belongs inside.
- Whoever stands outside may know what is inside. Whoever stands inside does not know what is outside.
- Calls may go in both directions. Where a call has to go out, put a port. It belongs to the inside, and speaks its words.
- A door translates, and decides nothing. Then a second door is two lines long. When Oscar copied the first one, the same late driver suddenly had two prices.
- What belongs together is kept together, or forgotten together. But no `ROLLBACK` reaches the bank.
- First the paper, then the bank, then the paper again, and always with a number. With the two simple ways, four of eight power cuts left something wrong. With this one, none of four did.
- Plug everything together in one single place. And nobody may hold on to something that should live shorter than he does.
- A rule about arrows helps only if a program reads it. In Rust, Cargo does this for you.
- Whoever only wants to know something may ask the database directly. This was one question instead of 1,987.
- A port only promises what its author has thought of. Time, other people and new ways to fail come through every wall.
- Rings have a price. If there are hardly any rules, do not build a wall around nothing.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Application architecture** | Where the rules of a program live, where the technology lives, and who may know whom |
| **Use case** | One wish of somebody outside, from the beginning to the end |
| **Port** | An agreement that belongs to the inside. It says what we need, and not how |
| **Adapter** | It translates between a port and one piece of technology |
| **Driving, driven** | Doors through which somebody comes to us, and tools with which we go to somebody |
| **Dependency rule** | All arrows of knowledge point inwards |
| **Layers** | One above the other, and everybody knows only the one below |
| **Hexagonal, onion, clean architecture** | Three drawings of the same idea |
| **Model-view-controller, MVC** | The thing itself, how it is shown, and who listens to the person |
| **Composition root** | The only place where everything is plugged together |
| **Container** | A machine that builds an object together with everything that it needs |
| **Singleton, scoped, transient** | It lives as long as the program, as long as one question, or only for a moment |
| **Captive dependency** | Something that should live for a short time, in the hands of something that lives long |
| **Unit of work** | Changes that are kept together, or forgotten together |
| **Idempotency key** | A number by which somebody sees that he has already done this |
| **CQRS** | One way for changing, and another one for asking |
| **Trigger** | A small program inside of the database that runs when somebody writes something |

## Exercises

1. **L3.** Model, office, door or tool? (a) *Children under six do not pay.* (b) *If the bank does not answer, we ask again tonight.* (c) *A password has at least twelve characters.* (d) *Only guests who were in the car may rate the driver.* (e) *On the bill, the date looks like this: 18.12.2026.* (f) *After ten seconds, we stop waiting for the map service.*
2. **L3.** In which files of Rides may you meet these words, and in which would they be a pipe in the living room? `409`, `PATIENCE`, `SELECT`, `<h1>`, `LATE_NO`, `Idempotency-Key`, `escape`.
3. **L3.** The office asks the shelf for a box, and behind the shelf, there is a database. Draw two kinds of arrows between `office.py`, `needs.py` and `sqlite_shelf.py`: who calls whom, and who knows whom? Between which two files is there no `import` at all?
4. **L3.** Some guests have an old telephone. They want to cancel with an SMS: `CANCEL 1`. Write this door. Which files do you have to change?
5. **L3.** What does Ana pay if she cancels exactly five minutes after her request? And one second later? Write a test for this in which nobody has to wait.
6. **L3.** The page should also exist in Portuguese. Where do the new words go? And which sentence stands in the wrong place today?
7. **L4.** Oscar wants to save a step, and calls `bank.charge` inside of the `with`. Which two things go wrong? The bank needs 300 ms for an answer. How many guests per second can get out of a car, in the whole city?
8. **L4.** A program has four doors, three shelves and two banks. How many combinations are there, and how many exams do you need with an office in the middle? What do you have to believe for the second number?
9. **L4.** Chapter [5.3](03-design-principles.md) counted the average reach of a change. Do this for the 16 files of Rides. What happens to the number if the office imports the shelf in the database? And if a bill imports the office, too?
10. **L4.** A new bank wants to tell the office when a card is refused, so it needs the office. What does our container say? What do you do?
11. **L4.** Every night at four o’clock, a program calls `collect_the_rest`. Is this program a door or a tool?
12. **L4.** Maya’s board and the list *my bills* on Ana’s phone come from a table that is two seconds late. Ana pays, opens the list, and her bill is not there. Find three ways out.
13. **L4.** `guests.py` could import `machines.py`, and our guard would not say a word. Why would this be bad? How do you forbid it?
14. **L5.** A colleague makes reports. He wants to read our tables directly: *I am only reading!* What do you answer, and what do you offer him?
15. **L5.** A company for parking spaces has three rules and forty forms. The new architect wants rings, *so that we are ready for the future*. Answer him in five sentences.
16. **L5.** You get a program with thirty pages like `page.py`, and nobody will pay for a new one. In which order do you go, and where do you stop?

### Answer sketches

1. (a) The model. (b) The office, because it is a step. (c) A door. Without a computer, there would be no passwords. (d) The model. (e) A door. (f) A tool. How long one waits depends on the service, and the office only needs to hear: *no answer*.
2. `PATIENCE` and `LATE_NO` belong to the model. `409`, `<h1>` and `escape` belong to a door, `SELECT` and `Idempotency-Key` to a tool. The office should not know any of these five. It may know `LATE_NO`, because arrows may point inwards.
3. The call goes from `office.py` to `sqlite_shelf.py`. The knowledge goes from both of them to `needs.py`. Between the office and the shelf in the database, there is no `import`, in neither direction. Only `main.py` has seen both.
4. One new file with about fifteen lines, and one more plug in `main.py`. Nothing else changes, and the guard finds no wrong arrow. The answers of ours (`exercises.py`):

```text
   cancel 1  Request 1 is cancelled. You pay 0.00 EUR.
   cancel 1  Sorry, this request has already been cancelled.
   cancel 7  We do not know request 7.
   help      Please write CANCEL and your number, for example CANCEL 7.
```

5. After five minutes, it costs nothing, and after five minutes and one second, it costs 4.00 euros. The clock is only a function, so the test gives the office a list of times: `lambda: next(times)`.
6. The views get a second set of words, and this happens in the door. But `NotPossible` carries an English sentence, *somebody does not want to share the car*, and this stands in the model. It should only say *which* rule says no, and the door finds the words for it.
7. If the power fails after the bank, the database forgets everything, and Ana may pay twice. And while the bank is thinking, our shelf is locked for all others. 1,000 / 300 is a little more than 3, so three guests per second can get out, and in this time, nobody can order a car. If the bank is not there at all, the whole city stands still.
8. 4 · 3 · 2 = 24 combinations, and 4 + 3 + 2 = 9 exams. You have to believe that every plug passes the whole exam of its port, and that the port says everything on which the office relies.
9. As it is, a change reaches 5.2 of the 16 files on average, which is 33 percent. If the office knows its shelf, it is 36 percent, and if a bill knows the office, 45 percent. Two lines have done this.
10. It says `a circle: Office needs Bank needs Office`. Ask what the bank really needs. It does not need the whole office, but only somebody who listens. The easiest way is the one we have: it says `Refused`, and whoever has called it decides what to do.
11. A door. It starts something, just like a guest who taps on a button. What it needs to know about Rides is one method. That a clock is behind it, the office never learns.
12. The answer to *get out* already contains the bill, so the phone can show it without asking again. Or the list *my bills* asks the place where bills are written, and only Maya’s board uses the late table. Or both are written in the same transaction, as our trigger does. Then nothing is late, and every bill is a little more work.
13. Suddenly, the page breaks because a hotel needs a new field. Our rule allows all arrows inside of one ring. Forbid them for doors and tools, and give shared files such as `web.py` a ring of their own.
14. From that day on, your tables would be a port, although nobody has decided this. Every new column could break his reports, so in the end, you would stop changing anything. Offer him a table or a view that is made for him, such as the board. It has a name, a description and a promise, and behind it, you stay free.
15. For example: *We have three rules. Let us write three functions for them that know neither a page nor a database, with a test for each. For the forty forms, we take a framework, and follow its way. If a second door or a tenth rule comes, the functions are ready to move. Until then, we do not build a wall around nothing.*
16. Begin with the rule that stands on the most pages, probably the fee, and with a net. Then the clock, and then a shelf for the tables that everybody uses. After this, go page by page, and always the one where somebody has something to do anyway. Switch the guard on at the first day, with a list of old exceptions that may only become shorter. Stop at every page that has no rule at all.

## Interview questions

- **L3. What is the idea behind clean, hexagonal and onion architecture?** All three are the same idea. The rules of the company stand in the middle and know nothing about technology. Web, database and foreign services stand outside, and every arrow of knowledge points inwards. So I can test the rules alone, and change the outside without touching them.
- **L3. What is the difference between layers and rings?** In layers, the rules know the database, because it stands below them. In rings, the database knows the rules, or at least an agreement that belongs to them. Only one arrow is turned round. The price is an additional file with the agreement, and somebody who plugs everything together.
- **L3. What is a port, and what is an adapter?** A port is an agreement in the words of the inside, for example: *charge this guest this amount*. An adapter keeps this agreement with one piece of technology, for example with the interface of a certain bank. The port belongs to us, and the adapter speaks both languages.
- **L3. The office calls the database. Does this not break the rule?** No. A call and an arrow of knowledge are two things. The office calls something that it only knows as *a shelf*. That there is a database behind it, only the place knows where everything is plugged together.
- **L3. Where does MVC fit in?** It describes the edge of a program that talks to people. The controller reads what somebody wants, and a view shows the answer. Behind them stands the application, and it should not be only a set of tables. If the rules live in the controllers, the next door will need a copy of them.
- **L3. Why should a rule not stand in the controller?** Because one day, there is a second way in: an app, a hotel, a job in the night. Then the rule is copied, and sooner or later, one of the copies is out of date. Nobody gets an error message for this. Two people just pay different prices.
- **L4. How do you handle transactions in such an architecture?** One use case is one unit of work. The office opens it and closes it, and the shelf decides how this is done. The rules do not know anything about it. Calls to other systems do not belong inside of it, because nobody can roll them back.
- **L4. You have to charge a card and save an order. In which order?** First I save what I am going to do, with a number. Then I call the bank with this number, and then I save that it is done. If anything fails in between, a job finds the open entry and tries again. The bank must recognise the number, so that nobody pays twice.
- **L4. Do you need a container for dependency injection?** Not for the idea. A class gets its tools from outside, and by hand, one readable file is enough. A container helps with hundreds of parts, or if the framework brings one. Then I let it build everything at the start, so that a missing part shows up at once, and I never hand the container itself to the inner classes.
- **L4. What is a captive dependency?** Something that should live for one request, in the hands of something that lives as long as the program. The classic example is a connection to the database inside of a singleton. With one user, all tests are green. With two, one of them commits or rolls back the work of the other.
- **L4. What is CQRS, and when do you use it?** One way for changing data, and another one for reading them. In its small form, screens and lists ask the database directly, and only changes go through the model. I use this nearly always. Separate databases that catch up later are the large form, and I need a strong reason for them.
- **L4. How do you make sure that nobody breaks the architecture?** With a test that reads the imports and compares them with a short list. In Rust, I give every ring a crate of its own, and Cargo does the rest. A rule that only stands in a document is broken after a few months, and nobody has noticed it.
- **L4. A port has a perfect stand-in for the tests, and in production, everything is slow. Why?** Because a port hides how something works, but it cannot hide how long it takes. A loop over a dictionary costs nothing, and over a table, it is a thousand questions. So I count the questions in one test with the real database.
- **L5. When would you not use a clean architecture?** If there are hardly any rules, if the program will be thrown away soon, or if a framework already does nearly all of the work. Then the model in the middle is empty, and we pay for the walls around it. I would still keep the few rules in functions of their own.
- **L5. How do you bring an old program to this structure?** In small steps, and never as a project of its own. A net of tests first, then I pull out the clock and the rules, then I give names to the queries. What is left in the middle is the use case. I start where a rule is copied most often, and I stop where there is no rule.
- **L5. Somebody says that we need ports so that we can change the database. What do you say?** It happens, but not often. In a study of 362 popular Java projects, 67 had ever replaced one. The better reasons are fast tests, a second way in, and services of other companies that change without asking us. And a real move is never just a new adapter, because time, locks and errors behave differently, too.

## Further reading

- **L3.** [Hexagonal architecture](https://alistair.cockburn.us/hexagonal-architecture/) by Alistair Cockburn, 2005. The original, with the wish that users, programs and tests can all come through the same doors.
- **L3.** [The Clean Architecture](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html) by Robert Martin, 2012. One page and one drawing, which half of the world has copied since then.
- **L3.** [MVC](https://duo.uio.no/handle/10852/9621) by Trygve Reenskaug, 1979. The first notes about models, views and controllers.
- **L4.** [Composition Root](https://blog.ploeh.dk/2011/07/28/CompositionRoot/) by Mark Seemann, 2011. Where the plugs go in, and why there is only one such place.
- **L4.** [Captive Dependency](https://blog.ploeh.dk/2014/06/02/captive-dependency/) by Mark Seemann, 2014. What happens if something with a long life holds something with a short one.
- **L4.** [CQRS](https://www.martinfowler.com/bliki/CQRS.html) by Martin Fowler, 2011. The idea, and a clear warning.
- **L4.** [Design philosophies](https://docs.djangoproject.com/en/dev/misc/design-philosophies/) of Django. A framework says what its layers may know, and what is more important to it than that.
- **L4.** [Ready for changes with Hexagonal Architecture](https://netflixtechblog.com/ready-for-changes-with-hexagonal-architecture-b315ec967749) by Damir Svrtan and Sergii Makagon, 2020. How a team at Netflix changed a source of data in two hours.
- **L5.** [Analyzing the Adoption of Database Management Systems Throughout the History of Open Source Projects](https://arxiv.org/html/2605.06817) by Camila Paiva and others, 2026. Which databases 362 Java projects have chosen, and how often they changed their mind.
- **L5.** [Architecture Anti-patterns](https://www.cs.drexel.edu/~yc349/papers/2019/tse2019.pdf) by Ran Mo and others, 2019. Which wrong arrows go together with many errors, in 19 large programs.
- **L5.** [Shearing layers](https://en.wikipedia.org/wiki/Shearing_layers). Stewart Brand’s six layers of a house, from the ground to the chairs.
- **For everybody.** [The pipes of the Centre Pompidou](https://www.centrepompidou.fr/en/pompidou-plus/magazine/article/architectural-secrets-the-pipes-of-the-centre-pompidou). What each colour means, and how angry some people were.

In Paris, the heating and the cooling are being replaced now. This does not mean that somebody made a mistake in 1977. The people who built this house knew that the day would come, and they put the pipes where one can reach them.

Rides is now a program with three doors, two shelves and a clean middle. All of it is one single program, and it runs on one computer. But Maya has hired two more teams. One of them wants to change something about the bills every day. The other one looks after the map, and is happy with one change in a month. And whenever one of them delivers something, the whole program stops for a moment, and everybody has to wait for everybody. Should each team get a house of its own? Then they would have to call each other over a network, and there are many more places at which the power can fail. One house or many? This is the next chapter: architectural styles (5.9).

---

[Contents](../README.md) · [Part V](README.md) · [← 5.7 Domain-driven design](07-domain-driven-design.md) · [5.9 Architectural styles →](09-architectural-styles.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
