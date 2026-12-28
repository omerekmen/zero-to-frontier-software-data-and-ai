# 5.3 Design principles

[Contents](../README.md) · [Part V](README.md) · [← 5.2 Clean code](02-clean-code.md) · [5.4 Design patterns →](04-design-patterns.md) · [Code](code/)

On the evening of December 31, 1999, many programmers did not dance. They sat next to their machines, and waited for midnight.

It was about two digits. In the early days, memory was [expensive](https://time.com/5752129/y2k-bug-history/), so people wrote the year in the shortest way: 67 instead of 1967. Everybody understood this, and for decades it was never wrong. But after 99 comes 00, and many programs would have taken this for the year 1900.

In one place, this is easy to repair. You write four digits instead of two. But the two digits did not stand in one place. In most programs on large computers, a date appeared [about once in every 50 lines](https://www.newsweek.com/day-world-shuts-down-173474). The repairs took years, and in the United States alone they cost [about 100 billion dollars](https://govexec.com/federal-news/1999/11/y2k-costs-government-businesses-100-billion/5119). This was 365 dollars for every citizen.

The night was quiet, because the work had been done. And what was the mistake? Not the two digits. At their time, they were a good idea. **The mistake was that every program knew about them.**

This chapter asks a single question: *if this changes, who has to know about it?* You will take four clean programs, and see how a small change runs through all of them. Then you will cut the same work into other pieces, and the change stays where it belongs. On the way, you will meet the old rules of the craft, among them the five letters that nearly every job interview asks for: SOLID. Each of these rules is only another answer to the same question.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself, formal setup, by hand, code | Find out who knows about a decision, give every decision one home, and explain the five letters of SOLID with your own examples |
| L3 | + How it works inside, in practice, Rust | Check whether a substitute keeps its promises, draw the arrows of a real program, and say when a rule goes too far |
| L4 | + Guarantees and limits | Say exactly what substitution means, prove how far a change can travel, and calculate when it is better to wait |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Classes, type hints and tests | L2 |
| [5.1 Programming paradigms](01-programming-paradigms.md) | Interfaces, composition, the core and the shell | L2 |
| [5.2 Clean code](02-clean-code.md) | Names, small functions, cohesion | L2 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Traits and `Result` | L3 |
| [4.12 Algorithmic problem solving](../part-04-how-software-works/12-algorithmic-problem-solving.md) | Following arrows through a map | L3 |

The programs were run with Python 3.15.2, Rust 1.100.1 and pytest 9.2.0 on Linux. Nothing in this chapter depends on the clock. With the same versions, you get the same numbers.

## [L2] The big idea

### The night when the clocks change

Lena, whom you know from chapter [5.2](02-clean-code.md), has found a flat in an old house in Lisbon. There are seven clocks in it. On the last Sunday in March, all of them have to go one hour forward.

When she wakes up, two of them are right already. Her phone and her laptop have no opinion about the time. Both of them ask the same place on the internet. The other five have a time of their own, so Lena walks from one to the next. On Monday, she burns a cake. She has forgotten the oven.

![Seven clocks, and one of them has been forgotten. Phone and laptop ask one clock on the internet. The clock on the wall, the alarm clock, the radio, the microwave and the oven must be changed by hand, and the oven still shows seven](images/03-1-seven-clocks-and-one-of-them.png)

*Phone and laptop ask one clock on the internet. The clock on the wall, the alarm clock, the radio, the microwave and the oven must be changed by hand, and the oven still shows seven*

An old saying goes: *whoever has one clock knows what time it is. Whoever has two is never sure.*

The time is a piece of knowledge, and in this flat it has six homes: one on the internet, and five in the rooms. When it changes, somebody must visit all six. And the home that you forget does not complain. It goes on ticking, and says something wrong.

### How far does a change travel?

A program is full of such knowledge: how high the tax is, what a file looks like, how a letter is sent. Somebody has decided this once, and one day somebody will decide it anew. Then a change goes on a journey. It begins in one place, and visits everybody who knows about the decision.

Two words describe how far it gets, and you will need them in every chapter that follows:

- **Coupling** says how much two pieces know about each other. The more they know, the further a change travels.
- **Cohesion** says how well the things inside of one piece belong together. You know it from functions (chapter [5.2](02-clean-code.md)). For files, classes and whole programs, it is the same.

A good design has little coupling and much cohesion. You can also say it in one sentence: **put together what changes together, and keep apart what does not.** If you forget everything else in this chapter, keep this sentence.

## [L2] See for yourself

### Four programs from four colleagues

Four small programs work in the office of Rides. Four colleagues have written them, on four different days:

| Program | What it does |
| --- | --- |
| `receipt.py` | When a ride is over, it writes the ride down, and sends the guest a receipt |
| `month.py` | At the end of the month, it sends a customer such as the Little Museum one statement for all rides |
| `drivers.py` | In the evening, it tells a driver what he has earned |
| `office.py` | Once a month, it says how much tax Rides owes the state |

All four are clean in the sense of chapter [5.2](02-clean-code.md). The names say what is inside, the functions are short, and no number stands around without a name. Here is the one for the drivers:

```python
WITHOUT_TAX = 100 / 106
DRIVERS_SHARE = 0.8


def earnings(folder: Path, name: str) -> None:
    total = 0
    for line in (folder / "rides.txt").read_text().splitlines():
        _, _, driver, price = line.split(",")
        if driver == name:
            total += int(price)
    share = round(round(total * WITHOUT_TAX) * DRIVERS_SHARE)
    text = f"Your share: {share / 100:.2f} euros."
    with (folder / "post.txt").open("a") as post:
        print(f"To: {name}\n{text}\n", file=post)
```

The tax is already in the price. Of 106 cents, 6 are tax, so the price times 100 / 106 is the price without it. And in this small world, letters are not really sent. They land in the file `post.txt`.

Now a law changes. From January 1 on, the tax is 5 percent, and no longer 6. Lena gets this task. **How many lines must she change?** Take a guess before you read on.

### One number, and four names

There are four of them, one in every program. Each colleague has given the number a good name, but it is never the same one:

```text
pages/drivers.py:5:WITHOUT_TAX = 100 / 106
pages/month.py:5:VAT = 0.06
pages/office.py:5:RATE = 6
pages/receipt.py:5:TAX_PERCENT = 6
```

If Lena searches for `TAX_PERCENT`, she finds one of them. If she searches for `= 6`, she finds two. And the line in `drivers.py` does not even look like a tax.

### What if she forgets one?

The program `forgotten.py` plays all four cases, for a month with 400 rides:

```text
forgotten: receipt.py
  it writes  Your ride: 5.15 euros, 0.29 of it tax.
  right is   Your ride: 5.15 euros, 0.25 of it tax.
forgotten: month.py
  it writes  Together: 2595.85 euros, 146.93 of it tax.
  right is   Together: 2595.85 euros, 123.61 of it tax.
forgotten: drivers.py
  it writes  Your share: 3934.26 euros.
  right is   Your share: 3971.74 euros.
forgotten: office.py
  it writes  Tax of this month: 295.07 euros.
  right is   Tax of this month: 248.23 euros.
```

Nothing crashes. No test fails either, because every program still does what it did yesterday. In the third case, Ben gets 37.48 euros less than he has earned. In the fourth, Rides gives the state 46.84 euros too much. The oven still shows seven.

**Every page is clean. The mistake lies between the pages**, in something that all four know, and that nobody has said aloud.

## [L2] Formal setup

### Four words

- A **module** is a piece of a program with a name: a function, a class, a file, or a whole package. (In Python, the word usually means a single file.)
- If one module uses another one, it **depends** on it. We draw this as an arrow, from the one who knows to the one who is known: `drivers → tax`. A change travels in the opposite direction. If `tax` changes, `drivers` may notice it.
- An **interface** is everything that others may know about a module. The rest is its secret.
- **Information hiding** means that every module keeps at least one decision as its secret.

### Where do you cut?

The last of these words comes from [an article](https://www.cs.lafayette.edu/~gexia/cs301/resources/parnas.html) of 1972. Its author, David Parnas, took a small program, and cut it into modules twice.

The first time, he did what nearly everybody does. The program reads something, then turns it round, then sorts it, and then prints it. So every step became a module. Our four pages were cut in this way, too: one page for each thing that happens.

Before the second time, he wrote a list of decisions that would probably change one day. Then each of these decisions got a module of its own, which hides it from all others.

Both programs did the same. But then he went through his list, and changed one decision after the other. When he wanted to store the characters in another way, he had to touch *every* module of the first program, and only *one* of the second.

So do not ask first: *what happens after what?* Ask this: ***what will change one day, and who should not notice it?***

### The rules at a glance

From this question come the rules that programmers have been telling each other for decades. Four of them stand alone:

| Rule | In one sentence | In the flat of Lena |
| --- | --- | --- |
| **DRY**, *don’t repeat yourself* | Every piece of knowledge has one home | The seven clocks |
| **YAGNI**, *you aren’t gonna need it* | Build something when you need it, and not before | The fondue set that has been standing in the cupboard for ten years |
| **Law of Demeter** | Talk to your friends, and not to strangers | The pizza courier says what he gets. He does not reach into her pocket |
| **Composition over inheritance** | Take the thing that you need, and not its whole family | She only wanted the clock of her grandfather, and has inherited his house and his debts |

Five others have become famous together. Robert Martin collected them around the year 2000, and a few years later, Michael Feathers [made a word](https://en.wikipedia.org/wiki/SOLID) out of their first letters, **SOLID**:

| Letter | Principle | In one sentence | In the flat of Lena |
| --- | --- | --- | --- |
| **S** | **Single responsibility** | A module has only one master: one person or one group that asks for changes | One key for the flat and for the office. The office gets a new lock, and she cannot get home |
| **O** | **Open/closed** | Something new comes in, and what is old stays as it is | A new lamp does not need a new wall |
| **L** | **Liskov substitution** | Whoever takes a place keeps all promises that belong to it | The plug of the hair dryer fits, but the voltage is wrong |
| **I** | **Interface segregation** | Nobody has to know things that he does not need | A remote control with sixty buttons, and she needs four |
| **D** | **Dependency inversion** | What is important does not depend on a detail. Both depend on an agreement | The flat knows the socket, and not the lamp |

(In this chapter, a socket is always the one in the wall, and never the one of chapter [4.6](../part-04-how-software-works/06-networks.md).)

People often learn these five by heart, like commandments. But read the third column once more. Every sentence says who should *not* have to notice a change. They are five answers to one question.

None of these rules is a law of nature, not even the one that is called a law. Later in this chapter, you will see them quarrel.

## [L2] Worked example by hand

### Write down the decisions

Lena does not begin with the code. She takes a sheet of paper, and writes down what somebody has decided, who may decide it anew, and who knows about it today:

| Decision | Who can change it | Who knows about it |
| --- | --- | --- |
| How high the tax is | The state | All four programs |
| What a line in `rides.txt` looks like | Selim, who looks after the data | All four |
| How a letter is sent | The guests, who would like something else | All four |
| What a ride costs | Maya, usually once a year | Only `receipt.py` |

The last line is in good order. The other three are clocks in four rooms.

### Every decision gets a home

So she cuts the program a second time. The tax moves into a file of its own, `tax.py`, and nobody else knows the number any more:

```python
TAX_PERCENT = 6


def tax_in(price: int) -> int:
    """How much of a price is tax?"""
    return price - round(price * 100 / (100 + TAX_PERCENT))
```

The lines in the file get a home, too. A `TextShelf` takes rides, and gives them back. That there is a comma between the fields is its secret:

```python
class TextShelf:
    def __init__(self, path: Path) -> None:
        self.path = path

    def add(self, ride: Ride) -> None:
        with self.path.open("a") as file:
            print(ride.number, ride.guest, ride.driver, ride.price, sep=",", file=file)

    def rides(self) -> list[Ride]:
        rides = []
        for line in self.path.read_text().splitlines():
            number, guest, driver, price = line.split(",")
            rides.append(Ride(int(number), guest, driver, int(price)))
        return rides
```

The letters move into `mail.py`, and the tariff into `tariff.py`. And now look at what is left of the program for the drivers:

```python
DRIVERS_SHARE = 0.8


def earnings(name: str, shelf: Shelf, post: Post) -> None:
    total = sum(ride.price for ride in shelf.rides() if ride.driver == name)
    share = round((total - tax_in(total)) * DRIVERS_SHARE)
    post.send(name, f"Your share: {share / 100:.2f} euros.")
```

Read it aloud. It says what a driver earns, and nothing else. There is no file in it, no comma, and no percent of tax.

Is it still right? Lena has put up a net again, as in chapter [5.2](02-clean-code.md). A test invents 100 months, and lets both versions write their letters. They are the same, down to the last cent.

### Five wishes

Is the new cut better than the old one? You cannot see this by looking at it. You only see it when something changes. So we have thought up five wishes, and fulfilled each of them in both versions, in the shortest way that we could find. The program `lab.py` compares the files before and after:

| Wish | Old files opened: pages | Old files opened: parts | Lines written: pages | Lines written: parts |
| --- | --- | --- | --- | --- |
| The tax falls from 6 to 5 percent | 4 | 1 | 4 | 1 |
| Whoever has given a phone number gets an SMS | 3 | 1 | 18 | 28 |
| The rides move into a database | 4 | 1 | 22 | 28 |
| Rides also has bikes | 1 | 1 | 4 | 4 |
| Guests can give a tip | 4 | 6 | 16 | 18 |

![Three of the wishes run through the pages, but open only one of the old parts. Two tables of squares, one for the four pages and one for the parts. The tax, the SMS and the database mark three or four of the pages, but only one of the old parts. The bikes mark one file on both sides, and the tips four pages, but six parts](images/03-2-three-of-the-wishes-run-through.png)

*Two tables of squares, one for the four pages and one for the parts. The tax, the SMS and the database mark three or four of the pages, but only one of the old parts. The bikes mark one file on both sides, and the tips four pages, but six parts*

Four things are worth a closer look:

- For the first three wishes, Lena has to open one old file, and not three or four.
- This does not mean less work. For the SMS and for the database, the parts even need *more* lines. But nearly all of them stand in a new file, where they cannot break anything old.
- With the bikes, there is no difference. The tariff had only one home from the beginning.
- With the tips, **the new version is worse**. A tip is a new piece of data, and it travels through the whole program. Somebody gives it, somebody keeps it, two letters show it, and the driver gets it. The more rooms a house has, the more doors stand in its way.

So there is no design that is simply good. **A design is good for certain changes, and bad for others.** This is why Parnas wrote his list first. Most of the work is to guess which changes will come.

And it has a price. The four pages with their `main.py` have 102 lines, and the parts have 159. For a program that runs only once, nobody needs them.

Of course, we have written both versions ourselves, and the wishes, too. So take this as an example, and not as a proof. In level L3, we look at a program that we have not written.

## [L2] Code

### A socket in the wall

How can `drivers.py` use a shelf without knowing which one it is? The answer stands in `needs.py`. This file only describes what the four programs need from the world:

```python
class Shelf(Protocol):
    """A place that keeps rides."""

    def add(self, ride: Ride) -> None: ...

    def rides(self) -> list[Ride]: ...


class Post(Protocol):
    """A way to tell somebody something."""

    def send(self, to: str, text: str) -> None: ...
```

It does not say who does this, or how. In Python, every class with the right methods fits (chapter [5.1](01-programming-paradigms.md)). So this is a socket in the wall. It says which shape a plug must have. What you will plug in three years from now, the wall does not know, and it does not have to.

But somebody must plug everything in. This happens in a single place, in `main.py`:

```python
def main(folder: Path, command: str, *words: str) -> None:
    shelf = TextShelf(folder / "rides.txt")
    post = Mail(folder / "post.txt")
    match command, words:
        case "receipt", (number, guest, driver, kind, km):
            ride = Ride(int(number), guest, driver, price_of(kind, int(km)))
            receipt.finish(ride, shelf, post)
        case "month", (customer,):
            month.statement(customer, shelf, post)
```

The programs do not fetch their tools. Somebody hands them over, as arguments. This is called **dependency injection**. The words are long, but they only mean: *do not fetch it yourself, let somebody give it to you.* And `main.py` is the only file that knows everybody. It is the shell of chapter [5.1](01-programming-paradigms.md).

### The arrow turns round

Before, `drivers.py` knew what a line in the file looks like. So the important thing, what a driver earns, depended on a comma. Now it only knows the agreement. The text file has to keep to this agreement as well, so its arrow also points there:

![The detail now points to the agreement. Before, an arrow leads from drivers.py down to the lines with commas. After, drivers.py points to the agreement Shelf, and TextShelf and DatabaseShelf point up to it from below](images/03-3-the-detail-now-points-to-the.png)

*Before, an arrow leads from drivers.py down to the lines with commas. After, drivers.py points to the agreement Shelf, and TextShelf and DatabaseShelf point up to it from below*

This is the **D** of SOLID, and it explains the strange word *inversion*. The agreement belongs to those who need it. That is why `Shelf` stands next to the office and speaks its language. It says *rides*, and not *rows* or *lines*.

### A new lamp

Now the guests want an SMS. A class named `Sms` can send one. And this class decides who gets what:

```python
class MailOrSms:
    """Whoever has given a phone number gets an SMS, everybody else a letter."""

    def __init__(self, mail: Post, sms: Post) -> None:
        self.mail = mail
        self.sms = sms

    def send(self, to: str, text: str) -> None:
        post = self.sms if to.startswith("+") else self.mail
        post.send(to, text)
```

`MailOrSms` is a `Post` that is made of two others. In `main.py`, Lena plugs it in, and nobody else notices anything. The four programs are *closed*, because nobody has to open them. And they are *open*, because they can do something new. This is the **O**.

You know from chapter [5.1](01-programming-paradigms.md) that no program is open in every direction. A new way to send letters is easy here, and a new piece of data, such as the tip, is not. You decide this when you choose where the sockets go.

### A remote control with four buttons

A socket has a second use. Nobody wants to write to the tax office only because he is testing a program. So the test plugs in something else, a stand-in that only writes down what it should have sent:

```python
class Notebook:
    """A stand-in for the post. It only writes down what it should have sent."""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def send(self, to: str, text: str) -> None:
        self.sent.append((to, text))
```

The stand-in for the shelf needs two rides, and nothing more:

```python
class TwoRides:
    """A stand-in for the test. It has one button, because nobody needs a second one."""

    def rides(self) -> list[Ride]:
        return [Ride(1, "ana", "ben", 1060), Ride(2, "museum", "rosa", 2120)]
```

But a `Shelf` also has the button `add`. Must the stand-in have it, too, although nobody will ever press it? Look at who needs what. Only `receipt.py` puts something on the shelf, and the other three only read. So the socket was larger than necessary. For the tax, a small one is enough:

```python
class RideList(Protocol):
    def rides(self) -> list[Ride]: ...


def tax_due(shelf: RideList, post: Post) -> None:
```

This is the **I**. Every program asks only for the buttons that it presses. It is not only good for tests: whoever can only read cannot delete anything by mistake.

### The cashier and the wallet

Ana wants to pay for her ride. This cashier helps himself:

```python
def reach_into_the_pocket(ride: Ride) -> bool:
    if ride.guest.wallet.cents < ride.price:
        return False
    ride.guest.wallet.cents -= ride.price
    return True
```

Follow the dots. He goes from the ride to the guest, from the guest to the wallet, and from the wallet to the cents. So he must know what a wallet looks like from the inside. One day, Ana has only 3 euros in cash, but also a voucher over 10 euros. The ride costs 9.90 euros. The cashier looks into her wallet, sees 3 euros, and sends her away.

The other cashier asks:

```python
def ask_the_guest(ride: Ride) -> bool:
    return ride.guest.pay(ride.price)
```

How a guest pays is his own business. The method `pay` knows about vouchers, and nobody else has to:

```text
reach_into_the_pocket  paid: False
ask_the_guest          paid: True
```

This is the **Law of Demeter**. Ian Holland [found it in 1987](https://www2.ccs.neu.edu/research/demeter/demeter-method/LawOfDemeter/general-formulation.html), when he was working on a project called Demeter. Its motto is to talk only to your immediate friends. One of the reasons is an old acquaintance from chapter [5.2](02-clean-code.md): people can keep only a few things in mind at the same time.

It is not about counting dots, though. `name.strip().lower().split()` has three of them, and talks to nobody but a text. Ask yourself whether you are walking through the rooms of somebody else.

### Grandfather’s clock

One rule is left. A ride can have extras: a child seat costs 2 euros more, and the museum pays 10 percent less. With inheritance, every extra becomes a class:

```python
class Seat(City):
    """A child seat costs two euros more."""

    def price(self) -> int:
        return super().price() + 200


class Museum(City):
    """The museum pays ten percent less."""

    def price(self) -> int:
        return super().price() * 90 // 100
```

And what if the museum orders a car with a child seat? Then you need a class with both parents, `SeatMuseum(Seat, Museum)`. Or is it `MuseumSeat(Museum, Seat)`? For a ride of 9.90 euros, this makes a difference:

```text
SeatMuseum 1091  MuseumSeat 1071
```

One of them is 20 cents more expensive, only because of the order of two words in brackets. And you have to read them backwards: in `SeatMuseum`, the museum gets its 10 percent first, and then the seat comes on top. Maya can say which one is right. But whoever reads the line does not even see that there is a question.

With composition, an extra is a small function, and a ride has a list of them:

```python
def price(cents: int, rules: list[Rule]) -> int:
    for rule in rules:
        cents = rule(cents)
    return cents
```

Now `price(990, [museum, seat])` says what comes first. And ten extras are ten rules. With inheritance, you need a class for every mixture:

```text
extras  classes  rules
     2        4      2
     3        8      3
     5       32      5
    10     1024     10
```

There is a second reason. A child inherits everything, also what it never wanted, just as Lena got the debts together with the clock. In chapter [5.1](01-programming-paradigms.md), a list that should count its rides failed because of this. James Gosling, who invented the language Java, was once asked what he would do differently. “I’d leave out classes,” he answered, [as a listener reports](https://www.infoworld.com/article/2160788/why-extends-is-evil.html), and then explained that he meant this kind of inheritance. Go and Rust have left it out.

This does not make inheritance wrong. It is fine if the parent was made for it, and if the child can really take the place of the parent. What this means exactly is the next question.

## [L3] How it works inside: what a substitute has promised

### An SMS that swallows the end

The class `Sms` fits the socket, and mypy has no objections. But on a real telephone network, an SMS has only room for 160 characters. Three colleagues have three ideas what to do about it. They stand in `exam/phones.py`:

```python
class CuttingSms(Phone):
    """Gives less than a Post has promised."""

    def send(self, to: str, text: str) -> None:
        self.screen.append(text[:ROOM])


class RefusingSms(Phone):
    """Asks for more than a Post may ask."""

    def send(self, to: str, text: str) -> None:
        if len(text) > ROOM:
            raise ValueError(f"an SMS has only room for {ROOM} characters")
        self.screen.append(text)


class PatientSms(Phone):
    """Keeps the promise: everything arrives, in as many pieces as it needs."""

    def send(self, to: str, text: str) -> None:
        for start in range(0, len(text), ROOM):
            self.screen.append(text[start : start + ROOM])
```

A guest with twelve rides wants his monthly statement by SMS. This is the end of what he sees on his screen:

```text
--- CuttingSms
...7: 8.95 / ride 4708: 8.95 / ride 4709: 8.95 / 
--- RefusingSms
ValueError: an SMS has only room for 160 characters
--- PatientSms
...7: 8.95 / ride 4708: 8.95 / ride 4709: 8.95 / 
... / Together: 107.40 euros, 6.08 of it tax.
```

The first one has swallowed the sum, and nobody has noticed. With the second one, the program crashes, only because a guest has a telephone. In both cases, `month.py` is innocent. It has only relied on what every `Post` has promised.

### Ask for no more, give no less

What may somebody do who takes the place of somebody else? Barbara Liskov spoke about this at a conference in 1987, and seven years later she and Jeannette Wing [wrote it down exactly](https://www.cs.columbia.edu/~wing/publications/LiskovWing94.pdf). The **L** in SOLID carries her name. The rule has two halves:

- **Ask for no more.** What the old one has accepted, the new one must accept, too.
- **Give no less.** What the old one has guaranteed, the new one must guarantee, too.

![Ask for no more, give no less. Four rows of bars. A Post takes every text, and the whole text arrives. CuttingSms takes every text, but only 160 characters arrive. RefusingSms takes only texts with up to 160 characters. PatientSms does the same as the Post](images/03-4-ask-for-no-more-give-no.png)

*Four rows of bars. A Post takes every text, and the whole text arrives. CuttingSms takes every text, but only 160 characters arrive. RefusingSms takes only texts with up to 160 characters. PatientSms does the same as the Post*

In the other direction, everything is allowed. A `Post` that can also send pictures disappoints nobody.

Imagine that Ben is ill, and another driver takes over his ride. He may come with a larger car, and he may be early. But he must not say *today only cash*, and he must not let Ana out two streets before her house.

### One exam for everybody

How do you find out whether a substitute keeps its promises? mypy looks at the shape of the plug, and at nothing else. That a new shelf is empty, or that the rides keep their order, stands in no type. It only stands in the heads of those who rely on it.

So write it down, as questions. Here are three of the five in `exam/questions.py`:

```python
def the_order_stays(shelf: Shelf) -> bool:
    shelf.add(FIRST)
    shelf.add(SECOND)
    return shelf.rides() == [FIRST, SECOND]


def the_same_ride_may_come_twice(shelf: Shelf) -> bool:
    shelf.add(FIRST)
    shelf.add(FIRST)
    return shelf.rides() == [FIRST, FIRST]


def my_list_is_my_own(shelf: Shelf) -> bool:
    shelf.add(FIRST)
    shelf.rides().clear()
    return shelf.rides() == [FIRST]
```

None of them knows which shelf it has in front of it. So every shelf can take the same exam. This is called a **contract test**. We invited three candidates: the `TextShelf` from above, a shelf with a database, and one that keeps the rides only in memory. This was the result:

```text
first try                             text  database    memory
  a new shelf is empty                  NO       yes       yes
  what goes in comes out               yes       yes       yes
  the order stays                      yes        NO       yes
  the same ride may come twice         yes        NO       yes
  my list is my own                    yes       yes        NO
```

Nobody has passed, and everybody has failed at something else:

- The **text shelf** crashes in the morning, before the first ride, because its file does not exist yet. This was a mistake of our own. We had compared the two versions of the office for 100 months, and none of them was without a ride.
- The **database shelf** takes the number of a ride as its key. So the same number cannot come twice, and the rides come back sorted by number, and not in the order in which they came.
- The **memory shelf** hands out its own list. If somebody clears the list that he has got, the shelf is empty.

These are small things, and each of them could have cost a night. After a few small repairs (`exam/second_try.py`), all three pass.

There is a nice reward. If two shelves keep the same promises, it is easy to move from one to the other. This is how the old rides get into the new database:

```python
    for ride in old.rides():
        new.add(ride)
```

### What belongs to the promise?

Does a shelf promise that the rides are still there tomorrow? The one in memory forgets everything when the program ends. For a test, this is good enough. For the office, it would be a disaster. So the exam needs a sixth question, or the memory shelf must never get this job.

A list of promises is never complete. Whenever a substitute disappoints somebody, write down one more question. And the more people use something, the more they rely on things that nobody has ever promised. Hyrum Wright, an engineer at Google, has noticed that in the end, somebody depends on [everything that can be seen](https://www.hyrumslaw.com/): the order of the answers, the wording of an error, and even the time that it takes.

## [L3] How it works inside: a program that draws the arrows

### Who knows whom?

In chapter [5.2](02-clean-code.md), a program has read other programs. This one, `arrows.py`, does the same, but it is only interested in the word `import`. Whoever imports a module knows it. So it reads all files of a package, and collects the arrows.

Then it follows them, as you have done with streets in chapter [4.12](../part-04-how-software-works/12-algorithmic-problem-solving.md):

```python
def reach(graph: Graph, start: str) -> set[str]:
    """Everything that one can get to by following the arrows, and the start itself."""
    seen = {start}
    todo = [start]
    while todo:
        for name in graph[todo.pop()] - seen:
            seen.add(name)
            todo.append(name)
    return seen
```

Two numbers come out of this:

- The largest **circle**: modules that can all reach each other. Nobody can understand, test or replace one of them alone.
- The **average reach**. If you change some module, which share of the program can notice it, directly or through others? The module itself counts as well. In research, this is called the *propagation cost*.

### The arrow that nobody sees

Let us begin with our own two versions of the office:

| Package | Modules | Arrows | Average reach |
| --- | --- | --- | --- |
| `pages` | 6 | 4 | 27.8 % |
| `parts` | 12 | 19 | 25.0 % |

This is a surprise. The pages have only four arrows, from `main.py` to each of them. Among themselves, there is none at all. (The sixth module is the package itself, which Python counts as well.) If you believe the arrows, the pages are the better program.

But you know what happened when the tax fell. The program can only see arrows that somebody has written down. That all four pages know the same number, the same file and the same comma stands in no `import`. **The dangerous arrow is the one that nobody sees.** You can follow a visible arrow with your editor. mypy checks it. And if you rename something, you get an error at once.

So a good design does not always have fewer arrows. It turns hidden ones into visible ones.

### The programs of others

The standard library of Python lies on your computer, too. So you can repeat what follows:

| Package | What it is for | Modules | Arrows | Largest circle | Average reach |
| --- | --- | --- | --- | --- | --- |
| `encodings` | From bytes to letters, and back | 123 | 2 | 1 | 0.8 % |
| `xml` | Reads XML | 23 | 39 | 4 | 20.4 % |
| `idlelib` | A small editor | 60 | 155 | 10 | 28.6 % |
| `_pytest` | Runs tests (from the package pytest) | 79 | 414 | 22 | 39.4 % |
| `asyncio` | Event loops (chapter [4.5](../part-04-how-software-works/05-concurrency.md)) | 35 | 138 | 14 | 50.2 % |
| `multiprocessing` | Shares work among several processes | 23 | 92 | 22 | 95.8 % |

`encodings` is a wall full of sockets. It has 123 modules, and nearly nobody knows anybody. 120 of them are plugs: each one contains a function named `getregentry`, and this is all that Python needs to know. If you want to add an encoding, you write a new file, and do not touch an old one. Here you can see the **O** of SOLID in the standard library.

`multiprocessing` stands at the other end. 22 of its 23 modules form a single circle, and nearly every change can reach everything.

How can such a program even start? If two modules need each other while they are loading, neither of them can begin. Python programmers know a trick: they write the `import` into a function, where it runs later. If we only count what happens while loading, the circle of 22 shrinks to 2, and the average reach falls to 24.2 percent. So an `import` in the middle of a function is often a circle in disguise. (Sometimes, it has an innocent reason: the module takes long to load, and is rarely needed.)

### Two arrows too many

![Two of 138 dots tie fourteen modules together. A square of 35 rows and 35 columns. Nearly all dots stand under the diagonal. Above it are only three: two orange ones in the row of events.py, and one for tasks.py and timeouts.py](images/03-5-two-of-138-dots-tie-fourteen.png)

*A square of 35 rows and 35 columns. Nearly all dots stand under the diagonal. Above it are only three: two orange ones in the row of events.py, and one for tasks.py and timeouts.py*

In `asyncio`, two single arrows make most of the difference. The module `events.py` describes what an event loop can do. It is the agreement, and twenty other modules rely on it, directly or through others. But inside of one of its functions, there are two more imports: the finished loops for Unix and for Windows. So the agreement knows the details. These two arrows point in the wrong direction.

The program `cut.py` takes them out, and counts again:

```text
asyncio        138 arrows, average reach 50.2%
              circle of 14 modules, events.py reaches 26 others
without two    136 arrows, average reach 29.1%
              circle of 2 modules, events.py reaches 2 others
```

Is this a mistake of the people who make Python? Not necessarily. Thanks to these two arrows, `asyncio.run(main())` works at once, and you do not have to plug in a loop first. This is comfortable, and here you see its price. In a program of your own, these two lines would stand in `main.py`.

It is worth looking for such arrows. In April 1998, a change in the browser Mozilla could reach 17 percent of its files on average. Then a small team tidied up for several months. In December, it was [less than 3 percent](https://www.hbs.edu/ris/Publication%20Files/05-016.pdf).

## [L3] How it works inside: what really changes together

### Eight years in the life of a program

An arrow says that a change *can* travel. But does it? For this, we need a real program with a long history. We have taken pytest, the tool that runs our own tests. In May 2018, its modules moved into the folder where they still are today. From that day until version 9.2.0, Git has kept 3,240 changes to them, and this is without the merges.

The program `together.py` looks at every pair of modules. It counts how many arrows lie between them, and how often both were changed in the same commit. Commits that touch more than ten modules do not count, because most of them are spring cleaning.

The first result is a compliment:

```text
3240 changes
  73.5% touch 1 module at most
  87.5% touch 2 modules at most
  92.2% touch 3 modules at most
```

If you believe the arrows, a change can reach 39 percent of pytest. In real life, three out of four changes stay in a single module.

### Do arrows carry changes?

They do, but fewer than you might expect:

![With every step, fewer changes arrive. Four bars. If two modules know each other, 8.9 percent of the changes touch both. With one module between them it is 3.6 percent, with two or more 1.7 percent, and without any way 1.8 percent](images/03-6-with-every-step-fewer-changes-arrive.png)

*Four bars. If two modules know each other, 8.9 percent of the changes touch both. With one module between them it is 3.6 percent, with two or more 1.7 percent, and without any way 1.8 percent*

If two modules know each other, about one change in eleven touches both. With another module between them, it is one in twenty-eight. After that, the arrows make no difference any more.

A part of this is chance. Modules that everybody knows are also changed more often than others. But if you take this into account, the direct arrows still come first. These pairs change together 1.3 times as often as chance would do it, and all the others less often than chance.

And one arrow is not like another. A tenth of the direct ones have not carried a single change in eight years. A fifth of them have carried more than half of all common changes. Researchers have found the same picture in [35 projects written in Java](https://doi.org/10.1145/1595696.1595739).

So do not only count your arrows. Look at what stands at the other end. You can use the function `len` a thousand times, and nothing will ever happen to you, because it never changes. **Depend on things that are calmer than you are.** This is also the real value of an agreement such as `Shelf`. It changes much less often than the things behind it.

### Together, and without an arrow

The most interesting pairs are those that do not know each other, and still change together again and again:

```text
without an arrow
  hookspec and warnings              16 times    30%
  warning_types and warnings         10 times    24%
```

Neither `hookspec` nor `warnings` imports the other one. But `hookspec` says that there is a socket with the name `pytest_warning_recorded`, and what is handed over there. And `warnings` uses this socket, by its name. So both know the same word, and the same order of things. When somebody gave the socket a better name in May 2020, he had to open both files.

This is a hidden arrow, like the one between the four pages. No program that reads the word `import` can find it. But Git has seen it. If two files in your own project always change together, ask yourself what both of them know. (The folder `history/` shows how to get such a list out of Git.)

## [L3] In practice

### How strong is an arrow?

Two modules can know very different things about each other. In 1992, Meilir Page-Jones gave names to these kinds of knowledge (the big word for it is [connascence](https://en.wikipedia.org/wiki/Connascence)). Here they are, from harmless to dangerous:

| Both sides must agree on | Example from this chapter | Who notices a mistake? |
| --- | --- | --- |
| A name | `drivers.py` calls `tax_in` | mypy, at once |
| A type | `send` takes two texts | mypy, at once |
| The meaning of a value | 6 means percent, and `+` means a telephone | Perhaps a test |
| An order of things | The price is the fourth field of a line | Perhaps a test |
| A way of calculating | All four pages round the tax in the same way | Somebody who puts two letters next to each other |
| A moment | The file must exist before somebody reads it | The first morning without a ride |

The further down you go, the later the mistake shows up. So you do not always have to remove an arrow. Often it is enough to lift it up. A dataclass turns *the fourth field* into the name `price`. A constant turns a meaning into a name. And a function turns a way of calculating into a name. **Whatever two modules must agree on, make it a name.**

The distance counts as well. Two lines of the same function may know everything about each other. Two companies should not.

### When the rules quarrel

The rules of this chapter are not a team. They contradict each other every day:

| One says | The other says | A good way out |
| --- | --- | --- |
| **DRY:** these two look the same, so give them one home | **S:** then one place has two masters | One home if they change for the same reason, and two if they only look alike |
| **O:** put a socket here, something new may come | **YAGNI:** nobody has asked for it | Build the socket when the second plug is really there |
| **S:** cut it into smaller pieces | Chapter [5.2](02-clean-code.md): too many signposts | Cut where a good name saves the reader from looking inside |
| **D:** hide every detail behind an agreement | More files, and more to read | Hide what will probably change, and what disturbs a test: files, the network, the clock |

The first quarrel is the most common one. Remember the two 300 of chapter [5.2](02-clean-code.md), seconds and cents. Whoever turns them into one constant follows the words of DRY, and breaks its meaning. Its inventors, Andy Hunt and Dave Thomas, call it [one of the most misunderstood parts](https://www.artima.com/articles/orthogonality-and-the-dry-principle) of their book. It is about knowledge, and not about lines that look alike.

### The function that wants to please everybody

```python
def letter(
    cents: int, *, driver: bool = False, museum: bool = False, sms: bool = False
) -> str:
    """Once, this was only the receipt."""
    word = "Your share" if driver else "Together" if museum else "Your ride"
    text = f"{word}: {cents / 100:.2f} euros"
    if not driver:
        text += f", {tax_in(cents) / 100:.2f} of it tax"
    if sms and not museum:
        text = text[:160]
    return text + "."
```

How does something like this come into the world? Somebody sees two letters that look alike, and makes a function out of them. Then comes a third letter, a little different, and the function gets a switch. Then another one. Now there are eight ways to call it, and for a normal price only three different letters come out. And whoever changes something for the drivers must be afraid for the museum.

Sandi Metz has found the right words for this: “[duplication is far cheaper than the wrong abstraction](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction)”. She also knows the way back. Copy the function into every place that calls it. In each place, delete what it does not need. Then look again at what they really have in common.

And when is the right time to pull something out? A [rule of thumb](https://en.wikipedia.org/wiki/Rule_of_three_%28computer_programming%29) by Don Roberts counts to three. The first time, you just write it. The second time, you notice that you are repeating yourself, and do it all the same. The third time, you pull it out, because now you can see what is really the same, and what is not. (With knowledge that has one master, such as the tax, you do not have to wait.)

### The fondue set

YAGNI is the answer that Kent Beck gave to a colleague, again and again, when he told him what their system would soon need. [Martin Fowler](https://martinfowler.com/bliki/Yagni.html) has counted what it costs to build something too early. You pay four times:

1. You build it.
2. Something useful has to wait in the meantime.
3. It stands in the way of every other change.
4. And when the day comes, it usually has to be repaired, because the real wish looks different.

The chances are not good either. Microsoft tested carefully planned improvements of its products with real users. Only a third of them made better what they were meant to make better.

YAGNI is not an excuse for bad code, though. You may only wait if you can add the thing later without pain. A clean program and good tests are the reason why you may wait.

### Six questions for a review

1. What will probably change within a year, and who will ask for it?
2. How many files must somebody open then?
3. What do two files know about each other that stands in no `import`?
4. Does this piece have two masters?
5. Can I test it without the network, without files and without the clock?
6. What is here only for *one day*?

If you read the code of a colleague, or of an assistant (chapter [5.13](13-ai-assisted-software-development.md)), these six are worth more than all five letters of SOLID.

## [L3] Rust: the compiler looks at the plug

### An agreement that also speaks of problems

In Rust, an agreement is a `trait`. This is our `Shelf` once more:

```rust
/// A new shelf is empty. Rides come out in the order in which they went in,
/// and the same ride may come twice.
pub trait Shelf {
    /// What can go wrong is different for every shelf.
    type Problem: Error;

    fn add(&mut self, ride: Ride) -> Result<(), Self::Problem>;
    fn rides(&self) -> Result<Vec<Ride>, Self::Problem>;
}
```

The word `Problem` is new. The agreement in Python does not say that something can go wrong. In Rust, it has to. But what is it that can go wrong? If we wrote `io::Error` here, every shelf would have to talk about files, also a database, and even one that only lives in memory. The agreement would give away a secret.

So every shelf names its own kind of problem. For the one in memory, this is `Infallible`, a type of which no value exists. It says that nothing can go wrong, and the compiler believes it. Then you do not need an answer for the bad case:

```rust
    let Ok(()) = tax_due(&shelf, &mut notebook);
```

### Whoever says it must do it

In Python, a class fits because it happens to have the right methods. In Rust, you must say it aloud: `impl Shelf for ...`. Then the compiler compares. Here is a shelf that swallows rides, and never gives them back:

```text
error[E0046]: not all trait items implemented, missing: `rides`
  --> half_a_plug.rs:10:1
```

The cashier who reaches into the pocket does not get far either. All fields are private, unless you open them:

```text
error[E0616]: field `cents` of struct `Guest` is private
  --> pocket.rs:25:9
   |
25 |     ana.cents -= 990;
   |         ^^^^^ private field
```

And two crates cannot need each other in a circle. Cargo refuses to begin:

```text
error: cyclic package dependency: package `office v0.1.0 (circle/office)` depends on itself. Cycle:
```

So whoever cuts a large program into crates gets a present: between the crates, there is never a circle. (Only tests may be an exception.) Inside of a single crate, the modules may still know each other in all directions.

### One exam for every shelf

In Rust, the contract test is a function that takes shelves of any type:

```rust
pub fn exam<S: Shelf>(make: impl Fn(&str) -> S) -> Vec<(&'static str, bool)> {
```

The `TidyShelf` sorts its rides by number. This looks good, and the compiler has nothing against it. Only the exam finds out:

```text
                                memory    tidy
a new shelf is empty               yes     yes
what goes in comes out             yes     yes
the order stays                    yes      NO
the same ride may come twice       yes     yes
```

So Rust, too, only looks at the shape of the plug, and not at the voltage. That the order stays is written in the comment above the trait, and nowhere else.

### An order that lies

What happens if somebody breaks such a promise? Every type that can be sorted has the trait `Ord`. It promises, among other things: if A is as large as B, and B as large as C, then A is as large as C. Now somebody wants to be generous. For him, two prices are the same if less than 50 cents lie between them:

```rust
impl Ord for Roughly {
    fn cmp(&self, other: &Self) -> Ordering {
        if self.0.abs_diff(other.0) < 50 { Ordering::Equal } else { self.0.cmp(&other.0) }
    }
}
```

This sounds harmless. But now 3.00 is the same as 3.40, and 3.40 is the same as 3.80, and still 3.00 is less than 3.80. The program `liar.rs` puts 1,000 rides into a map that is sorted by such prices, and then it sorts a list:

```text
rides put into the map: 1000
rides that it has kept: 73

thread 'main' panicked
user-provided comparison function does not correctly implement a total order
```

The map has lost 927 rides, and has not said a word. The sort has at least noticed that something is wrong, but it is not obliged to. Both rely on what `Ord` promises. Here you see the rule of Barbara Liskov at work, in the middle of the standard library. The memory stays safe, as always in Rust. The answer is wrong all the same.

## [L4] Guarantees and limits

### Substitution, word for word

*Ask for no more, give no less* is easy to remember. The article of Liskov and Wing says it more exactly: whatever you can prove about all objects of a type must also be true for all objects of its subtype. Four rules follow from this:

| Rule | Exactly | In our example |
| --- | --- | --- |
| **Precondition**: what must be true before a call | The substitute may only make it weaker | `RefusingSms` makes it stronger: at most 160 characters |
| **Postcondition**: what is true after a call | The substitute may only make it stronger | `CuttingSms` makes it weaker: only a part arrives |
| **Invariant**: what is always true | It stays true | A shelf never contains a ride that nobody has put there |
| **History**: what can never happen | It still cannot happen | A ride that is on the shelf does not change any more |

With these rules, you can answer an old question of many job interviews. Is a square a rectangle? In mathematics, it is. But take a rectangle in a program, with one method for the width and one for the height. Whoever sets the width to 5 and then the height to 4 expects an area of 20. In a square, both sides must stay equal. So the second call also changes the width, and the area is 16. The method gives less than the one of the rectangle, because it no longer leaves the other side alone. If nobody can change the sides, a square is a rectangle again, and everybody is happy.

So do not ask what a thing *is*. **Ask what people can do with it, and what they expect to happen.**

### What the type checker can promise

mypy knows a part of these rules. In `refused/plugs.py` there is a post that only takes numbers, and no longer any text. This is what mypy says about it:

```text
plugs.py:14: error: Argument 1 of "send" is incompatible with supertype "Post"; supertype defines the argument type as "str"  [override]
plugs.py:14: note: This violates the Liskov substitution principle
```

It even knows the name. For types, the two halves of the rule have names of their own. What goes in may become more general, and this is called **contravariant**. What comes out may become more special, and this is called **covariant**.

And what about something into which things go, and out of which they come? Here is a garage:

```python
def park_a_car(garage: list[Vehicle]) -> None:
    garage.append(Car())
```

A bike is a vehicle. Is a list of bikes a list of vehicles, then? If mypy allowed this, there would soon be a car among the bikes:

```text
plugs.py:44: error: Argument 1 to "park_a_car" has incompatible type "list[Bike]"; expected "list[Vehicle]"  [arg-type]
plugs.py:44: note: "list" is invariant -- see https://mypy.readthedocs.io/en/stable/common_issues.html#variance
plugs.py:44: note: Consider using "Sequence" instead, which is covariant
```

A list is **invariant**, so the types must be exactly the same. The advice in the last line is the remote control with fewer buttons. A `Sequence` can only be read, and whoever only wants to read may get any list of vehicles.

This is how far a type checker gets. It cannot check the behaviour. No program can decide for all others whether two functions always give the same answer. So the exam remains, and it has a limit, too: **an exam can find a broken promise, but it can never prove that all of them are kept.**

### How far can a change travel at most?

In `multiprocessing`, a change reaches 95.8 percent of the package. Could this also happen without a circle? No. **In a program with n modules and without a circle, the average reach is at most (n + 1) / 2n**, so only a little more than half.

The proof is short. If there is no circle, you can put all modules into a row, so that every arrow points to the left (chapter [4.12](../part-04-how-software-works/12-algorithmic-problem-solving.md)). Now the first module can only reach itself. The second one can reach two at most, and the one in place k can reach k at most: itself, and everybody to its left. Together, this is at most 1 + 2 + … + n, and this is n(n + 1) / 2. There are n modules, and each could reach n, so divide by n².

For the 23 modules of `multiprocessing`, the limit is 52.2 percent. And a single arrow is enough to break through it:

![One arrow back, and everybody reaches everybody. Two rows of six boxes, and every box points to its left neighbour. In the first row, they reach one, two, and so on up to six modules, 58 percent on average. In the second row, an orange arrow leads from the first box back to the last one, and now all of them reach six](images/03-7-one-arrow-back-and-everybody-reaches.png)

*Two rows of six boxes, and every box points to its left neighbour. In the first row, they reach one, two, and so on up to six modules, 58 percent on average. In the second row, an orange arrow leads from the first box back to the last one, and now all of them reach six*

Without circles, there is always a module that needs nobody. You can read it first, test it alone, and replace it alone. Then comes the next one. In a circle, there is no first one. This is the real damage: not that so many arrows exist, but that you cannot begin anywhere.

To open a circle, you do not have to tear the program apart. Look for the arrow that leads from something general to something special, put an agreement in between, and turn it round. In `asyncio`, two such arrows were enough.

### The price of waiting

Is it better to build something now, or later? Suppose that it costs 1 to build it now. Later, it costs more, k times as much, because you have to open old files again. But you only pay this if somebody really needs it, and this happens with the probability p. So waiting costs p · k on average. **Build it now only if p is larger than 1 / k.**

If the thing also stands in the way until then, and this costs c, the limit rises to (1 + c) / k. The program `wait.py` has calculated a few cases:

```text
later it costs   build now if it is needed with at least
                 nothing in the way   5% a month for a year
   1.5 times                  67%                never
     2 times                  50%                  80%
     3 times                  33%                  53%
    10 times                  10%                  16%
   100 times                   1%                   2%
```

If only one idea in three is good, as in the study of Microsoft, waiting is right as long as it does not cost more than three times as much later. With clean code and good tests, this is nearly always so.

But for some things, k is very large. Do not wait with these:

- **What strangers rely on.** If other companies use your interface, you cannot simply change it (chapter [5.10](10-api-design.md)).
- **What you do not write down.** Data that nobody stores today is gone next year, whatever you pay for it.
- **What can never be taken back.** A secret that has got out stays out.

The two digits of the year belong to the first group. In the end, every program was a stranger that relied on them. So put off what you can still change tomorrow, and think hard about the rest.

### What do we really know?

Have these rules been proved? Only a little. Here is what research can say today:

- **SOLID can help to understand a program.** In [an experiment](https://arxiv.org/abs/2402.05337) with 100 data scientists, one group read machine learning code from a company as it was, and the other group read it after it had been rebuilt with the five principles. The second group understood it better. But the experiment says nothing about how the code will look in two years.
- **Arrows carry changes, but only a few of them do.** This is what the 35 projects in Java have shown, and pytest as well.
- **Moving arrows is possible.** The browser Mozilla has shown this.

The rest is experience. So take the rules as good questions, and not as laws. Whoever follows all of them all the time ends up like us in this chapter: with eleven files for an office that first had 102 lines.

## Summary

- Every change asks: who has to know about it? In a good design, the answer is short.
- Put together what changes together, and keep apart what does not.
- DRY means that every piece of knowledge has one home. It is not about lines that look alike.
- Do not cut a program along the steps of its work. Cut it along the decisions that will change one day.
- An agreement says what you need. The details keep to it, and one single place plugs everything together.
- SOLID in one breath: one master, new things beside the old ones, substitutes that keep their promises, small sockets, and arrows that point to the agreement.
- Talk to your friends, and do not walk through the rooms of others. Take a thing into your box, instead of inheriting its whole family.
- A substitute asks for no more and gives no less. An exam that everybody has to take finds out who breaks a promise.
- The dangerous arrow is the one that nobody sees. Files that always change together give it away.
- Without circles, a change reaches at most a little more than half of a program on average. One wrong arrow can turn this into everything.
- Wait with what you can still add tomorrow. Think hard about what strangers will rely on.
- Every design is good for certain changes only, and the rules contradict each other. Take them as questions, and not as laws.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Module** | A piece of a program with a name |
| **Dependency** | An arrow from the one who knows to the one who is known |
| **Coupling** | How much two modules know about each other |
| **Cohesion** | How well the things inside of a module belong together |
| **Interface** | Everything that others may know about a module |
| **Information hiding** | Every module keeps a decision as its secret |
| **DRY** | Every piece of knowledge has one home |
| **YAGNI** | Build it when somebody needs it, and not before |
| **Law of Demeter** | Talk only to your immediate friends |
| **SOLID** | Single responsibility, open/closed, Liskov substitution, interface segregation, dependency inversion |
| **Dependency injection** | Somebody else hands you your tools |
| **Test double** | A stand-in for a real part, only for tests |
| **Contract test** | One exam for everybody who wants to take the same place |
| **Circle** | Modules that can all reach each other. The usual name is *cyclic dependency* |
| **Average reach** | The share of a program that can notice a change, on average (*propagation cost*) |
| **Precondition, postcondition** | What must be true before a call, and what is true after it |
| **Invariant** | Something that is always true. For types: neither more general nor more special is allowed |
| **Covariant, contravariant** | May become more special (what comes out), may become more general (what goes in) |

## Exercises

1. **L2.** In which of these cases does one piece of knowledge have two homes? (a) A table with the birthday and the age of every driver. (b) A copy of all photos on a second disk. (c) A file that contains every price twice, once with the tax and once without it. (d) Two constants, `FREE_SECONDS = 300` and `CANCELLATION_FEE = 300`. (e) A comment that says when the night begins, above a line of code that says it, too.
2. **L2.** A class `Invoice` has three methods. `total()` adds everything up, `as_pdf()` makes a nice page out of it, and `save()` writes it into the database. How many masters does this class have, and who are they?
3. **L2.** Who is walking through the rooms of somebody else? (a) `ride.guest.wallet.cards[0].charge(990)` (b) `name.strip().lower().split()` (c) `shelf.rides()` (d) `ride.driver.car.engine.oil_level()`
4. **L2.** A sixth wish: every Monday, Maya wants a letter that says how many rides there have been so far. What must somebody write in the pages, and what in the parts? Where does knowledge get one more home?
5. **L2.** At night, everything costs a quarter more. A child seat costs 2 euros more, and the museum pays 10 percent less. A ride costs 9.90 euros without any extras. What is the price if the rules come in the order night, seat, museum? And in the opposite order?
6. **L2.** Tomás writes from Brazil: *If Rides comes to Brazil one day, every price will need a currency. Shall we build this in now?* What do you answer?
7. **L3.** The function `price_of(km)` promises: for 1 to 100 kilometres, I return a price of at least 325 cents. Which substitutes keep this promise? (a) One that takes 0 to 1,000 kilometres. (b) One that raises an error above 50 kilometres. (c) One that returns `-1` if the road is closed. (d) One that never returns less than 400 cents.
8. **L3.** Write two questions for an exam that every `Post` has to take.
9. **L3.** Who can notice it if `tax.py` changes? Draw the arrows of the parts, and follow them backwards.
10. **L3.** Find the hidden arrow. What must both sides agree on? (a) A web page sends a field with the name `km`, and a server reads it. (b) One program writes `rides.txt`, and another one reads it. (c) One program rounds the tax down, and another one rounds it to the nearest cent.
11. **L3.** In our exam, every question gets a new shelf. Why?
12. **L3.** In Rust, every `Shelf` has its own type `Problem`. What would be worse if all methods simply returned an `io::Result`?
13. **L4.** The limit for the average reach without circles is (n + 1) / 2n. Which programs reach it?
14. **L4.** Building something now costs 4 days. In ten months, it would cost 6 days. Until then, it costs 0.2 days a month, because it stands in the way. How likely must it be that somebody needs it, so that building it now is right?
15. **L4.** A function asks for somebody who can repair bikes, `Callable[[Bike], None]`. May you give it somebody who can repair every vehicle, `Callable[[Vehicle], None]`? And the other way round?

### Answer sketches

1. In (a), (c) and (e). The age follows from the birthday, the price without tax from the price with tax, and the comment from the code. Sooner or later, one of the two will be wrong. (b) is a copy on purpose, and nobody changes it on its own. (d) only looks alike. These are two pieces of knowledge with two masters.
2. Three. The office decides what is added up, somebody else what the page looks like, and whoever looks after the data decides how it is stored. If the page gets a new logo, nobody should have to open the file with the sums.
3. (a) and (d). In (b), all steps talk to the same kind of thing, a text. In (c), there is only one step.
4. In both, a new file and two or three lines in `main.py`. But the new page must again know what a line in the file looks like, and how a letter is sent. So both get a fifth home. In the parts, the new program asks `shelf.rides()`, and calls `post.send`.
5. 12.93 euros, and 13.63 euros. In the first order, the museum also gets its 10 percent for the child seat and for the night. In the second one, the night makes the child seat more expensive, too.
6. Wait. Today, all prices are euros. If a second currency comes, you add a field, and say once that all old prices are euros. No knowledge is lost until then. It would be different if there were already two currencies in the file, and nobody had written down which is which.
7. (a) and (d). The first one asks for less, and the last one gives more. (b) asks for more, and (c) gives less: it is no price of at least 325 cents.
8. For example: *a long text arrives completely*, and *two letters arrive in the order in which they were sent*. `CuttingSms` and `RefusingSms` fail at the first one.
9. `receipt`, `month`, `drivers`, `office` and `main`, and of course `tax` itself. These are 6 of the 12 modules of the package. But they *can* notice it, they do not have to. When the tax fell to 5 percent, nobody had to open them.
10. (a) A name. (b) An order of things: which field comes first. (c) A way of calculating. You can lift all three up. For (a) and (b), write the format down in one place, and let both sides read it from there. For (c), both should call the same function.
11. Otherwise the rides of one question would still lie on the shelf at the next one. Then the result would depend on the order of the questions, and this would be a hidden arrow between them.
12. Then the agreement would say that there is a file behind every shelf. A database would have to disguise its errors as file errors. And with the shelf in memory, everybody would have to deal with an error that can never happen.
13. All in which every module can reach everybody to its left. It is enough if each one knows its left neighbour, as in the first row of the picture.
14. 100 percent. The delay makes it k = 6 / 4 = 1.5 times as expensive, and standing in the way costs c = 10 · 0.2 / 4 = 0.5. So the limit is (1 + 0.5) / 1.5 = 1. Build it now only if you are certain.
15. Yes. Whoever can repair every vehicle can also repair bikes. He asks for less than he may. The other way round, it does not work, because one day somebody will bring a car. What goes in is contravariant.

## Interview questions

- **L2. What are coupling and cohesion?** Coupling says how much two modules know about each other. Cohesion says how well the things inside of one module belong together. You want little of the first and much of the second, because then a change stays in one place.
- **L2. Explain SOLID.** Single responsibility: a module has one master who asks for changes. Open/closed: new things come in as new code, and the old code stays closed. Liskov substitution: whoever takes a place keeps its promises. Interface segregation: nobody depends on methods that he does not use. Dependency inversion: the important part and the detail both depend on an agreement.
- **L2. What does DRY mean, and when is it wrong?** Every piece of knowledge should have one home. It is wrong to merge two pieces of code that only look alike, but change for different reasons. Then two masters fight over one place, and the shared function fills up with switches.
- **L2. What is dependency injection? Do you need a framework for it?** An object gets its tools from outside, for example as arguments, and does not make them itself. So you can plug in something else, above all in tests. In most programs, a `main` function that plugs everything together is enough.
- **L2. What is the Law of Demeter?** A method should only talk to its immediate friends: itself, its arguments, and what it has made or owns. `a.b.c.do()` breaks it, because the caller must know how `b` is built inside. Chains on one kind of data, such as texts, are fine.
- **L3. What is the difference between dependency inversion and dependency injection?** Inversion is about the direction of the arrows: the detail depends on an agreement that belongs to the important part. Injection is a way to hand the detail over while the program runs. You often need the second to do the first, but you can also inject a concrete class, and invert nothing.
- **L3. Explain the Liskov substitution principle with an example.** A substitute may not ask for more, and may not give less. If a `Post` promises to deliver every text, an SMS class that cuts after 160 characters gives less, and one that refuses long texts asks for more. Both compile, and both break the callers.
- **L3. What is a contract test?** A set of tests that is written against the interface, and not against one class. Every implementation has to pass it, also the stand-ins that you use in other tests. So you can be sure that they really behave alike.
- **L3. How do you find hidden coupling in an old project?** Look into the history of Git. Files that often change in the same commit know something about each other, even if neither imports the other one. Then ask what it is: a name, a format, an order, a formula.
- **L3. How do you get rid of a circular import in Python?** Do not hide it by moving the import into a function. Look for the arrow that leads from something general to something special. Put an agreement in between, or move what both need into a third module.
- **L3. How do you recognise a wrong abstraction?** The function has several boolean parameters, and most callers use only one of the ways through it. Copy it back into its callers, delete in each of them what it does not need, and look again.
- **L3. What is the limit of the open/closed principle?** You can only be open in directions that you have thought of. A socket for new kinds of messages does not help you with a new field in the data. And every socket costs something, so build it when the second plug is there.
- **L4. Is a square a rectangle?** As long as nobody can change it, yes. If a rectangle has setters for width and height, a square cannot keep the promise that one of them leaves the other alone. Subtypes are about behaviour, and not about definitions.
- **L4. What do covariant, contravariant and invariant mean?** If a bike is a vehicle, then a read-only sequence of bikes is a sequence of vehicles (covariant). A function that takes any vehicle can be used where one for bikes is wanted (contravariant). A list, which can be read and written, must have exactly the right type (invariant).
- **L4. When do you build something in advance?** If the probability that somebody needs it is larger than one divided by how many times as expensive it will be later. With clean code and tests, waiting is usually cheaper. Interfaces for strangers, data that you do not store, and secrets are the exceptions.
- **L4. Are the SOLID principles proved?** Only partly. An experiment with data scientists found that they make code easier to understand. Studies of real projects show that many dependencies never carry a change. The principles are good questions for a design, and they contradict each other in practice.

## Further reading

- **L2.** [On the Criteria To Be Used in Decomposing Systems into Modules](https://www.cs.lafayette.edu/~gexia/cs301/resources/parnas.html) by David Parnas, 1972. Six pages, and still the best text about the question where to cut.
- **L2.** [The Single Responsibility Principle](https://blog.cleancoder.com/uncle-bob/2014/05/08/SingleReponsibilityPrinciple.html) by Robert Martin. Here you can read in his own words that it is about people, and not about small classes.
- **L2–L3.** [A conversation about DRY](https://www.artima.com/articles/orthogonality-and-the-dry-principle) with Andy Hunt and Dave Thomas, the authors of *The Pragmatic Programmer*.
- **L3.** [The Wrong Abstraction](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction) by Sandi Metz, about the function that wants to please everybody.
- **L3.** [Yagni](https://martinfowler.com/bliki/Yagni.html) by Martin Fowler, with the four costs of building something too early.
- **L3.** [The Law of Demeter](https://www2.ccs.neu.edu/research/demeter/demeter-method/LawOfDemeter/general-formulation.html) on the page of the project that gave it its name.
- **L3.** [Software Change Dynamics](https://doi.org/10.1145/1595696.1595739) by Markus Geipel and Frank Schweitzer looks at 35 Java projects, and asks which arrows really carry changes.
- **L4.** [A Behavioral Notion of Subtyping](https://www.cs.columbia.edu/~wing/publications/LiskovWing94.pdf) by Barbara Liskov and Jeannette Wing, with all rules and their proofs.
- **L4.** [Exploring the Structure of Complex Software Designs](https://www.hbs.edu/ris/Publication%20Files/05-016.pdf) by Alan MacCormack, John Rusnak and Carliss Baldwin compares Linux with Mozilla, before and after its big tidying up.

You now know what makes a cut a good one. But many cuts come back again and again: an adapter between a plug and a socket that do not fit, a box around a box, somebody who wants to be told when something happens. In 1994, four authors gave names to twenty-three of them, and since then, programmers all over the world have had the same words for them. In Python, some of these patterns are only a function that you hand over, and in Rust, some are only an `enum`. Which of them do you still need today? This is the next chapter: design patterns (5.4).

---

[Contents](../README.md) · [Part V](README.md) · [← 5.2 Clean code](02-clean-code.md) · [5.4 Design patterns →](04-design-patterns.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
