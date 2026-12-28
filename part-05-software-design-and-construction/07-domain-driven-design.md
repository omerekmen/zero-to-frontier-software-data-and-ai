# 5.7 Domain-driven design

[Contents](../README.md) · [Part V](README.md) · [← 5.6 Refactoring and legacy code](06-refactoring-and-legacy-code.md) · [5.8 Application architecture →](08-application-architecture.md) · [Code](code/)

In 2003, Germany and Switzerland were building a bridge across the Rhine, in the small town of Laufenburg. Each country built one half, and in the middle, both halves were to meet. But they did not fit. One of them was [54 centimetres](https://www.sciencedaily.com/releases/2013/10/131002103036.htm) higher than the other.

How can this happen to good engineers? In a plan, every height is given in metres above the sea. But there is no sea in Laufenburg. So the Germans measure from the North Sea, and [the Swiss from the Mediterranean](https://marine-digital.com/article_bridge_between_germany_and_switzerland). The same stone on the bank of the river has two heights, and one of the numbers is 27 centimetres larger.

Now comes the best part: **everybody knew this.** The 27 centimetres were a part of the calculation. But somebody had added them, and should have taken them away. So the difference did not become zero, but 54, and the German side [had to be lowered](https://www.thelocal.com/20100903/29599).

![Both numbers were right. Only the step from one to the other went wrong. Two drawings of a bridge. On the left, both halves are at the same height, which is 300.00 metres above the North Sea, and 300.27 metres above the Mediterranean. On the right, the German half is 54 centimetres higher than the Swiss one](images/07-1-both-numbers-were-right-only-the.png)

*Two drawings of a bridge. On the left, both halves are at the same height, which is 300.00 metres above the North Sea, and 300.27 metres above the Mediterranean. On the right, the German half is 54 centimetres higher than the Swiss one*

Who was wrong about the sea? Nobody. The people who measure the earth say it themselves: [*the* sea level does not exist](https://gibs.bkg.bund.de/geoid/en/dacherlaeuter_em.php). There is one for every country, and as long as you stay in this country, it is perfectly good. You only have to be careful at the border.

It is the same with the words in a company. At the end of the last chapter, Lena wanted to know what a ride is, and got three answers. This chapter is about programs for people who use the same words and mean different things. It is called **domain-driven design**, and one question will come back in every section: ***whose word is this, and what does it mean there?***

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L3 | The big idea, see for yourself, formal setup, by hand, code | Find the words of a company together with its people, tell values from entities, and write a small model that you can read aloud |
| L4 | + How it works inside, in practice, Rust, guarantees and limits | Guard a rule while many people change things at the same moment, choose the size of an aggregate, and say which rules need no guard at all |
| L5 | + The map of the company | Draw the borders between teams and programs, choose how they talk to each other, and decide where all this work is worth its price |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Classes, functions and modules | L3 |
| [5.1 Programming paradigms](01-programming-paradigms.md) | Values that nobody can change, and objects that guard their data | L3 |
| [5.3 Design principles](03-design-principles.md) | What changes together belongs together | L3 |
| [5.5 Testing software](05-testing-software.md) | Tests as sentences, and trying every order | L3 |
| [5.6 Refactoring and legacy code](06-refactoring-and-legacy-code.md) | The program in the cellar | L4 |
| [3.2 Getting and storing data](../part-03-data/02-getting-and-storing-data.md) | One table, and one `UPDATE` | L4 |
| [4.5 Concurrency](../part-04-how-software-works/05-concurrency.md) | Two people who look at the same moment | L4 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Enums, `match`, and who may borrow what | L4 |

This chapter begins with L3. If you have not written many programs yet, read chapters [5.2](02-clean-code.md) and [5.3](03-design-principles.md) first.

The programs were run with Python 3.15.2, pytest 9.2.0 and Rust 1.100.1 on Linux. Nothing here depends on the clock or on the machine. With the same versions, you get all numbers exactly as they stand here.

## [L3] The big idea

### On which floor does he live?

Lena’s cousin has moved to Chicago. *I live on the first floor*, he writes. In Lisbon, this is the floor above the shop. So on her first visit, Lena climbs the stairs, and rings at the door of a stranger. In the United States, the first floor is the one at the street.

Nobody has made a mistake. In every house, the word is clear. It only becomes dangerous when it travels. You do not need a law that makes all people in the world count their floors in the same way. You only have to know in which country you are.

### Three ideas

**Domain-driven design** uses this for programs. It has three ideas, and you will see them one after the other:

1. **One language.** The people who know the business and the people who write the program use the same words: when they talk, in the tests, and in the code. If Marta says *bill*, the class is called `Bill`, and not `InvoiceEntity`. This is called the **ubiquitous language**. *Ubiquitous* means that it is everywhere.
2. **Clear borders.** A word has one meaning only inside of a border. On the other side, it may have another one. Such a country is called a **bounded context**. And at the border stands an interpreter.
3. **A guard for every strict rule.** *There are never more guests in the car than seats.* Everything that this rule needs lives behind one door, and whoever wants to change something has to ask there. Such a group is called an **aggregate**.

| At the Rhine | In a company |
| --- | --- |
| Metres above the sea | A word such as *ride* or *customer* |
| A country with a zero of its own | A bounded context with a language of its own |
| 27 centimetres, and in which direction | The translation at the border |
| Somebody adds, and should have taken away | Somebody takes a number from the app, and puts it into the books |
| One sea level for the whole world | One class `Ride` for everybody. It sounds nice, and it is never ready |

### A model is not a photograph

The name comes from a book that Eric Evans wrote in 2003. The **domain** is what a program is about: taxis, a hospital, a bank. In most programs, Evans says, this is the hard part, and not the technology. So put your best work there.

The heart of such a program is a **model** of the domain. Think of the plan of a metro. It is wrong about nearly everything: the distances, the curves, the streets. And still, nobody would rather travel with a photograph of the city. The plan leaves out what you do not need, and shows what you do need very clearly. And look at the names on it. They are the same ones that stand on the walls of the stations.

## [L3] See for yourself

### How many rides were there on Friday?

On Monday morning, Maya needs a number for a talk with the bank: how many rides did we have on Friday? Three people answer, and all of them have looked at the same file (`friday.py`):

```text
       rides  average  bonus for
Maya   1,157     8.34  57 drivers   every tap on the button
Ben      940    10.27  54 drivers   every time that a guest gets into a car
Marta  1,127     8.57  62 drivers   every payment that has to come in
```

(No real person is in this file. Our dice have thrown the Friday.)

All three have counted correctly. But the word *ride* means something else for each of them. For Maya, a ride begins with a tap on the button. For Ben, who sits at the wheel, it begins when the door closes. And for Marta in the office, a ride is money. If four friends share a bill, she sees four of them.

The money in the file is always the same. But what does a ride cost on average, 8.34 euros or 10.27? And who gets the 5 euros for ten rides on a day: 57 drivers, or 54, or 62? Somebody will write this program one day. He will take one of the three meanings, and he will not even notice that there was a choice. There is no error, and no warning.

### One class for everybody

Many companies solve this with one class. Every team adds what it needs, and nobody dares to take anything away (`one.py`):

```python
@dataclass
class Ride:
    number: int
    guest: str
    phone: str
    pickup: str
    goal: str
    asked: int
    driver: int | None = None
    plate: str | None = None
    accepted: int | None = None
    got_in: int | None = None
    got_out: int | None = None
    km: float | None = None
    cancelled: int | None = None
    late: bool | None = None
    cents: int | None = None
    payers: int | None = None
    invoice: int | None = None
    paid: int | None = None
    rating: int | None = None
```

What does it mean if `cents` is empty? Is this ride still on its way? Did nobody come? Was it free? You have to know the whole story to understand one field. The program `empty.py` has tried every order of all actions, from the tap to the last star:

```text
19 fields, and 13 of them may be empty
8,192 patterns are possible
   14 patterns make sense
```

So this class can say 8,192 things, and 8,178 of them are nonsense.

Does this only happen in a small example? We have looked at a real program: [Saleor](https://github.com/saleor/saleor), an open shop system. Its class `Order` has 76 fields. We have counted which part of the program reads which of them (`shop.py`):

![Everybody needs another part of the order. Nine rows of dots over 38 fields. Taxes read 14 fields and payments 10, and only three dots stand under each other. Discounts read 11, plug-ins 11, and all others 8 or fewer](images/07-2-everybody-needs-another-part-of-the.png)

*Nine rows of dots over 38 fields. Taxes read 14 fields and payments 10, and only three dots stand under each other. Discounts read 11, plug-ins 11, and all others 8 or fewer*

The taxes need 14 fields, and the payments need 10. Only three of them are the same. And outside of its own home, nobody needs more than 14 of the 76. (Our program only sees places where the variable is called `order`, so there may be a few more.)

Nobody has done a bad job there. This is what happens to every important word. The order of the tax office and the order of the warehouse are two different things, and they have the same name.

### A sentence that this program cannot say

Now Maya has a wish: “From spring on, two strangers may share a ride, and each of them pays less. And if one of them cancels his ride, the ride of the other one goes on, of course.”

Read it once more. The word *ride* stands there three times, and it means two different things. The first ride is a car on its way through the city. The other two are what Ana and Carl have ordered. In the class `Ride`, all of this is one object. So `cancel(ride)` would throw both of them out of the car.

**If a wish is hard to say in the words of your program, a word is missing.**

## [L3] Formal setup

### The words

| Word | Meaning | At Rides |
| --- | --- | --- |
| **Domain** | What the program is about | Bringing people from one place to another |
| **Model** | A simple picture of it, with only what you need | Guests, trips, bills. The colour of the car is missing |
| **Ubiquitous language** | The words that everybody uses, in talks, tests and code | *request*, *trip*, *bill* |
| **Bounded context** | A border. Inside, every word has one meaning | Booking, driving, billing |
| **Entity** | A thing that stays the same, even if everything about it changes | Ana, who has a new telephone number |
| **Value object** | A thing that is only made of its properties | 5 euros, 4.2 kilometres, today |
| **Aggregate** | A group that shares a strict rule, behind one door | A trip with its seats and its guests |
| **Aggregate root** | The door. Only it may be asked | The trip |
| **Invariant** | A rule that has to be true at every moment | Never more guests than seats |
| **Repository** | A shelf for whole aggregates | You take a trip from it, and put it back |
| **Domain event** | Something that has happened, and that others want to know | *A guest has got out* |

### A ten-euro note

Lend a friend ten euros. Next week, he gives you ten euros back. Is it the same note? You do not know, and you do not care. For you, money is a **value**. Two notes of ten euros are equal, and each of them is as good as the other.

But every note has a number. For the central bank, it is not *ten euros*, but *this* note. It was printed on a certain day, it travels through the country, and one day it will be destroyed. For the bank, a note is an **entity**.

So you cannot see in a thing which of the two it is. You have to ask who is looking. And there is a simple question that helps: ***if two of them look exactly the same, do I have one thing or two?*** Two guests may be called Ana Silva, and have the same birthday. They are still two. Two prices of 7.24 euros are one price.

In a program, you notice the difference at once. Values are never changed. If you need another one, you make a new one. Entities have a number, and whoever compares them only compares the numbers.

### A box of eggs

In the supermarket, nobody sells you one egg. You take the whole box from the shelf, open it, look whether all eggs are whole, and close it again. The box knows its rule: six places, and one egg in each of them. Nobody can put in a seventh one, because then it does not close.

This is an aggregate. The eggs are inside, and the only way to them is the lid. This is the **root**. On the shelf, there are only whole boxes, and this is the **repository**. And on your shopping list, there is no box. There is only the word *eggs*. An aggregate does not contain another one. It only knows its number.

## [L3] Worked example by hand

### One thing, or two?

Take a pencil. For each of these six things, ask: is it a value or an entity? And who might see it differently?

|  | For one person | For another one |
| --- | --- | --- |
| A ten-euro note | For Ana: a value | For the central bank: an entity with a number |
| A seat | For Ben: a value. *Two seats are free* | For a theatre: an entity. *Row 5, seat 12* belongs to one person |
| An address | For Ben: a value. He only wants to get there | For the town hall: an entity. If the street gets a new name, the house is still the same |
| A car | For Ana: a value. *A car is coming* | For the garage: an entity with a plate and a long history |
| 4.2 kilometres | A value | A value, too |
| A guest | For Maya: an entity | For the statistics: only a number more or less |

In most of the rows, the two answers are different, and both are right. This is why you decide it anew in every context.

### Which things belong together?

Now the harder question. Which things need a common guard? Here are nine rules of Rides. The things that they speak about are printed in italics:

1. There are never more *guests* in a car than *seats*.
2. Every *stop* belongs to a *guest*.
3. The *parts* of a bill add up to its *amount*.
4. Nobody pays the same *part* twice. So we have to know the *payments*.
5. A *request* has at most one driver.
6. Ten *trips today* bring a driver a *bonus*.
7. The number of *trips today* goes up when the last *guest* has got out.
8. The *screen* on Maya’s wall shows all *payments*.
9. And it shows all trips with their *guests*.

Write down the ten things. Then draw a line between two of them if a rule needs both.

What do you get? One big island with nine things, and next to it the request. In a program, this would mean: while Carl gets into a car, nobody in the whole city can pay. Everybody is waiting at the same door.

So go back to the rules, and ask Maya about each of them: ***does this have to be true at every moment, or is it enough if it is true a little later?*** Her screen may be a minute old. And the bonus is only worked out at night, so rule 7 has time, too. Three lines become dashed, and the big island falls apart:

![Strict rules glue things together. Every island is one aggregate. Ten things as dots, with lines between them. On the left, eight lines connect nine of them to one big island, and only the request stands alone. On the right, three of the lines are dashed, and there are four islands: seats, guests and stops; trips today and bonus; payments, parts and amount; and the request](images/07-3-strict-rules-glue-things-together-every.png)

*Ten things as dots, with lines between them. On the left, eight lines connect nine of them to one big island, and only the request stands alone. On the right, three of the lines are dashed, and there are four islands: seats, guests and stops; trips today and bonus; payments, parts and amount; and the request*

The program `islands.py` says the same:

```text
if three of them may be late:
  amount, parts, payments
  guests, seats, stops
  bonus, trips today
  request
```

These four islands are your aggregates. And look at what has decided this. You cannot see in a list of things which of them belong together. **Aggregates do not come from things. They come from rules.**

What if Maya is not sure? Eric Evans has [a good question](https://www.dddcommunity.org/wp-content/uploads/files/pdf_articles/Vernon_2011_2.pdf) for this. Whose job is it to make the rule true? If it is the job of the person who is pressing the button right now, it should be true at once. If somebody else looks after it, or a program at night, it may be late.

## [L3] Code: a model that you can read aloud

### A roll of paper

Lena hangs a long roll of paper on the wall, and puts a pile of orange notes on the table. She has invited everybody who knows something: Maya, Ben and Marta. There is only one rule. On every note stands something that **has happened**, as a short sentence. *The guest has got in.* Not *save ride*, and not *the table of rides*. Everybody writes, and everybody puts the notes on the wall. Time runs from left to right.

Such a meeting is called **event storming**. Alberto Brandolini [described it in 2013](https://ziobrando.blogspot.com/2013/11/introducing-event-storming.html), with a roll of paper from a furniture shop. The notes are the **domain events**.

![Where the word changes, there is a border. A roll of paper with six orange notes from left to right: the guest has asked for a car, a driver has accepted, the guest has got in, the guest has got out, a bill has been written, the bill has been paid. Two dashed borders cut the roll into request, trip and bill](images/07-4-where-the-word-changes-there-is.png)

*A roll of paper with six orange notes from left to right: the guest has asked for a car, a driver has accepted, the guest has got in, the guest has got out, a bill has been written, the bill has been paid. Two dashed borders cut the roll into request, trip and bill*

After an hour, forty notes hang there. But the treasure does not stand on the notes. It is in the questions between them. *And if nobody accepts? And if four friends share the bill?* Then Ben says: “And what do you call it when I drive there, and nobody stands in the street?” Everybody is silent. There has never been a word for it, and so nobody has ever counted it. On our Friday, it has happened 104 times.

Now Lena asks the three of them to show on the wall where a ride begins, and where it ends. And suddenly, everybody sees it. There are three rides on this paper. Nobody has to win now. They only need three words:

| Word | It begins | It ends |
| --- | --- | --- |
| **Request** | When a guest taps the button | When a driver takes it, or the guest cancels |
| **Trip** | When the driver sets off | When the last guest has got out |
| **Bill** | When a guest has got out, or has cancelled too late | When all parts are paid |

And *ride*? In the office, nobody uses this word any more. In the app, it may stay. The guests have a language of their own.

### Values first

Begin with the smallest things. Money is a value (`three/money.py`):

```python
@dataclass(frozen=True)
class Money:
    cents: int
    currency: str = "EUR"

    def __add__(self, other: Self) -> Self:
        if other.currency != self.currency:
            raise OtherCurrency(f"{self} and {other}")
        return type(self)(self.cents + other.cents, self.currency)
```

`frozen=True` means that nobody can change it. Two amounts with the same cents are equal, because a dataclass compares its fields. And this value watches over a rule of its own: nobody can add euros and francs. In Laufenburg, both lie in the same drawer. Whoever wants to add them needs a rate, and has to say where it comes from.

Such small types cost you ten lines, and they are used everywhere. Nobody can give kilometres to a function that wants `Money`.

### Then the things that live

A request is an entity. It has a number, and it goes through a small life (`three/booking.py`):

```python
    def accept(self, driver: int, promised: datetime) -> RequestAccepted:
        if self.driver or self.cancelled:
            raise NotPossible("somebody was faster, or the guest has gone")
        self.driver, self.promised = driver, promised
        return RequestAccepted(self.number, driver, self.shared)
```

```python
    def cancel(self, now: datetime) -> RequestCancelled:
        if self.cancelled:
            raise NotPossible("this request has already been cancelled")
        self.cancelled = True
        return RequestCancelled(self.number, self.driver, self.costs_something(now))

    def costs_something(self, now: datetime) -> bool:
        """Not in the first five minutes, and not if the driver is very late."""
        if self.promised is None:
            return False
        return now > self.asked + FREE and now <= self.promised + PATIENCE
```

Read it slowly. There is hardly a word in it that Maya does not know. And nobody changes a field from outside. You do not write `request.cancelled = True`. You say `request.cancel(now)`, and the request knows its own rule. It gives you back what has happened: `RequestCancelled`. This is one of the orange notes.

### Read it aloud

In chapter [5.5](05-testing-software.md), the name of a test was a sentence. Now somebody listens to it. The program `aloud.py` only prints the names of the tests:

```text
A request has only one driver.
Whoever cancels in the first five minutes pays nothing.
Whoever cancels later pays 4 euros.
But if the driver is more than ten minutes late it costs nothing.
A driver has only one trip at a time.
Nobody has to sit next to a stranger.
```

Lena reads them to Maya. After every sentence, Maya says *yes*, or she says *stop*.

The fourth sentence has a story, and it is a true one. When we wrote this chapter, it was missing. We had forgotten one half of the rule of chapter [5.5](05-testing-software.md), and after exactly five minutes, our program already wanted money. All tests were green. Of course they were, because the same person had written the program and the tests. We only noticed it when we wanted to read the names aloud.

**A test only knows what its author knows. But a sentence can be heard by somebody who knows more.**

## [L3] Code: two strangers in one car

### Now you can say it

Here is Maya’s wish once more, with the new words: *Two guests may share a trip. If Carl cancels his request, Ana’s trip goes on, and each of them gets a bill of their own.*

Nobody can misunderstand this sentence. And it even tells you where the work is. A request stays a request, and a bill stays a bill. Only the trip has to learn something. So far, it had one guest, and now, it may have several.

![Two requests, one trip, two bills. Three contexts side by side. In booking, there are Ana’s request and Carl’s request. In driving, there is one trip with four seats. In billing, there are two bills: 5.07 euros for a trip, and 4.00 euros for a late no. Only arrows with news go from one context to the next](images/07-5-two-requests-one-trip-two-bills.png)

*Three contexts side by side. In booking, there are Ana’s request and Carl’s request. In driving, there is one trip with four seats. In billing, there are two bills: 5.07 euros for a trip, and 4.00 euros for a late no. Only arrows with news go from one context to the next*

This brings a new strict rule: *never more guests than seats*. So the trip becomes an aggregate, and guards its seats (`three/driving.py`):

```python
    def __init__(self, driver: int, *, shared: bool = False, seats: int = 4):
        self.driver, self.shared, self.seats = driver, shared, seats
        self.expected: set[int] = set()  # their requests: these guests will get in
        self.on_board: set[int] = set()
        self.arrived: list[int] = []

    def take(self, request: int, *, shared: bool = False) -> None:
        """Keeps a seat for a guest."""
        guests = self.expected | self.on_board
        if request in guests:
            return  # the same news has come twice
        if guests and not (self.shared and shared):
            raise NotPossible("somebody does not want to share the car")
        if len(guests) == self.seats:
            raise NotPossible("the car is full")
        self.expected.add(request)
```

The two sets are the eggs, and the methods are the lid. Whoever wants a seat has to ask the trip. And look at what is inside of these sets. There are no guests with names and telephone numbers, but only the numbers of their requests. A trip does not contain requests. It only knows which ones belong to it.

### Only news crosses the border

How does billing learn that Ana has got out? The trip does not know what a bill is. It only says what has happened: `GuestGotOut`. In the office sits an interpreter, who knows the words of all three contexts. He has no rules of his own. He only translates (`three/office.py`):

```python
        match news:
            case booking.RequestAccepted(request, driver, shared):
                try:
                    self.trip_of(driver, shared=shared).take(request, shared=shared)
                except driving.NotPossible:
                    self.requests[request].reopen()
                    raise
            case booking.RequestCancelled(request, driver, late):
                if driver and self.trips[driver][-1].does_not_come(request) and late:
                    self.write_bill(request, "a late no", billing.LATE_NO)
            case driving.GuestGotOut(request):
                self.write_bill(request, "a trip", self.requests[request].price)
```

These are three sentences. *Whenever a driver has accepted a request, his trip takes the guest. Whenever a guest has cancelled, the seat is free again, and if it was late, there is a bill. Whenever a guest has got out, there is a bill for the trip.*

Look at the `except`, too. Booking has already said yes, and then the car is full. For a short moment, two contexts have different opinions. If you draw borders, this will happen, and you cannot forbid it. So you have to decide what comes next. Here, the request is open again, and another driver may come.

### An evening for two

The program `share.py` plays Maya’s sentence:

```text
Ana pays 5.07 EUR, and alone 7.24 EUR
Carl pays 6.93 EUR, and alone 9.90 EUR
one trip, and 2 guests are expected
Carl cancels. In the car: ['Ana']
Carl gets a bill for a late no: 4.00 EUR
Ana gets a bill for a trip: 5.07 EUR
```

What has the wish cost? The folder `before/` contains the three contexts as they were. The program `wish.py` compares them, line by line:

```text
             lines  gone  new
booking         62     5   10
driving         39    14   33
office          45    10    7
billing         33     0    0
```

Most of the work is in the one place where something has really changed. Billing has not even noticed it. It has never known how many people sit in a car, so it cannot be wrong about it.

### And the bank?

Maya still needs her number. But now, nobody can ask this program how many rides there were on Friday. It would ask back: requests, trips or bills? The program `replay.py` plays the same Friday once more, with the new words:

```text
 1,157 requests
   940 trips, and 104 times a driver set off for nothing
   981 bills with 1,127 parts
```

These are the three numbers from the beginning. Nothing has changed about them. But now, each of them has a name.

## [L4] How it works inside: who guards the last seat?

### Two guests, and one moment

Three seats are taken. Ana and Carl both want the fourth one, and they tap at the same moment. If there is only one program, this is easy. It serves one after the other, and the second one hears *the car is full*.

But ten copies of this program are running, on several computers. Each of them takes the trip from the shelf, looks into it, and puts it back. Between looking and writing, there is a tiny gap. You know it from chapter [4.5](../part-04-how-software-works/05-concurrency.md). The program `seat.py` tries every order in which the steps can happen:

```text
2 guests want the last seat
  look, then write     4 of    6 orders are wrong
  look, then + 1       4 of    6 orders are wrong
  with a version       0 of    6 orders are wrong
3 guests want the last seat
  look, then write    72 of   90 orders are wrong
  look, then + 1      72 of   90 orders are wrong
  with a version       0 of  198 orders are wrong
```

*Wrong* means that more people have been promised a seat than there are seats. The second line is interesting. Here, the database adds the one guest itself, so that no guest gets lost. It does not help. *Is there a seat?* and *then I take it* belong together, and there is still a gap between them.

### A number on the box

The third line needs only one little thing. Every box on the shelf has a **version number**. Whoever puts a box back says which number he has seen. If there is another number now, somebody was faster, and the shelf does not take the box:

![Both have looked at version 7. Only the first one may put the box back. Two lines of time with the shelf between them. Ana and Carl both take version 7. Ana puts her box back first, and now version 8 stands on the shelf. When Carl wants to put back his box, version 7 has gone, and the shelf says no. He takes version 8, and sees that the car is full](images/07-6-both-have-looked-at-version-7.png)

*Two lines of time with the shelf between them. Ana and Carl both take version 7. Ana puts her box back first, and now version 8 stands on the shelf. When Carl wants to put back his box, version 7 has gone, and the shelf says no. He takes version 8, and sees that the car is full*

For the database, this is a single command (`shelf.py`):

```python
    def put(self, number: int, trip: Trip, version: int) -> None:
        with self.db:
            changed = self.db.execute(
                "UPDATE trips SET trip = ?, version = version + 1"
                " WHERE number = ? AND version = ?",
                (pack(trip), number, version),
            ).rowcount
        if not changed:
            raise SomebodyWasFaster(number)
```

This is called **optimistic locking**. You hope that nobody disturbs you, and only look at the end. In chapter [3.8](../part-03-data/08-data-at-scale.md), two jobs have written into the same table in this way.

It works because the whole trip has *one* number. If the guests and the seats had a number each, Ana could change one of them, and Carl the other, and nobody would notice that the rule is broken. So keep in mind: **one aggregate, one version, one transaction.**

### The shelf knows only whole boxes

A repository has very few methods. This is everything that the rest of the program knows about it:

```python
class Trips(Protocol):
    """What the rest of the program knows about a shelf."""

    def add(self, number: int, trip: Trip) -> None: ...
    def get(self, number: int) -> tuple[Trip, int]: ...
    def put(self, number: int, trip: Trip, version: int) -> None: ...
```

There are two such shelves in our program. One of them keeps the trips in memory, and is good for tests. The other one keeps them in a database. Both have to pass the same tests, as in chapter [5.5](05-testing-software.md). There is no shelf for single guests or for single seats. If there were one, somebody could take an egg without opening the box.

### How large may a box be?

If boxes are so good, why not put the whole city into a single one? Then every rule would be easy.

The price is that people disturb each other. Let us say that 50 milliseconds pass between looking and writing. Whoever was too slow has to look again. How often does a guest have to try on average? The program `crowd.py` throws the dice for ten minutes:

![The more people share one box, the sooner everybody waits. Three curves over the number of requests per second. With one box for the whole city, the curve rises early: 2 tries at 10 requests, nearly 4 at 15, and no end at 20. With one box for each of ten districts, there are 2 tries at 100 requests. With one box for each of 300 cars, the curve stays flat at 1](images/07-7-the-more-people-share-one-box.png)

*Three curves over the number of requests per second. With one box for the whole city, the curve rises early: 2 tries at 10 requests, nearly 4 at 15, and no end at 20. With one box for each of ten districts, there are 2 tries at 100 requests. With one box for each of 300 cars, the curve stays flat at 1*

On a quiet morning, one box for the whole city is fine. With 10 requests per second, everybody already needs two tries. With 19, it is 22. And at 20, it is over: one box can only be changed 20 times in a second, if each change takes 50 milliseconds. A larger computer does not help, because all of them are waiting for the same box. This will happen on New Year’s Eve, and never in a test.

The curves follow a short formula. Let λ be the number of requests per second, d the time between looking and writing, and n the number of boxes. Then the **load** is the part of the time in which a box is in somebody’s hands, and the average number of tries depends only on it:

```math
\text{load} = \frac{\lambda \cdot d}{n} \qquad \text{tries} = \frac{1}{1 - \text{load}}
```

The reason is simple. In every 50 milliseconds, only one can win. So the load is also the chance that somebody disturbs you. (In chapter [4.10](../part-04-how-software-works/10-what-a-server-is.md), the same fraction told you how busy a server is.)

With one box for each car, the load is tiny, and even 200 requests per second need only 1.03 tries. So an aggregate should be **as large as its strict rules need, and not one egg larger**.

Vaughn Vernon has put this into [four rules](https://dddcommunity.org/wp-content/uploads/files/pdf_articles/Vernon_2011_1.pdf). Guard the real invariants. Keep aggregates small. Let them know each other only by their numbers. And if a change has to go further than one aggregate, let the others follow a little later.

### When the news comes late

Between two aggregates, there is no common number and no common door. There is only news. And news needs time, and sometimes, it comes twice.

Ana cancels at the very moment when she gets into the car. What does she have to pay? The program `moment.py` mixes her tap and its news with the trip and its news, in all 35 ways:

```text
35 orders. She should pay 7.24 for a trip, or 4.00 for a late no
two judges  4 orders are right. The most that she pays: 22.48
one judge  35 orders are right. The most that she pays: 7.24
```

In the first version, billing believed everybody. A late *no* brought a bill, and a trip brought one, too. And because every piece of news came twice, there were four of them. For a short trip through the city, Ana would have paid 22.48 euros.

In the second version, there is one judge: the trip. Either Ana sits in the car, or her seat is free again. Both cannot be true, because one aggregate guards both. This is why `does_not_come` gives an answer, and why the office asks for it before it writes a bill. And if the same news comes once more, there is a bill already, and nothing happens.

**If a question may have only one answer, let only one aggregate give it.** How news gets from one computer to the next without getting lost is the subject of chapter 6.12.

## [L4] How it works inside: a program that listens to words

### One word may have many homes

Is it dangerous if two classes have the same name? Look at a program that you use every day, the standard library of Python (`names.py`):

```text
669 files, 1,609 class names, 80 with several homes
Error     9  concurrent configparser copy ftplib mailbox shutil wave webbrowser xmlrpc
Event     5  _pyrepl asyncio multiprocessing threading tkinter
Message   4  email importlib mailbox tkinter
Protocol  2  asyncio typing
Generator 2  _collections_abc email
```

In `asyncio`, a `Protocol` says how two computers talk to each other. In `typing`, it says what an object must be able to do. In `tkinter`, an `Event` is a click with the mouse, and in `threading`, it is a flag for which others are waiting. Nobody is confused, because every word has a home. You write `asyncio.Protocol` or `typing.Protocol`, and everything is clear.

So you do not need long names such as `BillingGuestEntity`. The package is the border. In our program, `booking`, `driving` and `billing` each have a `NotPossible` of their own, and nobody has ever mixed them up.

### A dictionary for everybody

A language needs a dictionary. Ours is a file next to the code, and it is so simple that Maya can read it (`dictionary.toml`). This is a part of it:

```toml
[booking]
request = "what a guest wishes, from the tap on the button until a driver takes it"
guest = "somebody who wants to go somewhere"
```

```toml
[driving]
trip = "one way of a car through the city, from the first guest to the last"
driver = "whoever sits at the wheel. Has one trip at a time"
request = "only a number: which guest is it?"
guest = "somebody who has a seat"
```

The word *request* stands there twice. In booking, it is a whole story. In driving, it is only a number. This is no mistake. This is why there are two pages.

At the end, there is a list of false friends. These words sound right, and mean something else here:

```toml
driving = { ride = "trip", passenger = "guest", cancel = "does not come" }
```

### And a program that reads it

Now a machine can listen to us. The program `words.py` takes all names out of a context: classes, functions, arguments and fields. Then it cuts them into words, and looks up every single one:

```python
def split(name: str) -> list[str]:
    """RequestAccepted and request_accepted become the same two words."""
    return re.findall(r"[a-z]+", re.sub(r"([A-Z][a-z])", r"_\1", name).lower())
```

Our three contexts speak their language:

```text
booking  25 names, 0 remarks
driving  18 names, 0 remarks
billing  14 names, 0 remarks
```

Then Oscar comes, who is new in this team. For driving, he has written the function `cancel_ride(passenger, price)`:

```text
driving, line 2: 'cancel' in cancel_ride: say 'does not come'
driving, line 2: 'ride' in cancel_ride: say 'trip'
driving, line 2: 'passenger' in passenger: say 'guest'
driving, line 2: 'price' in price: a word of booking
```

The last remark is the best one. It is not about a nicer word. It says that Oscar is building something in driving that belongs to booking. **A foreign word is often the first sign that somebody is crossing a border.**

This check is one of our tests, so it runs after every change. A new word is not forbidden. It only needs an entry in the dictionary, and before you write one, you have to talk to somebody. This is the whole purpose.

The tool has about 70 lines, and it is rough. It cannot tell whether a name is a good one. But it never gets tired. And your dictionary has a second reader. A coding assistant has learned its words from the whole world, where people say *customer*, *order* and *booking*. If you give it your dictionary, it says *guest* and *request* (more about this in chapter [5.13](13-ai-assisted-software-development.md)).

## [L4] In practice

### How to begin

1. **Listen before you write.** Spend an hour at the wall with the people who do the work every day. Write down their sentences, and not the tables that you will need.
2. **Look for the words that make them argue.** This is where the borders are.
3. **Write a dictionary.** For the beginning, twenty words are enough.
4. **Start with the values.** Money, distances, the number of a request. They are cheap, and they help at once.
5. **Write the strict rules as tests**, and read them aloud.
6. **Then build one aggregate.** Take the one with the most important rule. One, and not ten.

### Where do the files live?

| A folder for every kind of class | A folder for every context |
| --- | --- |
| `models/`, `services/`, `repositories/`, `events/` | `booking/`, `driving/`, `billing/` |
| For one wish, you open all of them | For one wish, you usually open one |
| It tells you which patterns somebody has used | It tells you what the company does |

Take the right side. And let a test watch the borders. In our program, `booking`, `driving` and `billing` may not import each other. Only `Money` is used on two sides, in booking and in billing. Such a common piece is called a **shared kernel**. Keep it very small, because whoever changes it has to ask everybody.

### An old program speaks an old language

In the cellar of Rides runs the program from chapter [5.6](06-refactoring-and-legacy-code.md). It only knows one word: a line with a driver, a way of paying, and a price. Does it have to learn what a trip is? No. Does the new program have to say *ride* again? No, either. At the door stands an interpreter (`interpreter.py`):

```python
def for_the_cellar(office: Office) -> list[str]:
    """In the cellar, a ride is one line: driver;card;cents. For us, this is a trip."""
    lines = []
    for driver, trips in office.trips.items():
        for trip in trips:
            if trip.arrived:
                bills = [office.bills[request] for request in trip.arrived]
                cents = sum(bill.amount.cents for bill in bills)
                lines.append(f"{driver};card;{cents}")
    return lines
```

```text
940 lines for the cellar: 87;card;781  87;card;724  87;card;743  ...
the cellar pays 88 drivers: SUM;788994
```

Ten lines, and two programs understand each other that are nine years apart. This is called an **anti-corruption layer**. Foreign words stay outside of the door.

The function also shows where translating is hard. Since Maya’s wish, two guests may sit in one car. Is this one ride for the cellar, or two? There, ten rides on a day bring a bonus, so it does matter. The interpreter has to know what *the cellar* means by a ride. There, it is one car on its way, and so he adds up the bills of all guests. Somebody has to ask this question. If nobody does, you get the 54 centimetres.

This is also the best way to begin if you already have a large old program. Do not clean it up. Build one small context next to it, with a clean language, and put an interpreter between them.

### What about the database?

The easiest way is one row for each box. Our `SqliteTrips` writes the whole trip as JSON into one field, next to its version. With ordinary tables, it works as well. Then one `get` reads from several tables, and one `put` writes into all of them in a single transaction.

But do not let the tables decide what your classes look like. Many tools that turn tables into objects, the so-called ORMs, want exactly this: a class for each table, and every field open to everybody. Leave them behind the shelf.

And not every question needs a box. *Show me all trips of today, sorted by time* changes nothing, so no rule can break. Ask the database directly (more about this in chapter [5.8](08-application-architecture.md)).

### What goes wrong

| Mistake | How you notice it | What helps |
| --- | --- | --- |
| **Empty shells.** The classes only have fields, and all rules live in a `RideManager` | The same check stands in ten places | Move every rule to the data that it guards. Martin Fowler has called this an [anemic domain model](https://www.martinfowler.com/bliki/AnemicDomainModel.html) |
| **Aggregates made of things** | *A guest has trips, so `Guest` contains a list of trips.* After a year, it takes seconds to load a guest | Ask for the strict rule. Here, there is none, so numbers are enough |
| **A shelf for every table** | A `SeatRepository` | Shelves are only for whole boxes |
| **News that gives orders** | `WriteBillNow` | News is always in the past: *a guest has got out*. The receiver decides what to do |
| **One language for the whole company** | Ten people sit in a room, and look for *the* definition of a customer | Draw a border |
| **Only the patterns** | Forty classes are called `Entity`, `Factory` or `Repository`, and nobody has ever talked to Marta | Begin again at the wall |

Be most afraid of the last one. Without the talks, all the rest is only ceremony.

### And when should you not do it?

A list of the coffee cups in the office needs no aggregate. If a program only puts forms into tables, and shows them again, there is no rule to guard. For two or three simple rules, a few functions are enough. And if nobody will talk to you who knows the work, no pattern can help you.

So take what you need. The words and the borders are nearly always worth it, because they only cost a few good talks. The guards are worth it where strict rules are.

## [L4] Rust: a compiler that knows the model

Much of what Python leaves to our discipline, Rust writes into the types. The crate `rides` has the same contexts and the same rules, and it finds the same three numbers for our Friday:

```text
1157 requests
940 trips, and 104 times a driver set off for nothing
981 bills with 1127 parts
```

### Every number has a type of its own

In our Python model, request 1 and driver 8 are both an `int`. If you swap them, the wrong person gets a car. In Rust, each of them is a small type (`refused/numbers.rs`):

```rust
struct RequestId(u32);
struct DriverId(u32);

fn accept(request: RequestId, driver: DriverId) {
    println!("driver {} comes for request {}", driver.0, request.0);
}

fn main() {
    let (ana, ben) = (RequestId(1), DriverId(8));
    accept(ben, ana);
}
```

```text
error[E0308]: arguments to this function are incorrect
...
help: swap these arguments
```

### Is it a value or an entity?

You see it in the line above the type. `Money` has `derive(Clone, Copy, Debug, PartialEq, Eq, Hash)`. You may copy it as often as you like, and two of them are equal if their content is equal. `Trip` only has `derive(Debug)`. It cannot be copied, because there is only one of it. And the question whether two trips have the same content does not even compile.

### A state that cannot lie

In Python, a request has three fields that belong together: the driver, the promised time, and whether it has been cancelled. A driver without a promised time makes no sense, but Python lets you write it. In Rust, all of this is a single field:

```rust
enum State {
    Open,
    Accepted { driver: DriverId, promised: u32 },
    Cancelled,
}
```

There is no driver without a time, and no time without a driver. This is the thought from chapter [5.1](01-programming-paradigms.md): nonsense cannot be written down. And a rule that nobody can break needs no test.

### The last seat, inside of one program

Ana and Carl both want to change the same trip (`refused/two_hands.rs`):

```text
error[E0499]: cannot borrow `trip` as mutable more than once at a time
```

Whoever changes a trip holds it in his hand, and there is only one such hand at a time. So inside of one program, the compiler guards the last seat. But this ends at the border of the program. Ten copies of it, on ten computers, know nothing about each other. There, you still need the number on the box.

### A new kind of news is a question to everybody

Somebody adds `GuestForgotUmbrella` to the list of news, and billing does not know it:

```text
error[E0004]: non-exhaustive patterns: `News::GuestForgotUmbrella` not covered
```

Does a forgotten umbrella cost anything? The compiler cannot know this. But it makes sure that somebody gives an answer, in every context that listens to the news.

Python can do this as well, if you ask for it. With `mypy --strict`, our office would get no remark, because its method `tell` returns nothing. With the additional switch `--enable-error-code exhaustive-match`, mypy looks at every `match`.

### What the compiler does not see

It does not know whether *trip* is the right word. And inside of one crate, the borders between the modules are thin. In our crate, booking and driving know the types of each other’s numbers, and nobody stops you from importing more. If a border has to be strict, make a crate out of every context. Then `Cargo.toml` says who may know whom.

## [L4] Guarantees and limits: which rules need a guard?

### Two changes, and nobody knows of the other

A guard is expensive. Whoever has to ask him must wait. And if nobody can reach him, nothing goes on. So before you build one, find out whether your rule needs it at all.

The test is simple. Two people change something at the same time, and neither of them knows of the other. Each change alone keeps the rule. Then both are put together. ***Is the rule still true?*** The program `guard.py` tries all small cases, and if a pair breaks the rule, it shows you the smallest one:

```text
GUARD never more than 4 guests in a car
         Ana, Carl, Dana | + Eva | + Finn
GUARD a driver has one trip at a time
         nothing yet | + trip 1 | + trip 2
GUARD a wallet never goes below zero, and money goes out
         10 in | + 10 out | + another 10 out
free  a wallet never goes below zero, and money only comes in
free  every rating has one to five stars
GUARD no two bills have the same number: 1, 2, 3 ...
         nothing yet | + Marta writes 1 | + Lena writes 1
free  the same, but Marta has the even numbers, and Lena the odd ones
free  every bill has a trip, and nothing is deleted
GUARD every bill has a trip, and trips may be deleted
         trip 1 | - trip 1 | + bill 1
```

Look at the first rule. Three guests have a seat. Somewhere, Eva becomes the fourth one, and somewhere else, so does Finn. Both are allowed. But together, there are five.

And the ratings? Five stars stay five stars, whatever the others write. Every phone can check this rule alone, even in a tunnel.

This is more than a rule of thumb. Peter Bailis and others [proved it in 2014](https://arxiv.org/pdf/1402.2237). Two people begin with the same data, and make D₁ and D₂ out of it. The sign ⊔ means *put together*. For a rule I, the question is whether this is always true:

```math
I(D_1) \;\text{ and }\; I(D_2) \quad\Rightarrow\quad I(D_1 \sqcup D_2)
```

If it is, nobody ever has to wait. If it is not, there is no trick in the world with which everybody can answer at once, and the rule is still true when all of it comes together. The authors have used this for a well-known test with the database of a shop. They asked for a guard only where a rule needs one, and on 200 servers, it was up to 25 times as fast as before.

### How to need fewer guards

If a rule needs a guard, you can sometimes find another rule that does not:

| Trick | Example |
| --- | --- |
| Give everybody a share in advance | Marta has the even numbers, and Lena the odd ones. Or ten shops sell 1,000 tickets, and each of them gets 100 |
| Write down what has happened, and not the result | Not *12 euros in the wallet*, but *10 in, 2 in*. Two new lines never overwrite each other |
| Never delete | A wrong bill gets a second one that takes it back. Marta does it like this anyway |
| Allow it, and make it good again | An airline sells more seats than there are, and pays whoever has to wait |

The last one is not a question for you, but for Maya: *what do we do if it happens after all?* Sometimes, an apology and a voucher cost less than a guard. And sometimes, as with the fourth seat in a car, there is nothing to make good.

### What an aggregate does not promise

- **Between two aggregates, there is a moment in which they do not fit.** Ana has got out, and there is no bill yet. If the program crashes exactly now, the news is lost, and she never pays. Our office can do nothing about it. Chapter 6.12 shows what helps.
- **It does not see who goes around the door.** If another program writes directly into the table, nobody asks the trip. So put your most important rules into the database as well.
- **It only knows itself.** Has something struck you in the list above? *A driver has one trip at a time* needs a guard, but a trip cannot be this guard, because the rule speaks about two trips. In our program, the office takes care of it. With ten offices on ten computers, Ben could get two trips at once.

For the last one, a line in the database is enough. Among all trips that have not ended, no driver may stand twice:

```sql
CREATE UNIQUE INDEX one_trip_at_a_time ON trips (driver) WHERE ended IS NULL
```

### What is known, and what is not

Does all of this make programs better? In 2023, three researchers looked for [every study about it](https://arxiv.org/pdf/2310.01905), and found 36. Most people who have used domain-driven design are content with it. But 17 of the studies contain no measure at all, and there are hardly any numbers that somebody could check.

Three years later, the same people looked for [open programs that really use it](https://arxiv.org/pdf/2607.06471). They found 2,502 of them. So the ideas are alive, and many people think that they are worth the work. Nobody has shown by how much.

Two smaller things are certain, and you have seen both in this chapter. An unclear word gives you a wrong number. And without a guard, two people get the same seat.

## [L5] The map of the company

### Who has to live with whose words?

Whatever somebody pours into the Rhine in Switzerland arrives in the Netherlands, and never the other way round. It is the same with words. Between two contexts, one of them usually stands **upstream**. It decides what a word means. The other one stands **downstream**, and has to live with it.

So a company needs a map. It does not show computers. It shows languages. This is called a **context map**:

![A map of Rides: who has to live with whose words? A map with nine boxes. Inside of Rides there are booking, driving, billing, and in blue the question who drives. Outside, there are the map company, the bank, the tax office, the cellar, and a list of birthdays without any arrow. The arrows carry numbers from 1 to 8, which the table below explains](images/07-8-a-map-of-rides-who-has.png)

*A map with nine boxes. Inside of Rides there are booking, driving, billing, and in blue the question who drives. Outside, there are the map company, the bank, the tax office, the cellar, and a list of birthdays without any arrow. The arrows carry numbers from 1 to 8, which the table below explains*

The numbers stand for eight kinds of neighbours. You find all of their names in [the short reference](https://domainlanguage.com/wp-content/uploads/2016/05/DDD_Reference_2015-03.pdf) by Eric Evans:

| No. | Name | Who decides? | At Rides |
| --- | --- | --- | --- |
| 1 | **Partnership** | Both. They plan together, and they fail together | Booking and driving |
| 2 | **Shared kernel** | Both. Nobody changes it alone | `Money` |
| 3 | **Customer and supplier** | The supplier, but the customer may say what he needs | Driving tells billing who has got out |
| 4 | **Conformist** | The other one. You take his words as they are | The forms of the tax office |
| 5 | **Anti-corruption layer** | The other one outside, and you inside. An interpreter stands between you | The cellar |
| 6 | **Open host service** with a **published language** | One side offers the same door to everybody, and describes it well | The map company, the bank |
| 7 | **Separate ways** | Nobody. You have nothing to do with each other | The list of birthdays |
| 8 | **Big ball of mud** | Nobody knows. Put a fence around it | The cellar, once more |

Numbers 4 and 5 are two answers to the same question. What do you do with a neighbour who does not listen to you? If his words are good, take them, because this is cheap. If they would make your own language unclear, pay for an interpreter.

### Where do your best people work?

Not every context deserves the same care. Three kinds of them need three different answers:

| Kind | How to know it | At Rides | What to do |
| --- | --- | --- | --- |
| **Core** | For this, people choose you, and not somebody else | The car comes quickly. *Who drives?* | Give it your best people and all the tools of this chapter |
| **Supporting** | You need it, but nobody chooses you for it | Bills that four friends can share | Build it, and keep it simple |
| **Generic** | It is hard, but everybody has the same problem | Cards, maps, the login | [Buy it](https://www.oreilly.com/library/view/what-is-domain-driven/9781492057802/ch01.html), or take an open program |

It is tempting to do it the other way round. For good programmers, a login of their own is such a nice problem. But no guest has ever chosen a taxi because of its login.

### A context is not a computer

Does every context need a program and a database of its own? No. In this chapter, all three of them live in a single program. A context is a border for *words*. A service is a border for *computers*, and it has a price of its own (chapter [5.9](09-architectural-styles.md)).

And it does not work the other way round, either. In 2020, Uber had [about 2,200 services](https://www.uber.com/en-us/blog/microservice-architecture/). To find the cause of a single problem, an engineer sometimes had to look into 50 of them, which belonged to 12 teams. So Uber began to draw borders around groups of services. There were 70 such domains, and each of them has only a few doors. The article names domain-driven design as one of its sources. Many small programs do not give you clear words. You have to draw the borders yourself.

### One team, one language

In 1968, Melvin Conway [wrote down a law](http://www.melconway.com/Home/Committees_Paper.html): a system looks like the organisation that has designed it. Where people talk to each other every day, their parts grow together. Where they only write letters, a wall appears.

You can make use of this. Give every context to one team. A team may look after two contexts. But two teams should never share one, because then both of them change its words, and nobody is responsible for them.

And how large should a context be? Listen for two signs:

- **It is too large** if two people in it argue about what a word means.
- **It is too small** if nearly every wish needs a change in three contexts at once. Git knows whether this is true, as you have seen in chapter [5.3](03-design-principles.md).

### When is it worth its price?

Nothing of this is free. Every border needs an interpreter, and somebody has to write, test and repair him. The people who know the work have to give you their time, again and again. And everybody in the team has to learn a new way of thinking.

It pays if three things come together: the rules are difficult, the program will live for years, and you can talk to people who know the work. If one of them is missing, take the dictionary and the values, and leave the rest.

### What can an assistant do?

A coding assistant writes a class within seconds. So the question *which class?* becomes more important, and not less. Give it your dictionary, your map, and your rules as sentences.

Can it also find the words? [A study from 2026](https://arxiv.org/html/2603.26244) has tried this with language models. They were good partners in a conversation, for a first dictionary and for a first map. The authors do not advise you to leave the whole work to them. Somebody still has to ask Ben what he calls it when nobody stands in the street.

And Eric Evans [has noticed something else](https://www.infoq.com/news/2024/03/Evans-ddd-experiment-llm/). A trained language model is a bounded context, too. It has learned a language of its own, and its *customer* is not your *customer*. So here as well, an interpreter belongs at the door.

## Summary

- An unclear word gives you a wrong number, and nobody gets a warning. Three people counted one Friday, and found 1,157, 940 and 1,127 rides.
- Use the same words in your talks, in your tests and in your code. Read the names of your tests aloud to somebody who knows more than you.
- No word has only one meaning in a whole company. Draw a border around every language, and put an interpreter at the door.
- Two values are equal if their content is equal, and nobody changes them. An entity has a number, and stays the same while everything about it changes. Which of the two something is depends on who is looking.
- Aggregates come from strict rules, and not from things. Ask for every rule whether it may be true a little later.
- One aggregate, one version, one transaction. Make it as large as its strict rules need, and not larger.
- Between aggregates, only news travels. It may come late, and it may come twice. If a question may have only one answer, let only one aggregate give it.
- Before you build a guard, put two changes together. If the rule is always true after this, you do not need him.
- A program can read your dictionary, and check your names. A foreign word is often the first sign that somebody is crossing a border.
- A context is a border for words, and not for computers. Give it to one team.
- Put your best people where your guests choose you. Buy what everybody needs.
- The talks are the important part. Without them, all the patterns are only ceremony.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Domain, model** | What a program is about, and a simple picture of it that leaves out everything you do not need |
| **Ubiquitous language** | The same words everywhere: in talks, in tests and in the code |
| **Bounded context** | A border. Inside of it, every word has one meaning |
| **Entity** | It has a number, and stays the same, even if everything about it changes |
| **Value object** | It is only its content. Two of them with the same content are the same |
| **Aggregate, root** | Things that share a strict rule, and the only door to them |
| **Invariant** | A rule that must be true at every moment |
| **Repository** | A shelf for whole aggregates |
| **Domain event** | News: something has happened. Always in the past |
| **Event storming** | A roll of paper, orange notes, and everybody who knows something |
| **Optimistic locking** | Nobody waits. Whoever writes says which version he has seen |
| **Load** | The part of the time in which a box is in somebody’s hands |
| **Shared kernel** | A small piece that belongs to two contexts |
| **Anti-corruption layer** | An interpreter who keeps foreign words outside |
| **Context map** | All contexts of a company, and who has to live with whose words |
| **Upstream, downstream** | Whoever decides, and whoever has to live with it |
| **Core, supporting, generic** | Why people choose you, what you need as well, and what everybody needs |
| **Anemic domain model** | Classes with fields and without rules |

## Exercises

1. **L3.** A value or an entity? (a) A date. (b) A bank account. (c) The colour red. (d) A parcel. (e) A telephone number. (f) A white pawn in a game of chess.
2. **L3.** In a restaurant, you hear three sentences. *The order of table 5 is ready. Table 5 wants to change its order. Table 5 pays its order in two halves.* Which three things hide behind this word? Give each of them a name.
3. **L3.** What is a *book* in a library? Somebody would like to borrow *Don Quixote*. There are three of them, and one has coffee on page 12.
4. **L3.** Somebody writes `trip.on_board.add(5)`. What happens now? What should he write instead?
5. **L3.** What does Python say to `bill.amount.cents = 0`? And what would happen in our program if it said nothing? Look at `LATE_NO` in `three/billing.py`.
6. **L3.** Read these names to Maya: `accept`, `RideManagerImpl`, `version`, `does_not_come`, `rowcount`, `processEntity`. Which ones does she understand? What do you do with the others?
7. **L4.** Guests want to give a tip. Into which context does it belong? Write down five questions, and whom you ask.
8. **L4.** A new rule: the open bills of a guest are never more than 50 euros together. What does this do to your islands? And what do you ask Maya?
9. **L4.** Which of these rules need a guard? (a) No two guests have the same nickname. (b) A voucher is used only once. (c) The number of all trips on our web page never goes down.
10. **L4.** Each of five districts is one box. In the whole city, 30 requests arrive per second, and there are 20 ms between looking and writing. How often does a guest have to try on average? And at how many requests is it over?
11. **L4.** Instead of the number on the box, every guest writes a row of his own, such as *trip 1, seat 3*. The database makes sure that no two rows are the same. Is the last seat safe now? Which rule of the trip is not?
12. **L4.** Ben drives through a long valley without a network. The news *a guest has got out* arrives three hours late. What can go wrong? What has to stand in the news?
13. **L4.** In a program, you find `TripRepository`, `GuestRepository`, `SeatRepository` and `StopRepository`. What does this tell you? Which ones may stay?
14. **L4.** The map company sends its points as *longitude, latitude*, and calls them `POI`. We say *latitude, longitude*, and *place*. What do you build, and how do you test it?
15. **L5.** A chain of bakeries has four programs: (a) how much bread do we bake tomorrow, (b) the mails to the customers, (c) who works on which day, (d) paying by card. Core, supporting or generic? And for a company that sells card payments to others?
16. **L5.** You are three people, and in three months, the first version has to be ready. How many contexts, how many programs and how many databases do you want? What do you do on the first day, and what can wait?

### Answer sketches

1. (a) A value. (b) An entity. (c) A value. (d) An entity. Two parcels may look the same, and they still go to two people. (e) For you, a value. For the telephone company, it is an entity, because one day, it will give the same number to somebody else. (f) In the game, a value: if two white pawns change places, nothing has changed. In a museum, it is an entity.
2. A plate that the kitchen has cooked, a wish of the guests, and a bill. The cook, the waiter and the person at the desk each mean something else. To test your names, send one soup back. The plate returns, the wish stays, and the bill changes.
3. For the catalogue, it is a work with a title and an author. For the person at the desk, it is one of the three copies, with a number on its back. For whoever plans the shelves, it is 4 centimetres, and so a value. People reserve a work, and borrow a copy. With a single class `Book`, nobody can reserve *any of the three*.
4. A guest sits in the car whom nobody has expected, and perhaps he is the fifth one. No rule has been asked. The right way is `trip.take(5, shared=True)`, and later `trip.get_in(5)`. In Python, nobody can forbid the first line, but the name `_on_board` would say: keep out. In Rust, the field is private, and the compiler says no.
5. It says `FrozenInstanceError`. All bills for a late *no* share the same object `LATE_NO`. If somebody could change it, one kind gesture would make every late *no* in the city free. If you want to give a discount, make a new amount, and let the bill check first that nobody has paid yet.
6. She understands `accept` and `does_not_come`. `RideManagerImpl` and `processEntity` say nothing to anybody, so look for the real word. `version` and `rowcount` are technology. We need them, but not in the model. In our program, they only stand in `shelf.py`.
7. Probably into billing, as a thing of its own, because the parts of a bill have to add up to its amount. Does Rides keep a share of it (Maya)? Can Ana give it on the next day (Maya)? Can she take it back (Marta)? Is it income for the tax office (Marta)? Does Ben see at once who has given it (Ben)?
8. All bills of a guest become one island (`exercises.py`). So the box is not a bill any more, but the whole account of a guest. This is larger, but hardly anybody taps on two bills at the same moment. Ask Maya whether it is enough if a guest cannot *ask for a new car* above 50 euros. Then the rule may be a little late, and a bill stays a bill.
9. (a) and (b) need a guard. Two people can do it at the same moment, and each of them sees nothing wrong. (c) is free, because trips only come in.
10. The load is 30 · 0.02 / 5 = 0.12, so 1 / 0.88 = 1.14 tries. At 5 / 0.02 = 250 requests per second, it is over. The dice say 1.15 (`exercises.py`).
11. Yes. In all 198 orders, nobody gets a seat that is not there. But *nobody has to sit next to a stranger* speaks about two rows at once, and the database only looks for equal ones. For this rule, you still need the whole trip.
12. The bill could get the wrong time, and in the night to January 1, even the wrong fee. The bonus for the day has already been worked out. And for the office, Ana is still sitting in a car, although she is asking for the next one. So the news has to say *when it happened*, and not when it arrived. It needs a number, too, because after such a gap, many things come twice.
13. There is a shelf for every table. So somebody can take a seat without asking the trip. Seats and stops live inside of the trip, and only `TripRepository` may stay. Guests need a shelf if they have a rule of their own.
14. An interpreter at the door. It makes a `Point` out of their answer, and this type has two fields with names, so that nobody has to remember an order. For the test, take a place that you know. Lisbon lies at 38.7 and −9.1. If it suddenly lies in Tanzania, somebody has changed the two numbers. The word `POI` stays outside.
15. (a) is the core: fresh bread at eight o’clock, and little waste. (c) is supporting. (b) and (d) are generic. For the other company, card payments are the core. It is not the thing that decides, but why people come to you.
16. One program, one database, and two or three folders with words of their own. On the first day, you need the talks, the dictionary, and interpreters towards foreign programs. Services, and a database for each of them, can wait. If a border turns out to be wrong, moving a folder costs you a day. Moving a service costs you months.

## Interview questions

- **L3. What is domain-driven design?** A way to build programs around the language and the rules of the people who use them. We find the words together, give each of them a clear home, and put every strict rule behind one door. It is most useful where the rules are the hard part, and not the technology.
- **L3. What is a ubiquitous language, and how do you get one?** Developers and the people who know the work use the same words in talks, tests and code. I get it by listening, for example with orange notes on a long roll of paper. Wherever people argue about a word, I ask once more. Then I write a small dictionary, and I keep it up to date.
- **L3. What is the difference between an entity and a value object?** If two of them look exactly the same, do I have one or two? Two guests with the same name are two, so a guest is an entity with a number. Two prices of 5 euros are one price, so a price is a value. I never change a value. I make a new one.
- **L3. What is an aggregate?** A group of things that share a strict rule, with a single door. Everybody has to go through the root, and it checks the rule. I load it, change it and save it as a whole. Other aggregates only know its number.
- **L3. What is a bounded context?** A border inside of which every word has exactly one meaning. A guest in booking has wishes, and in billing, he has debts. So these are two classes, and between them stands a translation.
- **L3. Why not one class `Customer` for the whole company?** Because every team means something else by it. The class gets more and more fields, most of them are empty for most people, and nobody dares to change it. In a real shop program, we counted 76 fields in the order, and no part outside of its home reads more than 14.
- **L4. How do you find the borders of an aggregate?** I write down the rules, and not the things. For each rule, I ask whether it has to be true at every moment, or a little later. Things that share a strict rule belong together. Then I keep the group as small as possible, because everybody who changes it has to wait for the others.
- **L4. Two people change the same aggregate at the same moment. What happens?** Each of them has read a version number, and writes only if it is still the same. The second one gets a conflict, reads again, checks the rule once more, and tries again. If this happens very often, the aggregate is too large. With a load of 50 percent, everybody already needs two tries.
- **L4. What does a repository do, and what does it not do?** It gives me a whole aggregate, and takes it back as a whole. For the rest of the program, it looks like a shelf, and nobody sees the database. It is not a class for each table. And for lists and reports, I ask the database directly.
- **L4. How do two aggregates stay in step?** With news. One of them changes and says what has happened, and the other one follows a little later. So the news must not get lost, and nothing bad may happen if it comes twice. If two of them could give different answers to the same question, I let only one of them decide.
- **L4. What is an anti-corruption layer?** An interpreter between my model and a foreign one, for example an old system or the program of another company. It turns their words into mine, and back. I pay for it if their model would make mine unclear. If their model is good, I simply use it.
- **L4. What is an anemic domain model?** Classes with fields and without rules. The rules live somewhere else, usually in several places, and nobody can be sure that all of them are asked. I move every rule to the data that it guards.
- **L4. Which rules can you keep without any coordination?** Those that stay true when I put together any two changes, each of which is allowed. For example, if money only comes in, a wallet never goes below zero. A limit, a unique name, or the last seat needs a guard. This is a theorem, and not only a rule of thumb.
- **L5. How do you cut a system into contexts?** I follow the words. Where the same word begins to mean something else, there is a border. Then I look at the teams, and at which files change together. One context belongs to one team. I begin with a few large ones in a single program, because a wrong border is cheap there.
- **L5. Is a bounded context the same as a microservice?** No. A context is a border for words, and a service is something that I can deliver alone. Several contexts can live in one program. But a service with two contexts inside, or a context that is spread over five services, usually causes trouble.
- **L5. What is a core domain, and what does it change?** It is the part for which people choose us. There, I put the best people, and we build it ourselves. What everybody needs, such as a login or card payments, I buy. What is necessary but not special, we build in a simple way.
- **L5. When would you not use domain-driven design?** If the program only puts forms into tables, if it will be thrown away next year, or if I cannot talk to anybody who knows the work. Even then, I would keep a small dictionary, and types for money and numbers.

## Further reading

- **L3.** [Bounded Context](https://martinfowler.com/bliki/BoundedContext.html) by Martin Fowler, 2014. One page about an electricity company in which the word *meter* had several meanings.
- **L3.** [Introducing Event Storming](https://ziobrando.blogspot.com/2013/11/introducing-event-storming.html) by Alberto Brandolini, 2013. The first description, with a roll of paper and many orange notes.
- **L3.** [Parse, don’t validate](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/) by Alexis King, 2019. How to build types that cannot hold nonsense.
- **L4.** [Effective Aggregate Design](https://dddcommunity.org/wp-content/uploads/files/pdf_articles/Vernon_2011_1.pdf) by Vaughn Vernon, 2011. A team builds its box too large, takes it apart, and learns why. The first of three parts.
- **L4.** [Anemic Domain Model](https://www.martinfowler.com/bliki/AnemicDomainModel.html) by Martin Fowler, 2003. Why classes without rules are only half of the idea.
- **L4.** [Coordination Avoidance in Database Systems](https://arxiv.org/pdf/1402.2237) by Peter Bailis and others, 2014. Which rules need a guard, with a proof.
- **L5.** [Domain-Driven Design Reference](https://domainlanguage.com/wp-content/uploads/2016/05/DDD_Reference_2015-03.pdf) by Eric Evans, 2015. Most words of this chapter and many more, each of them in a few lines.
- **L5.** [Core Domain Charts](https://github.com/ddd-crew/core-domain-charts). A picture that helps a team to decide where its best people should work.
- **L5.** [Introducing Domain-Oriented Microservice Architecture](https://www.uber.com/en-us/blog/microservice-architecture/) by Adam Gluck, 2020. How Uber drew borders around 2,200 services.
- **L5.** [How do Committees Invent?](http://www.melconway.com/Home/Committees_Paper.html) by Melvin Conway, 1968. Four pages, and they are still true.
- **For everybody.** [One sea level for the whole world](https://idw-online.de/en/news765443). How researchers in Munich want to make sure that no bridge goes wrong again.

In Laufenburg, the cars have been crossing the Rhine for a long time now. Nobody notices the 54 centimetres any more. Germany and Switzerland still have two different seas. It does no harm, as long as everybody knows at which point of the bridge he has to translate.

Lena’s program now speaks the language of Maya, Ben and Marta. Nothing in it says a word about a database, a web page or a bank. But no guest can tap on a Python class, and in the evening, somebody switches the computer off. So all of this must go somewhere. Where do you put the technology, so that the model stays as clean as it is? This is the next chapter: application architecture (5.8).

---

[Contents](../README.md) · [Part V](README.md) · [← 5.6 Refactoring and legacy code](06-refactoring-and-legacy-code.md) · [5.8 Application architecture →](08-application-architecture.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
