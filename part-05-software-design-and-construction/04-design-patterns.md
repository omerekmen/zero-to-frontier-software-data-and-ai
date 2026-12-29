# 5.4 Design patterns

[Contents](../README.md) · [Part V](README.md) · [← 5.3 Design principles](03-design-principles.md) · [5.5 Testing software →](05-testing-software.md) · [Code](code/)

Look up at the houses in your street. On some of the balconies, people are having breakfast. On others, there is an old bicycle, or nothing at all. Why?

In 1977, the architect Christopher Alexander and his colleagues gave an answer that fits into one line: [a balcony that is less than six feet deep is hardly ever used](https://urbigenous.net/a-pattern-language/pattern-167.html). Six feet are about 1.80 metres. So if you build a balcony, make it at least that deep.

This is number 167 in [their book](https://en.wikipedia.org/wiki/A_Pattern_Language), and there are 253 of them, for towns, for houses and for single rooms. All of them have the same form. Here is a problem that comes back again and again, and here is an answer that has worked. And each of them has a name. So an owner can say *six-foot balcony* to a builder, and both know what they mean.

Ten years later, two people read this book who did not want to build houses. Kent Beck and Ward Cunningham built windows for screens, and [wrote down five such patterns](https://c2.com/doc/oopsla87.html) for programs. In 1994, four authors [published twenty-three](https://en.wikipedia.org/wiki/Design_Patterns), and their book became one of the most famous ones of the craft. In job interviews, people still ask about it.

But more than thirty years are a long time. Some of these patterns, you will use next week. Others have shrunk to a single word of the language, and one or two are better left alone. In this chapter, you will meet all of them, on one morning in a café. Then you will build the most useful ones, and count what is left of the rest. And one question will come back in every section: *what should be free to change here, and where do you put it?*

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself, formal setup, by hand, code | Recognise all 23 patterns, draw the states of a thing on paper, and use the six patterns that you will need first |
| L3 | + How it works inside, in practice, Rust | Say what can go wrong with a pattern, choose between a function, a table and a class, and know when to use no pattern at all |
| L4 | + Guarantees and limits | Explain with three rules from school why so many patterns disappear, and say what a detour costs |
| L5 | + At scale and in production | Use the same ideas for a million rides, and recognise them between computers |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Classes, type hints and generators | L2 |
| [5.1 Programming paradigms](01-programming-paradigms.md) | Functions as values, `match`, composition | L2 |
| [5.3 Design principles](03-design-principles.md) | Agreements, substitutes, arrows between modules | L2 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Enums, traits and ownership | L3 |
| [4.12 Algorithmic problem solving](../part-04-how-software-works/12-algorithmic-problem-solving.md) | Searching all ways through a map | L3 |
| [4.10 What a server is](../part-04-how-software-works/10-what-a-server-is.md) | The way of a request | L5 |

The programs were run with Python 3.15.2, Rust 1.100.1 and pytest 9.2.0 on Linux, on a virtual machine with two cores. Only the times in level L4 depend on the machine. With the same versions, you get all other numbers exactly as they stand here.

## [L2] The big idea

### The thing that shakes

Two streets from her new flat, Lena has found her favourite café. It is called *Café Padrão*. The word is Portuguese, and it means *pattern*.

On her first evening there, she orders a pizza at the counter. The man behind it gives her a small round piece of plastic, and says: *It will shake.* She sits down at the window and reads. After twelve minutes it shakes, and the pizza is ready.

Look at what has *not* happened. Lena has not gone to the counter every minute to ask *is it ready?* And the cook has not walked through the room to look for the woman with the pizza. He does not even know who she is. He has pressed a button, and whoever holds the right piece of plastic gets the news.

Somebody has thought of this once, and now you meet it everywhere: in the letter that a shop sends to all who have asked for it, and in the message that says that your parcel is on its way. The things look different. But the problem is the same, and so is the answer: *do not keep asking. Leave your address, and you will be told.*

This is a pattern. Programmers call it **observer**.

### A problem, an answer, a name and a price

A **design pattern** has four parts. Here they are, for a balcony and for the thing that shakes:

|  | The balcony | The pizza |
| --- | --- | --- |
| **Name** | Six-foot balcony | Observer |
| **Problem** | Everybody wants a balcony, and nobody sits on it | Somebody wants to know when something happens, and he does not want to ask all the time |
| **Answer** | Make it at least six feet deep | He leaves his address, and then he is told |
| **Price** | More concrete, and less light for the flat below | Whoever presses the button cannot see who will come running |

![Where a table fits, people stay. Two people sit on their balconies, seen from the side. On the first one, which is one metre deep, the knees are already close to the railing, and a table would hang over the edge. On the second one, which is 1.80 metres deep, there is room for a table with a cup](images/04-1-where-a-table-fits-people-stay.png)

*Two people sit on their balconies, seen from the side. On the first one, which is one metre deep, the knees are already close to the railing, and a table would hang over the edge. On the second one, which is 1.80 metres deep, there is room for a table with a cup*

People like to forget the last line. But no pattern is free. Each of them makes one thing easy to change, and in return, there is one more thing in your way.

### Why the name matters

Psychologists have shown a chessboard with a game on it to different players, for a few seconds. [A master puts nearly all pieces back](https://apps.dtic.mil/sti/pdfs/ADA114634.pdf) into their places. A beginner manages three or four. Does a master simply have a better memory? No. When the pieces stood on the board at random, all players did equally badly.

William Chase and Herbert Simon [explained this in 1973](https://andymatuschak.org/prompts/Chase1973.pdf). The master does not see twenty pieces. He sees about five things that he knows, and each of them consists of four or five pieces.

From chapter [5.2](02-clean-code.md), you know that only about four things fit into a head at the same time. A name turns many things into one. If a colleague tells you that *there is an observer on the rides*, you have understood everything. Without the word, he must explain that there is a list of functions, that the program goes through this list when a ride is over, and that others can put themselves on it. So a pattern is not only an answer. It is also a word, and perhaps this is the greater gift.

### What is free to change?

Twenty-three words are a lot. But one question brings order into them: ***what is free to change here, without the others noticing?*** With the pizza, it is *who wants to know*. For the cook, it makes no difference whether three guests are waiting or thirty.

This question is an old friend. In chapter [5.3](03-design-principles.md), you asked who has to know about a decision, and you gave every decision a home. A pattern is such a cut, too. It is only one that so many people have needed that it has got a name.

## [L2] See for yourself

### Five buttons and five switches

Every ride at Rides has a small life of its own. A driver accepts it, he sets off, he arrives, and the guest pays. And sometimes, somebody cancels. The first program for this has five buttons. Behind them are five switches, and each of them is either on or off:

```python
class Ride:
    def __init__(self) -> None:
        self.accepted = False
        self.driving = False
        self.finished = False
        self.cancelled = False
        self.paid = False

    def accept(self) -> None:
        if not self.cancelled:
            self.accepted = True

    def start(self) -> None:
        if self.accepted:
            self.driving = True

    def finish(self) -> None:
        if self.driving:
            self.driving = False
            self.finished = True

    def cancel(self) -> None:
        if not self.finished:
            self.cancelled = True

    def pay(self) -> None:
        if self.finished:
            self.paid = True
```

Read it slowly. Nobody can start a ride that no driver has accepted. Nobody can pay before the end. Nobody can cancel when everything is over. Every button checks something, and every check looks right.

Now we put a monkey in front of the program. For each of 10,000 rides, it presses six buttons, just as it likes. **How many of these rides end in a condition that cannot exist**, such as finished and cancelled at the same time? Take a guess before you read on.

### One ride in seven

```text
Five switches. 10,000 rides, and 6 random buttons for each of them:
  rides that cannot exist: 1364
```

How can this be, if every check is right? The program `monkey.py` has also tried out all ways (with the search of chapter [4.12](../part-04-how-software-works/12-algorithmic-problem-solving.md)). Here is the shortest way to four of these strange rides:

```text
Some that do not:
  accepted + driving + cancelled: accept, start, cancel
  accepted + finished + cancelled: accept, start, cancel, finish
  accepted + finished + cancelled + paid: accept, start, cancel, finish, pay
  accepted + driving + finished + paid: accept, start, finish, start, pay
```

Look at the second line. Ana cancels while the car is already driving. Nobody has thought of this, so nobody forbids it. The ride goes on and arrives, and now it is finished *and* cancelled. With the next button, Ana even pays for it. In the last line, a ride that is over sets off once more.

No single button is wrong. What is missing is a question that nobody has asked: ***what may come next?*** Every button looks at one switch only. But five switches have 2 · 2 · 2 · 2 · 2 = 32 combinations:

![Seven of the 32 combinations make sense, and seven others can happen, too. All 32 combinations of five switches as small boxes with five lamps. Seven are blue and make sense: new, accepted, driving, finished, paid, and two for cancelled. Seven are orange: they can happen, but they make no sense, and in the last one all lamps are on. The other eighteen are grey and never happen](images/04-2-seven-of-the-32-combinations-make.png)

*All 32 combinations of five switches as small boxes with five lamps. Seven are blue and make sense: new, accepted, driving, finished, paid, and two for cancelled. Seven are orange: they can happen, but they make no sense, and in the last one all lamps are on. The other eighteen are grey and never happen*

Of course, a guest is not a monkey. But with ten thousand rides a day, you do not need a monkey. It is enough that somebody has a bad connection, and taps three times.

### One word instead of five switches

A ride is not five things. At every moment, it is exactly one: new, accepted, driving, finished, paid or cancelled. So write down only this one word, and next to it, what may come next:

```python
NEXT: dict[tuple[State, Button], State] = {
    ("new", "accept"): "accepted",
    ("new", "cancel"): "cancelled",
    ("accepted", "start"): "driving",
    ("accepted", "cancel"): "cancelled",
    ("driving", "finish"): "finished",
    ("finished", "pay"): "paid",
}


class Ride:
    def __init__(self) -> None:
        self.state: State = "new"

    def press(self, button: Button) -> None:
        if (self.state, button) not in NEXT:
            raise ValueError(f"a ride that is {self.state} cannot {button}")
        self.state = NEXT[self.state, button]
```

Everything that may happen stands in one table, and what does not stand there does not happen. If Ana cancels on the way, the program says: *a ride that is driving cannot cancel*. Then the monkey presses the same buttons again:

```text
One state. The same rides, and the same buttons:
  states: accepted, cancelled, driving, finished, new, paid
```

Six states, and no seventh. A ride that is finished and cancelled is not forbidden any more. **There is simply no word for it.**

This is a pattern, too. Its name is **state**. (`State` and `Button` are lists of the allowed words, so mypy even finds a typing mistake in the table. You can see it in `refused/typo.py`.)

## [L2] Formal setup

### What a pattern is not

You now know the four parts: a name, a problem that comes back, an answer that has worked, and a price. It is just as important to know what a pattern is *not*:

- **It is not a library.** You cannot install it. It looks a little different in every program, just as no two balconies are the same.
- **It is not a rule.** Nobody has to use one. A program without any pattern can be a very good program.
- **It is not an architecture.** A pattern says how a few pieces work together, usually two to five. How a whole system is built is the topic of the chapters [5.8](08-application-architecture.md) and [5.9](09-architectural-styles.md).

### One morning in the Café Padrão

The book of 1994 sorts its patterns into three families. **Creational** patterns say how things come into the world. **Structural** patterns say how things fit together. **Behavioral** patterns say how things work together.

Do you have to learn 23 things by heart now? No. Come with Lena to the café. It is Saturday morning, and all 23 of them happen there. Read the second column like a story, and the third one as the answer to our question: *what is free to change?*

**How things come into the world (creational)**

| Pattern | In the café | Free to change |
| --- | --- | --- |
| **Factory method** | *Something to eat, please.* One counter takes a croissant, the other one makes a toast. The rest is the same | Which thing is made in the middle of the work |
| **Abstract factory** | In the morning, there is a cup on the table and an open window behind it. In the evening, there is a glass and a candle. Nobody mixes them | A whole set of things that fit together |
| **Builder** | A sandwich, step by step: rye bread, then cheese, then tomato, and that is all | What is put together from the same steps |
| **Prototype** | *The same again, please, but with oat milk* | The example that is copied |
| **Singleton** | There is one till, and everybody can reach it | Nothing, and you will see that this is a problem |

**How things fit together (structural)**

| Pattern | In the café | Free to change |
| --- | --- | --- |
| **Adapter** | The jukebox is from 1970, and only takes escudos, the old money of Portugal. A small box on its front takes a coin of 50 cents, and puts in 100 escudos | The shape of a thing that somebody else has built |
| **Decorator** | A pastel de nata, in a box, in a bag. Whatever is around it, it is still a pastel de nata | What is wrapped around a thing |
| **Composite** | *A bill for Ana, please*, or *a bill for the whole table*. It is the same question | One thing, or many things as if they were one |
| **Facade** | You talk to the waiter. He talks to the kitchen, to the bar and to the till | Everything behind one door |
| **Proxy** | A sign says *pizza*, but the oven is still cold. It only gets hot when somebody orders the first one | When, and for whom, the real thing begins to work |
| **Bridge** | *Today fish* and *closed at 8* can both be written on the board or be said aloud | Two things that have nothing to do with each other: what is said, and how |
| **Flyweight** | On the slip for the kitchen stands only *14*. The recipe hangs on the wall, once | How many things share the same heavy part |

**How things work together (behavioral)**

| Pattern | In the café | Free to change |
| --- | --- | --- |
| **Strategy** | How do we split the bill? In equal parts, or each his own? | How something is worked out |
| **Observer** | The piece of plastic shakes when the pizza is ready | Who wants to know |
| **Command** | An order is a slip of paper. It can wait in a row, and it can also be torn up again | What is done, and when, and whether it is undone |
| **State** | The coffee machine has one button. It gives you a coffee, or it says *please fill in water* | What the same button does, now and later |
| **Iterator** | The waiter goes from table to table, first inside, then on the terrace | How one walks through many things |
| **Template method** | Every evening: lock the door, *something else*, lights off. On Mondays, this is watering the flowers | One step in the middle of a fixed plan |
| **Chain of responsibility** | The soup was cold. The waiter may give back 5 euros, the chef 20, and the owner everything. Whoever may do it does it | Who takes care of something |
| **Mediator** | Everybody wants the table at the window. The head waiter decides, so the guests do not have to talk to each other | The rules between people who do not know each other |
| **Memento** | Two men play chess. Before lunch, the waiter takes a photo of the board, because of the cat | How one gets back to an earlier moment |
| **Visitor** | Today, somebody checks the extinguishers in every room. Tomorrow, somebody else checks the fridges. The rooms stay the same | What one wants to know about a fixed set of things |
| **Interpreter** | *2 x 14 + 7* stands on the slip. This is a small language | The sentences of a small language |

The folder `today` contains every one of these scenes as a very small program. If a word in this chapter tells you nothing any more, open the file with its name.

### You have been speaking prose

In a play by Molière, a rich man takes lessons. His teacher explains to him that everything that is not a verse is called prose. The man is delighted. For more than forty years he has been speaking prose, and he has not known it!

You are in the same position. You have been using patterns for a long time:

| Chapter | What you have seen there | Its name |
| --- | --- | --- |
| 2.2 | [The function `batches` hands out one batch after the other, and the loop does not know where they come from](../part-02-programming-and-tools/02-python-for-ml.md) | Iterator |
| 4.6 | [A connection has states such as `TIME_WAIT`, and only certain things may happen in each of them](../part-04-how-software-works/06-networks.md) | State |
| 4.10 | [A server such as nginx stands in front of the house, and speaks for it](../part-04-how-software-works/10-what-a-server-is.md) | Proxy |
| 4.12 | [`@cache` is put around a function, and remembers its answers](../part-04-how-software-works/12-algorithmic-problem-solving.md) | Decorator |
| 5.3 | [The price of a ride goes through a list of rules, and each rule is a function](03-design-principles.md) | Strategy |
| 5.3 | [pytest calls out `pytest_warning_recorded`, and whoever wants to can listen](03-design-principles.md) | Observer |

Nobody has built these things because he had read the book. It is the other way round. The four authors looked at good programs, and wrote down what they saw again and again.

## [L2] Worked example by hand

### Thirty cells on a sheet of paper

How do you find such a table? Not at the computer. Lena takes a sheet of paper. She writes the states down the side and the buttons along the top. Then she goes to Maya, who decides what Rides does, and asks for every single cell: *the ride is in this state, and somebody presses this button. What happens?*

|  | accept | start | finish | cancel | pay |
| --- | --- | --- | --- | --- | --- |
| **new** | accepted | – | – | cancelled | – |
| **accepted** | – | driving | – | cancelled | – |
| **driving** | – | – | finished | **?** | – |
| **finished** | – | – | – | – | paid |
| **paid** | – | – | – | – | – |
| **cancelled** | – | – | – | – | – |

Most of the thirty cells are easy. A ride that is over does not set off again. But at one of them, Maya stops. *Ana wants to get out on the way. What happens then?*

Nobody has ever asked her this. All the same, the old program had an answer: the ride was cancelled and went on all the same, and in the end, Ana could even pay for it. Nobody had decided this. It just happened.

Maya thinks for a moment. *If somebody gets out, this is the end of the ride. She pays for the way until there.* So Ben presses `finish`, and the cell stays empty. **An empty cell is an answer, too.** It says: we have thought about this, and it cannot happen.

![Six arrows, and one that nobody had thought of. The states of a ride as boxes. Arrows lead from new to accepted, driving, finished and paid. From new and from accepted, one arrow each leads down to cancelled. A dashed orange arrow leads from driving to cancelled, with a question mark. Maya has said no to it](images/04-3-six-arrows-and-one-that-nobody.png)

*The states of a ride as boxes. Arrows lead from new to accepted, driving, finished and paid. From new and from accepted, one arrow each leads down to cancelled. A dashed orange arrow leads from driving to cancelled, with a question mark. Maya has said no to it*

The best thing about this pattern is not the code. It is the sheet of paper. It asks the thirty questions that the five switches had hidden.

### The next wish

In spring, the guests want to see when their car is at the door. So a ride gets one more state, `waiting`, and one more button, `arrive`.

With the switches, there is now a sixth one, and there are 64 combinations. Lena would have to look at every button again. In the table, one arrow goes away, and three new ones come in (`door.py`):

```python
WITH_DOOR |= {
    ("accepted", "arrive"): "waiting",
    ("waiting", "start"): "driving",
    ("waiting", "cancel"): "cancelled",
}
```

The sheet of paper has 42 cells now, and Maya gets twelve new questions. One of them is good: *does it cost something to cancel when the driver is already standing at the door?*

This is what a pattern can do for you. The next change costs a few lines and one conversation, and not a search through the whole program.

## [L2] Code: one week at Rides

Now you know the names. But what does it look like in real work? Let us look over Lena’s shoulder for a week. Every day, somebody at Rides has a wish. And every day, she asks the same question first: *what should be free to change?*

### Monday: the new map comes from Boston

To work out a price, Rides asks a company how far it is from one place to another. From today on, this is another company, *MilesAhead* in Boston. Its library speaks a language of its own:

```text
they say: {'miles': 3.12, 'minutes': 9.0}
```

The programs of Rides want to hear something else. They have an agreement, as in chapter [5.3](03-design-principles.md):

```python
class Map(Protocol):
    def km(self, start: str, end: str) -> int: ...
```

Lena cannot change the library from Boston, and she does not want to change all programs of Rides. So she builds something that stands between the two:

```python
class MilesMap:
    """An adapter: a Map on the outside, and MilesAhead on the inside."""

    def __init__(self, service: MilesAhead) -> None:
        self.service = service

    def km(self, start: str, end: str) -> int:
        answer = self.service.find_route([start, end])
        return round(answer["miles"] * KM_PER_MILE)
```

This is an **adapter**, like the one in your suitcase when you travel to another country. *Free to change* is now the company. If Rides chooses a third one next year, somebody writes a new adapter, and nothing else.

There is one more good thing about it: **the miles end here.** Behind this line, there is no mile in the whole program. You know from chapter [5.2](02-clean-code.md) what two units in the same program can do to a spacecraft.

**The price:** one more stop on the way to the answer. If you may change one of the two sides, change it, and leave the adapter out.

### Tuesday: the bill is too high

MilesAhead wants 2 cents for every question. After the first day, there is a bill for 1,000 questions, and it says 20 euros. But most guests want to go to the same few places. So why ask again and again?

Lena could change `MilesMap`, so that it remembers the answers. But remembering has nothing to do with miles, and next week she will want it for something else. So she puts a box around it:

```python
class Remembering:
    """A decorator: it asks every question only once."""

    def __init__(self, inner: Map) -> None:
        self.inner = inner
        self.known: dict[tuple[str, str], int] = {}

    def km(self, start: str, end: str) -> int:
        if (start, end) not in self.known:
            self.known[start, end] = self.inner.km(start, end)
        return self.known[start, end]
```

The trick is at the two ends. `Remembering` *takes* a `Map`, and it *is* a `Map`. So you can put it around every map, and also around another box. A second box, `Counting`, counts the questions that come past, and Lena uses it twice:

```python
    inside = Counting(MilesMap(service))
    outside = Counting(Remembering(inside))
```

This is a **decorator**. And this is the bill before and after:

```text
no box:    1000 requests, 20.00 euros
two boxes: 48 requests, 0.96 euros
  the counter outside says 1000
  the counter inside says  48
```

Which of the two counters is right? Both of them. The first one says how often a guest has asked, and the second one how often we have asked Boston.

![Both counters are right, because they stand in different places. Four boxes, one inside of the other: Counting, Remembering, Counting and MilesMap. A thick band of 1000 questions goes through the first box into the second one, and ends there. A thin arrow leads on. The first counter says 1000, the second one says 48](images/04-4-both-counters-are-right-because-they.png)

*Four boxes, one inside of the other: Counting, Remembering, Counting and MilesMap. A thick band of 1000 questions goes through the first box into the second one, and ends there. A thin arrow leads on. The first counter says 1000, the second one says 48*

**Where you put a box decides what it sees.** This can become expensive. Imagine that MilesAhead allows only 100 questions a day, and a colleague builds a box `Limited` that says no after the hundredth one. Does it belong outside, or inside?

```text
And now with a limit of 100 questions a day:
  Limited(Remembering(map)): 100 guests hear an answer
  Remembering(Limited(map)): 1000 guests hear one
```

In the first line, the box counts questions that Boston never hears. After a hundred of them, 900 guests get no answer, although 48 questions would have been enough for everybody.

Python has a sign for such boxes. You know it from `@cache`. It means nearly the same, but with `@`, the box is put on when the function is written down, for everybody and for ever. With the pattern, you decide while the program is running, and for every map anew. When Python got this sign, there were [complaints about its name](https://peps.python.org/pep-0318), because it does not quite mean the same as in the book.

**The price:** whoever reads `outside.km(...)` does not see how many boxes there are. And no type checker tells you that they are in the wrong order.

### Wednesday: three colleagues want to know

When a ride is over, the guest gets a receipt. The driver must get his money. And the city wants to know how many rides there were. Until now, somebody has added one more line to the function `finish` for each of these wishes. But whoever ends a ride should not have to know who is interested in it.

So Lena hangs up a bell:

```python
class Bell:
    """Rings when a ride is over. It does not know who is listening."""

    def __init__(self) -> None:
        self.listeners: list[Listener] = []

    def ring(self, ride: Ride) -> None:
        for listener in self.listeners:
            listener(ride)
```

A listener is a function that takes a ride, and nothing more. Whoever wants to know puts himself on the list:

```python
    finished = Bell()
    finished.listeners.append(send_receipt)
    finished.listeners.append(pay_driver)
    finished.listeners.append(count_for_the_city)
```

Now the ride only calls `finished.ring(ride)`, and the rest happens by itself:

```text
  to ana: 10.60 euros, thank you
  to museum: 21.20 euros, thank you
owed to the drivers: {'ben': 2544}
rides for the city:  [1, 2]
```

This is the **observer**, the piece of plastic in the café. *Free to change* is who wants to know.

**The price:** you can no longer read what happens. From `finished.ring(ride)`, no path leads to `pay_driver`. In chapter [5.3](03-design-principles.md), this was the hidden arrow. And what happens to the others if one of the listeners crashes? You will see it in level L3.

### Thursday: Marta has pressed the wrong button

In the office, Marta decides which driver takes which ride. She has just given a ride of Ben to Tiago, by mistake. Now she has only one wish: *back!*

As long as a step is only a line that runs, there is nothing that you could take back. So Lena turns every step into a *thing*:

```python
@dataclass
class Assign:
    """Give a ride to a driver, and remember who had it before."""

    ride: int
    driver: str
    before: str | None = None

    def do(self, plan: Plan) -> None:
        self.before = plan.get(self.ride)
        plan[self.ride] = self.driver

    def undo(self, plan: Plan) -> None:
        if self.before is None:
            del plan[self.ride]
        else:
            plan[self.ride] = self.before
```

The thing knows what to do, and it remembers what was there before. A `History` puts all of them on a pile, and to go back, it takes the top one off again:

```python
    def undo(self) -> None:
        step = self.done.pop()
        step.undo(self.plan)
        self.undone.append(step)
```

```text
in the morning: {7: 'ben'}
two steps:      {7: 'tiago', 8: 'tiago'}
undo:           {7: 'ben', 8: 'tiago'}
undo:           {7: 'ben'}
redo:           {7: 'ben', 8: 'tiago'}
```

This is a **command**: a step that has become a thing. With a line that runs, you can only do it. With a thing, you can do more: put it into a row, write it down, send it to another computer, do it again next Monday, or take it back. The slip of paper in the café is nothing else.

**The price:** every step needs a way back, and some of them have none. An SMS that is on its way cannot be fetched back. The best that you can do is to send a second one: *Sorry, please forget the first one.*

### Friday: the museum books a whole day

The Little Museum has guests, and books a whole day: in the morning there and back, at noon to the airport, in the evening there and back again. But it wants *one* price.

```python
@dataclass(frozen=True)
class Ride:
    km: int

    def price(self) -> int:
        return 325 + 95 * self.km


@dataclass(frozen=True)
class Trip:
    """Rides that belong together, and trips that belong together."""

    parts: tuple[Ride | Trip, ...]

    def price(self) -> int:
        return sum(part.price() for part in self.parts)
```

A `Trip` has parts, and every part is a ride, or a trip again. Both of them have a `price()`. So you never have to ask what you are holding in your hand:

```python
    there_and_back = Trip((Ride(5), Ride(5)))
    day = Trip((there_and_back, Ride(12), there_and_back))
```

```text
one ride   8.00 euros
a trip    16.00 euros
a day     46.65 euros
```

This is a **composite**, and you see one every day. A folder on your computer contains files and other folders, and you can move or delete both in the same way.

**The price:** everything must be able to do the same. A ride has a driver. But who is the driver of a day? As soon as you have to ask *are you one or many?*, the pattern begins to hurt.

### The week at a glance

| Day | What hurt | Free to change | Pattern |
| --- | --- | --- | --- |
| Monday | A library speaks another language | The company | Adapter |
| Tuesday | Something should happen before or after every question | What is around the map | Decorator |
| Wednesday | More and more people want to know | Who wants to know | Observer |
| Thursday | Somebody wants to go back | What is done, and whether it is undone | Command |
| Friday | One, or many, or many in many | Whether it is one thing or many | Composite |

Together with *state* from the beginning, these are the six patterns that you will need first. A seventh one, **strategy**, has been with you since chapter [5.3](03-design-principles.md): hand over a function that says how something is worked out.

## [L3] How it works inside: a bell with four traps

Of all patterns of this week, the bell is the most popular one, and the most dangerous one. It is only a list and a loop. The program `traps.py` shows four ways in which it goes wrong all the same. Every time, guess first what will happen.

### 1. Somebody forgets to say goodbye

In the office, you can open a window that shows every ride that is over. When it opens, it puts itself on the list:

```python
class Screen:
    """A window in the office. It wants to show every ride that is over."""

    def __init__(self, bell: Bell) -> None:
        self.shown = 0
        bell.listeners.append(self.show)
```

We open and close 1,000 of these windows. How many of them are still in memory?

```text
   closed windows that are still there: 1000
```

All of them. Python throws a thing away when nothing points at it any more (chapter [2.2](../part-02-programming-and-tools/02-python-for-ml.md)). But the list of the bell still points at every window. So they stay for ever, and whenever a ride is over, the bell calls a thousand windows that nobody can see. This mistake is so common that it has a name of its own, the [lapsed listener](https://en.wikipedia.org/wiki/Lapsed_listener_problem).

There are two ways out. Either every listener must say goodbye when it goes. Or the bell only keeps a **weak reference**. This is a note that says where something is, but it does not hold it back. The [signals of Django](https://code.djangoproject.com/ticket/35801) work in this way. But then there is a surprise on the other side:

```text
   with weak references:                0
   a lambda with a weak reference:      gone at once
```

The closed windows are gone, as they should be. But a small `lambda` that nobody else knows is thrown away as well, before the bell has rung for the first time. It is never called, and nobody tells you.

### 2. One of them crashes

Three listeners are on the list. The second one works out an average, and divides by zero:

```text
   bell:   receipt, average, (crash)
```

Ben does not get his money. His function has no mistake in it, and it knows nothing about the other two. But it was behind them in the list.

### 3. Somebody leaves while the bell is ringing

The first listener greets new guests. It wants to be called only once, so it takes itself off the list:

```python
    def listener(_: Ride) -> None:
        names.append("welcome")
        bell.listeners.remove(listener)
```

Then come the receipt and the driver. Who is called?

```text
   bell:   welcome, driver
```

Where is the receipt? The loop stood at place 0 of the list. Then the first listener left, and all others moved up by one. So the receipt was now at place 0, and the loop went on to place 1. **Whoever leaves takes his neighbour with him.** This is not only true for bells. Never change a list while you are walking through it.

### 4. Two bells answer each other

When a price changes, somebody wants to hear it, and changes the tariff. When the tariff changes, somebody else wants to hear it, and changes the price.

```text
   RecursionError: maximum recursion depth exceeded
```

Each of the two makes sense, and nobody has written a loop. All the same, there is one now. This is the circle of chapter [5.3](03-design-principles.md), but you find it in no `import`. It only exists while the program is running.

### A sturdy bell

Against the traps 2 and 3, two small changes are enough:

```python
    def ring(self, ride: Ride) -> None:
        problems = []
        for listener in tuple(self.listeners):
            try:
                listener(ride)
            except Exception as problem:  # noqa: BLE001 - it is reported below
                problems.append(problem)
        if problems:
            raise ExceptionGroup("some listeners have failed", problems)
```

The word `tuple` makes a copy, and the loop walks through this copy. And whoever crashes no longer stops the others. The bell collects the problems, and reports all of them at the end. An `ExceptionGroup` is an error that contains other errors.

```text
   sturdy: receipt, average, driver, (1 problem reported)
   sturdy: welcome, receipt, driver
```

In real work, you will rarely write a bell yourself, because your framework has one. But now you know what to ask about it. *Does it hold its listeners in memory? What happens to the others when one of them crashes? And in which order are they called?*

## [L3] How it works inside: what is left of the 23

### The same bill, twice

The book of 1994 was written for a certain kind of language, [somewhere between C++ and Smalltalk](https://www.informit.com/articles/article.aspx?p=1404056), as one of its authors said later. What do its patterns look like in a language of today?

We have built every scene from the café twice. The folder `classic` follows the book, with classes for everything. The folder `today` does the same in the shortest way that Python has to offer. And because one can only compare two things that do the same, both have to pass the same exam (chapter [5.3](03-design-principles.md)): every scene must print the same lines.

Take the bill. Ana and Ben want to split it. This is the **strategy** in the way of 1994:

```python
class Split(ABC):
    @abstractmethod
    def shares(self, eaten: Eaten) -> list[int]: ...


class EqualParts(Split):
    def shares(self, eaten: Eaten) -> list[int]:
        return [sum(eaten.values()) // len(eaten)] * len(eaten)


class EachHisOwn(Split):
    def shares(self, eaten: Eaten) -> list[int]:
        return list(eaten.values())


class Bill:
    def __init__(self, eaten: Eaten, split: Split) -> None:
        self.eaten = eaten
        self.split = split

    def text(self) -> str:
        shares = zip(self.eaten, self.split.shares(self.eaten), strict=True)
        return ", ".join(f"{name} {cents / 100:.2f}" for name, cents in shares)
```

And this is the same thing today:

```python
def equal_parts(eaten: Eaten) -> list[int]:
    return [sum(eaten.values()) // len(eaten)] * len(eaten)


def each_his_own(eaten: Eaten) -> list[int]:
    return list(eaten.values())


def bill(eaten: Eaten, split: Callable[[Eaten], list[int]]) -> str:
    shares = zip(eaten, split(eaten), strict=True)
    return ", ".join(f"{name} {cents / 100:.2f}" for name, cents in shares)
```

Look at the class `Split`. It has a single method. What do you do with an object that can do only one thing? You call it. So it is a function, and it only wears the clothes of a class. In a language where you cannot hand over a function, you need these clothes. In Python, you write `bill(eaten, equal_parts)`, and nothing is missing.

### Of 92 classes, seven are left

![Every square was a class, and only the blue ones are left. For each of the 23 patterns, a row of squares, one for every class of the version from 1994. The abstract factory has nine, and most others have three to six. Only seven of the 92 squares are blue: one for abstract factory, two for visitor, and one each for adapter, mediator, prototype and singleton](images/04-5-every-square-was-a-class-and.png)

*For each of the 23 patterns, a row of squares, one for every class of the version from 1994. The abstract factory has nine, and most others have three to six. Only seven of the 92 squares are blue: one for abstract factory, two for visitor, and one each for adapter, mediator, prototype and singleton*

In the way of 1994, the 23 scenes need 92 classes and 475 lines of Python. The short versions need 7 classes and 168 lines. For 17 of the patterns, not a single class is left. Peter Norvig had already seen something like this in 1996. In the languages Lisp and Dylan, he said in a talk, [16 of the 23 patterns are either invisible or simpler](https://www.oreilly.com/library/view/fluent-python/9781491946237/ch06.html).

Look at the seven that are left: `Table`, `Coffee`, `Till`, `Jukebox`, `Kitchen`, `Bar` and `HeadWaiter`. **All of them are things that you could meet in the café.** Many of those that have gone, such as `Split`, `Builder` and `Walk`, were only there for the pattern.

Where have they gone? You find them again in quite ordinary things:

| What has become of it | Patterns |
| --- | --- |
| A function that you hand over, or several of them | Strategy, factory method, template method, observer, bridge, chain of responsibility, abstract factory |
| A function that gives back a function | Decorator, command |
| A function, and nothing else | Adapter, builder, facade |
| A word of the language or of its library | Iterator (`yield`), prototype (`copy.replace`), proxy and flyweight (`@cache`) |
| `match`, or a small recursion | Visitor, interpreter, composite |
| A dictionary | State |
| A value that never changes | Memento: the old value itself is the photo |
| A variable in a module | Singleton |
| Still a class | Mediator |

### The clothes have gone, the problem has not

Nobody writes the four classes of the iterator any more. But you still walk through many things every day, and the problem that the pattern describes is the same as in 1994. It is only that the language has learned the answer. And the name is still useful, because you can talk to a colleague about it.

Please be careful with our count, though. We have written both versions ourselves. And we have chosen scenes that are as small as possible, so that every thing can do only one thing. That is why a function is enough. In our week at Rides, the classes have stayed. `Remembering` must keep its answers, and `History` needs its two piles.

So this is the rule: **for one ability, take a function. For several abilities that share something, take a class.** Do not begin with the clothes.

## [L3] In practice

### Where does it hurt?

Nobody should begin the day with the question *which pattern can I use today?* Begin with what hurts:

| What you see in the code | Think of |
| --- | --- |
| Several switches, and only some combinations make sense | State |
| The same `if kind == ...` stands in five functions | A table from the kind to a function (strategy), or `match` in one place |
| A word from a file or from a button decides which thing is made | A dictionary from the word to a class. This is all that is left of the factories |
| Units or names are changed in many places | Adapter |
| The same three lines stand around many functions: measure, write down, try again | Decorator |
| A function ends with a list of people who want to know | Observer |
| A program asks every second whether something is ready | Observer |
| *Back*, *once more*, *later* or *tonight at three* | Command |
| One thing, or many things, or many things in many things | Composite |
| A call with nine arguments, and five of them are `None` | Arguments with names and defaults. In Rust, a builder |
| Eight calls in the right order, only to get one thing done | Facade: write one function that does it |
| The same long text lies in memory a million times | Flyweight |
| *There may be only one of it* | No pattern at all, as you will see below |

### Four that people mix up

If you draw them, an adapter, a decorator, a proxy and a facade look the same: something stands in front of something else. Job interviews love this question. The difference is not in the picture. It is in the *why*:

| Pattern | What the caller sees | Why it is there |
| --- | --- | --- |
| **Adapter** | Another shape than before | Because two things do not fit together |
| **Decorator** | The same shape, and something more happens | Because you want to add something, and to be able to take it away again |
| **Proxy** | The same shape, and the same answers | Because somebody must decide when, where or for whom the real thing works |
| **Facade** | A new and smaller shape, in front of many things | Because the way through all of them is too long |

A second pair is *strategy* and *state*. In both, you exchange what a thing does. But a strategy is chosen by somebody from outside, and it knows nothing about the others. A state changes by itself when something happens, and it knows which one comes next.

### Listen to the names

How common are patterns in real programs? One can hear it in the names. We have collected the names of all types in three standard libraries (Java 25, Python 3.15 and Rust 1.100), and searched for four words (`names.py`):

```text
in the name        Java   Python     Rust
(all types)       7,124    2,559    1,803
factory             119        1        0
visitor              14        1        0
builder              70       10       12
iterator            116       12       73
```

There are 119 factories in Java, one in Python, and none in Rust. Of course, things are made in Python, too. But there, a class is itself something that you can call and hand over, so every class is its own factory. And nobody needs a visitor where there is a `match`. The iterators are at home everywhere.

This tells you two things. If you come from Java to Python or Rust, leave your factories at home. And if you read Java, listen to the names, because they help you. In the framework Spring, there is a class with the name [`AbstractSingletonProxyFactoryBean`](https://github.com/spring-projects/spring-framework/blob/v7.1.0/spring-aop/src/main/java/org/springframework/aop/framework/AbstractSingletonProxyFactoryBean.java). It sounds like a joke. But read it from the end: it is a building block (Spring calls it a *bean*) that makes (*factory*) a stand-in (*proxy*), and only one of them (*singleton*). And it is not finished yet, because others are meant to build on it (*abstract*).

### The one that people regret

There is one till in the café. So is it not natural that there is only one in the program, too, and that everybody can reach it from everywhere? This was the idea of the **singleton**. Here are two tests for it:

```python
def test_a_guest_pays() -> None:
    Till.instance().take(500)
    assert Till.instance().cents == 500


def test_a_new_day_begins_with_nothing() -> None:
    assert Till.instance().cents == 0
```

Both of them are right. But look what happens when they run:

```text
each one alone:
  test_a_guest_pays passes
  test_a_new_day_begins_with_nothing passes
together:
  test_a_guest_pays passes, test_a_new_day_begins_with_nothing FAILS
  test_a_new_day_begins_with_nothing passes, test_a_guest_pays passes
```

The first test has left 5 euros in the till, and the second one finds them. So the result depends on the order. Whoever touches the till is connected with everybody else who touches it, and no argument and no `import` tells you about it. It is a hidden arrow from everybody to everybody.

In 2009, Erich Gamma was asked what he would change in the book, and he answered: “[I’m in favor of dropping Singleton. Its use is almost always a design smell](https://www.informit.com/articles/article.aspx?p=1404056).” He is one of the four authors.

The way out is not exciting. Make *one* till in `main.py`, and hand it to everybody who needs it (chapter [5.3](03-design-principles.md)). That there is only one is a fact about the café. That everybody can reach it from everywhere is a decision, and not a good one.

### Guilty on all counts

On November 3, 1999, the four authors of the book [stood before a court](https://www.laputan.org/patterns/gang-of-four.html). It was at a conference in Denver. They were accused of *crimes against computer science*. Kent Beck was the prosecutor, nearly 2,000 programmers were the jury, and all four were found guilty.

It was a joke, and the accused played along. But like all good jokes, it had a serious side. By then, some people were putting patterns into their programs because they knew them, and not because they needed them. A program that could be read in five minutes became a tour through forty classes.

So here are four rules, against too much of a good thing:

1. **Write the simple thing first.** An `if` with two cases is not an illness.
2. **Wait for the second wish** in the same direction. Then you know what must be free to change, and you do not have to guess (YAGNI, chapter [5.3](03-design-principles.md)).
3. **Take the smallest form.** A function before a class, and a table before five classes.
4. **Name things after what they do**, and mention the pattern in the docstring. `Remembering` tells the reader more than `MapDecorator`.

And do not be afraid to take a pattern out again. If nobody has used the freedom in two years, it is only a detour.

## [L3] Rust: patterns that the compiler can read

The same 23 scenes also exist in Rust, in the crate `patterns`, and they print the same lines. Many patterns look different there, because Rust has other tools: enums that carry data, traits, and ownership. Five of them are worth a closer look.

### States that carry their luggage

In Python, the state of a ride was a single word. Who the driver is, and what the ride costs, stood somewhere else, or it was `None`. In Rust, every state carries what is known at that moment, and nothing else:

```rust
pub enum State {
    New,
    Accepted { driver: String },
    Driving { driver: String },
    Finished { driver: String, cents: u32 },
    Paid { cents: u32 },
    Cancelled,
}
```

A new ride has no driver. This is not a `None` that somebody must check. The field does not exist. And whoever wants to know the price must first show that the ride is finished. The table turns into a `match`:

```rust
    Ok(match (state, button) {
        (S::New, B::Accept { driver }) => S::Accepted { driver },
        (S::New | S::Accepted { .. }, B::Cancel) => S::Cancelled,
        (S::Accepted { driver }, B::Start) => S::Driving { driver },
        (S::Driving { driver }, B::Finish { km }) => S::Finished { driver, cents: 325 + 95 * km },
        (S::Finished { cents, .. }, B::Pay) => S::Paid { cents },
        (state, _) => return Err(state),
    })
```

The last line stands for all empty cells of the sheet of paper. It is comfortable, but it has a price. If somebody adds a new state one day, the compiler does not ask any more what the buttons should do there. If you want to be asked, write the empty cells down one by one.

### The compiler at the door

You can go one step further, and give every state a type of its own:

```rust
    impl Ride<Accepted> {
        pub fn new(guest: &str) -> Self {
            Ride { guest: guest.into(), state: Accepted }
        }

        pub fn start(self) -> Ride<Driving> {
            Ride { guest: self.guest, state: Driving }
        }
    }

    impl Ride<Driving> {
        pub fn finish(self, km: u32) -> Ride<Finished> {
            Ride { guest: self.guest, state: Finished { cents: 325 + 95 * km } }
        }
    }
```

The method `pay` only exists for a `Ride<Finished>`. Whoever wants to pay before he has arrived does not get past the compiler:

```text
error[E0599]: no method named `pay` found for struct `Ride<Driving>` in the current scope
```

A few lines further down, it even says where he would find it:

```text
   = note: the method was found for `Ride<Finished>`
```

And nobody can arrive twice. The method `finish` takes the ride itself (`self`, without a `&`). After that, the old ride does not exist any more:

```text
error[E0382]: use of moved value: `ride`
```

This is called [**typestate**](https://doc.rust-lang.org/stable/embedded-book/static-guarantees/typestate-programming.html). A monkey has no chance here, because a wrong program does not even come into the world.

Which of the two should you take? If you know the state while you are writing the code, take the types. An example is a connection that is opened, used and closed. If the state only comes in while the program is running, from a button or from a database, take the enum. The compiler cannot know in which state a ride is that you have just read from a table.

### Step by step

In Python, you write `Order("museum", "airport", seats=3)`, and everything else has a default. Rust has no such arguments. If a thing has many parts that may be missing, you build it step by step:

```rust
    let order = Order::new("museum", "airport").seats(3).child_seat().note("two bags");
```

This is a **builder**. Every method takes the order, changes one thing, and gives it back:

```rust
    pub fn seats(self, seats: u8) -> Self {
        Order { seats, ..self }
    }
```

What must be there, `new` asks for at once. What may be there gets a method. The [guidelines for Rust](https://rust-lang.github.io/api-guidelines/type-safety.html) recommend this for complicated values, and the standard library does it, too. `std::process::Command` collects the name of a program and its arguments, and starts it at the end. So its name is *Command*, but first of all, it is a builder.

### An adapter in one line, and boxes with a type

The trait `Map` is ours. So we may put it directly onto the type from Boston, without a class in between:

```rust
impl Map for miles_ahead::Client {
    fn km(&self, start: &str, end: &str) -> u32 {
        (self.find_route(start, end) * 1.609344).round() as u32
    }
}
```

If neither the trait nor the type is yours, this is not allowed, as you saw in chapter [5.3](03-design-principles.md). Then put a small type of your own around the foreign one, as with the cents and the kilometres of chapter [5.2](02-clean-code.md). This is the **newtype**, and it is the adapter of Rust.

A decorator says in its type what is inside of it:

```rust
impl<M: Map> Map for Remembering<M> {
    fn km(&self, start: &str, end: &str) -> u32 {
        let ask = || self.inner.km(start, end);
        *self.known.borrow_mut().entry((start.into(), end.into())).or_insert_with(ask)
    }
}
```

So `Counting<Remembering<Client>>` is one type, and the compiler sees all boxes at once. In level L4, you will see what it makes of this.

### Two pens for one notebook

The bell is the pattern that Rust likes least. Two listeners want to write into the same notebook:

```text
error[E0499]: cannot borrow `notebook` as mutable more than once at a time
```

In Python, nobody minds. In Rust, two parts of a program cannot hold a pen for the same page at the same time (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)). But this is just what a listener is: somebody who writes somewhere, at a moment that he does not choose himself.

The usual way out is a channel. The kitchen calls nobody any more. It sends a message, and every guest reads it when he has time:

```rust
/// The kitchen holds one end of every channel, and the guests hold the other ends.
fn bake(dish: &str, guests: &[(&str, Sender<String>)]) {
    for (guest, buzzer) in guests {
        // An error only means that the guest has already left.
        let _ = buzzer.send(format!("{guest} hears: the {dish} is ready"));
    }
}
```

And two of our four traps have gone. Whoever has left is no longer held in memory, and `send` says that he is gone. And if a guest crashes while he is reading, the kitchen and the others do not notice.

So you have now met four patterns that do not stand in the book of 1994: typestate, newtype, the builder with one method for each part, and the channel. Every language grows its own. Erich Gamma [says the same](https://www.informit.com/articles/article.aspx?p=1404056): sooner or later, patterns appear in every language.

## [L4] Guarantees and limits

### Two rules from school

Why do so many patterns shrink to a function or to a `match`? This is not a matter of taste. It follows from two rules that you learned in school:

```math
x^{a+b} = x^a \cdot x^b \qquad\qquad x^{a \cdot b} = (x^a)^b
```

To see it, count functions. A function gets one of 3 inputs, and answers yes or no. For each input, it chooses one of 2 answers. So there are 2 · 2 · 2 = 2³ = 8 different functions, and no more. In general, there are xᵃ functions from *a* inputs to *x* answers.

### A visitor is a match in other clothes

Take the first rule. In a very small town, a ride is *either* a city ride with 1, 2 or 3 kilometres, *or* an airport ride in the left or in the right lane. This makes 3 + 2 = 5 possible rides. So there are 2⁵ = 32 different questions about a ride that you can answer with yes or no.

A visitor has two methods, one for the city and one for the airport. For the first one, there are 2³ = 8 possibilities, and for the second one 2² = 4. Together, these are 8 · 4 = 32.

![One function for five rides is the same as two functions, for three and for two. On the left, one function answers for five rides: 1, 2 and 3 kilometres in the city, and the left and the right lane at the airport. On the right, the same five answers are divided between two functions, one for the three city rides and one for the two airport rides. Both sides have 32 possibilities](images/04-6-one-function-for-five-rides-is.png)

*On the left, one function answers for five rides: 1, 2 and 3 kilometres in the city, and the left and the right lane at the airport. On the right, the same five answers are divided between two functions, one for the three city rides and one for the two airport rides. Both sides have 32 possibilities*

This is no coincidence. You can cut every question into two methods, and glue every two methods together to one question. Nothing gets lost, and nothing is left over. The program `powers.py` has done it with all of them:

```text
questions with yes or no: 32
visitors with two methods: 32
different visitors made from the questions: 32
every visitor is there: True
```

So a visitor and a `match` are the same thing, written down in two ways. Whoever has a `match` does not need a visitor.

It also tells you what a visitor cannot do. In chapter [5.1](01-programming-paradigms.md), there was a table with one row for each kind of ride and one column for each question. With `match`, a new column is easy, and a new row is hard. With a visitor, it is just the same. It only helps in a language in which a new column would be hard otherwise.

### An object with one method is a function that remembers

Now the second rule. A price depends on the tariff and on the distance. Let there be 2 tariffs, 3 distances and 4 possible prices. A function with two inputs has 2 · 3 = 6 cases, so there are 4⁶ = 4,096 such functions.

You can also do it in two steps. First, you only give the tariff, and you get back a function that still wants to know the distance. There are 4³ = 64 functions from a distance to a price. For each of the 2 tariffs, you choose one of them, and this makes 64² possibilities:

```text
functions with two inputs: 4096
functions that return a function: 4096
```

Again the same. And now think of an object with a single method. What you give to its constructor is the first input. What you give to its method is the second one. So **an object with one method is a function that remembers something.** This is why strategy, command, factory method and template method all shrink to the same thing. And it is why a class remains when an object has two methods or more that share something.

### Add, and do not multiply

The third rule is even simpler. If a thing has *this and that*, its possibilities are multiplied. If it is *this or that*, they are added.

```text
five switches: 32
six states: 6
```

The monkey found its strange rides between these two numbers. With switches, you build a large space, and then you must guard its corners for ever. With states, you build only what may exist. Yaron Minsky has made a saying out of this that many people know by heart: [make illegal states unrepresentable](https://buttondown.com/hillelwayne/archive/making-illegal-states-unrepresentable/).

### What does a box cost?

Every pattern is a detour. What does the machine pay for it? In `layers.py` and in the crate, every box asks the one inside, and adds one cent. We have measured it four times:

|  | No box | Eight boxes | One box more |
| --- | --- | --- | --- |
| Python | 27 to 29 ns | 192 to 225 ns | 20 to 25 ns |
| Rust, `Box<dyn Price>` | 1.1 to 1.6 ns | 9.4 to 10.1 ns | 1.0 to 1.1 ns |
| Rust, `Plus<P>` | 0.6 to 0.7 ns | 0.6 to 0.7 ns | nothing |

In the second line, the program finds out what is inside of a box while it is running. In the third line, the type says it. So the compiler looks through all eight boxes, and makes a single addition out of eight. In the finished program, nothing of the pattern is left.

And even in Python, a box costs 25 billionths of a second. A question to Boston takes many thousand times as long. So the time is hardly ever a reason against a pattern, except in the innermost loop of a calculation. The real price is paid by the person who reads the program, and has to open one box after the other.

### What do we really know?

There are experiments with patterns, and they are honest enough to contradict each other:

- **In 2001, patterns looked good.** 29 professionals [changed small programs](https://ps.ipd.kit.edu/english/176_778.php), some with a pattern and some with a simpler solution. In most of the nine tasks, the pattern helped, or at least it did no harm. In a few of them, it did.
- **In 2004, it depended on the pattern.** [44 paid participants](https://ps.ipd.kit.edu/886.php) did similar tasks at the computer. After a short course, the groups with an observer and with a decorator needed only about half as much time. The composite was hard for many of them, because of the recursion. And with the visitor, things got worse. Only 7 of 22 people used it at all, although it was already there, and there were more mistakes.
- **In 2011, the first experiment was repeated three times.** [Two results were mixed, and one did not fit at all](https://forrt.org/flora-replication-atlas/doi/10.1109/32.988711/).
- **Coding assistants know the names.** But when they have to continue a project, they [often miss the patterns](https://arxiv.org/abs/2501.04835) that it already has. So tell them (chapter [5.13](13-ai-assisted-software-development.md)).

One thing fits together here. The visitor, which is only a disguised `match`, is also the pattern that people found hardest.

And one limit remains for all of them. A pattern opens a program in *one* direction. With a bell, a new listener is easy. But if all listeners need one more piece of information, you have to open every one of them. No pattern can tell you which direction will be needed. This is still your job.

## [L5] At scale and in production

With one ride, a pattern is a matter of order. With a million rides, it becomes a matter of memory and money. And between two computers, you meet the same ideas under new names.

### The same word, a million times

On the slip for the kitchen stands *14*, and the recipe hangs on the wall. This is the **flyweight**, and its hour comes when things become many. The program `share.py` reads a million rides from a file. Every ride has a driver, a car and a kind. There are 200 drivers, 5 cars and 2 kinds, so there are only 207 different words. How many texts lie in memory after that?

```text
as it comes     231 MB   3,000,000 texts in memory
shared           80 MB         207 texts in memory
```

Whoever reads a file gets a new text for every field. So the words *Toyota Corolla* lie in memory about 200,000 times. In the second version, every word goes through `sys.intern`. It looks whether Python already knows this text, and then gives back the old one:

```python
    share = sys.intern
    rows = csv.reader(lines(number))
    return [(share(who), share(car), share(kind)) for who, car, kind in rows]
```

Databases and table programs do the same. They write every word of a column down once, in a small dictionary, and the column itself only contains numbers (chapter 10.5). This works for one reason only: **nobody ever changes a text.** As soon as somebody can change what is shared, he changes it for a million others.

### Two ways back, and both together

Marta had one plan and one wish: *back!* Now there is a plan with 1,000 rides, and 100,000 steps in two days. And somebody asks: *what did the plan look like on Tuesday at noon?*

You know two patterns for this. The **memento** is a photo of everything. The **command** is a list of all steps. With a photo after every step, you would keep 100 million entries. With the steps alone, you would have to repeat everything from the beginning. So take both:

![Load the last photo, and repeat only the steps since then. A time line from Monday to Tuesday evening with four photos and nine small steps between each two of them. Somebody asks for Tuesday at noon. An orange arrow leads from the photo of Tuesday morning over six steps to this moment](images/04-7-load-the-last-photo-and-repeat.png)

*A time line from Monday to Tuesday evening with four photos and nine small steps between each two of them. Somebody asks for Tuesday at noon. An orange arrow leads from the photo of Tuesday morning over six steps to this moment*

But after how many steps should there be a photo? The program `back.py` tries it out:

```text
100,000 steps in a plan with 1,000 rides
photo after     entries kept   entries read for one way back
     10 steps     10,002,979            999
    100 steps      1,090,725          1,043
  1,000 steps        199,436          1,498
 10,000 steps        110,000          5,778
100,000 steps        101,000         51,444
```

The middle line is a good place, and you can say why. The plan has 1,000 entries, and there is a photo after every 1,000 steps. So all photos together are as large as all steps, and you keep at most twice as much as necessary. And on the way back, you repeat at most as many steps as the photo has entries, so you read at most twice as much as necessary. **Take a photo after as many steps as the thing has entries.** Then you never pay more than double, on either side.

Databases work in this way. They write down every step in a log, and now and then they take a photo, the *checkpoint* (chapter [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md)). A film on your telephone does it, too: a whole picture from time to time, and in between only what has changed.

### How often does pytest ring?

What does a bell look like in a program that is used all over the world? pytest has put nearly everything on bells. Its version 9.2 has 52 of them, and even its own parts are only listeners. We have added a listener that does nothing but count (`hooks.py`):

```text
pytest 9.2.0 has 52 bells
plugins at the start: 33, and one of them is ours
one empty test:       116 rings
101 empty tests:      2016 rings
for every further test: 19 rings
```

For every test that does nothing at all, 19 bells ring, and 63 listeners are called. This is the reason why you can teach pytest nearly anything without opening one of its files. And it is the reason why nobody can read from top to bottom what happens during a test. Both are the same decision.

### The onion of a web server

Most web frameworks build a server from boxes around boxes. Here, they are called **middleware**. Each layer sees the request on its way in, and the answer on its way out, and it can also answer by itself. So it is a decorator and a chain of responsibility at the same time. Here is one of the three layers in `server.py`:

```python
def only_friends(app: App) -> App:
    def layer(who: str, path: str) -> Answer:
        if who not in {"ana", "ben"}:
            return 401, "who are you?"
        return app(who, path)

    return layer
```

A second one writes down every answer, and a third one catches crashes and turns them into the answer 500. In which order do you put them around the program?

```text
logged(no_crash(only_friends(rides)))
  in the log: ana /rides 200; eve /rides 401; ana /crash 500
no_crash(logged(only_friends(rides)))
  in the log: ana /rides 200; eve /rides 401
```

The guests notice no difference. But in the second order, the crash is missing in the log:

![A crash flies past every layer until somebody catches it. Two onions of three layers around the program rides, from which a crash comes. On the left, no_crash catches it, and logged, the outer layer, writes it down. On the right, logged lies inside, and the crash flies past it to no_crash, the outer layer. In this log, there is not a word about it](images/04-8-a-crash-flies-past-every-layer.png)

*Two onions of three layers around the program rides, from which a crash comes. On the left, no\_crash catches it, and logged, the outer layer, writes it down. On the right, logged lies inside, and the crash flies past it to no\_crash, the outer layer. In this log, there is not a word about it*

The layer `logged` waits for an answer, but there comes none. The crash flies past it. So on the very day on which you need the log, the important line is not there. In chapter [6.3](../part-06-backend-engineering-with-rust/03-http-service-from-scratch.md), you will build such an onion for real. Then ask of every layer: ***what does it see, and what flies past it?***

### The same patterns between computers

The further you get in this guide, the larger the pieces become. The ideas stay the same:

| Inside of one program | Between computers | Chapter |
| --- | --- | --- |
| Observer: a list of functions | A service such as Kafka, and whoever wants to know reads along | 6.11, 8.10 |
| Command: a slip of paper that can wait | A queue of jobs, and workers that take the next one | 6.11 |
| Command: a way back for every step | A *saga*: for every step, there is a second one that makes up for it | 8.9 |
| State: one word, and a table | One column in a database, and a rule which change is allowed | [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md) |
| Memento and command: photos and steps | A checkpoint and a log | [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md) |
| Proxy: somebody stands in front | A reverse proxy, or copies all over the world | 4.10, 8.3 |
| Decorator: a box around it | A *sidecar*, a small program next to every service | 8.12 |
| Adapter: a plug between two shapes | An *anti-corruption layer* in front of an old system | 8.12 |
| Facade: one door | An *API gateway* | 8.12 |

But one thing is new, and it changes the price of all of them. Inside of a program, a call comes back, or it crashes. Between two computers, there is a third possibility: nothing happens, and you do not know why (chapter 8.1). The bell may ring twice, or not at all. The slip of paper may get lost, or be cooked two times. This is why the patterns of Part VIII begin where those of this chapter end.

## Summary

- A pattern is a problem that comes back, together with an answer, a name and a price.
- The name is half of the gift. It turns many pieces into one thing that fits into a head.
- Ask the same question every time: what is free to change here, without the others noticing?
- Draw the states of a thing on a sheet of paper. Every empty cell is a question that somebody must answer.
- An adapter stops a foreign shape at the border. A decorator takes a thing, and is such a thing itself. A command turns a step into a thing. A composite treats one and many alike.
- Where you put a box decides what it sees, and what flies past it.
- With an observer, whoever wants to know leaves his address. But a bell has four traps: listeners that nobody has taken off the list, a crash that silences the others, somebody who leaves in the middle, and two bells that answer each other.
- Most patterns of 1994 are a function, a table or a word of the language today. The problems are still there.
- A visitor is a `match` in other clothes. An object with one method is a function that remembers something.
- Add, and do not multiply. Build only what may exist, and you do not have to forbid the rest.
- That there is only one of a thing is a fact. That everybody can reach it from everywhere is a decision, and usually a bad one.
- When things become many, share what never changes, and take a photo after as many steps as the thing has entries.
- Write the simple thing first. Take the smallest form of a pattern, and take it out again if nobody uses its freedom.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Design pattern** | A name for a problem that comes back, an answer that has worked, and its price |
| **State** | One word says what a thing is now, and a table says what may come next |
| **Adapter** | Stands between two shapes that do not fit together |
| **Decorator** | A box around a thing that looks like the thing itself |
| **Observer** | Whoever wants to know puts himself on a list, and is called |
| **Command** | A step that has become a thing. It can wait, be written down, or be undone |
| **Composite** | One thing and many things answer the same question |
| **Strategy** | A function that you hand over, and that says how something is worked out |
| **Facade, proxy** | One simple door in front of many things, and a stand-in in front of one thing |
| **Builder** | Puts something together step by step |
| **Flyweight** | Many things share one heavy part that never changes |
| **Memento** | A photo of an earlier moment |
| **Visitor** | One method for every kind of thing. Today, this is a `match` |
| **Singleton** | Only one of a thing, and everybody can reach it from everywhere |
| **Weak reference** | Knows where something is, but does not hold it back |
| **Lapsed listener** | A listener that nobody has taken off the list |
| **Typestate** | Every state has a type of its own, and the compiler checks the order |
| **Newtype** | A small type of your own around a foreign one |
| **Middleware** | The layers of a web server. Each of them sees the request first, and the answer last |

## Exercises

1. **L2.** Which pattern is this? (a) Your bank sends you an SMS as soon as money arrives. (b) At a conference, somebody translates for you. (c) A present in paper, and the paper in a bag. (d) *The same as yesterday, but two of them.* (e) A travel agency books the flight, the hotel and the taxi with one call. (f) In a text program, you go back ten steps. (g) `sorted(rides, key=price)`. (h) A traffic light.
2. **L2.** A colleague repairs the ride with the five switches. In `start`, he now writes `if self.accepted and not self.cancelled:`. How many of the seven strange combinations are left? Take a guess, and then try it out with `monkey.py`.
3. **L2.** A table in the café is free, reserved or taken. There are three buttons: *reserve*, *sit down* and *leave*. Draw the nine cells. For which of them must you ask the owner?
4. **L2.** Write a box `Loud` for the map that prints every question. Where do you put it if you want to see what Boston is really asked?
5. **L2.** The café has five kinds of news and four ways to tell them. How many classes do you need if every mixture is a class of its own? And how many with a bridge?
6. **L2.** Maya wants to give 10 percent off to a trip with at least five rides. The day of the museum from Friday has three parts. Does it get the discount? What do you ask Maya, and what do you have to add to the code?
7. **L2.** Why can you undo `Assign`, but not an SMS? Find two more steps that have no way back. What can you do instead?
8. **L3.** While the bell is ringing, the first listener puts another one on the list. Is the new one called in the same round? Answer for `Bell` and for `SturdyBell`.
9. **L3.** Adapter, decorator, proxy or facade? (a) A function `backup()` that calls five programs in the right order. (b) An object that looks like a large picture, but reads the file only when somebody wants to see it. (c) `gzip.open` makes something that you read like any other file. (d) A class that makes an old library with French names look like your agreement.
10. **L3.** In Rust, you write `Command::new("ls").arg("-l")`, and later `.spawn()`, perhaps even several times. Which part of this is a builder, and which part is a command in the sense of the book?
11. **L3.** The two tests of the till depend on their order. Think of two ways to repair this. Which one is better?
12. **L4.** There are three kinds of rides, with 2, 3 and 4 possible values. How many questions with yes or no are there? How many visitors?
13. **L4.** A payment is open, or it has been made in cash or by card, or it has failed for one of three reasons. How many possibilities does a type have that allows only this? And how many if you take three fields: paid (yes or no), the kind of payment (or `None`), and the reason (or `None`)?
14. **L4.** Two rules around a price: 10 percent less for the museum, and 25 percent more at night. Each of them rounds to whole cents. Does their order matter?
15. **L5.** A plan has 500 rides, and there are 20,000 steps a day. After how many steps do you take a photo? How many entries do you keep per day?

### Answer sketches

1. (a) Observer. (b) Adapter. (c) Decorator. (d) Prototype. (e) Facade. (f) Command, or memento if the program keeps old versions. (g) Strategy. (h) State.
2. Five. The colleague has closed one hole. But a ride can still be cancelled on the way, and a ride that is over can still set off again. As long as every button only looks at its own switches, you repair one hole after the other.
3. *Reserve* leads from free to reserved, *sit down* from free or reserved to taken, and *leave* from taken to free. Ask about *sit down* at a reserved table: is it the guest who has reserved it? And about *reserve* at a table that is taken: is this for later? Then a single word is perhaps not enough for this table.
4. It looks like `Counting`, with a `print` instead of the counter. It belongs inside, directly around `MilesMap`. Outside, it would show what the guests ask.
5. 5 · 4 = 20 classes, and 5 + 4 = 9 with a bridge. This is adding instead of multiplying once more.
6. It has three parts, but five rides. So the question is what counts: the parts, or the rides in them? For the rides, a `Trip` needs a second method that counts, and that asks its parts again. The composite makes it easy to ask everybody the same question. You must only say which one.
7. The plan belongs to us, so we can put the old name back. The SMS has left our house. Two others are a payment to another bank, and a door that a robot has opened. All that you can do is a second step that makes up for the first one: money back, or a second message.
8. With `Bell`, yes. The loop walks through the list itself, and the list has just become longer. With `SturdyBell`, only at the next ring, because the loop walks through a copy. If a listener puts itself on the list again every time, a `Bell` never stops.
9. (a) Facade. (b) Proxy. (c) Decorator: it is a file, it has a file inside, and it does something more. (d) Adapter.
10. `new` and `arg` are the builder. They only collect. The finished value is a command: a step that has become a thing, and that somebody can carry out later, and more than once.
11. You can empty the till before every test. Then every new test must think of it. Or you give every test a till of its own, as an argument. This is better, because no test can forget it.
12. 2⁹ = 512, because there are 2 + 3 + 4 = 9 possible rides. There are 2² · 2³ · 2⁴ = 4 · 8 · 16 = 512 visitors. It must be the same number.
13. 1 + 2 + 3 = 6. With three fields, there are 2 · 3 · 4 = 24, and 18 of them make no sense, for example a payment that has been made and has failed.
14. Yes, sometimes. On paper, 0.9 · 1.25 is the same as 1.25 · 0.9. But each rule rounds, and so 3,250 of the 10,000 prices up to 100 euros differ by a cent. Decide on one order, and write it down.
15. After 500 steps, because the plan has 500 entries. This makes 40 photos a day with 20,000 entries, and 20,000 steps. Together, these are 40,000 entries, twice as many as the steps alone.

## Interview questions

- **L2. What is a design pattern?** A name for a problem that comes back in many programs, together with an answer that has worked, and its price. It is neither a library nor a finished piece of code. The name is important in itself, because a team can talk about a design in a few words.
- **L2. Which three families are there?** Creational patterns such as builder and factory method say how things are made. Structural patterns such as adapter, decorator and composite say how things fit together. Behavioral patterns such as observer, strategy and state say how things work together.
- **L2. What is the difference between adapter, decorator, proxy and facade?** An adapter changes the shape, because two sides do not fit. A decorator keeps the shape and adds something. A proxy keeps the shape and decides when, where or for whom the real thing works. A facade gives you one simple door to many things.
- **L2. What is the difference between strategy and state?** Both exchange what a thing does. A strategy is chosen from outside, and it does not know the others. A state changes by itself when something happens, and it knows which one may come next.
- **L2. When do you use an observer, and what is its price?** When something happens and more and more others want to know about it. The sender does not have to know them. The price is that you can no longer read in the code who reacts, in which order, and what happens if one of them fails.
- **L2. How would you model the life of an order?** With one state instead of several boolean fields, and with a table that says which state may follow which one. I would draw this table with the people who know the business, because the empty cells are questions to them.
- **L3. How do you build undo?** Either every step is an object that knows how to do and how to undo itself (command), or you keep the old version (memento). Commands need little memory, but every step needs a way back. Photos are simple, but large, unless the data never changes and can be shared.
- **L3. Is singleton an antipattern?** Usually. The problem is not that there is only one, but that everybody can reach it from everywhere. Tests influence each other, and the dependencies are invisible. Make one object in `main`, and hand it over.
- **L3. What is the lapsed listener problem?** A listener is no longer needed, but it is still on the list. So it stays in memory, and is still called. Either every listener signs off, or the sender only keeps weak references. Then somebody else must hold the listener, or it is gone at once.
- **L3. Is a Python decorator with `@` the decorator pattern?** Nearly. Both put something around a thing without changing its shape. But `@` works when a function is defined, for all callers and for good. The pattern works on single objects while the program is running, and you can combine the boxes freely.
- **L3. Why does Rust need builders, and Python hardly ever?** Python has arguments with names and defaults. Rust has neither. A builder replaces them with one method for each part. With types, it can even check at compile time that nothing is missing.
- **L3. What is typestate, and when is it the wrong choice?** Every state is a type of its own, so a call in the wrong state does not compile. It is wrong if the state only becomes known while the program is running, for example when it comes from a database. Then take an enum.
- **L4. Why have so many patterns of 1994 disappeared in modern languages?** Because an object with a single method is a function that remembers something, and because a visitor is the same as a `match`. In a language that has functions as values and pattern matching, you do not need the classes. The problems and the names remain.
- **L4. What does *make illegal states unrepresentable* mean?** Choose types that can only express what may exist. Fields multiply the possibilities, and alternatives add them. So take an enum with data instead of several optional fields, and you do not have to check for nonsense any more.
- **L4. Do patterns make a program slow?** Hardly ever. In our measurement, a box around a call cost 20 to 25 nanoseconds in Python, one nanosecond with dynamic dispatch in Rust, and nothing with generics. The larger price is paid by the reader.
- **L5. Does the order of middleware matter?** Yes. Each layer only sees what comes past it. If the layer that writes the log lies inside of the one that catches crashes, a crash flies past the log. Ask what each layer sees on the way in, on the way out, and in the case of an error.
- **L5. How do you keep the history of a large object?** Write down every step, and take a photo from time to time. A good distance is as many steps as the object has entries. Then storage and reading cost at most twice as much as necessary. Databases do this with their log and their checkpoints.

## Further reading

- **L2.** [Pattern 167: Six-Foot Balcony](https://urbigenous.net/a-pattern-language/pattern-167.html) from *A Pattern Language* by Christopher Alexander, Sara Ishikawa and Murray Silverstein. It takes two minutes, and afterwards you will look at houses with other eyes.
- **L2–L3.** [Design Patterns](https://en.wikipedia.org/wiki/Design_Patterns) by Erich Gamma, Richard Helm, Ralph Johnson and John Vlissides, 1994. Read the first chapter, and look the patterns up when you need them.
- **L2–L3.** [Python Design Patterns](https://python-patterns.guide/) by Brandon Rhodes goes through the old patterns one by one, and asks what is left of them in Python.
- **L3.** [Design Patterns 15 Years Later](https://www.informit.com/articles/article.aspx?p=1404056), a conversation with three of the four authors. They say which patterns they would add, and which one they would drop.
- **L3.** [Design Patterns in Dynamic Languages](https://norvig.com/design-patterns/) by Peter Norvig, 1996. The slides are old, and still surprising.
- **L3.** [Rust Design Patterns](https://rust-unofficial.github.io/patterns/), a free book by many authors, with idioms, patterns and also bad habits.
- **L4.** [Making Illegal States Unrepresentable](https://buttondown.com/hillelwayne/archive/making-illegal-states-unrepresentable/) by Hillel Wayne, who also shows where the idea ends.
- **L4.** [A Controlled Experiment Comparing the Maintainability of Programs Designed with and without Design Patterns](https://ps.ipd.kit.edu/886.php) by Marek Vokáč and others, 2004. It tells you which patterns people found easy, and which ones they did not.
- **L5.** [The Show Trial of the Gang of Four](https://www.laputan.org/patterns/trial.html), with all charges. Under the jokes, there is a good list of what can go wrong with a good idea.

In this chapter, a monkey has pressed 60,000 buttons. In a moment, it has found something that nobody had thought of, and that no careful reading had shown. This is a strange thought. We ourselves can only test what comes to our mind. So how do you write tests that find the mistakes that do *not* come to your mind? How many tests are enough? And how do you find out whether your tests are any good at all? This is the next chapter: testing software (5.5).

---

[Contents](../README.md) · [Part V](README.md) · [← 5.3 Design principles](03-design-principles.md) · [5.5 Testing software →](05-testing-software.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
