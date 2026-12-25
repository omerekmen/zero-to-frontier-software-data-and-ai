# 5.9 Architectural styles

[Contents](../README.md) · [Part V](README.md) · [← 5.8 Application architecture](08-application-architecture.md) · [5.10 API design →](10-api-design.md) · [Code](code/)

In March 2020, a man wanted to buy two night shirts in the village of Baarle. The shop was open. The shirts were there. But the assistant had to say: I am sorry, [the shirts are in Belgium](https://www.dutchnews.nl/2020/03/border-shop-split-in-two-sorry-no-shirts-theyre-in-belgium).

In Baarle, the border between the Netherlands and Belgium runs through streets, through houses, and also through the middle of this shop. In that spring, Belgium had closed most of its shops because of the new virus, and the Netherlands had not. So somebody put a tape on the floor, and [only half of the shop was open](https://www.brusselstimes.com/all-news/belgium-all-news/102653/coronavirus-only-half-a-store-opens-on-the-dutch-belgian-border/):

![One shop, two countries. A shop from above, with a dashed line through the middle. On the left, in the Netherlands, stands a guest. The night shirts lie on the right, in Belgium, and his way ends at the line](images/09-1-one-shop-two-countries.png)

*A shop from above, with a dashed line through the middle. On the left, in the Netherlands, stands a guest. The night shirts lie on the right, in Belgium, and his way ends at the line*

A border in the middle of a shop sounds like a bad joke. But it also has a good side. One half was closed, and the other one could go on. Each half decides for itself, and nobody has to ask the other one.

This has its price. About 8,500 people live in Baarle, and they have [two of everything](https://focusonbelgium.be/en/facts/beer-bar-belgium-toilet-netherlands): two town halls, two fire brigades, two police stations. Only a few things belong to both, such as [the library](https://en.wikipedia.org/wiki/Baarle). And in which country does a house stand if the border runs through its kitchen? There is a simple rule: the front door decides. One woman is said to have [swapped her door with a window](https://www.aol.com/articles/town-where-international-border-runs-193847848.html), because she wanted to stay Belgian.

Rides stands at such a point now. At the end of the last chapter, the teams were in each other’s way. One of them wants to change the bills every day, and the other one is happy with one new map in a month. Whenever somebody delivers something, the whole program stops for a moment. Does Rides need a border in the middle? Or three of them, or thirty?

There are several well-known ways to build a whole system, and they are called **architectural styles**. One question will help us to compare them, and it will come back in every section: ***what can this part do alone?***

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L3 | The big idea, see for yourself, formal setup, by hand, code | Tell seven styles apart, say what a part can do alone in each of them, and build the same small program as one house, as four houses, and with slips on a rail |
| L4 | + How it works inside, in practice, Rust, guarantees and limits | Measure what a border costs, keep the rooms of one large program apart, know when a cook may sleep, and take one part out of an old program while it is running |
| L5 | + How many houses does a company need? | Choose a style that fits the teams, the load and the money that you have, and explain why the answer is usually a smaller number than people expect |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [5.8 Application architecture](08-application-architecture.md) | Doors, tools, and *paper, bank, paper* | L3 |
| [5.7 Domain-driven design](07-domain-driven-design.md) | Bounded contexts, and news between them | L3 |
| [4.3 Operating systems](../part-04-how-software-works/03-operating-systems.md) | Processes, and how they end | L3 |
| [4.8 HTTP and the web](../part-04-how-software-works/08-http-and-the-web.md) | A question and an answer over the network | L3 |
| [1.7 Probability](../part-01-mathematical-foundations/07-probability.md) | How to multiply chances | L3 |
| [5.3 Design principles](03-design-principles.md) | The average reach of a change | L4 |
| [4.2 How a computer runs a program](../part-04-how-software-works/02-how-a-computer-runs-a-program.md) | Nanoseconds, microseconds and milliseconds | L4 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Traits and `Result` | L4 |

This chapter begins with L3. If you have never seen a program that is built from several parts, read chapter [5.8](08-application-architecture.md) up to L3 first.

The programs were run with Python 3.15.2, pytest 9.2.0 and Rust 1.100.1 on Linux, on a virtual machine with two cores. Where you see nanoseconds or milliseconds, every program was run four times. Everything else gives the same result every time, and this is also true for the games with dice.

## [L3] The big idea

### One kitchen, or ten?

Think of a small restaurant with one kitchen. If the cook needs more soup, he calls it over his shoulder. Nobody writes anything down, and a moment later, the pot is there. There is one fridge, one cash desk, and one key for the morning.

Now think of a food hall. It has ten stands, and every stand has a cook, a fridge and a cash desk of its own. If the oven for the pizza breaks, you can still have a soup. The soup stand can change its menu at noon, and it does not have to ask anybody. And on a cold day, it puts a second pot on the fire, while the ice cream next door does nothing at all.

But then a family arrives, and each of the four wants something else. So they stand in four queues, and when the noodles are ready, the pizza is cold. And somebody has to pay for ten fridges.

Is a food hall better than a restaurant? This is the wrong question. It is good for something else.

### What does *alone* mean?

The word can mean four things, and it helps to keep them apart:

1. **To change.** Can somebody understand and change this part without reading all the others?
2. **To be delivered.** Can its new version go to the guests while the others stay as they are?
3. **To fall over.** If this part breaks, do the others go on?
4. **To grow.** If everybody wants soup today, can you buy only another pot for soup?

For most teams, the first one is by far the most important. And it is the only one for which you do not need a second house. A room with a door is enough.

### Seven plans

![Seven plans for the same restaurant. Seven small drawings. Monolith: six parts in one box, connected in every direction. Modular monolith: one box with four rooms. Service-oriented: three boxes on a common bus. Microservices: six small boxes with lines between them. Event-driven: three boxes that look at slips on a rail. Serverless: six boxes, and four of them are asleep. Microkernel: a core with five parts plugged into it](images/09-2-seven-plans-for-the-same-restaurant.png)

*Seven small drawings. Monolith: six parts in one box, connected in every direction. Modular monolith: one box with four rooms. Service-oriented: three boxes on a common bus. Microservices: six small boxes with lines between them. Event-driven: three boxes that look at slips on a rail. Serverless: six boxes, and four of them are asleep. Microkernel: a core with five parts plugged into it*

| Plan | In the kitchen | In a program |
| --- | --- | --- |
| **Monolith** | One kitchen, and everybody works everywhere | One program, one delivery, and usually one database. The word is Greek, and means *a single stone* |
| **Modular monolith** | One kitchen with stations: sauces, cold dishes, the grill. Nobody reaches into the drawer of somebody else | One program with rooms, and every room has a front door |
| **Service-oriented** | A hotel. One laundry works for all its restaurants, and one office passes on all the orders | A few large services for a whole company, often connected by a common *bus* |
| **Microservices** | The food hall | Many small programs. Each of them has its own data, and is delivered alone |
| **Event-driven** | The waiter hangs a slip on the rail, and goes on. Whoever it concerns has a look | Whoever has news writes it down. The others read it when they can |
| **Serverless** | A cook who comes when somebody orders, and is paid for each dish | Functions that somebody else wakes up, copies and switches off |
| **Microkernel** | A kitchen machine with one motor and many attachments | A small core, and everything else is a plug-in |

These are not seven kinds of animals, so that every system is exactly one of them. The first four say where the borders are. The fifth one says how the parts talk to each other. The sixth one says who runs the kitchen, and the last one says who may add something. A real system is often three of them at once.

## [L3] See for yourself

### Four parts and three houses

In this chapter, Rides has only four parts. The **map** knows the ways. The **billing** knows the prices, and writes the bills. The **post** thanks the guests with a letter. And **booking** talks to the guests and to the drivers. Each of these parts exists only once, in the folder `rides/`. But there are three houses for them:

- **One house.** All four live in the same program.
- **Four houses.** Every part is a program of its own, with a database of its own. They call each other over the network.
- **Slips on a rail.** These are four programs, too. But when a car has arrived, booking only hangs up a slip, and goes on. Billing and post read it when they are there.

### Somebody falls over

The program `half_open.py` plays the same scene twelve times. Ana is sitting in a car. Suddenly, one part is gone. This does not happen politely. The program is killed from one moment to the next, as if its computer had lost its power.

And just now, two things happen. Carl asks for a new car. And Ana arrives, so Ben taps on his phone. A little later, somebody switches the missing part on again, and we look into the books: is there a bill for Ana, and a letter?

![One part is missing. Who can go on? A table with three houses and four scenes. In one house, as soon as anybody is missing, there is no car, no bill and no letter. In four houses, without the billing there is no car, no bill and no letter, and without the post there is never a letter. With slips on a rail, the bill or the letter only comes later, and only without the map there is no car](images/09-3-one-part-is-missing-who-can.png)

*A table with three houses and four scenes. In one house, as soon as anybody is missing, there is no car, no bill and no letter. In four houses, without the billing there is no car, no bill and no letter, and without the post there is never a letter. With slips on a rail, the bill or the letter only comes later, and only without the map there is no car*

**In one house, everybody falls over together.** Carl does not get a car, because the post is broken. This sounds terrible. But it is also easy to understand: either everything works, or nothing does.

**Four houses are better, but not by as much as you might think.** Without the billing, Carl does not get a car, because nobody can tell him the price. And look at the last row. The bill is written, and then nobody opens at the post. So booking gets no answer, Ben sees an error, and the letter never comes. This is the power cut from chapter [5.8](08-application-architecture.md), right between two steps. Now it can happen on every normal day.

**With slips on a rail, nothing gets lost.** Whoever was missing comes back, reads all the slips that he has not read yet, and does his work. The bill comes later, but it comes. Only without the map, Carl still gets no car. He wants to know the price *now*, and for this, somebody has to know the way.

***What can this part do alone?*** In the second plan, surprisingly little. The four parts have moved into four houses, but they are still holding hands.

(A small mistake is not what we mean here. If one question makes no sense, all three houses say so, and go on. In our scene, somebody is really gone.)

## [L3] Formal setup

### What is a style?

An architecture belongs to one system. A **style** is a whole family of them. Roy Fielding, who has worked out the style of the web, calls it [a named set of rules](https://ics.uci.edu/~fielding/pubs/dissertation/abstract.htm). This is the important point. A style does not add anything to your program. It *forbids* something. And because everybody keeps to it, you may rely on something else:

| Style | What nobody may do | What you get for it |
| --- | --- | --- |
| **Monolith** | Run alone | Calls cost nothing, and one transaction is enough for everything |
| **Modular monolith** | Use a back door | You can change one room without reading the others |
| **Service-oriented** | Build again what the company already has | One place for every ability, for example a single list of customers |
| **Microservices** | Touch the data of somebody else | Every part can be delivered, fall over and grow alone |
| **Event-driven** | Wait for an answer | Whoever is missing does not stop the others |
| **Serverless** | Remember anything between two calls | Somebody else starts, copies and stops the program, even down to zero |
| **Microkernel** | Mention an attachment in the core | Other people can add something without asking you |

If you want the right column, you have to pay with the middle one. Many teams buy only the name.

### Who can do what alone?

| Style | Change | Be delivered | Fall over | Grow |
| --- | --- | --- | --- | --- |
| Monolith | Hardly | No | No | Only the whole house |
| Modular monolith | Yes | No | No | Only the whole house |
| Service-oriented | Yes | Often only together | Partly | Yes |
| Microservices that call each other | Yes | Yes | Only if the others can live without it | Yes |
| Microservices with events | Yes | Yes | Yes | Yes |
| Serverless | Yes | Yes | Yes | Yes, by itself |
| Microkernel | Its attachments | Its attachments | If the core protects itself | Only the whole house |

### Two ways to talk

There are two ways in which one house can talk to another one:

- **Synchronous.** I ask, and wait for the answer. Both of us have to be awake at the same moment.
- **Asynchronous.** I leave a message, and go on. You may read it an hour later.

If two parts have to be awake at the same moment, they are **coupled in time**. This explains the second house in our experiment. A border in *space* does not help much, as long as there is none in *time*.

And there are two kinds of messages. An **order**, or *command*, says what somebody has to do: *write a bill for ride 1*. Whoever sends it knows who is responsible. **News**, or an *event*, only says what has happened: *ride 1 has arrived*. Whoever sends it does not know who is listening, and does not have to know. This is what *event-driven* means.

### Some words that people mix up

| Word | Meaning |
| --- | --- |
| **Module** | A room. The border exists only in the code |
| **Process** | Something that runs. It starts and falls over as a whole |
| **Service** | A process with a front door in the network, or several copies of it |
| **Deployment** | Bringing a new version to the guests. In this chapter, we say *deliver* |
| **Distributed system** | Parts on several computers that can only write to each other. One of them can be gone while the others go on |

## [L3] Worked example by hand

### How many have to be awake?

Take a pencil. Each part of Rides is there for 99.9 percent of the time. This sounds like *always*. But a year has 8,760 hours, so each part is missing for 0.001 · 8,760 = 8.8 hours.

A wish comes true if all parts that it needs are there at the same moment. If they fall over independently of each other, you multiply their chances (chapter [1.7](../part-01-mathematical-foundations/07-probability.md)). With k parts, and the chance p for each of them:

```math
P(\text{a wish comes true}) = p^k
```

So the whole question is: how large is k? Count it for the two wishes in our experiment:

| Wish | One house | Four houses | Slips on a rail |
| --- | --- | --- | --- |
| *A car, please* | 4, because everybody falls over together | 3: booking, map, billing | 2: booking and map |
| *We have arrived* | 4 | 3: booking, billing, post | 1: booking |

Now you can calculate:

| Parts | Chance | Hours a year without it |
| --- | --- | --- |
| 1 | 0.999 = 99.90 % | 8.8 |
| 2 | 0.999² = 99.80 % | 17.5 |
| 3 | 0.999³ = 99.70 % | 26.3 |
| 4 | 0.999⁴ = 99.60 % | 35.0 |

Four houses have saved Ben nine hours a year. The slips have saved him 26. **It is not the walls that help, but the waiting that has disappeared.**

We have left out one thing, and you should know it: the rail itself. If it is gone, nobody can hang up anything. So a rail has to be small, boring, and better than everything else in the kitchen.

### A long chain

And if a wish goes through thirty houses, one after the other? Each of them is excellent, and the numbers come from `chain.py`:

| Houses in the chain | Chance | Hours a year without it |
| --- | --- | --- |
| 5 | 99.50 % | 44 |
| 10 | 99.00 % | 87 |
| 30 | 97.04 % | 259 |
| 100 | 90.48 % | 834 |

With thirty houses, these are eleven days a year, and nobody has done anything wrong.

### Who moves out first?

Lena has written down what she knows about the four parts. If one of them got a house of its own, which one would it be?

| Part | How often does it change? | How much work is it? | What does it share with others? |
| --- | --- | --- | --- |
| Booking | Every week | Most questions | The ride and its price |
| Billing | Every day | Little | The ride and its price |
| Map | Once a month | A lot of calculating | Nothing |
| Post | Hardly ever | Little, and it may be late | Nothing |

The map is a good candidate. It has another rhythm, it needs other computers, and it shares nothing with anybody. The post would be the second one. But booking and billing talk about the same ride all day long. If you put a road between these two, you will walk on it all day long. They get two rooms with a door in between.

## [L3] Code: the same parts in one house and in four

### A part that does not know its neighbours

Booking needs three things from others: a way, a price, and somebody who listens when a car has arrived. It gets all three from outside, as you know it from chapter [5.8](08-application-architecture.md) (`rides/booking/`):

```python
class Booking:
    """It needs a way, a price, and somebody who listens. It does not know where they live."""

    def __init__(self, path: Path, way: Way, price: Price, arrived: Arrived) -> None:
        self.way, self.price, self.arrived = way, price, arrived
```

And this is what it does with them:

```python
    def ask(self, guest: str, start: str, goal: str) -> tuple[int, int]:
        """A car, please. The answer is a number and a price."""
        cents = self.price(self.way(start, goal))
        entry = "INSERT INTO rides (guest, cents) VALUES (?, ?) RETURNING number"
        [number] = self.db.execute(entry, (guest, cents)).fetchone()
        return number, cents
```

### One house

In `one.py`, the neighbours are simply objects in the same program:

```python
    billing, post = Billing(path), Post(path)

    def arrived(ride: int, guest: str, cents: int) -> None:
        billing.write(ride, guest, cents)
        post.thank(ride, guest, cents)

    booking = Booking(path, Maps().way, billing.price, arrived)
    open_house(int(port), ask=booking.ask, arrive=booking.arrive)
```

### Four houses

In the village, somebody has to go over the road. This is the job of `Far` (`road.py`). It looks like the neighbour, but it turns every question into a letter:

```python
    def __getattr__(self, wish: str) -> Callable[..., Any]:
        def ask(*words: object) -> Any:
            try:
                question = json.dumps(words).encode()
                with urlopen(f"{self.address}/{wish}", question, timeout=2) as answer:
                    return json.load(answer)
            except OSError as error:
                raise NoAnswer(wish) from error

        return ask
```

Python calls `__getattr__` for every name that an object does not have. So `far.price(4.2)` becomes a letter to the address `/price`, with `[4.2]` in the envelope. And in `village.py`, the neighbours of booking are now of this kind:

```python
        case "booking":
            maps, far_billing, post = (Far(int(other)) for other in others)

            def arrived(ride: int, guest: str, cents: int) -> None:
                far_billing.write(ride, guest, cents)
                post.thank(ride, guest, cents)

            booking = Booking(path, maps.way, far_billing.price, arrived)
```

The class `Booking` has not changed by a single letter. If the rooms are clean, you can decide in one small file where everybody lives. This is why so many people advise you to begin with rooms.

### A line that looks harmless

But look at this line once more: `far_billing.price`. It looks like any other function, and it is a trap. A function in our own house has two endings: it gives an answer, or it says what is wrong. Here, there is a third one. *Nobody answers.* You do not know whether he has heard you, and you cannot see any of this in the line.

This is also why there is a `timeout=2` in the letter. Without it, booking would wait for a missing neighbour until somebody pulls the plug, and behind it, all guests would wait, too.

Martin Fowler has made a law out of this experience, the first law of distributed objects: [*“don’t distribute your objects”*](https://www.martinfowler.com/articles/distributed-objects-microservices.html). He does not mean that you may never do it. But you should never do it without noticing.

## [L3] Code: slips on a rail

### Hang it up, and go on

In many kitchens, there is a rail above the counter. The waiter hangs up a slip, and goes back to his guests. He does not wait until somebody has read it. This is our rail (`rail.py`), a table with numbers:

```python
    def hang(self, news: str, *words: object) -> None:
        entry = "INSERT INTO slips (news, words) VALUES (?, ?)"
        self.db.execute(entry, (news, json.dumps(words)))
```

Now booking gets something else in the third place. In `slips.py`, nobody calls the billing or the post any more:

```python
            booking = Booking(path, maps.way, price, partial(rail.hang, "arrived"))
```

(`partial` makes a new function out of `hang`, with the first word already filled in.) When a car arrives, booking hangs up a slip with the word *arrived*. It does not know who reads it. Perhaps nobody does, and perhaps five people do.

![Who waits for whom? Two panels with four rows for Ben, booking, billing and post. With calls, Ben and booking wait until first the billing and then the post have done their work. With a slip, Ben may drive on after a short moment, and billing and post do their work later, at the same time](images/09-4-who-waits-for-whom.png)

*Two panels with four rows for Ben, booking, billing and post. With calls, Ben and booking wait until first the billing and then the post have done their work. With a slip, Ben may drive on after a short moment, and billing and post do their work later, at the same time*

### Everybody reads for himself

On our rail, nobody takes a slip away. Everybody only remembers the last number that he has read:

```python
    def read(self, name: str, listeners: dict[str, Callable[..., None]]) -> None:
        """First do it, and then remember that it is done. So a slip may come twice."""
        for number, news, words in self.unread(name):
            if news in listeners:
                listeners[news](*words)
            entry = "INSERT OR REPLACE INTO readers VALUES (?, ?)"
            self.db.execute(entry, (name, number))
```

This small idea explains the third house in our experiment. If the billing was missing for an hour, it still knows its last number, and continues there. And if Rides wants to give points to faithful guests tomorrow, somebody writes a new reader. It can even begin with the very first slip. Nobody else has to change anything.

### What does it cost?

**The same data exist twice.** Before, booking asked the billing for every price. Now it has a copy of its own. Whenever the prices change, the billing hangs up a slip, and booking looks at the last one:

```python
            def price(km: float) -> int:
                """We have our own copy of the prices, so we do not have to ask."""
                base, per_km = rail.last("prices")
                return int(base + round(per_km * km))
```

Even a small formula exists twice now, once in the billing and once here. This is the second town hall of Baarle. You pay for it so that nobody has to ask.

**For a moment, the houses do not agree.** The car has arrived, and there is no bill yet. Usually, this takes a few milliseconds. After an accident, it can be an hour. People call this **eventual consistency**: in the end, everything fits together again.

**A slip may come twice.** Look at `read` once more. The billing writes the bill, falls over, and has not yet remembered the number. So the same slip comes again. Every reader has to be able to bear this. Our billing can, because its table allows only one bill for each ride. This is the *idempotent* of chapter [5.8](08-application-architecture.md).

In real systems, the rail is not a small table, but a program of its own, such as Kafka or RabbitMQ. You will build with them in chapters 6.11 and 6.12.

## [L4] How it works inside: what does a border cost?

### One small question

*How much are 4.2 kilometres?* The programs `border.py` and `village/`, one in Python and one in Rust, ask this question again and again. First the billing stands next to them. Then it lives in another house. Both houses are on the same computer, so there is not even a cable:

![What does one small question cost? Six bars on a scale from one nanosecond to one millisecond. Over the shoulder, a question costs 0.8 to 1.4 nanoseconds in Rust and 82 to 86 in Python. On paper it costs 5.4 to 5.6 microseconds. Over the road it costs 27 to 31 microseconds in Rust on an open line, 44 to 62 on a new one, and 0.44 to 0.58 milliseconds in Python](images/09-5-what-does-one-small-question-cost.png)

*Six bars on a scale from one nanosecond to one millisecond. Over the shoulder, a question costs 0.8 to 1.4 nanoseconds in Rust and 82 to 86 in Python. On paper it costs 5.4 to 5.6 microseconds. Over the road it costs 27 to 31 microseconds in Rust on an open line, 44 to 62 on a new one, and 0.44 to 0.58 milliseconds in Python*

Over the shoulder, the question costs almost nothing. In Rust, the compiler has even put the whole little function into the place where it is called. On paper, which means into JSON and back again, it already costs more than five microseconds. And over the road, a question in Python costs 5,000 to 7,000 times as much as before. In Rust, it is more than 20,000 times.

Is this much? For one question, it is not. Nobody notices half a millisecond. But listen to how two cooks talk to each other: *Salt? Here. The large pan? Here. Hot enough? No.* Over the road, nobody can talk like this. If a page asks 200 small questions, one after the other, this takes 17 microseconds in one house. Over the road, it takes a tenth of a second, and there is no real network yet.

**So a border also changes the shape of the questions.** In a room, many small ones are fine. Over the road, you ask one large question: *please give me everything that I need for this ride.* James Lewis and Martin Fowler say that a good door inside a program is [usually not a good door for a service](https://www.martinfowler.com/articles/microservices.html). This is why you cannot simply cut a room out of a house, and put it down somewhere else.

### Four bills

Time is only the first bill. For every border, you get four of them:

| Bill | What it means | What you have to build |
| --- | --- | --- |
| **Time** | Thousands of times as much for each question | Fewer and larger questions |
| **A third ending** | *Nobody answers* | A limit for your patience, and a plan: try again, use an old answer, or say no in a friendly way |
| **Two truths** | No `with` reaches over the road. Two houses can never change something in one single step | *Paper, bank, paper*, or slips on a rail |
| **Two of everything** | Deliveries, logs, alarms, backups, and somebody who gets up at night | Tools that do most of this by themselves |

The last one is often the largest. If a guest calls because his ride has no bill, you need the notes from five houses, and you have to know which of them belong together (chapter 6.14).

### Two kitchens, one fridge

There is a way to pay all four bills and to get nothing for them. Two teams have two programs, but only one table in the database. This is what happens in `fridge.py`:

```text
both programs read the same table
  Monday   the report says: 15.06 EUR
  Tuesday  the report says: no such column: cents
```

On Tuesday, the team of the billing has given a new name to one of its columns. All of its tests are green. But nobody has told them that there is a report, and that it looks into their fridge every night.

So these two programs cannot be delivered alone, however many roads lie between them. This is called a **distributed monolith**. It has all the borders of a food hall, and still everybody has to ask everybody.

If somebody else really needs your data, give him a front door. In a database, this can be a **view**, a table that only looks like one:

```sql
CREATE VIEW bills_for_others AS SELECT ride, cents FROM bills
```

Whoever changes the table also takes care of the view. Then the report still says 15.06 euros on Tuesday, and the team may call its columns whatever it likes.

## [L4] How it works inside: a house with rooms

### The front door, and the back door

The first *alone* was: change something without reading everything else. For this, you do not need a road. You need rooms, and people who use the doors.

In `rides/`, every part is a folder. Its `__init__.py` is the front door. All other files are private, for example `streets.py`, which knows how the map finds a way, or `books.py`, in which Marta keeps her bills. But Python does not stop anybody from using the back door. One line is enough: `from ..billing.books import Books`.

So there is a guard again. The one in chapter [5.8](08-application-architecture.md) asked whether an arrow points inwards. This one asks whether you have come through the front door. It reads its rules in `fence.toml`:

```toml
[booking]
asks = []  # it gets everything that it needs from outside
tables = ["rides"]

[billing]
asks = []
tables = ["bills"]
```

The last line is the one that most people forget. A room does not only have a door, it also has a fridge. **Every table belongs to exactly one room.** So the guard also reads the questions to the database, and looks at every name behind `FROM`, `JOIN`, `INTO` and `UPDATE`. Oscar has tried three shortcuts:

```text
  booking/__init__.py, line 1: this is the back door of billing
  maps/streets.py, line 1: the table bills belongs to billing
  post/__init__.py, line 1: post may not ask booking
```

### But I need both tables!

*Show me all rides together with their bills.* Until now, this was one question with a `JOIN`. Now booking has to ask at two doors, or the billing offers a view. This hurts, and it is supposed to hurt here. With two houses, you would have the same pain, and a road on top of it. In one house, you find out early whether the wall stands in the right place. And if it does not, you move it in an afternoon.

### A very large one

Behind Shopify and its shops stands one single program. In 2020, it had [2.8 million lines of Ruby and 37 rooms](https://shopify.engineering/shopify-monolith), and hundreds of people were working on it. A guard named *Packwerk* reads every change, and says no if somebody uses a back door. A few things have moved into houses of their own, but only for a good reason. One of them handles the credit cards, so that nothing else ever has to see their numbers.

The team is honest about the hard parts, too. After three years, only about a third of the rooms had this guard. And some of the early rules made the program worse, because people changed their problem until it fitted the rule.

### Why rooms first?

- **A wrong wall is cheap.** In a house, moving it costs an afternoon. Between two houses, it costs months.
- **Every later move begins here.** If a room has a door and a fridge of its own, you can carry it out. If not, you cannot.
- **Perhaps you will never need more.**

## [L4] How it works inside: a cook who sleeps

### He comes when somebody orders

At four in the morning, nobody wants a soup. But in your own restaurant, you pay the cook also for sitting there. With **serverless** functions, the kitchen belongs to somebody else. You only hand in a recipe. If an order arrives, a cook comes. If ten arrive at once, ten cooks come. If nobody orders for a while, they all go home, and you pay for each dish. (Of course there are servers. They are only not yours.)

No other plan can grow as well as this one, and it can even shrink to nothing. But the first guest after a break has to wait until the cook has put on his shoes. This is called a **cold start**. Our `cook.py` is such a program. It comes, answers one question, and goes home:

| The cook | How long does one price take? |
| --- | --- |
| Is awake, and we ask him over the road | 0.43 to 0.49 ms |
| Has to come first | 20.9 to 23.8 ms |

And our cook lives next door. In a cloud, somebody first has to find a free computer, and carry the program there. For its own service, Amazon speaks of [less than 100 milliseconds to more than a second](https://aws.amazon.com/blogs/compute/operating-lambda-performance-optimization-part-1), for less than one call in a hundred.

### How many guests wake him up?

This depends on how many guests there are. The program `cold.py` takes the 1,157 orders of the Friday from chapter [5.7](07-domain-driven-design.md). Then it takes only every tenth of them, and only every thirtieth, as if Rides had started in a village:

![Where hardly anybody orders, everybody has to wake up the cook. Three rows for one day. With 1,157 orders, the cook is awake nearly all day, and 3 guests wake him up. With 116 orders, there are 43 short pieces, each of them with a guest who has to wait. With 39 orders, every single one wakes him up](images/09-6-where-hardly-anybody-orders-everybody-has.png)

*Three rows for one day. With 1,157 orders, the cook is awake nearly all day, and 3 guests wake him up. With 116 orders, there are 43 short pieces, each of them with a guest who has to wait. With 39 orders, every single one wakes him up*

In the city, three guests in a whole day have to wait. In the village, everybody has to. And the village is just the place for which a sleeping cook is so cheap.

If the orders came evenly, λ of them in a minute, you could calculate it. The chance that nobody orders for T minutes is (chapter [1.7](../part-01-mathematical-foundations/07-probability.md)):

```math
P(\text{the cook sleeps}) = e^{-\lambda T}
```

For 386 orders a day and ten minutes, this gives 6.9 percent. On our Friday, it was only 2.1, because people like to go out at the same time.

### When does it fit?

| It fits well | It fits badly |
| --- | --- |
| Work that comes seldom, or in waves: a picture that somebody uploads, a report at the end of the month | Work that never stops. A cook who is paid by the dish, and cooks all day long, is the most expensive of all |
| Small things that can be done alone | Long things. At Amazon, a cook has to be ready [after 15 minutes](https://aws.amazon.com/lambda/faqs) |
| Cooks who do not have to remember anything | A thousand cooks who all open a line to the same database at once |

A team at Amazon Prime Video has learnt this in public. Their program looks for errors in video streams. The first version had many small serverless parts, and each of them handed the pictures on to the next one. It was ready quickly, but it could carry [only about five percent of the expected load](https://infoq.com/news/2023/05/prime-ec2-ecs-saves-costs). And the most expensive thing was not the work itself, but to hand on the pictures, and to direct all the parts. In 2023, they put all parts back into one single program, and it [cost 90 percent less](https://thenewstack.io/return-of-the-monolith-amazon-dumps-microservices-for-video-monitoring/).

## [L4] How it works inside: a machine with attachments

### A core that knows nobody

A good kitchen machine has a motor and a socket. Whoever has built the motor does not know what people will plug into it in ten years. This is the idea of the **microkernel**, or *plug-in* architecture.

Our machine calculates prices (`machine/core.py`). It asks everybody who is plugged in whether he wants to change something:

```python
    def price(self, order: Order) -> int:
        cents = 325 + round(95 * order.km)
        for name, change in self.attachments.items():
            if name in self.switched_off:
                continue
            try:
                cents = change(order, cents)
            except Exception as error:  # noqa: BLE001  it was written by somebody else
                self.switched_off[name] = repr(error)
        return cents
```

An attachment is a file in a folder. This one is for the airport, which wants three euros from every car:

```python
def change(order: Order, cents: int) -> int:
    return cents + 300 if order.goal == "airport" else cents
```

Nobody has mentioned this file anywhere. The core loads whatever lies in the folder. So somebody whom you have never met can add a rule, and he does not even have to ask you.

### And if an attachment is broken?

The attachment for the rain was written in a hurry. It divides by the hour, and at midnight, the hour is zero. This is the output of `attach.py`:

```text
attachments: airport, night, rain
  castle   15:00          5.25 EUR
  airport  23:00         12.81 EUR
  airport  00:00, rain   15.37 EUR
  castle   01:00, rain    6.30 EUR
switched off: rain, because of ZeroDivisionError('division by zero')
```

The core has caught the error, switched off this one attachment, and gone on. The price is a little too low, but everybody gets a car.

Do not trust this too much, though. The core can catch an error, but not an attachment that never comes back, or one that eats the whole memory. All of them live in the same program. And an attachment may do everything that the core may do, so it is also a question of safety (chapter [0.9](../part-00-orientation/09-your-workstation.md)). Whoever wants a real wall has to give each attachment a process of its own.

### You have used one all the time

pytest is such a machine. Version 9.2.0 brings 30 attachments with it, and there are only five without which it cannot work. The clear messages after an `assert`, the folder `tmp_path`, even the dots on your screen: all of these are attachments. When our `run_all.sh` says `-p no:cacheprovider`, it pulls one of them out. Eclipse, a well-known editor for programs, is without its plug-ins [only a simple editor for texts](https://www.oreilly.com/library/view/fundamentals-of-software/9781492043447/ch12.html).

The hardest part of such a machine is neither the motor nor the attachments. It is the socket. As soon as strangers have built something for it, you can hardly ever change it again. So make it small, promise little, and give it a number.

## [L4] In practice

### How to carry out a room

The map gets a house of its own. Rides is running day and night, and no guest may notice anything. In chapter [5.6](06-refactoring-and-legacy-code.md), you have met the strangler fig, and this is how it looks here. After every step, Lena can stop, or go back:

1. **Close the back doors.** Nobody uses `streets.py` from outside any more, and nobody else reads the tables of the map. The guard takes care of this. It is the largest step, and all of it happens in the old house.
2. **Ask larger questions.** One question with forty places, and not forty questions with one place.
3. **Write the third ending.** What does booking do if the map does not answer? It takes the last way that it knows. If there is none, it says: *the price will follow in a moment*.
4. **Build the new house next door.** The same code, but with a delivery, an alarm and a key of its own. Nobody asks it yet.
5. **Ask both.** For a week, booking asks the old map and the new one. It uses the old answer, and writes down every difference.
6. **Turn the switch slowly.** First for one guest in a hundred, then for ten, then for all.
7. **Pull down the old room.** Whoever forgets this has two maps from now on.

### How large is a house?

The word *micro* has misled many people. The size in lines does not matter. Ask three questions:

- Can one team own it, and really know it?
- Can it make most wishes come true without asking somebody else?
- Are all things inside that have to be true at the same moment (chapter [5.7](07-domain-driven-design.md))?

And there is a fourth one, for houses that already exist. If you always deliver two of them together, they are one house, and the road between them is only for show.

### What you need before the second house

| Before you build it | Because |
| --- | --- |
| A delivery at the push of a button (chapter 9.8) | You will need one for each house |
| All logs in one place, with a number for each wish (chapter 6.14) | One wish now leaves its traces in several houses |
| Limits for patience, and rules for trying again (chapter 8.11) | *Nobody answers* is a normal case now |
| An alarm, and somebody who hears it (chapter 9.10) | Half of the shop can be closed without anybody noticing |

If you do not have these four things for one house, twelve houses will not make it better.

### The clever bus

In the years after 2000, many large companies wanted to connect their old programs. The plan was called **service-oriented architecture**, or **SOA**, and the idea was good: every ability of the company exists only once, and everybody can use it. In the middle, there was often an *enterprise service bus*. It passed on all messages. But soon, it also translated them, decided who gets what, and knew half of the rules of the company. So the bus became the next monolith, and a single team stood in everybody’s way. Jim Webber has given a new meaning to its three letters: [*“Erroneous Spaghetti Box”*](https://www.martinfowler.com/articles/microservices.html).

The lesson is worth remembering, whatever the next fashion is called: **put the brain into the houses, and keep the roads stupid.**

### What goes wrong

| Mistake | How you notice it | What helps |
| --- | --- | --- |
| **A distributed monolith** | Two houses can only be delivered together | A fridge for every kitchen. Or go back to one house |
| **A house for every noun**: guests, seats, streets | One wish walks through nine houses | Cut along the wishes and the words, and not along the tables |
| **A clever road** | Every new rule needs the team in the middle | Stupid roads |
| **Orders that dress up as news** | The slip says *a bill must be written now*, and its author checks whether this has happened | Say what has happened. Or send an honest order |
| **Nobody knows who is listening** | You change a word on a slip, and three houses further on, something breaks | A list of all slips and their readers, and a number for every version (chapter 6.12) |
| **Too early** | Four people and eleven services | Rooms |

## [L4] Rust: a type that says who may be missing

### He says himself what can go wrong

In Python, you cannot see whether a question goes over the road. In Rust, you can write it into the type (`village/src/lib.rs`). Whoever knows the prices also says what kind of trouble he may cause:

```rust
pub trait Prices {
    type Trouble;

    /// # Errors
    /// It depends on where he lives.
    fn price(&mut self, tenths: u64) -> Result<u64, Self::Trouble>;
}
```

The one who stands next to you never causes any. For this, the standard library has a type with a wonderful name:

```rust
impl Prices for Near {
    type Trouble = Infallible;

    fn price(&mut self, tenths: u64) -> Result<u64, Infallible> {
        Ok(325 + (95 * tenths + 5) / 10)
    }
}
```

`Infallible` is an `enum` without a single variant. Nobody can ever make a value of it. So the compiler knows that this `Result` is always `Ok`, and you may write `let Ok(cents) = Near.price(42);` without looking at the other case.

### The day on which he moves out

Now he moves down the road. His trouble is called `NoAnswer` from now on. In `refused/moved_out.rs`, everything else stays as it was, and the compiler says:

```text
error[E0005]: refutable pattern in local binding
  --> moved_out.rs:22:9
   |
22 |     let Ok(after) = far(42);
   |         ^^^^^^^^^ pattern `Err(_)` not covered
```

This is not a nuisance. It is a gift. You get a list of all the places in your program that have relied on him being there, and at each of them, somebody has to decide: try again, use an old price, or say no. In Python, the same lines go on as if nothing had happened, until the first night in which nobody answers.

### Hang up after an error

This is how `Far` asks for a price. Look at what happens to the line:

```rust
    fn price(&mut self, tenths: u64) -> Result<u64, NoAnswer> {
        let mut line = self.line.take().ok_or(NoAnswer)?;
        line.get_mut().write_all(format!("{tenths}\n").as_bytes())?;
        let mut answer = String::new();
        line.read_line(&mut answer)?;
        let cents = answer.trim_end().parse().map_err(|_| NoAnswer)?;
        self.line = Some(line); // only if everything went well, we do not hang up
        Ok(cents)
    }
```

`take` picks up the line, and leaves nothing in its place. Every `?` is a way out of the function. If we leave through one of them, `line` is dropped at the end, and this hangs up. Only at the very end, we put the line back.

Why so strict? Imagine that you ask for the price of 4.2 kilometres. After one second, you lose your patience, and ask for another price on the same line. Now the old answer arrives, 724 cents, and you take it for the answer to the new question. Nobody gets an error, and the price is wrong. One of the tests plays just this scene.

The idea is not limited to Rust. **After an answer that did not come, never use the same line again.**

### What it costs

Whoever can live in both houses has to be written for both. A function that takes any `Prices` has to hand on its trouble as well, and the types become longer. For four parts, this is easy. For forty, many teams choose a simpler rule: everything that might ever move out gets `NoAnswer` from the first day, even as long as it still lives in the same house.

## [L4] Guarantees and limits

### More walls never help by themselves

In the example by hand, a wish needed k parts at the same moment, and its chance was pᵏ. Because p is smaller than 1, every additional part makes it worse. No plan in the world can change this. There are only two ways out.

The first one is a smaller k. This is what the rail does.

The second one is a second cook. If every part exists n times, and one of them is enough, a part is only missing if all of its copies are missing at the same moment:

```math
P = \left(1 - (1 - p)^n\right)^k
```

With p = 0.999, three parts and two copies of each, 26 hours a year become less than two minutes. This is why *grow alone* is worth so much. But read the small print: the copies have to fall over **independently**. Two cooks with the same recipe make the same mistake at the same moment. And if both of them stand in the same kitchen, one power cut is enough.

### You cannot have both

The road between two houses is closed. Ana wants to cancel her ride, and booking cannot reach the billing. There are only two possibilities:

- Booking **waits** until the road is open again. Then it cannot work alone.
- Booking **decides** alone. Then for a while, the two houses tell two different stories.

There is no third one, however clever you are. This is not a weakness of Rides, but a theorem, and you will prove it in chapter 8.6. Which rules allow you to decide alone, you know from chapter [5.7](07-domain-driven-design.md): put two changes together, and look whether the rule is still true.

So do not ask *how do we avoid it?* Ask Maya: *what is worse, a guest who has to wait, or a bill that is wrong for ten minutes?*

### What a border in the code can do, and what only a road can do

| Wish | Is a room enough? | Do you need a house? |
| --- | --- | --- |
| Understand a part without the others | Yes |  |
| Give a part to one team | Yes, with a guard |  |
| Deliver it alone |  | Yes |
| Protect the others if it falls over |  | Yes, or a copy of the same program that has only this job (see L5) |
| Give it other computers, or more of them |  | Yes, or such a copy |
| Keep secrets away from the others |  | Yes |
| Write it in another language |  | Usually |

Most of what people hope for stands in the first two lines.

### What is known, and what is not

- **Speed.** In 2022, Grzegorz Blinowski and others built the same application four times, and measured it. [On a single machine, the monolith was faster](https://mostwiedzy.pl/en/publication/monolithic-vs-microservice-architecture-a-performance-and-scalability-evaluation,157735-1). After our picture with the road, this is no surprise.
- **The way back.** In 2024, Ruoyu Su and others looked for companies that had [returned from microservices to a monolith](https://mdpi.com/2079-9292/13/8/1452). They found only four cases that were described well enough. The reasons were cost, complexity, scalability, performance and organisation.
- **Teams.** The researchers of DORA have asked many thousands of people for years. Teams that [can test and deliver without asking others](https://dora.dev/capabilities/loosely-coupled-teams/) do better. But they also say that this is possible with an old mainframe, and that many service-oriented systems do not have it. What counts is the *alone*, and not the number of houses.

Nobody has ever built the same company twice, once with one house and once with a hundred. So be careful with everybody who knows the answer without knowing your company.

## [L5] How many houses does a company need?

### The queue at the door

Until now, we have asked what a part can do alone while the program is running. But the teams of Rides have another problem, too. They wait for each other at the door, because everybody wants to deliver something.

The program `train.py` plays a whole year of this with dice. Every team finishes two changes a day. One delivery takes 20 minutes: all tests, the new version, and a look at the numbers. One change in twenty is broken. Then everything has to come back, and this takes the same time once more. What happens if there are more and more teams?

![How long does a finished change wait? Three lines for one to 200 teams. One by one, a change waits for 27 minutes with one team and for 56 with eight, and from ten teams on for more than two days. With one train for everybody, it waits for 34 minutes with ten teams, 82 with a hundred and 206 with two hundred. With a track for every team, it is always 26 or 27 minutes](images/09-7-how-long-does-a-finished-change.png)

*Three lines for one to 200 teams. One by one, a change waits for 27 minutes with one team and for 56 with eight, and from ten teams on for more than two days. With one train for everybody, it waits for 34 minutes with ten teams, 82 with a hundred and 206 with two hundred. With a track for every team, it is always 26 or 27 minutes*

- **One by one.** Every change travels alone. With ten teams, the track is busy for 92 percent of the day. This sounds as if there were still some room. But a queue does not grow slowly. It explodes before the track is full, because every bad morning leaves something behind for the afternoon.
- **One train for everybody.** Whoever is ready gets on. If one change is broken, all of them have to come back. And still, this works for a hundred teams. They wait for 82 minutes on average.
- **A track for every team.** Only a house of its own can give a team this. It takes 26 minutes, with ten teams and with two hundred.

So the last plan is the fastest one. But look at how far the second one goes. With fifty teams, everybody waits for less than half an hour more. As long as you are smaller than this, the queue at the door is a reason for a faster track and a common train, and not for a second house.

### One program, several jobs

Between one house and two, there is a step that many people forget. You start the same program several times, and give each copy another job. The first one answers the guests. The second one reads the slips. The third one calculates the reports at night.

There is still only one delivery, and no rule exists twice. But if the reports eat up all the memory, only the third copy falls over, and no guest notices it. And if there are many slips, you start a few more copies of the second one. So you already have two of the four *alones*: to fall over, and to grow.

How often do people do this? We have taken twelve well-known open programs, and counted what you have to start before you can use them (`houses.py`):

![How many programs is a program? Twelve rows of small boxes. Paperless and Plausible need 3 boxes, Immich 4, NetBox and Mastodon 5, Superset and Langfuse 7, ERPNext 9, Supabase and the Boutique 11, Plane 12 and Sentry 53. Sentry has only 8 programs of its own, but starts them 44 times](images/09-8-how-many-programs-is-a-program.png)

*Twelve rows of small boxes. Paperless and Plausible need 3 boxes, Immich 4, NetBox and Mastodon 5, Superset and Langfuse 7, ERPNext 9, Supabase and the Boutique 11, Plane 12 and Sentry 53. Sentry has only 8 programs of its own, but starts them 44 times*

- Eight of the twelve have at most three programs of their own.
- Half of them start one of these programs more than once. Sentry, which collects the errors of other programs, needs 53 boxes. But its people have built only eight programs. One of them runs 18 times and another one 19 times, always with a different job.
- Only the boutique has ten. It is a shop that sells nothing. Google has built it [as an example for microservices](https://github.com/GoogleCloudPlatform/microservices-demo).

### Five questions from Istio

Istio looks after the roads between microservices. So its own middle part consisted of microservices, too. What else? In 2020, its makers took all the good reasons for this, one after the other, and asked whether they were true for themselves. Do we need several languages? Does every part have a team of its own? Do we ever deliver one of them alone? Do several of them have to grow? Do the walls keep anybody out? The answer was always [no, or hardly](https://istio.io/latest/blog/2020/istiod/). So they built one single program out of all of them.

This is our question once more: ***what can this part do alone?*** And behind it stands a second one, which is even more useful: ***and do we ever do it?***

Segment learnt the same in another way. This company passes on data to many other systems, and for every one of them, it had a service of its own. In the end, there were [more than 140](https://segment.com/blog/goodbye-microservices), and every month, three more. All of them shared some code, so a small change in it meant 140 deliveries. Then the team put everything into one service. Now, a single engineer can do this in a few minutes.

### Which plan for whom?

| Your situation | Begin with |
| --- | --- |
| A weekend, a first version, one team | One house. The rooms come as soon as you know what the business is about |
| Several teams that get in each other’s way | One house with rooms, a guard, and one fast train |
| One part has much more to do than the others, or may not pull them down | The same program once more, with another job |
| One part has another language, another rhythm, or secrets of its own | A house for this part, and only for this one |
| Small jobs that come seldom or in waves | A cook who sleeps |
| Others want to hear about something, and it may take a while | Slips on a rail. They also work inside one house |
| Strangers want to add something | A core with attachments |
| Dozens of teams, and each of them has a business of its own | Many houses, and a team that only looks after roads, keys and alarms |

Count your teams before you count your services. A house without a team is a ruin. The light is still on, but nobody knows any more where the key is.

### Three sentences

Before a part moves out, somebody has to finish these three sentences:

1. *This part has to be changed, be delivered, fall over or grow alone, because …* Behind the *because*, there has to be a number, and not a feeling.
2. *We have already tried …, and it was not enough.* For example a room, a faster track, or a copy with another job.
3. *If the road is closed, a guest sees …*

Whoever can finish all three should build the house. In many meetings, it becomes quiet after the first *because*.

### But the large companies do it, too!

They do. They also have thousands of developers, and some of these do nothing else but look after roads, keys and alarms. A company with eight people has neither the problem nor the people. So never ask only what a company has built. Ask which problem it had, and whether you have the same one.

### Signs in both directions

| It is time to split | It is time to put together |
| --- | --- |
| Teams wait for each other, although the delivery is fast | Most changes touch two houses or more |
| One part needs ten times as many computers as all the others | Two houses are always delivered on the same day |
| Something that nobody needs at night pulls down the rest | One wish goes over four roads, one after the other |
| People can see secrets that are not meant for them | There are more houses than people who can repair them |

You do not have to guess. Git knows what changes together (chapter [5.3](03-design-principles.md)), and your logs know who calls whom.

And the number of houses is not a decision for life. If the walls stand in the right places, you can carry out a room, and you can also bring it back. So the most important question was never *one or many?* It is *where are the walls?*

## Summary

- A style does not add anything to a program. It forbids something, so that you can rely on something else.
- Ask for every part: *what can it do alone?* It can be changed, be delivered, fall over, or grow.
- For the first *alone*, a room with a door is enough. To fall over alone and to grow alone, a copy of the same program with another job is often enough. Only to be delivered alone, a part really needs a house of its own.
- A wish needs everybody who has to answer at the same moment. With three parts of 99.9 percent each, it already fails for 26 hours a year.
- It is not the walls that help, but the waiting that disappears. Four houses that call each other were hardly better than one. With slips on a rail, nothing got lost.
- Every border has four bills: time, a third ending, two truths, and two of everything. Over the road, a small question took thousands of times as long.
- Two programs with one common fridge have paid all the bills, and can do nothing alone.
- Every table belongs to exactly one room, and a guard has to watch the tables as well as the doors.
- A cook who sleeps is cheap where hardly anybody orders. But just there, nearly every guest has to wake him up.
- In a machine with attachments, the socket is the part that you can never change again. So keep it small.
- If somebody lives in another house, the code should say so. And after an answer that did not come, never use the same line again.
- One common train is enough for dozens of teams. And the same program can be started several times, each time with another job.
- Begin with rooms. A part moves out when somebody can finish this sentence with a number: *it has to do this alone, because …*

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Architectural style** | A family of systems that keep the same rules |
| **Monolith** | One program, one delivery |
| **Modular monolith** | One program with rooms, front doors and a guard |
| **Service-oriented architecture, SOA** | A few large services for a whole company |
| **Enterprise service bus** | A common road that also thinks, and soon knows too much |
| **Microservices** | Many small programs with data of their own, and each of them is delivered alone |
| **Event-driven** | Whoever has news writes it down, and waits for nobody |
| **Serverless** | Functions that somebody else starts, copies and stops |
| **Microkernel, plug-in** | A small core with a socket, and attachments that it does not know |
| **Synchronous, asynchronous** | I wait for your answer, or I leave a message and go on |
| **Coupled in time** | Both have to be awake at the same moment |
| **Command, event** | An order for somebody, or news for whoever is interested |
| **Eventual consistency** | For a while, two houses tell different stories. In the end, they agree |
| **Distributed monolith** | Several programs that can only be delivered together |
| **Cold start** | The first guest waits until the cook is there |
| **Service, process, module** | Something with a front door in the network, something that runs, and a room in the code |
| **Deployment** | Bringing a new version to the guests |

## Exercises

1. **L3.** Which style is it? (a) *An editor for texts. Everybody can add his own small helpers.* (b) *For every photo that somebody uploads, a program makes a small copy. At night, nothing runs.* (c) *One program with a folder for each team, and a test that reads the imports.* (d) *In a bank, all programs ask the same customer service, and all messages go through one office.* (e) *The shop writes “sold”. Stock, bills and statistics read it later.* (f) *Nine small programs, each with a database of its own, and each delivered by its own team.*
2. **L3.** What can the billing do alone in a house with rooms, and what in the plan with four houses? Use the four meanings of the word.
3. **L3.** Look at our experiment once more. In the plan with four houses, the post was gone when Ana arrived. Ben sees an error. Then the post is there again, and Ben taps a second time. How many bills are there now, and how many letters?
4. **L3.** A wish needs eight services at the same moment. Each of them is there for 99.95 percent of the time. For how many hours a year does the wish fail? What helps more: only four services, or two copies of all eight?
5. **L3.** Rides wants to give points to faithful guests, one for every full euro. Write this as a new reader of the rail. Who else has to change anything?
6. **L4.** The billing reads a slip, writes the bill, and falls over before it has remembered the number. How many slips does it read afterwards, and how many bills are there in the end? And what if it remembered first, and wrote the bill then?
7. **L4.** One page asks the neighbours 60 small questions, one after the other. How long does this take over the shoulder, and how long over the road on the same computer, in Python? And if a real network adds half a millisecond to each question? What do you do?
8. **L4.** Why does our guard also read the questions to the database, and not only the imports? Find a way to get past it.
9. **L4.** A function warns the bank if a payment looks strange. It is called 50 times a day, evenly spread, and the cook goes home after 15 minutes. How many of the calls have to wake him up? Is this bad?
10. **L4.** A cook who is paid by the second costs six times as much for each second as one whom you hire for the whole day. Up to how many hours of work a day is he cheaper?
11. **L4.** In our machine, a broken attachment stays switched off until somebody starts the machine again. Is this good? Think of the rain, and then of an attachment that refuses stolen cards.
12. **L4.** In forty places of a Rust program, you can read `let Ok(cents) = near.price(km);`. Now the billing moves out. What happens? And what would happen if there were `near.price(km).unwrap()` instead?
13. **L5.** Three developers want to build a shop. One of them says: *Let us take twelve services, like Netflix.* Answer in five sentences.
14. **L5.** Rides gets a new part. It guesses how long a ride will take, it is written in another language, and it needs a graphics card. A room, a copy with another job, or a house? Finish the three sentences.
15. **L5.** Twelve teams share a track, and one delivery takes 40 minutes. How long does a change wait, one by one and with a common train? What happens if a delivery takes only 20 minutes, or only ten? (`train.py`, the number is called `TRACK`.)
16. **L5.** You come to a company with nine services. Name five signs by which you can tell that they are a distributed monolith.

### Answer sketches

1. (a) Microkernel. (b) Serverless. (c) Modular monolith. (d) Service-oriented. (e) Event-driven. (f) Microservices.
2. In a house with rooms, it can only be changed alone. In four houses, it can also be delivered alone, and grow. But when it falls over, the others cannot go on, because booking has to ask it for every price.
3. One bill and one letter. The billing hears the same wish twice, but its table allows only one bill for each ride. Then the post writes its letter. This is what `exercises.py` says:

```text
   first tap: an error, bills: 1, letters: 0
   second tap: done, bills: 1, letters: 1
```

So a second try repairs everything, but only because both parts can bear it. And somebody has to try. A slip does this by itself.

4. 0.9995⁸ is 99.60 percent, so 35 hours a year. With four services, it is half of this. With two copies of all eight, only about one minute is left, if the copies really fall over independently of each other.
5. Nobody else changes anything. The new reader even finds the slips of the last days, 12 points for Ana and nine for Carl:

```python
        def arrived(ride: int, guest: str, cents: int) -> None:
            points[guest] = points.get(guest, 0) + cents // 100

        rail.read("points", {"arrived": arrived})
```

6. It reads the same slip once more, and there is still only one bill. The other way round, the slip would be ticked off, and the bill would never be written. So first do it, and then remember it, and take care that nothing bad happens if it comes twice.
7. Over the shoulder, it takes about 5 microseconds. Over the road, it takes 30 milliseconds, and with the network 60. Ask one large question for everything, or ask several neighbours at the same time.
8. Two rooms can be tied together by a table, and no `import` shows it. Our guard only knows names that stand in the text. So `f"SELECT * FROM {table}"` gets past, and also a view or a trigger inside of the database. It is safer if the database helps you, and gives every room a user of its own who can only open his own tables.
9. e to the power of −50 · 15 / 1,440 is 59 percent. It is not bad at all, because nobody sits there and waits. A cold start only hurts if somebody is waiting for the answer.
10. For the same money, he may work for one sixth of the day, so for four hours. If he has less to do, he is cheaper. If he has more to do, hire somebody.
11. For the rain, it is fine. Everybody gets a car, and we lose a few cents, but somebody should hear an alarm. For the stolen cards, it is terrible. The attachment breaks, and from then on, every card is good. So the core has to know for each attachment what happens without it: go on, or stop.
12. The compiler shows you all forty places, and at each of them, you have to decide something. With `unwrap`, it does not say a word. The program is built, and it stops with a panic on the first evening on which nobody answers.
13. For example: *Twelve services need twelve deliveries, twelve alarms, and somebody who gets up at night for each of them. We are three people, and we have lunch together. Netflix had a problem with very many teams, and we do not have it. Let us take one program with rooms, and a guard for the doors and the tables. If a room has to do something alone one day, it can move out.*
14. A house. *It has to grow alone and be delivered alone, because it needs a graphics card, and the other parts do not.* Here belongs the price of the card, and the number of rides per second. *We have already tried a copy with another job, but it is another language.* *If the road is closed, a guest sees* a simple guess, the way divided by the usual speed.
15. With 40 minutes, one by one, a change waits for more than two days, and with a common train for 81 minutes. With 20 minutes, it is still more than two days, and 36 minutes. With ten minutes, it is 20 and 17 minutes. On a fast track, the plan hardly matters any more. So make the tests faster first.
16. For example: They are always delivered on the same day. There is a list that says in which order. Two of them read the same table. The rules live in a common library, and a new version of it has to go everywhere at once. To test one of them, you have to start all nine.

## Interview questions

- **L3. What is an architectural style?** A family of systems that keep the same rules. It does not add anything, it forbids something. With microservices, nobody may touch the data of somebody else, and this is why each part can be delivered alone. Whoever takes only the name gets only the costs.
- **L3. What is the difference between a monolith and microservices?** A monolith is one program with one delivery. Calls are fast, they cannot get lost, and one transaction protects everything. Microservices are many programs with data of their own, and each of them is delivered alone. For this, every call can fail, and the data often agree only a little later.
- **L3. What is a modular monolith?** One program with clear parts. Every part has a public interface and its own tables, and a test checks that nobody goes around them. This gives me most of the order of microservices, and I do not need a network for it. If a part has to move out later, the hardest work is already done.
- **L3. What is the difference between a command and an event?** A command says what somebody has to do, and its sender knows who is responsible. An event says what has happened, and its sender does not know who is listening. So with commands, the sender depends on the receiver, and with events, it is the other way round.
- **L3. What do you gain with events, and what do you pay?** Nobody has to be awake at the same moment, and new listeners can come without a change at the sender. In return, data exist twice, they do not agree for a while, a message can come twice, and it is harder to follow what happens to one order.
- **L3. Why are ten services that call each other not safer than one program?** Because an order needs all of them at the same moment, and the chances are multiplied. Ten times 99.9 percent is 99.0, which means 87 hours a year. It gets better only if there is less waiting, with messages or with a copy of the data, or if every service runs several times.
- **L4. What is a distributed monolith?** Several services that can only be delivered together. The usual reasons are a common database, a common library full of rules, or calls in every direction. It has the costs of both worlds. Either I really separate the data, or I put the services together again.
- **L4. Why should every service have its own database?** Because a table is also an interface, and the widest of all. If others read my tables, I cannot rename a column without asking them. The price is that there is no common join and no common transaction any more.
- **L4. What changes if a function call becomes a call over the network?** It takes thousands of times as long, and it gets a third ending: no answer. Then I do not know whether the work was done. So I need a timeout, a key that makes a second try harmless, and fewer but larger questions.
- **L4. How do you take a service out of a running monolith?** First I clean up inside: one interface, own tables, larger questions, and a plan for the case without an answer. Then the new service runs next to the old code, and I compare their answers. I move the users over in small steps, and at the end, I delete the old part. I can stop after every step.
- **L4. When do you use serverless functions, and when not?** For small jobs that come seldom or in waves. Nobody has to look after a server, and if there is no work, it costs nothing. I do not use them for steady load, for long jobs, or if a person waits and calls are so rare that nearly each of them is a cold start.
- **L4. What is a microkernel architecture?** A small core with an interface for plug-ins that it does not know. pytest and many editors work like this. The hard part is the interface, because it can hardly be changed once strangers use it. And as long as a plug-in runs in the same process, it can pull down the core.
- **L5. Four developers want to start with microservices. What do you advise?** One program with clear parts. They do not have the problem of many teams, and nobody knows yet where the borders are. To move a border between two services is expensive, and inside of one program it is cheap. If they keep interfaces and tables clean, they can still separate something later.
- **L5. When is it time to split a monolith?** When a part has to do something alone, and I can give a number for it. For example, the teams still wait for each other although the pipeline is fast, or one part needs completely different machines. Before this, I try the cheaper ways: clear parts, faster tests, deliveries in batches, and the same program in several roles.
- **L5. Where do you cut?** Along the words and the wishes of the users, and not along the tables. I look at which rules have to be true at the same moment, which files change together, and which team is responsible. A cut is good if few wishes have to cross it.
- **L5. A company has 80 services and 25 developers. What do you do?** I look for services that are always delivered together, or that call each other for every request. These go back into one service, group by group. What really works alone stays as it is. And every service gets an owner. The aim is not a certain number, but that one team can finish most of its work without the others.

## Further reading

- **L3.** [Microservices](https://www.martinfowler.com/articles/microservices.html) by James Lewis and Martin Fowler, 2014. The article that has made the word famous, with nine marks by which you can recognise the style.
- **L3.** [Microservices and the First Law of Distributed Objects](https://www.martinfowler.com/articles/distributed-objects-microservices.html) by Martin Fowler, 2014. The old law, and what is left of it today.
- **L4.** [Under Deconstruction: The State of Shopify’s Monolith](https://shopify.engineering/shopify-monolith) by Philip Müller, 2020. Three years with rooms and a guard, and also what did not work.
- **L4.** [Architectural Styles and the Design of Network-based Software Architectures](https://ics.uci.edu/~fielding/pubs/dissertation/abstract.htm) by Roy Fielding, 2000. A style is a set of rules. The first chapters compare many of them.
- **L4.** [Architecture styles](https://learn.microsoft.com/azure/architecture/guide/architecture-styles/) by Microsoft. For each style, one page with its rules, its good sides and its problems.
- **L4.** [Microkernel Architecture Style](https://www.oreilly.com/library/view/fundamentals-of-software/9781492043447/ch12.html) by Mark Richards and Neal Ford, 2020. One chapter from a book that treats every style in the same way.
- **L4.** [Operating Lambda: Performance optimization](https://aws.amazon.com/blogs/compute/operating-lambda-performance-optimization-part-1), from the AWS blog. What exactly happens during a cold start.
- **L5.** [Introducing istiod](https://istio.io/latest/blog/2020/istiod/) by Craig Box, 2020. Five good reasons for microservices, and an honest look at each of them.
- **L5.** [Goodbye Microservices](https://segment.com/blog/goodbye-microservices) by Alexandra Noonan, 2018. How more than 140 services became one, and what is worse now.
- **L5.** [From Microservice to Monolith](https://mdpi.com/2079-9292/13/8/1452) by Ruoyu Su, Xiaozhou Li and Davide Taibi, 2024. Who has gone back, and why.
- **L5.** [Loosely coupled teams](https://dora.dev/capabilities/loosely-coupled-teams/) by DORA. What teams can do alone, and how you can measure it.
- **For everybody.** [The house with a border running through the front door](https://www.brusselstimes.com/1987760/hidden-belgium-the-house-with-a-border-running-through-the-front-door). A visit to Baarle.

In Baarle, the shops on both sides of the line have been open again for a long time. The border is still there, but the guests walk across it without looking down. It only becomes important again when one side has to decide something alone. This is the best that you can say about a border.

Rides has made its decision, too. It stays one house with clean rooms, and a guard watches the doors. Only the map moves out, because it needs other computers. On its first day in the new house, the team of the map sends a letter: *What exactly do you want to ask us, and what should our answer look like? Please think carefully. We cannot change it any more when half of the city uses it.* Nobody at Rides had thought about this. As long as you live in one house, you simply call. How do you write down a door so that strangers can use it, and so that it is still right in five years? This is the next chapter: API design (5.10).

---

[Contents](../README.md) · [Part V](README.md) · [← 5.8 Application architecture](08-application-architecture.md) · [5.10 API design →](10-api-design.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
