# 5.10 API design

[Contents](../README.md) · [Part V](README.md) · [← 5.9 Architectural styles](09-architectural-styles.md) · [5.11 Documenting and deciding →](11-documenting-and-deciding.md) · [Code](code/)

When a lamp is broken, you buy a new one, and screw it in. Nobody asks you which company has built the lamp, or how old the house is. It fits.

This was not always so. By 1892, there were [fourteen kinds of sockets](https://gutenberg.org/cache/epub/68326/pg68326-images.html) on the market, and a lamp for one of them did not fit into the others. One of the fourteen came from Thomas Edison. His [patent](https://patents.google.com/patent/US251554) is from December 27, 1881, and he is said to have found the idea on [the lid of a can](https://en.wikipedia.org/wiki/Edison_screw). In 1900, seventy of a hundred lamps in the United States already had his thread. For the other sockets, people could buy adapters at a very low price. A few years later, nearly the whole world used the same thread, and only England kept its own.

Now look at what has happened since then, on both sides of it:

![Everything has changed, but not the socket. Five lamps in a row: a thread of carbon, a wire of metal, gas in a tube, diodes, and diodes with a radio. All of them have the same blue thread at the bottom. Below the wall, the power comes from steam, from water and coal, and from wind and sun](images/10-1-everything-has-changed-but-not-the.png)

*Five lamps in a row: a thread of carbon, a wire of metal, gas in a tube, diodes, and diodes with a radio. All of them have the same blue thread at the bottom. Below the wall, the power comes from steam, from water and coal, and from wind and sun*

In front of the thread, everything has changed. A lamp of today has nothing in common with a lamp of 1881, and some of them even have a small computer inside. Behind the thread, everything has changed as well. And all these people never had to ask each other. The only thing that has stayed as it was is a few centimetres of metal in the middle.

This is what everybody dreams of who builds a door for programs.

At the end of the last chapter, the map of Rides moved into a house of its own, and its team sent us a letter: *What exactly do you want to ask us, and what should our answer look like? Please think carefully. We cannot change it any more when half of the city uses it.* And there is Nuno. He stands at the night desk of a hotel, and he has a program of his own that wants to order cars. We do not know this program. We cannot repair it, and nobody at the hotel will change it because we have had a nice idea on a Monday.

How do you build a door that still fits in many years, although everything in front of it and behind it will change? One question will help us, and it comes back in every section: ***who will notice if we change this?***

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself | Say what an API is, why it is a promise, and why even a small change can hurt somebody whom you do not know |
| L3 | + Formal setup, by hand, code | Cut a program into things with addresses, build a door with clear errors, pages that do not slip, and orders that may arrive twice, and say for every change whether it is allowed |
| L4 | + The guard, names or numbers, exactly what I need, in practice, Rust, guarantees and limits | Let a program guard your promises, explain what gRPC and GraphQL do differently, change a door without breaking it, and say goodbye to an old one |
| L5 | + A promise to a thousand strangers | Choose a style for each door of a company, learn from two real doors and their mistakes, and decide who may promise something |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.8 HTTP and the web](../part-04-how-software-works/08-http-and-the-web.md) | Questions and answers, methods as promises, statuses | L2 |
| [5.9 Architectural styles](09-architectural-styles.md) | Two houses, a road between them, and *nobody answers* | L3 |
| [5.8 Application architecture](08-application-architecture.md) | Doors, and *paper, bank, paper* | L3 |
| [4.5 Concurrency](../part-04-how-software-works/05-concurrency.md) | Two people who want the same thing at the same moment | L3 |
| [3.1 What data is](../part-03-data/01-what-data-is.md) | Bits and bytes, and how text becomes numbers | L4 |
| [5.3 Design principles](03-design-principles.md) | Hidden arrows, and what a caller may know | L4 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | `enum`, `match` and `Result` | L4 |

If you have never seen a program that talks to another program, begin with chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md) up to L2, and come back.

The programs were run with Python 3.15.2, pytest 9.2.0 and Rust 1.100.1 on Linux, on a virtual machine with two cores. Where you see milliseconds, every program was run four times. Everything else gives the same result every time, and this is also true for the games with dice.

## [L2] The big idea

### A socket for programs

You use such doors all day long. The weather on your telephone comes from the computer of a weather service. When you pay in a shop on the internet, the shop asks a bank. Somewhere, somebody has written down what one may ask, and what the answer looks like. This agreement is called an **API**, an *application programming interface*. It is a socket for programs.

There are always two sides. The one who offers the door is the **provider**. The one who uses it is the **client**. And they are like the builder of a house and the maker of a lamp: usually, they have never met.

### Why is this harder than a function?

Inside of your own program, you may rename a function whenever you like. Your editor finds all the places where it is called, and the tests tell you whether you have forgotten one. After ten minutes, everything is as if it had always been like this.

With a door, this does not work any more:

- **You do not see who calls.** Perhaps nobody does, perhaps ten thousand programs do.
- **You cannot change them.** They belong to other people, and these people have other things to do.
- **They do not change at the same time as you.** Ana has installed our app two years ago, and has never updated it. The program on her telephone is as old as this, but it talks to the server of today.

So an API is not a piece of code. It is a **promise**. The code behind it may change every day, as long as the promise is kept.

### What is written on a door?

A good door answers three questions, and most bad ones have forgotten the third:

1. **What may I ask?** *A car, please, from the station to the castle.*
2. **What will I get?** *A number, a price, and the time at which I have asked.*
3. **What happens if it does not work?** *There is no such place.* Or: *You have already asked.* Or nobody answers at all, and I do not know whether a car is coming.

### Three rules that you can remember

1. **You can always promise more tomorrow, but never less.** A new door in the wall hurts nobody. A door that has disappeared hurts everybody who wanted to go through it. So begin small, and leave out everything that you are not sure about.
2. **Describe what your guests want to do, and not what your house looks like inside.** Nuno wants a car. He does not want to know that there is a table with the name `rides_new_2`. If you show it to him, you can never tidy up again.
3. **People also rely on what you have never promised.** They do not read the letter. They look at what comes out of the wall, and build something that fits.

The third rule sounds like an exaggeration. The next section shows that it is not.

## [L2] See for yourself

### One answer, and four people who read it

Two years ago, Rides opened a first small door. If somebody asked about a ride, this came out:

```json
{"number": 17, "state": "on_the_way", "cents": 525, "driver": "Ben", "arrives": "2026-12-18T23:52:00+01:00"}
```

Four programs read such answers, and nobody has touched them since then:

- **Ana’s app** says: *Ben is coming at 23:52, 5.25 EUR*. For every state, it knows one sentence.
- **Nuno’s screen** at the hotel likes order. It has a form with exactly these five fields, and each of them has a type.
- **Marta’s table** adds up the prices. She has not used a library for JSON, but searches in the text for ` "cents":  ` and the digits behind it.
- **A careful program** takes only what it needs. If it does not know something, it has a plan: *Your ride goes on*.

### Ten good ideas

Now the people at Rides want to make their door better. They have ten ideas, and all of them are small. The program `old_phones.py` tries each of them on all four readers:

![Ten small changes, and somebody notices every one of them. A table with ten changes and four programs. Every change breaks at least one of the three ordinary programs, or makes it say something wrong. The careful one bears nine of the ten, and only when the cents have another name, it says that the price is unknown](images/10-2-ten-small-changes-and-somebody-notices.png)

*A table with ten changes and four programs. Every change breaks at least one of the three ordinary programs, or makes it say something wrong. The careful one bears nine of the ten, and only when the cents have another name, it says that the price is unknown*

**There is not one change that nobody notices.** Even the spaces between the words were important to somebody, and Rides has never said a word about spaces.

Marta should have used a library, that is true. But she is not here to defend herself. She is on holiday, her table is empty, and the telephone rings at Rides.

### The dark ones are the worst

Look at the dark fields. Nobody gets an error there. These are the lines on the screens:

```text
  no driver yet         app    None is coming at 23:52, 5.25 EUR
  no driver yet         hotel  0017 None at 23:52, 5.25 EUR
  525.0 instead of 525  hotel  0017 Ben at 23:52, 5.0.25.0 EUR
  the time in UTC       app    Ben is coming at 22:52, 5.25 EUR
  the time in UTC       hotel  0017 Ben at 22:52, 5.25 EUR
  the time in UTC       table  22:52, 5.25
```

The last three are really mean. The new time is perfectly right, only in another time zone. The programs show it, everybody believes it, and Ana stands on the street one hour too early.

### What can both sides learn?

**If you read answers:** take only what you need, use a library, and have a plan for everything that you do not know. This is called a **tolerant reader**. Our careful program is one, and it has survived nine of ten ideas.

**If you write answers:** you cannot choose your readers. Say from the first day what may change: *there may be new fields, and new states*. Then nobody can say that he has not been told. But do not hope that everybody has read it.

And there is one change that even the careful program could not bear. The price had another name. It said politely that the price was unknown, but this did not help Ana. **What is gone, is gone, for everybody.**

## [L3] Formal setup

### Things with addresses

The first step is to cut the program into **resources**. A resource is a thing that a guest can name, and it has an address of its own. `/rides/17` is one ride, and `/rides` is the collection of all of them. What you can do with a thing, the method says (chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md)).

A resource is not a row in the database. It is what strangers may see. When it travels, it takes on a form, for example JSON, and this form is called its **representation**.

Many first drafts consist of verbs. But nearly always, a noun is hidden in the verb:

| Wish | First draft | Better |
| --- | --- | --- |
| Order a car | `POST /createRide` | `POST /rides` |
| Look at ride 17 | `GET /getRide?id=17` | `GET /rides/17` |
| Cancel it | `GET /cancelRide?id=17` | `PUT /rides/17/cancellation` |
| Rate the driver | `POST /rateDriver` | `PUT /rides/17/rating` |
| My rides in December | `GET /getRidesByMonth?m=12` | `GET /rides?month=2026-12` |

A cancellation is a thing. It has a time, perhaps a reason and a fee, and somebody may want to look at it next week. As soon as you have found the noun, the rest is easy, because everybody already knows what `GET`, `PUT` and `DELETE` mean.

And with the third line of the first draft, you have already seen in chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md) what happens. A program that follows all links cancels all rides.

### What people mean by REST

In chapter [5.9](09-architectural-styles.md), a style was a set of rules. Roy Fielding, who had worked out the one of the web, called it **REST**. In simple words, these are its most important rules:

- The server forgets you after every answer. So each question carries everything that is needed.
- Every answer says whether one may keep a copy of it.
- There are only a few ways to handle things, and they are the same for all things.
- The answers contain links, and the links say what you can do next.

In 2008, Leonard Richardson looked at many doors, and [sorted them into levels](https://www.martinfowler.com/articles/richardsonMaturityModel.html):

| Level | What the door looks like |
| --- | --- |
| 0 | One address for everything. What you want stands somewhere in the letter |
| 1 | Every thing has its own address |
| 2 | Methods and statuses mean what they mean everywhere in the web |
| 3 | The answers contain the addresses of the next steps. This is called *hypermedia* |

Most doors that call themselves *REST* stand on level 2. Fielding does not like this at all. For him, it is only REST [if the links are there](https://www.bcs.org/articles-opinion-and-research/hypermedia-controls-in-rest-the-final-hurdle/). We will not argue about the word. But we take one piece of his idea with us, because it helps a lot: **never let a guest build an address that you could have given to him.** An address that he builds is a promise. An address that he only carries back is not.

### When is a change allowed?

Now we can say exactly what the old telephones have shown us. Let Q be the set of all questions that a door accepts, and A(q) the set of all answers that it may give to a question q. The new door, with Q′ and A′, keeps the old promise if

```math
Q \subseteq Q' \qquad \text{and} \qquad A'(q) \subseteq A(q) \quad \text{for every } q \in Q
```

In words: **questions may grow, and answers may shrink.** Whoever knew how to ask can still ask. And whoever could read all the old answers can read all the new ones, because nothing new is among them.

From this one line, you can work out the whole table:

| Change | In a question | In an answer |
| --- | --- | --- |
| A new field that may be missing | Allowed | Only if you have said that there may be new fields |
| A new field that has to be there | Breaks | Only if you have said that there may be new fields |
| A field is gone | Breaks | Breaks |
| A field may be missing now, or be `null` | Allowed | Breaks |
| A field is always there now | Breaks | Allowed |
| A new value, such as a new state | Allowed | Only if you have said that there may be new values |
| A value is gone | Breaks | Allowed |

The two columns are nearly the mirror image of each other. Many people learn this table by heart, and mix up the sides. You do not have to. Ask only: *who has to understand this?* A question has to be understood by us, and an answer by strangers.

Look at the words *only if you have said it*. The sets depend on what stands in your description. If it says *a ride has at least these five fields*, an answer with a sixth one was always possible, and Ana has been warned. So this short sentence is worth more than many version numbers.

### Some words

| Word | Meaning |
| --- | --- |
| **Endpoint**, or operation | One method at one address, such as `GET /rides/{number}` |
| **Contract** | Everything that is promised, in writing |
| **Breaking change** | Somebody has to change his program |
| **Backward compatible** | The new door still understands the old guests |
| **Forward compatible** | The old guests can also live with the new door |

## [L3] Worked example by hand

### The second page

Ana wants to see her old rides, the newest one first. There are nine of them, and three fit on her screen. So the door gives her the first page: 9, 8, 7.

How does she ask for the second one? The simplest idea is: *skip three, and give me the next three*. Most people begin like this. In the address, it looks harmless: `/rides?page=2`.

Take a pencil, and do it with a list that does not stand still:

![The list moves while Ana reads it. Two scenes with rows of numbered rides. On the left, ride 10 comes to the top. Skipping three gives 7, 6, 5, so ride 7 comes twice. On the right, ride 9 disappears. Skipping three gives 5, 4, 3, and nobody ever sees ride 6. Continuing after ride 7 gives 6, 5, 4 in both scenes](images/10-3-the-list-moves-while-ana-reads.png)

*Two scenes with rows of numbered rides. On the left, ride 10 comes to the top. Skipping three gives 7, 6, 5, so ride 7 comes twice. On the right, ride 9 disappears. Skipping three gives 5, 4, 3, and nobody ever sees ride 6. Continuing after ride 7 gives 6, 5, 4 in both scenes*

On the left, a new ride has come to the top, and everything has moved down by one. So *skip three* now begins at ride 7, and Ana sees it again. On the right, a ride has disappeared, and everything has moved up. Now one ride falls into the gap between the two pages. Nobody tells Ana that something is missing.

The other idea is a **bookmark**, or *cursor*: *continue after ride 7*. It does not count from the top, but begins at a place that does not move. In both scenes, the result is 6, 5, 4.

### And if she scrolls for a long time?

The program `scroll.py` lets a thousand guests read a thousand rides each, 20 on a page. Between two pages, a new ride comes with a chance of one half, and an old one disappears with a chance of one half:

```text
1,000 guests read 1,000 rides each, 20 on a page
  skip   18,835 rides twice  6,167 never seen, 1,000 guests with a wrong list
  after       0 rides twice      0 never seen,     0 guests with a wrong list
```

With *skip*, not a single guest got the right list. If one of them is a program that adds up the prices, its sum is wrong, and nobody will find out why.

### What does the database do?

There is a second reason. In order to skip a hundred thousand rides, the database has to walk over all of them. With a bookmark and an index, it jumps to the right place (chapter [4.11](../part-04-how-software-works/11-data-structures-and-algorithms.md)). This is the time for one page of a list with a million rides, in milliseconds:

| Rides above this page | *Skip them* | *Continue after this one* |
| --- | --- | --- |
| 0 | 0.008 to 0.015 | 0.008 to 0.015 |
| 1,000 | 0.016 to 0.026 | 0.008 to 0.015 |
| 10,000 | 0.092 to 0.118 | 0.008 to 0.015 |
| 100,000 | 0.87 to 1.05 | 0.008 to 0.016 |
| 999,980 | 9.0 to 9.9 | 0.008 to 0.015 |

Hardly any person ever scrolls down so far. But programs do. Somewhere, a program copies your whole list every night, page after page.

### What you pay for it

With a bookmark, you cannot jump to page 17, and you cannot say how many pages there are. For a list that somebody scrolls through, nobody misses this. If a person really needs page numbers, for example in an office with a list that hardly ever changes, skipping is fine.

And be careful with the thing that you put into the bookmark. It has to be unique. If two rides were ordered in the same second, *earlier than 22:52* is not a place, but a crack into which a ride can fall. Exercise 5 plays this through.

## [L3] Code: a door for strangers

### What strangers see

The new door of Rides is in the folder `door/`. Behind it stands a shelf with a table, and its columns are called `start`, `goal` and `cents`. No stranger will ever see these names. Between the table and the world, there is one small function (`door/rides.py`):

```python
def show(ride: Row) -> dict[str, Any]:
    """The ride as strangers see it. The shelf may change, and this may not."""
    return {
        "number": str(ride.number),
        "state": ride.state,
        "from": ride.start,
        "to": ride.goal,
        "price": {"amount": ride.cents, "currency": "EUR"},
        "asked_at": ride.asked_at,
    }
```

The old door has taught us something, and you can see it in four places:

- **The number is a text.** Nobody has to calculate with it. If Rides uses letters one day, nobody will notice.
- **The price is an object**, with the amount in the smallest unit, and with its currency. If Rides opens in another country, there is already a place for this.
- **The time is in UTC**, and says so with a `Z` at the end. This is the only time that means the same everywhere.
- **The state is a word**, and the description says that there may be new words.

### One question after the other

The door itself is one `match`. The first word is the method, and behind it stands the address, cut into pieces:

```python
    def answer(self, question: Question) -> Answer:
        match question.method, question.path.strip("/").split("/"):
            case "POST", ["rides"]:
                order = read(question)
                return once(self.shelf, question, lambda: self.order(order))
            case "GET", ["rides"]:
                return self.list(question.asked)
            case "GET", ["rides", number]:
                return Answer(200, show(self.find(number)))
            case "PUT", ["rides", number, "cancellation"]:
                return self.cancel(self.find(number))
            case _, ["rides"]:
                raise Problem(405, "method", "Not like this", {"Allow": "GET, POST"})
        raise Problem(404, "nothing-here", "There is nothing at this address")
```

Whoever reads these lines knows everything that one can do here. The function `once` is the topic of the next section.

### When it does not work

Nuno has built his program late at night, and there are two spelling mistakes in his order. In `talk.py`, this is what he gets:

```text
    422 Unprocessable Content
    Content-Type: application/problem+json
    {
      "type": "https://rides.example/problems/order-is-wrong",
      "title": "We cannot send a car",
      "status": 422,
      "errors": [
        {
          "field": "from",
          "problem": "we do not know the place 'castel'"
        },
        {
          "field": "to",
          "problem": "we do not know the place 'airprt'"
        }
      ]
    }
```

For a long time, every door had its own way to say *no*. Since 2023, there is a common one with the name **problem details** ([RFC 9457](https://rfc-editor.org/rfc/rfc9457.html)). It says which field is for whom:

| Field | What it is | Who will notice if we change it? |
| --- | --- | --- |
| `type` | An address that stands for this kind of problem. Behind it, there may be a page that explains it | Every program. It must never change |
| `title` | The problem in a few words, for people | Nobody. It may even be translated |
| `status` | The number from the first line once more | It never changes alone |
| `detail`, `instance` | What exactly has happened this time, and in which case | Nobody |
| Your own fields, such as `errors` | Everything that helps to repair it | Programs, so there may be more, but not less |

Look at the difference between the first two lines. If there were only a sentence, programs would search in this sentence, just as Marta did. Then you could never correct a spelling mistake in it. Because programs have the `type`, the words stay free.

Three habits make a *no* friendly. **Say everything at once**, and not only the first mistake. **Say what one can do.** And **do not say what is nobody’s business**: no names of tables, no lines of code, and not whether another guest exists.

### The address of the next page

This is the end of a long list:

```text
      "next": "/rides?limit=1&after=eyJsYXN0IjogNH0"
```

The guest does not build this address. He only carries it back. And what stands behind `after=` looks strange on purpose (`door/pages.py`):

```python
def bookmark(last: int) -> str:
    """Whoever gets it brings it back as it is. What is inside is our business."""
    return urlsafe_b64encode(json.dumps({"last": last}).encode()).decode().rstrip("=")
```

It is not a secret. Whoever knows the trick can open it. But nobody will calculate with it by accident, or believe that we have promised him what is inside. If we need two things in the bookmark tomorrow, nobody will notice.

On the last page, `next` is `null`. And however much somebody asks for, he never gets more than a hundred rides at once.

## [L3] Code: asked twice, and only one car

### Three ways to hear nothing

Nuno’s program sends an order, and nobody answers. What has happened?

![Three ways to hear nothing. Three small scenes with a phone and a door. In the first one, the question is lost on the way, and no car is coming. In the second one, the door falls over while it works, and perhaps a car is coming. In the third one, the door has written down ride 17, but its answer is lost, and a car is coming. The phone gets no answer in all three](images/10-4-three-ways-to-hear-nothing.png)

*Three small scenes with a phone and a door. In the first one, the question is lost on the way, and no car is coming. In the second one, the door falls over while it works, and perhaps a car is coming. In the third one, the door has written down ride 17, but its answer is lost, and a car is coming. The phone gets no answer in all three*

The telephone cannot see which of the three it was. If it gives up, some guests stand in the rain. If it asks again, two cars may come. In chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md), you have seen that a browser even does this by itself.

How bad is it? In `lost.py`, a thousand guests want a car, and the road loses one letter in ten, in both directions:

```text
the telephone          no car   one car   more   never hears of its car
asks once                 108       892      0          85
asks again                  0       905     95           0
asks again, same key        0     1,000      0           0
```

In the first line, 108 guests get no car. And 85 others do get one, but nobody tells them. Ben waits for somebody who has long since taken a taxi. In the second line, everybody has a car, and 95 have more than one. Only in the last line, everything is right.

### One key for one wish

Before the first try, the telephone invents a key, for example a long random number. All tries for the same wish carry the same key, in the header `Idempotency-Key`. The door remembers for every key what it has answered. If a key comes for the second time, it does not work again. It says the same as before (`door/keys.py`):

```python
    with shelf.together():
        ask = "SELECT question, status, body, headers FROM keys WHERE key = ?"
        if known := shelf.db.execute(ask, (key,)).fetchone():
            before, status, body, headers = known
            if before != fingerprint:
                title = "This key belongs to another question"
                raise Problem(422, "key-is-used", title)
            return Answer(status, json.loads(body), json.loads(headers))
        answer = work()
```

After these lines, the answer is written into the table `keys`, too.

The most important word stands in the first line: `together`. The new ride and the memory of it are one single step (chapter [5.8](08-application-architecture.md)). If the light goes out in between, both of them are gone, and the next try begins from the start. If they were two steps, you would have the same old problem once more, only in a smaller gap.

### The small print

| What if … | Our door says |
| --- | --- |
| … there is no key? | 400. An order without a key is dangerous, so we do not take it |
| … the key is known, but the order is another one? | 422. Somebody has made a mistake, and it is better to say so |
| … two tries arrive at the same moment? | The second one waits until the first one is done. If the work takes long, 409 is better: *we are still working on it* |
| … the order was wrong? | We remember nothing. The guest repairs it, and may use the same key again |
| … somebody asks again after three weeks? | How long we remember is a promise, too. So it has to stand in the description |

Many doors that handle money work like this. There is still no finished standard for it. But the [draft](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/09/) has got a new version in November 2026, and it uses the same three statuses.

### Who does not need a key?

Look at `PUT /rides/17/cancellation`. Here, twice is the same as once, without any memory. The difference is in the wish. *One more car, please* counts. *This ride shall be cancelled* does not count, it describes how things should be in the end. **If you can say how it should be, and not what should be done, you do not need a key.**

## [L4] A guard for promises

### The promise in writing

If a promise lives only in somebody’s head, nobody can check it. For doors like ours, there is a common form to write it down: **OpenAPI**. Its [newest version](https://www.openapis.org/?p=4078), 3.2, is from September 2025. It is one file, and it says for every endpoint what one may ask, and what will come back. This is one of the four endpoints in `openapi.json`:

```json
    "/rides/{number}/cancellation": {
      "parameters": [{"$ref": "#/components/parameters/Number"}],
      "put": {
        "summary": "Cancel a ride. Twice is the same as once",
        "responses": {
          "200": {
            "description": "The cancelled ride",
            "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Ride"}}}
          },
          "default": {"$ref": "#/components/responses/Problem"}
        }
      }
    }
```

The word `$ref` means: *this stands somewhere else, because we need it more than once*. And this is how the description of a ride begins:

```json
      "Ride": {
        "type": "object",
        "required": ["number", "state", "from", "to", "price", "asked_at"],
        "properties": {
          "number": {"type": "string"},
          "state": {
            "type": "string",
            "enum": ["waiting", "on_the_way", "arrived", "cancelled"],
            "description": "More states may come. If you do not know one, say that the ride goes on"
          },
```

The sentence in the last line is as important as all the types. With it, we have warned the readers that there will be new states. At the top of the file, there is a second one of this kind: *in every object, new fields may appear at any time.*

Why is such a file better than a page with explanations? Because programs can read it, too. Out of this one file, people make pages for guests, clients in many languages, and tests. And [AI assistants](https://www.openapis.org/?p=4159) read it, in order to find out what they can do with a door.

We do two things with it ourselves.

### Does the door keep its word?

The program `contract.py` asks the door 25 questions of every kind, good ones and bad ones, and compares each answer with the description:

```text
25 questions, 0 faults

Oscar has added the driver, and has told nobody
  POST /rides 201.driver: nobody has written this down
  GET /rides/{number} 200.driver: nobody has written this down
  PUT /rides/{number}/cancellation 200.driver: nobody has written this down
```

Oscar’s new field does not hurt anybody. But the first guests will soon find it, and use it. From this day on, it is a promise. So it has to be a decision, and not an accident.

A test like this is called a **contract test**. You will meet it again in chapter 6.15.

### Is the new promise still the old one?

The program `compat.py` reads two descriptions, the old one and the new one, and walks through both of them at the same time. It knows the table of the formal setup by heart. This is its most important part:

```python
        if side == "question":
            for kind in gone:
                self.note("!", where, f"it does not take {kind.word} any more")
            for kind in came:
                self.note("+", where, f"it also takes {kind.word}")
        for kind in came if side == "answer" else []:
            if gone or kind.word == "null":
                self.note("!", where, f"suddenly, it can be {kind.word}")
            else:
                self.note("?", where, f"it can also be {kind.word} now")
```

The same news is good on one side, and bad on the other. This is why the guard always has to know whether it is looking at a question or at an answer.

Oscar has eight ideas for the next version, and the guard reads them before a stranger does (`oscar.py`):

```text
! GET /rides.after: this field is gone
+ Order.child_seat: this field is new
! Order.phone: this field is new, and necessary
! PUT /rides/{}/cancellation: the answer 200 is gone
! Ride.asked_at: this field can be missing now
! Ride.price: suddenly, it can be integer
+ Ride.seats: this field is new
? Ride.state: the value in_traffic is new

2 nobody notices, 1 it depends, 5 not like this
```

This does not mean that the ideas are bad. It means that Oscar now knows their price. And often, there is a free way to the same goal. If the phone number may be missing, the `!` in the third line becomes a `+`.

### Where does the guard stand?

It stands where the tests stand, and looks at every change. If it finds a `!`, the change does not go in, unless somebody says with his name that he wants it. You do not have to build it yourself. For Protocol Buffers, there is [Buf](https://github.com/bufbuild/buf), for GraphQL the [GraphQL Inspector](https://github.com/graphql-hive/graphql-inspector), and for OpenAPI several others. We will meet the first two languages in the next sections.

### What comes first?

Some teams write the description first, and then the code. Others write the code, and a library makes the description out of it (chapter [6.4](../part-06-backend-engineering-with-rust/04-rest-and-grpc-apis-in-rust.md)). Both ways are good, if one thing is clear: the file lies next to the code, a person has read it, and a machine compares it. If a library writes it, and nobody ever looks, it only says what the door *does*. But it should say what you *promise*.

## [L4] Names or numbers

### The same ride in ten bytes

In JSON, every ride carries the names of its fields with it. But our door and Ana’s phone have both known these names for a long time. Why do we send them again and again?

**Protocol Buffers** gives a number to every field, and both sides have a list that says which number means what. The program `wire.py` writes the same ride in both ways:

```text
with names    {"number": 17, "cents": 525, "guest": "ana"}  44 bytes
with numbers  08 11 10 8d 04 1a 03 61 6e 61  10 bytes
```

This is how one reads the ten bytes:

![Ten bytes, and no name among them. Ten bytes in three groups. The first group, 08 and 11, says field 1, a number, and 17. The second one, 10, 8d and 04, says field 2, a number, 13 and then more, and 4 times 128. The third one, 1a, 03, 61, 6e and 61, says field 3, a text, three letters, a, n and a](images/10-5-ten-bytes-and-no-name-among.png)

*Ten bytes in three groups. The first group, 08 and 11, says field 1, a number, and 17. The second one, 10, 8d and 04, says field 2, a number, 13 and then more, and 4 times 128. The third one, 1a, 03, 61, 6e and 61, says field 3, a text, three letters, a, n and a*

The first byte of a field says two things: the number of the field, and its kind. The kind stands in the last three bits. So `08` is field 1 of kind 0, which is a number, and `1a` is field 3 of kind 2, where the length comes first.

Numbers are as long as they have to be. Each byte holds seven bits, and the eighth one says whether there is more:

```python
def varint(number: int) -> bytes:
    """Seven bits in every byte. The eighth one says that there is more."""
    out = bytearray()
    while number > 127:
        out.append(number & 127 | 128)
        number >>= 7
    return bytes([*out, number])
```

### Other promises are easy now, and others are hard

Because the kind says how long a field is, a reader can step over a field that he does not know. So everybody can live with new fields from the first day, and nobody has to be warned. But look at what happens with other changes. The old phone knows only three fields, 1 for the number, 2 for the cents, and 3 for the guest:

```text
the old phone reads what the new door writes
  nothing is new            ana, ride 17, 5.25 EUR
  a new field, number 4     ana, ride 17, 5.25 EUR
  cents are gone            ana, ride 17, 0.00 EUR
  number 2 now means seats  ana, ride 17, 0.02 EUR
```

In the last two lines, there is no error. Ana simply gets a wrong price.

| Change | With names | With numbers |
| --- | --- | --- |
| A field gets another name | Breaks | Nobody notices on the way, because the name does not travel. Only the code has to be changed when it is built again |
| A field is gone | An error, if you are lucky | It is zero, or empty |
| A field gets another number | – | Breaks, and the old readers find nothing |
| An old name, or an old number, means something new | Wrong, but who would call seats *cents*? | Wrong, and it happens easily. A free number looks harmless |

This is why there is [one rule without any exception](https://protobuf.dev/best-practices/dos-donts/): **never use a number for a second time.** Whoever deletes a field writes its number on a list of reserved numbers. From then on, the compiler watches over it.

### Does it save so much?

```text
a thousand rides            bytes    squeezed
  with names, JSON        156,872       9,410
  with numbers             38,373       8,072
```

The numbers need only a quarter of the space. But most doors squeeze their answers before they send them, and then, the difference is small. A name that comes back a thousand times is exactly what such a program likes. So the bytes alone are seldom a good reason.

There is a better one. With numbers, nothing works without the list. So **the description always comes first**, and it can never be forgotten. From this one file, a program writes the code for both sides, in many languages.

### gRPC

**gRPC** makes a whole door out of this. In its file, there are not only the things, but also the questions:

```text
service Rides {
  rpc OrderRide(Order) returns (Ride);
  rpc WatchRide(RideNumber) returns (stream Place);
}
```

The word `stream` means that the answer does not come at once, but piece by piece. While Ben is driving, one place comes after the other, and the car moves on Ana’s map.

For the programmer, `order_ride(order)` now looks like a function in the next room. This is comfortable, and it is also a trap. Behind this line, there is still the road that loses letters. Everything about keys stays true.

At the front door of a company, you will seldom find gRPC. It needs things of HTTP/2 that [no browser gives to a web page](https://learn.microsoft.com/aspnet/core/grpc/browser). So for browsers, there has to be a translator in between. Behind the front door, between the programs of the same company, it is at home. In chapter [6.4](../part-06-backend-engineering-with-rust/04-rest-and-grpc-apis-in-rust.md), we build one in Rust.

## [L4] Exactly what I need

### One screen, four ways

Ana’s app shows her last ten rides: where she went, what it cost, and the name of the driver. How do these things come to the screen? The program `one_screen.py` compares four ways:

```text
                                rounds  questions  bytes
the rides, then every driver         2          5  2,379
the rides, with their drivers        1          1  3,156
only what the screen needs           1          1    725
the same, with numbers               1          1    230
```

In the first line, the app first asks for the rides, and then for the four drivers who were part of them. It can only ask for them after the first answer has come, so there are two rounds, one after the other. On a slow road, you can feel each of them. In the second line, the door packs the whole drivers into the first answer, with their cars and photos. Nobody has asked for the photos.

The third line is what Ana needs. But Nuno’s screen needs something else, and Marta’s table needs something else again. If every screen gets its own endpoint, we build endpoints all day long.

In 2012, Facebook had this problem with its app for telephones. The answer was **GraphQL**, and since 2015, [everybody can use it](https://engineering.fb.com/2015/09/14/core-infra/graphql-a-data-query-language). The guest writes down what he wants, and gets exactly this, and in the same form:

```text
{ rides(first: 10) { number cents driver { name } } }
```

There is only one address, and all questions go there. The description, which is called the **schema**, says which fields there are, and how one gets from one to the other. The guest chooses.

### The work behind the door

The simplest way to answer this question is: take the rides, and for every ride, get its driver. The program `graph.py` counts how often it has to ask the database:

```text
{ rides(first: 10) { number cents driver { name } } }
  one_by_one   11 questions to the database
  collected     2 questions to the database
```

Once for the list, and then once for each of the ten rides. This is the famous **N+1 problem** (chapter [6.6](../part-06-backend-engineering-with-rust/06-data-access-in-rust.md)). The cure is to wait a little. First collect all the numbers, and then ask once:

```python
def collected(shelf: Shelf, rides: list[dict[str, Any]]) -> list[Any]:
    """First collect all the numbers, and then ask once."""
    found = shelf.drivers({ride["driver"] for ride in rides})
    return [found[ride["driver"]] for ride in rides]
```

### A small question, and a huge answer

A ride has a driver, a driver has rides, and these rides have a driver. In a schema, one can walk in circles:

```text
how many things can one question ask for?
  a hundred rides                                          100
  ... their drivers, and a hundred rides of each        10,200
  ... and once more                                  1,020,200
  ... and once more                                102,020,200
the door: this could be 10,202,020,200 things, and we only give 10,000
```

It does not take a bad person to do this. It is enough that somebody tries something out on a Friday evening. So the door has to calculate before it begins to work:

```python
def things(wishes: list[Wish]) -> int:
    """How many things can come back? One can know this before anybody has begun to work."""
    return sum(wish.first * (1 + things(wish.inside)) for wish in wishes if wish.inside)
```

This works because every list in the question has to say how many it wants. With endpoints, you get this protection for free, because there are only as many kinds of questions as you have built. With GraphQL, every guest can invent a new kind.

### The three next to each other

|  | REST | gRPC | GraphQL |
| --- | --- | --- | --- |
| You give names to | Things with addresses | Functions | Fields |
| Who decides what comes back? | The door | The door | The guest |
| What travels? | Mostly JSON | Numbers instead of names | JSON |
| Where is the promise? | In a second file. One can forget it | In the file that the code comes from | In the schema. It is always there |
| Can others keep a copy? | Yes, the whole web knows how (chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md)) | No | Hardly, because all questions go to one address |
| From a web page? | Yes | With a translator | Yes |
| Who still uses this field? | You do not know | You do not know | You know, because it stands in every question |
| What you pay with | Many small decisions | Tools on both sides | Limits, and more work behind the door |

Look at the last line but one. In all other doors, you only hear that a field is needed when you take it away. Here, you can look it up. This is a great advantage for everybody who wants to say goodbye to something.

Which one is right for which door? This is a question for L5. But one thing holds for all three: Q may grow, and A may shrink.

## [L4] In practice

### Small decisions for a long time

Most promises are made in a hurry, while somebody writes down a field. These questions take one minute, and they save years:

| Ask yourself | If you are not sure | And not |
| --- | --- | --- |
| Can there ever be more than one? | `"drivers": […]` | `"driver": …` |
| Will there always be only two possibilities? | `"state": "arrived"` | `"finished": true` |
| Will this list need a second page one day, or a sum? | `{"rides": […], "next": null}` | `[…]` |
| Will anybody calculate with this number? | `"number": "17"`. A web page loses the last digits of very large numbers (chapter [4.2](../part-04-how-software-works/02-how-a-computer-runs-a-program.md)) | `"number": 17` |
| In which unit, and in which money? | `{"amount": 525, "currency": "EUR"}` | `"price": 5.25` |
| When, and in which place of the world? | `2026-12-18T22:52:00Z` | `18/12/26 22:52` |
| What if there is none? | `null`, and the description says when | `""`, `0`, or `"unknown"` |
| Has anybody asked for this field? | Leave it out | It does no harm |

The last line is the most important one. What you have left out, you can add tomorrow. What you have given, you cannot take back. An old rule says it in six words: *when in doubt, leave it out.*

### First add, then take away

Now it has happened. Rides opens in a country with another money, and `"cents": 525` is not enough any more. One can get from here to there without hurting anybody, but not in one step:

1. Add the new field, and keep the old one next to it.
2. Tell everybody that the old one will go, and when.
3. Find out who still needs it, and write to them.
4. Take it away.

Months may lie between these steps. During all this time, both fields are there, and this is not beautiful. But it is the price for a great advantage: every guest chooses the day of his own change. In the kitchen of a database, one does the same (chapter [6.6](../part-06-backend-engineering-with-rust/06-data-access-in-rust.md)). It is often called **expand and contract**.

For the second step, the description has a word, `deprecated`. And if a whole address says goodbye, two headers can say so in every answer:

```text
Deprecation: @1798761600
Sunset: Thu, 01 Jul 2027 00:00:00 GMT
Link: <https://rides.example/news/price>; rel="deprecation"
```

From the [first day](https://www.rfc-editor.org/rfc/rfc9745.html) on, one should not use this address any more. The first header counts it in seconds since 1970, and here it is January 1, 2027. On the [second day](https://datatracker.ietf.org/doc/draft-wilde-sunset-header/), the address will be gone. A program can read this, and wake up a person in time.

### Versions

Sometimes, the old and the new do not fit into one answer. Then the door has two **versions**, and the guest has to say which one he wants. There are three common ways:

| Where does it stand? | For example | What is good about it | What is not |
| --- | --- | --- | --- |
| In the address | `/v2/rides/17` | Everybody sees it, and it is easy to try out | Now ride 17 has two addresses. And with one large step, all things change at the same time |
| In a header, with a number | `Rides-Version: 2` | The address stays as it is | Nobody sees it, and it is easy to forget |
| In a header, with a date | `Rides-Version: 2026-12-01` | The steps are small. If somebody says nothing, he gets the version of his first day | The door has to carry all old forms with it |

The third way comes from doors with very many guests, such as [Stripe](https://stripe.com/au/blog/api-versioning) and [GitHub](https://docs.github.com/en/enterprise-server@latest/rest/about-the-rest-api/api-versions). How can one carry a hundred old forms, without asking everywhere in the program *which version is this?* The answer is in `versions.py`:

![The way back to an old promise. Three boxes in a row. The newest form has a price of 525 EUR and the drivers Ben and Eva, for guests since September 2027. The function one_driver leads to the second box with only one driver, for guests since March 2027. The function only_cents leads to the third box with cents 525, for guests since December 2026](images/10-6-the-way-back-to-an-old.png)

*Three boxes in a row. The newest form has a price of 525 EUR and the drivers Ben and Eva, for guests since September 2027. The function one\_driver leads to the second box with only one driver, for guests since March 2027. The function only\_cents leads to the third box with cents 525, for guests since December 2026*

```python
def answer(version: str) -> Json:
    ride = dict(NEWEST)
    for day in sorted(BACK, reverse=True):
        if version < day:  # this guest came before the change
            ride = BACK[day](ride)
    return ride
```

Each of the small functions knows only one single change. The rest of the program knows nothing about versions at all.

But do not begin with versions. Every old version has to be tested, explained and kept safe until its last guest has gone. Forgotten old doors are [number nine](https://github.com/OWASP/API-Security/blob/master/editions/2023/en/0x11-t10.md) on a well-known list of the dangers for APIs. **The best version is the one that you never need.**

### Two people change the same ride

Ana sits in the car, and changes the goal to the airport. In the same minute, Nuno changes it to the castle, because he has not seen what she has done. Whoever comes last wins, and the other one never hears of it.

In chapter [5.7](07-domain-driven-design.md), the cure was: say which version you have seen. The web has two headers for this. With every ride, the door sends a mark, and whoever wants to change something brings this mark back:

```text
GET /rides/17         200, ETag: "v3"
PUT /rides/17/goal    with If-Match: "v3"
                      412, because the ride has the mark "v4" by now
```

The status `412 Precondition Failed` means: *somebody was faster than you, please look again.* Nuno’s program looks again, sees the airport, and asks him.

### Work that takes long

A bill for the whole year is not ready in one second. Do not let the guest stand in the door. Say `202 Accepted`, and [give him an address](https://learn.microsoft.com/azure/architecture/patterns/asynchronous-request-reply) where he can look:

```text
POST /bills      202, Location: /bills/8, Retry-After: 30
GET  /bills/8    200, "state": "working"
GET  /bills/8    200, "state": "ready", "file": "/bills/8.pdf"
```

So a long piece of work is a thing with an address, too. Or you turn it around, and *you* knock at *his* door when it is ready. This is called a **webhook**. But then, you are the one who hears nothing, and who asks twice. So send a key.

### Not too many at once

If one guest asks a thousand times in a second, all the others have to wait. So each guest gets a budget, and when it is used up, the answer is `429 Too Many Requests`, again with `Retry-After`. The budget is a part of the promise, and belongs into the description. How to build this, you will see in chapter 6.10.

### Whose ride is this?

Nuno looks at `/rides/17`. What happens if he tries `/rides/18`? If the door only asks *are you a guest?*, and not *is this your ride?*, he sees where a stranger has gone. This is the [first danger](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/) on the list of dangers from above, and it is found very often. An address is not a permission. The door has to ask this question again for every single thing (chapter [6.9](../part-06-backend-engineering-with-rust/09-authentication-and-authorization.md)).

### What goes wrong

| What you see | What is behind it | What helps |
| --- | --- | --- |
| `200 OK`, and inside stands `"ok": false` | Somebody believes that the status is only for the network | The right status, and a problem with a `type` |
| Fields with names such as `cust_ref_2` | The door shows the shelf | One function in between, such as `show` |
| Twenty addresses with verbs | The door describes the buttons of a screen | Find the nouns |
| Guests search in the words of your errors | There is no `type` | Give them one, and keep it |
| Every guest asks every second whether there is news | He has no other way to find out | `Retry-After`, a webhook, or a line that stays open (chapter 6.13) |
| After every Tuesday, somebody calls | Nobody compares the descriptions | The guard |
| The description and the door say different things | Somebody wrote it two years ago | The contract test |

## [L4] Rust: more may come

### A sentence that the compiler can read

Not only doors make promises to strangers. A library does the same, and there is a small word for it in Rust. This is the state of a ride in the crate `rides_api`, which other people build into their programs:

```rust
/// Where a ride is. There may be more states in the next version.
#[non_exhaustive]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum State {
    Waiting,
    OnTheWay,
    Arrived,
    Cancelled,
}
```

In our own house, the compiler looks after every `match`. If one of the four states is missing, it says so. We have used this many times, for example in chapter [5.7](07-domain-driven-design.md). But towards strangers, it is a promise that is much too strong: *there will never be a fifth one*. With a fifth state, no program out there could be built any more.

With `#[non_exhaustive]`, we say: *more may come*. Now the compiler does not accept a stranger who has no plan for it (`refused/no_plan.rs`):

```text
error[E0004]: non-exhaustive patterns: `_` not covered
  --> no_plan.rs:6:11
   |
 6 |     match state {
   |           ^^^^^ pattern `_` not covered
   |
note: `State` defined here
  --> rides_api/src/lib.rs:6:0
   = note: the matched value is of type `State`
   = note: `State` is marked as non-exhaustive, so a wildcard `_` is necessary to match exhaustively
```

In our description, there is a polite sentence, *if you do not know a state, say that the ride goes on*. Whoever does not read it makes a mistake. Here, the same sentence has become a law. He cannot make this mistake.

The same word stands above the struct `Ride`. Because of it, strangers can read all the fields, but they cannot build a ride by hand with exactly these three (error `E0639`). So we can add a fourth one, and nobody notices.

### A state from tomorrow

The word helps when a program is built. But Ana’s phone was built two years ago, and today, a state number 7 arrives. What is the right type for something that nobody has thought of yet?

```rust
    /// A state that we know, or a number that nobody had thought of when this was built.
    pub state: Result<State, u64>,
```

So the unknown number is not thrown away, and it is not an error either. It is a second kind of answer. When the phone reads a ride from its bytes, it takes the fields that it knows, and steps over everything else:

```rust
            match (tag >> 3, tag & 7) {
                (1, 0) => ride.number = varint(&mut bytes)?,
                (2, 0) => ride.state = varint(&mut bytes)?.try_into(),
                (3, 0) => ride.cents = varint(&mut bytes)?,
                (_, 0) => _ = varint(&mut bytes)?,
                (_, 2) => {
                    let size = varint(&mut bytes)?.try_into().map_err(|_| Broken)?;
                    bytes = bytes.get(size..).ok_or(Broken)?;
                }
                _ => return Err(Broken),
            }
```

The cases `(_, 0)` and `(_, 2)` are for numbers and for texts that this phone has never heard of. For its owner, it looks like this (`phone/src/main.rs`):

```rust
    let words = match ride.state {
        Ok(State::Waiting) => "We are looking for a car",
        Ok(State::OnTheWay) => "Your car is coming",
        Ok(State::Arrived) => "Thank you",
        Ok(State::Cancelled) => "See you next time",
        _ => "Your ride goes on", // a state from tomorrow
    };
```

```text
the door two years ago:  Your car is coming, 5.25 EUR
the door today:          Your ride goes on, 5.25 EUR
```

The phone does not know what is happening. But it says something that is true.

### The price of this word

When we wrote this phone, we forgot the state `Cancelled`. And the compiler, which finds such things in our own house at once, said nothing at all. The line with the `_` had swallowed it. The phone would have told everybody who had cancelled: *your ride goes on*.

This is the exchange. Whoever has a plan for the unknown will not be reminded of the known any more. So use this word only where strangers are. Between the crates of your own house, leave it out, and let the compiler find every place for you.

For libraries, there is a finished guard, too. It is called [cargo-semver-checks](https://crates.io/crates/cargo-semver-checks), and it compares the version that you want to publish with the one that is already out there.

## [L4] Guarantees and limits

### What the rule promises

Take a program that could live with everything that stood in the old description. Will it also work with the new door? With our rule, the proof is short. The program asks a question q from Q. This question is also in Q′, so the new door accepts it. The answer comes from A′(q), and all of A′(q) lies in A(q). And with everything in A(q), the program can live. So it works.

Now look at what is *not* in this proof:

- **The meaning.** If the tip is suddenly a part of the price, the form has not changed at all, and the guard sees nothing.
- **What never comes any more.** Answers may shrink. But if the door stops saying `arrived`, a program that waits for this word will wait forever. Every single answer is allowed, and the whole is wrong.
- **What was never written down.** The proof begins with a program that could live with *everything* in the old description. The old phones could not. They only knew what they had seen.

### Hyrum’s law

The third point is so common that it has got a name. Hyrum Wright changed libraries at Google that very many people used, and he observed that with enough users, “[all observable behaviors of your system](https://www.hyrumslaw.com) will be depended on by somebody”. The order of the fields, the words of an error, even the time that an answer needs: somebody relies on it.

So is the written promise worth nothing? It is worth a lot. If something breaks, it says who has to repair it. And the law teaches a second thing: **do not show what you do not want to promise.** This is why our bookmark looks like nonsense. Google goes even further. Its own hash tables (chapter [4.11](../part-04-how-software-works/11-data-structures-and-algorithms.md)) [change such things on purpose](https://abseil.io/fast/93), for example the order in which they give out what is inside, so that nobody can get used to it.

### Exactly once

Can a door promise that every order arrives exactly once? No. A letter can always get lost, and then nobody knows whether it was the question or the answer. But two smaller promises are possible. The guest promises to ask until he hears an answer, so his wish arrives *at least once*. And the door promises that the second time does no harm. Both together look exactly like the thing that is impossible.

This has limits, too. It only works as long as the door remembers the key. And it only works for things that can be written into the same transaction. If the door calls a bank while it works on an order, the bank needs a key as well.

### What a bookmark promises

| It promises | It does not promise |
| --- | --- |
| No ride twice, and none left out, among those that were there all the time | That new rides at the top appear before you begin again |
| The same speed on every page | A photo of one single moment. A ride may be cancelled while you read |
| That `null` means the end | That you may keep it for years. If the order of the list changes, the bookmark does not fit any more |

### Does anybody keep to all this?

At the university in Lugano, researchers have compared the descriptions of thousands of doors over time. They have used the same idea as our guard.

- In [3,075 doors](https://design.inf.usi.ch/node/405) with 16,053 new versions, 927 never had a breaking change. 1,970 had at least one that was hidden behind a small new version number, so nobody was warned.
- In another study, [67,577 operations](https://oas-search.inf.usi.ch/pdf/ecsa-2022.pdf) had disappeared from the descriptions. Only 466 of them, 0.7 percent, had been marked as `deprecated` before.

So as a guest, you cannot rely on the politeness of a door. Read like the careful one: take only what you need, have a plan for what is missing, and for what is new. And let a program tell you when the description of a door changes that you live on.

### What is missing in our door

It does not ask who you are (chapter [6.9](../part-06-backend-engineering-with-rust/09-authentication-and-authorization.md)). It has no budget for anybody (chapter 6.10). It never forgets a key, so its shelf grows forever. And it is one single process with one file. It is made for learning, and it must not stand on a street.

## [L5] A promise to a thousand strangers

### Two real doors in four years

[GitHub](https://github.com/github/rest-api-description) and [Stripe](https://github.com/stripe/openapi) publish the descriptions of their doors, together with all their older states. So we can send our guard there. We have chosen one day in December of every year, and compared each description with the one from the year before:

![Two real doors, year after year. Two groups of bars for the years 2023 to 2026. At GitHub, the notes for more grow from 220 to 604, and the notes for a broken program lie between 85 and 136. At Stripe, the notes for more grow from 790 to 1,506, and the notes for a broken program lie between 29 and 142. GitHub grows from 927 to 1,307 endpoints, and Stripe from 498 to 737](images/10-7-two-real-doors-year-after-year.png)

*Two groups of bars for the years 2023 to 2026. At GitHub, the notes for more grow from 220 to 604, and the notes for a broken program lie between 85 and 136. At Stripe, the notes for more grow from 790 to 1,506, and the notes for a broken program lie between 29 and 142. GitHub grows from 927 to 1,307 endpoints, and Stripe from 498 to 737*

**A door only grows.** In four years, GitHub has gone from 866 to 1,307 endpoints, and Stripe from 444 to 737. Everything that you add once has to be explained, tested and kept, as long as somebody uses it.

**Most changes hurt nobody.** For every orange note, there are at least two blue ones, and in one year nearly fifty. Whoever knows the rule can build something new every day.

**And even careful teams have orange notes in every year.** With Stripe, no promise is broken by them. The file always shows the newest version, and every guest keeps the version of his first day. With GitHub, they are more of a surprise, because we have compared the version `2022-11-28` with itself. So we have looked at the last year more closely. Of the 37 endpoints that had disappeared, 19 had only moved to another description, the one for large companies. 18 were really gone, and 8 of these had been marked as `deprecated` before. And often, the door had probably always worked like this, and only the description had been wrong. Then somebody corrects it, and the guard cries out.

This is a limit of every guard. It compares two pieces of paper, and not two doors.

### Twenty-six regrets

In March 2026, GitHub published a new version, the first one since 2022. With it came a [list of all 26 changes](https://github.com/github/docs/blob/main/data/reusables/rest-api/breaking-changes-changelog.md), and each of them has a reason. Such a list is worth a whole book. It shows what a good team would do differently, after many years with strangers. We have sorted the reasons into heaps (`regrets.csv`):

| What they regret | How often | One of them | Our guard has found |
| --- | --- | --- | --- |
| The wrong word | 9 | The answer was `403`, *you may not*. In truth, a law forbids it, and this is `451` | 1 |
| It is long gone | 5 | `has_downloads`. It had been on its way out for more than ten years | 4 |
| Said twice | 3 | `master_branch`, although there is `default_branch` | 3 |
| One became many | 3 | `assignee` became `assignees` | 3 |
| The answer said too little | 2 | `204`, *it is done*. In truth, the work was only beginning | 2 |
| The answer said too much | 2 | A large bundle, where its address would have been enough | 2 |
| An accident | 1 | Two fields that nobody had wanted to show | 1 |
| Too many ways to ask | 1 | A number was also allowed to be a text | 1 |

Now go back to the small questions at the beginning of *In practice*. *Can there ever be more than one? Has anybody asked for this field?* Nearly every line of this table has its question there, and it would have taken one minute.

And look at the last column. Our guard has found 17 of the 26. What disappears, it sees nearly always. The wrong word, it does not see. For a program, `403` and `451` are two numbers. Only a person knows that the *no* of a judge is something else than the *no* of a door. So a guard helps the reader, and it does not replace him.

### How these two keep an old promise

|  | GitHub | Stripe |
| --- | --- | --- |
| How does the guest say it? | A date in a header | A date in a header |
| If he says nothing | He gets the old version, 2022-11-28 | He gets the version of his first day |
| When does a new one come? | After more than three years | [Twice a year](https://docs.stripe.com/api-versions), and every month small ones that break nothing |
| How long does an old one live? | [At least 24 more months](https://docs.github.com/en/enterprise-server@latest/rest/about-the-rest-api/api-versions) | In 2017, [every version since 2011](https://stripe.com/au/blog/api-versioning) still worked |

The steps are large at one of them, and small at the other. But one thing is the same: **the guest chooses the day.** He tries the new version with one line, and if something breaks, he takes this line out again, and has time.

### Which door for whom?

| Who is asking? | A good first choice | Why |
| --- | --- | --- |
| Strangers, in every language of the world | REST with OpenAPI | Everybody can try it in one minute, and nobody has to install anything |
| Our own houses, among each other | gRPC | Nothing works without the description, and both sides are built from it |
| Many different screens, all of them our own | GraphQL, or one small door for each app (chapter 8.12) | Every screen takes what it needs, and we know all the guests |
| Somebody who only wants to hear when something happens | Slips (chapter [5.9](09-architectural-styles.md)), or a webhook | He does not have to ask all the time |
| Two programs of the same team | Whatever you already have | You can change both of them on the same day |

These are not religions. One house can have several doors, and with the building plan of chapter [5.8](08-application-architecture.md), each of them is only an adapter. What must not happen is that there are three doors for the same guest.

### Before the code

With one team, somebody looks over your shoulder. With fifty teams, the same thing is called `userId` at one door, `user_id` at the next one, and `customer` at the third. For a guest, this is like a house where every light switch works in a different way. So large companies write down how a door looks in their house. The [advice of Microsoft](https://learn.microsoft.com/azure/architecture/best-practices/api-design) is a good example. Half of it can be checked by a program: names, statuses, a `next` in every list.

But more important than the rules is the moment at which somebody looks. As long as there is no code, a door is one page of text, and you can change everything in ten minutes. After the first guest, it is a promise. So **write the description first, and let one guest read it before you build it.** Give him an invented answer, and let him write his program against it. In one hour, he finds what you would regret for ten years.

### Who is still there?

Nobody can say goodbye if he does not know to whom. So every guest gets a key with his name, and the door writes down who asks for what, in which version, and when he did it for the last time. Then *three percent still use the old version* becomes *Nuno and two others*. You can call three people.

If somebody still does not hear you, close the old door for one hour, on a quiet Tuesday morning, and open it again. Whoever has overlooked all your letters will notice this, and he still has time. After the last day, the door says `410 Gone`, and where one can read more.

### The newest guests

More and more often, the one who stands in front of the door is an AI assistant. It reads the description, and decides by itself which endpoint it needs. The people behind OpenAPI [think about these guests, too](https://www.openapis.org/?p=4159). They change less than one might believe, but three things become more important:

- **The words.** Behind every endpoint stands a sentence that says what it is for. A person who does not understand it asks somebody. A machine guesses.
- **A clear *no*.** An assistant that reads *we do not know the place ‘castel’* repairs its question by itself.
- **The keys.** It tries again without getting tired. An order that must not arrive twice needs a key even more than before.

Most of what helps an assistant helps a tired person at two in the morning as well. More about tools for assistants comes in chapter 17.5.

### Our answer to the two letters

**To the team of the map:** *We only want to know one thing: how far is it from here to there? We ask with `GET`, and asking twice does no harm. Please write into your description that there may be new fields, and put your guard next to your tests. JSON is good enough for us, because it is one question, and we both live in the same street.*

**To Nuno:** *Here is the description of our door. It has four endpoints, and we have not opened it yet. Please try to order a car on paper, and tell us what is missing.*

He answered on the next morning. *Where do I say that the guest has a dog?*

Nobody at Rides had thought of a dog. On this day, it was one line.

## Summary

- An API is a promise to strangers. You do not see them, you cannot change them, and their programs are as old as the day on which they were built.
- Before every change, and even better before every new field, ask: *who will notice if we change this?*
- Cut your program into things with addresses. In nearly every verb, a noun is hidden.
- **Questions may grow, and answers may shrink.** Everything else follows from this. And if you say from the first day that new fields and new values may come, answers may grow as well.
- For long lists, give your guests a bookmark. In our game, all 1,000 guests got a wrong list with *skip three*, and nobody with *continue after this one*.
- A good *no* has a type for programs and a title for people, and it names all mistakes at once.
- Nobody can hear the difference between a lost question and a lost answer. One key for each wish makes the second time harmless: 1,000 guests, 1,000 cars.
- A promise in a file can be checked by a program, in two ways: does the door do what we say, and is the new promise still the old one?
- With numbers instead of names, the bytes are few, and an old number is never used again. With GraphQL, the guest chooses, and the door has to calculate before it works.
- Say goodbye in four steps: add, tell, find out who is left, take away. The best version is the one that you never need.
- What you do not want to promise, do not show.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **API**, provider, client | A door for programs, the one who offers it, and the one who uses it |
| **Resource**, representation | A thing with an address, and the form in which it travels |
| **Endpoint** | One method at one address |
| **Contract**, contract test | What is promised in writing, and a test that compares the door with it |
| **Breaking change** | Somebody has to change his program |
| **Tolerant reader** | A client that takes only what it needs, and has a plan for everything else |
| **Cursor** | A bookmark: *continue after this one* |
| **Problem details** | The common form for errors, RFC 9457 |
| **Idempotency key** | A name for one wish, so that asking twice does no harm |
| **OpenAPI** | The common form for the description of a door |
| **Protocol Buffers**, gRPC | Numbers instead of field names, and doors that are built with them |
| **GraphQL**, schema | The guest chooses the fields, and a map of all fields that there are |
| **N+1 problem** | One question for a list, and then one more for every thing in it |
| **Expand and contract** | First add the new thing, and only later take the old one away |
| **Deprecated**, sunset | *Please do not use this any more*, and the day on which it disappears |
| **Webhook** | The door knocks at the guest’s door when something has happened |
| **Hyrum’s law** | With enough guests, somebody relies on everything that can be seen |

## Exercises

1. **L2.** Which of these is a promise to strangers? (a) The name of a function that only you call. (b) The name of a column in your database. (c) The name of a field in an answer. (d) The order of the fields in an answer. (e) The words of an error.
2. **L3.** Find good addresses, with a method, for these four wishes: a guest has forgotten his umbrella in the car and tells us; a driver goes home; somebody wants to see all drivers who are free at the moment; a guest on the way changes the goal of ride 17.
3. **L3.** Which status fits? (a) A car has been ordered. (b) The same order comes once more, with the same key. (c) Somebody cancels a ride that is already over. (d) There is no ride 99. (e) A guest has asked a thousand times in one second.
4. **L3.** Ana has ten rides, and four of them fit on one page. She sees 10, 9, 8, 7. Then rides 11 and 12 come. What is on her second page with *skip four*, and what with *continue after ride 7*?
5. **L3.** The bookmark of a colleague only holds the time. There are two rides on a page, and these are the rides: number 6 at 22:55, numbers 5, 4 and 3 all at 22:52, and number 2 at 22:50. What does a guest see if the second page is *earlier than 22:52*? And what if it is *not later than 22:52*? Repair it.
6. **L3.** A door answers `200 OK`, and in it stands `{"ok": false, "msg": "Sorry, card expired!!"}`. Write a better answer.
7. **L3.** Two people build a telephone. One of them invents a new key for every try. The other one makes the key out of the start and the goal of the ride. What happens to their guests?
8. **L3.** Our door forgets every key after 24 hours. Ana orders a car for next Sunday, and at this moment, her plane takes off. Two days later, she turns on her phone, and it asks again. What happens? What could you do?
9. **L4.** Write `+`, `?` or `!` in front of these six changes. (a) There is a new address `/places`. (b) An order may have a `note`. (c) There are never more than 50 rides on a page, and it used to be 100. (d) From now on, the tip is a part of the price. (e) The goal of a ride can be `null`, because some guests only say *just drive*. (f) There is a new place, the harbour. Which of them does our guard not see?
10. **L4.** Take a pencil, and write the number 300 in the way of Protocol Buffers. Then write field 3 with the text `ok`.
11. **L4.** Oscar has deleted field 2, `cents`, and wants to use the 2 for the seats. *All phones have been updated*, he says. Why is it still a bad idea?
12. **L4.** How many things can this question bring back? `{ rides(first: 50) { driver { rides(first: 20) { number } } } }`
13. **L4.** Somebody likes `#[non_exhaustive]` so much that he writes it above every enum in the house. What does he lose?
14. **L5.** Three percent of all questions still come with version 1. Your boss wants to close it on Friday. What do you do?
15. **L5.** *We need GraphQL. REST is old.* Answer in five friendly sentences.
16. **L5.** Choose three of the regrets of GitHub. Which question on the first day would have avoided each of them?

### Answer sketches

1. Only (c) is a promise that everybody accepts as one. But (d) and (e) can be seen, so sooner or later somebody relies on them, and Marta has relied on the spaces, too. (a) and (b) are yours, as long as they do not shine through.
2. For example `POST /lost-things`, with the number of the ride in it. `PUT /drivers/ben/state` with the word *off*, because it does not count, and twice is the same as once. `GET /drivers?state=free`. `PUT /rides/17/goal`, and here the door may also say no, because a new goal has a new price.
3. (a) 201, with the address of the new ride. (b) 201 once more, and the same words as before. (c) 409, with a `type` such as *ride-is-over*. (d) 404. (e) 429, with `Retry-After`.
4. With *skip four*: 8, 7, 6, 5, so two rides come twice. With *continue after ride 7*: 6, 5, 4, 3.
5. The first page is 6 and 5. With *earlier than 22:52*, only ride 2 follows, and nobody ever sees 4 and 3. With *not later than 22:52*, ride 5 comes twice. The bookmark needs a second part that is unique: *earlier than 22:52, or at 22:52 with a number below 5*. Then 4, 3 and 2 follow.
6. The status is 402 or 422, and the kind is `application/problem+json`. Inside stand a `type` such as `https://rides.example/problems/card-expired`, a `title` such as *This card has expired*, and what one can do now: `"cards": "/me/cards"`. The words may change, and the `type` may not.
7. With a new key for every try, every try is a new wish, and two cars may come. With a key made of start and goal, Ana gets no second car when she takes the same way tomorrow. The door says *I know this already*, and shows the old ride. One wish, one key, and it is invented before the first try.
8. The door does not know the key any more, and a second car is ordered. The phone knows how old its wish is. After such a long time, it should not ask again by itself, but look first: `GET /rides`. Or the door remembers for longer. In both cases, the number of hours belongs into the description, so that the phone can know it.
9. (a) `+`. (b) `+`. (c) `?`. Whoever follows `next` notices nothing, but whoever asks for 100 and believes that this is everything loses half. (d) `!`, because the meaning is another one. (e) `!`. (f) Both `+` and `?`. In an order, it is one more place that you may name. In an answer, it is a word that an old program has never heard. The guard does not see (c), because it does not read limits, and not (d), because no program can read the meaning. The other four, it reports exactly like this (`exercises.py`).
10. 300 is 2 · 128 + 44. First come the 44 with the bit for *more*, which is `ac`, and then the 2: `ac 02`. Field 3 with a text begins with `1a`, then follow the length and the two letters: `1a 02 6f 6b`.
11. Phones are not the only readers. Old bytes lie in the database, in a queue, in a backup, in the log of last week. If somebody reads them with the new list, a ride for 525 cents has 525 seats. A number costs nothing. Take the next one, and write the 2 on the list of reserved numbers.
12. 1,100. There are 50 rides and a driver for each of them, and each driver has up to 20 rides: 50 + 50 + 1,000.
13. The compiler does not tell him any more which places he has forgotten when a new state comes. Every `match` in another crate has a line with `_`, and swallows it. Towards strangers, this is the right exchange. In your own house, you give away the best help that you have.
14. First find out who they are. Three percent of the questions can be one single program, and it may be the one of your largest customer. Then write to them, with a date and an example. Put the two headers into every answer of version 1. Close it for one hour as a test. After this, Friday is a good day, only not this one. And if they all are strangers without a name, begin with this: from now on, every guest gets a key.
15. For example: *I would like to understand which screen is slow today. If it is only one, a new address with exactly its fields helps us by next week. If we really have many different screens that change all the time, and all of them are our own, GraphQL is a good choice. Then we also need somebody who builds the limits and looks after the questions to the database. For strangers like Nuno, our present door would stay, because he can try it with one line.*
16. For example: `assignee` – *can there ever be more than one?* `has_downloads` – *who has asked for this, and what will we do when it is gone?* `204` for work that is only beginning – *is it really done when we say so?* Two fields by accident – *does a test compare the answer with the description?*

## Interview questions

- **L2. What is an API, and why is it harder to change than a function?** An API is a door for programs of other people. It is a promise about what one may ask, what comes back, and what happens when it does not work. I can rename a function in ten minutes, because I see all the callers. At a door, I do not see them, I cannot change them, and some of them are years old.
- **L2. What is a tolerant reader?** A client that takes only the fields that it needs, steps over the ones that it does not know, and has a plan for missing fields and new values. It survives most changes. As the provider, I hope for such clients, but I do not count on them.
- **L3. How do you find the resources of an API?** I listen to what the guests want to do, and look for the nouns in it. *Cancel a ride* becomes a cancellation with an address of its own. The tables of the database are not a good list of resources, because then I promise the inside of my house to strangers.
- **L3. What makes an API RESTful?** In the strict sense, a set of rules from Fielding: no memory between two questions, answers that say whether one may keep them, few methods with the same meaning everywhere, and links that lead to the next step. Most APIs stop before the links. I say this openly, and I still give the address of the next page, so that nobody has to build it.
- **L3. When is a change a breaking change?** When a client that has kept to the description has to change something. Questions may grow, answers may shrink. An optional field in a question is harmless. A necessary one, a field that is gone, or a `null` where there was never one, breaks. New fields and new values in answers are only harmless if I have announced them from the beginning.
- **L3. Offset or cursor?** A cursor for everything that is long, or that changes while somebody reads. An offset shows things twice or leaves some out, and it gets slower with each page, because the database walks over everything that it skips. The cursor needs a unique order, and one cannot jump to page 17. For a small list that hardly changes, an offset is fine.
- **L3. How do you design errors?** With the right status, and with problem details from RFC 9457: a `type` that never changes, for programs, a `title` for people, and the fields that are wrong, all of them at once. Nothing about the inside: no tables, no lines of code, and no hint whether somebody else exists.
- **L3. What does an idempotency key do, and how would you build it?** The client invents one key for each wish, and sends it with every try. The server writes the work and its answer into the same transaction. If the key comes again, it returns the old answer. If the key comes with another question, it says 422, and if the first try is still running, 409. I also have to say how long I remember.
- **L4. How do you notice a breaking change before your customers do?** The description lies next to the code. One program compares it with the description of the last release, and stops everything that takes something away. A second one asks the real door, and compares the answers with the description. A person still has to read it, because no program notices that the meaning of a field has changed.
- **L4. How do Protocol Buffers stay compatible?** A field travels with its number and its kind, and not with its name. So an old reader can step over new fields, and names are free. But a number must never be used again, and a missing field looks like a zero. If the difference matters, the field has to say whether it is there.
- **L4. REST, gRPC or GraphQL?** It depends on who is asking. For strangers REST, because everybody can try it at once, and the web can keep copies. Between my own services gRPC, because the code of both sides comes from one description, and because of the streams. For many different screens of my own GraphQL, if I am ready to pay for limits and for the work behind the door.
- **L4. What is the N+1 problem, and how else do you protect a GraphQL API?** One question brings a list, and then every row asks the database once more. I collect the numbers first and ask once. And because questions can be nested, I calculate how large the answer can become before I begin, and say no above a limit. Every list needs a maximum.
- **L4. How do you version an API?** As late as possible. Most changes can be made by adding something. If it has to be, I like a date in a header, because the steps are small. Inside, there is only the newest form, and small functions translate it back for older guests. A number in the address is simpler and easy to see, but everything changes at once.
- **L4. How do you remove a field that a thousand clients use?** I add the new one next to it. I mark the old one as deprecated, with a date and an example. Then I look who still uses it, and for this, every client needs a key with a name. I write to the last ones, switch it off for one hour as a test, and only then take it away.
- **L4. What follows from Hyrum’s law?** With enough clients, somebody relies on everything that can be seen, even if I have never promised it. So I show as little as possible, I make the things that look like a promise but are none hard to read, such as cursors, and I expect that even a harmless change can hurt somebody.
- **L5. How would you begin with an API for a new product?** With two or three real guests, and the things that they want to do. I write the description before the code, and let one guest try it with invented answers. For every field, I ask who needs it, and whether there can ever be more than one. Keys, cursors, problem details and a limit for every client are there from the first day, because later they are breaking changes. Versions are not.
- **L5. Fifty teams, and every API looks different. What do you do?** I begin with a short guide of one or two pages: names, errors, lists, times, money. What a program can check, a program checks. For new doors, somebody from another team reads the description before there is code. I do not change the old doors only for the sake of beauty, because every one of these changes would hurt somebody outside.

## Further reading

- **L3.** [Best practices for RESTful web API design](https://learn.microsoft.com/azure/architecture/best-practices/api-design) by Microsoft. One long page with much of what has only one line here: methods, statuses, long work, versions.
- **L3.** [Richardson Maturity Model](https://www.martinfowler.com/articles/richardsonMaturityModel.html) by Martin Fowler, 2010. The four levels, with one small example that grows from step to step.
- **L3.** [We need tool support for keyset pagination](https://use-the-index-luke.com/no-offset) by Markus Winand. The bookmark, seen from inside of the database.
- **L3.** [Evolving API Pagination at Slack](https://slack.engineering/evolving-api-pagination-at-slack/), 2017. How a large door went over from page numbers to cursors.
- **L3.** [RFC 9457: Problem Details for HTTP APIs](https://rfc-editor.org/rfc/rfc9457.html) by Mark Nottingham, Erik Wilde and Sanjay Dalal, 2023. A short standard, and easy to read.
- **L4.** [APIs as infrastructure: future-proofing Stripe with versioning](https://stripe.com/au/blog/api-versioning) by Brandur Leach, 2017. Where our small functions come from.
- **L4.** [Encoding](https://protobuf.dev/programming-guides/encoding/), from the documentation of Protocol Buffers. All rules for the bytes on one page. If you have done exercise 10, you will understand it.
- **L4.** [GraphQL: A data query language](https://engineering.fb.com/2015/09/14/core-infra/graphql-a-data-query-language), from the engineers of Facebook, 2015. The problem comes first, and then the idea.
- **L4.** [Software Engineering at Google](https://abseil.io/resources/swe-book/html/ch01.html) by Titus Winters, Tom Manshreck and Hyrum Wright, 2020. The first chapter explains the law, and its example is the order of a hash table.
- **L5.** [Breaking changes](https://github.com/github/docs/blob/main/data/reusables/rest-api/breaking-changes-changelog.md) of GitHub, 2026. The twenty-six regrets in the original.
- **L5.** [To deprecate or to simply drop operations?](https://oas-search.inf.usi.ch/pdf/ecsa-2022.pdf) by Fabio Di Lauro, Souhaila Serbout and Cesare Pautasso, 2022. How politely the doors of the web say goodbye.
- **For everybody.** [History of Electric Light](https://gutenberg.org/cache/epub/68326/pg68326-images.html) by Henry Schroeder, 1923. With the story of the fourteen sockets that nobody remembers any more.

Somewhere in your home, there is a lamp. If you switch it off tonight, let it get cold, and take it out of its socket, you hold a piece of metal in your hand that a person from 1881 would recognise at once. He would not understand anything else about this lamp. But he could screw it in.

Rides has a door now. Nuno orders his cars with it, four or five in a night, and once with a dog. Behind the door, we have changed nearly everything in the meantime, and he has never noticed. For a door, there is no greater praise.

But last week, somebody new came to the team, and she asked questions. *Why is the price in cents? Why is there no GraphQL? Why does the map live in a house of its own?* Everybody looked at Oscar, and Oscar looked at the ceiling. There had been good reasons, he was sure of it. He only did not remember them. In the next chapter, [5.11](11-documenting-and-deciding.md), we learn how to decide something, and how to write it down, so that it can still be understood in two years.

---

[Contents](../README.md) · [Part V](README.md) · [← 5.9 Architectural styles](09-architectural-styles.md) · [5.11 Documenting and deciding →](11-documenting-and-deciding.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
