# 6.7 Beyond relational

[Contents](../README.md) · [Part VI](README.md) · [← 6.6 Data access in Rust](06-data-access-in-rust.md) · [6.8 Caching →](08-caching.md) · [Code](code/)

You see a bird in the garden, and you want to know what it is called. There is a good book about birds in the house. But its pages stand in the order of the names. So in order to find the bird, you have to know what it is called. And if you knew this, you would not need the book.

In December 1915, Horace Taylor of Brookline, Massachusetts, [got a patent](https://patents.google.com/patent/US1165465) for a way out. It begins with a large sheet. On it, each of the common winter birds of the eastern states has a place, and this place never changes. Then there are masks that fit onto the sheet, for everything that one can see on a bird. The mask for *with a crest* has a hole at the place of every bird with a crest, and it covers all the others.

Now you look out of the window. The bird has a crest. You lay the first mask on the sheet, and through its holes, you still see five birds. It sits on a branch: three. It is neither large nor small: two. It is blue. One hole is left, and in it stands *blue jay*.

![Four masks, and only the blue jay is left. The same sheet with twenty places, drawn four times. Each time, one more mask lies on it. With a crest, five birds are left, on a branch three, of medium size two, and blue only one, the blue jay. This is a drawing of the idea. The real sheet has its own places, and pictures of the birds](images/7-1-four-masks-and-only-the-blue-jay.png)

*The same sheet with twenty places, drawn four times. Each time, one more mask lies on it. With a crest, five birds are left, on a branch three, of medium size two, and blue only one, the blue jay. This is a drawing of the idea. The real sheet has its own places, and pictures of the birds*

Look at what has happened here. The book and the sheet know the same birds, and the same facts about them. Only the order is another one. The book asks *what is it called?*, and then it tells you everything about it. The masks ask *what have you seen?*, and then they tell you what it is called. With one of the two, you find the jay today, and with the other one, you do not.

Taylor knew that this has nothing to do with birds. In his patent, there may also be “names of objects of nature, books, pictures, historical events” on the sheet. About 25 years later, W. E. Batten in England [did it with patents](http://www.cdpa.co.uk/UoP/HoC/Lectures/Punch2.pdf). He had one card for every word, with 400 small squares on it, and each square stood for one patent. Whoever was looking for two things at once took two cards, and held them against a lamp. Where the light came through, there was his patent.

Nuno has no lamp. Yesterday, a guest was on the phone who had lost her purse in October. He typed *purse* and *handbag* into the search field, and found nothing. Then he went through the whole list by hand, and there it was: October 27, *yellow wallet*.

“What did she know about it?”, asks Oscar.

“That it was yellow, and made of cloth, and that there were photos of her dog in it.”

“And what did our shelf want to know from you?”

“What we call it.”

There is no dog on our shelf. But whoever finds something in a car writes a line about it into his phone, and nobody has ever read these lines. Clara has collected them. Now there is a note for each of the 40,152 things of the year. The one from October 27 says: “Yellow wallet, made of cloth, closes with a button, photo of a dog inside. Lay in the boot.”

So everything was there. Only the way to it began at the wrong end. This is the question of this chapter: ***what do you know when you come, and what do you want to take home?***

It comes back at every shelf. Somebody comes with a number, and wants one thing, as quickly as possible. Somebody comes with a car and an evening, and wants to see the whole way. Somebody comes with three words. Somebody asks how warm it was last Tuesday. And somebody only knows that two guests use the same phone. For each of them, there are databases that do nothing else, and do this very well.

We build these shelves by hand, in Rust, each of them in a few hundred lines, and without any library. Then we open the real ones: Redis, MongoDB, Cassandra and Neo4j. And at every shelf, we also ask the old one. Could our PostgreSQL not do the same? In the end, Rides takes one new program into the house, and not four. Why only one, and why this one, is the second half of the story.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself | Say for any question what somebody knows who asks it, and which kind of shelf is made for this |
| L3 | + Formal setup, and the six shelves | Build the smallest form of each of these stores, say what reading, writing and room cost there, and put a question to the real ones |
| L4 | + Six questions for one PostgreSQL, a second truth, in practice, guarantees and limits | Choose a store with a good reason, or stay with the one that you have, and keep two of them together |
| L5 | + Reading, writing, room | Calculate what a merge costs, and share out the memory of the filters so that fewer blocks are read for nothing |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [6.5 Relational databases in depth](05-relational-databases-in-depth.md) | The shelf of Rides with its things and rides, pages, the log, and lists such as the B-tree | L2 |
| [4.11 Data structures and algorithms](../part-04-how-software-works/11-data-structures-and-algorithms.md) | Hash maps, sorted lists, the filter that says *certainly not*, graphs | L3 |
| [3.2 Getting and storing data](../part-03-data/02-getting-and-storing-data.md) | The language SQL | L3 |
| [6.6 Data access in Rust](06-data-access-in-rust.md) | What a flight to a database costs, and why the way is often longer than the work | L3 |
| [5.7 Domain-driven design](../part-05-software-design-and-construction/07-domain-driven-design.md) | What belongs together, and is changed together | L4 |
| [4.5 Concurrency](../part-04-how-software-works/05-concurrency.md) | Two people who do something at the same time, in every possible order | L4 |

The programs were run with Rust 1.100.1, Python 3.15.2 and PostgreSQL 19.0, on Linux, on a virtual machine with two cores. The four others come as official images from Docker Hub: Redis 8.12.2, MongoDB 9.0.9, Cassandra 5.0.9, and Neo4j 5.26.35 in its community edition, which is the line with long support. We talk to them through their own shells, and to Redis over a line that we build ourselves. So this chapter needs no new library at all, neither in Rust nor in Python.

## [L2] The big idea

### A shelf is an answer that somebody has prepared

Every shelf has an order, and it can only have one. The books in a library stand by subject, so all books about birds are next to each other. But whoever is looking for everything by one author has to walk through the whole house. Or somebody has written a list for him before he came.

It is the same with a database. It is quick for the questions that somebody has thought of beforehand. For all others, it has to look at everything. So one cannot say that one database is quicker than another one. One can only ask: quick for whom? ***What do you know when you come, and what do you want to take home?***

### Six people at the counter

On an ordinary day, six people come to the office of Rides, and each of them knows something else:

- **Selim knows a number.** A guest stands at the door and says 471108. Is this right, and who is it? He wants one single thing, and he wants it now.
- **Fatma knows one thing, and wants everything about it.** This umbrella: which handle, which pattern, is a rib broken? She wants to have all of it in one piece.
- **Rui knows whose it is, and from when till when.** Where was car 7 between eight and ten past eight? He wants a long row of small things, in the right order.
- **Nuno knows a few words.** *Yellow, dog, purse.* He does not want everything. He wants the ten best ones.
- **Oscar looks at the clock.** How warm was it in our cars last Tuesday, hour by hour? He does not want to see a single one of the six million points. He wants a line.
- **Eva knows a neighbour.** This guest uses the same phone as that one, and that one the same card as a third one. Who belongs together?

![Six people come, and each of them needs another order. Six rows, one for each person. Selim knows a number, and gets one small thing out of pairs of keys and values. Fatma knows one thing, and gets a whole folder. Rui knows whose it is and from when till when, and gets a piece of one drawer. Nuno knows a few words, and gets the holes in a card. Oscar knows two moments, and gets a line. Eva knows a neighbour, and gets everybody who hangs together with him](images/7-2-six-people-come-and-each-of-them.png)

*Six rows, one for each person. Selim knows a number, and gets one small thing out of pairs of keys and values. Fatma knows one thing, and gets a whole folder. Rui knows whose it is and from when till when, and gets a piece of one drawer. Nuno knows a few words, and gets the holes in a card. Oscar knows two moments, and gets a line. Eva knows a neighbour, and gets everybody who hangs together with him*

For each of these six, people have built databases of their own. Their names say what lies in them: **key-value stores**, **document stores**, **wide-column stores**, **search engines**, **time-series databases** and **graph databases**. All together, they are often called **NoSQL**. This word only says what they are not, and it is not even right any more, because several of them have a language now that looks like SQL. We shall ask each of them for whom its shelf is made.

### And who is the seventh one?

Clara. She does not know yet what somebody will ask tomorrow. So she wants a shelf that can answer everything, although it may take a little longer. This is what the relational database of chapter [6.5](05-relational-databases-in-depth.md) was made for. Its tables have no favourite question. And with a good list next to it, it is quick for many others as well.

How many questions really need this? In 2007, Amazon described its store Dynamo. Before that, its engineers looked at how their own databases were used. In [about 70 percent of the cases](https://allthingsdistributed.com/2017/10/a-decade-of-dynamo.html), somebody came with a key, and wanted one row. In another 20 percent, he wanted several rows, but out of one single table. So only one of ten questions put tables together. This thought is one of the roots of the stores in this chapter.

There is also another voice. Michael Stonebraker has built databases for fifty years. In 2024, he and Andrew Pavlo [looked back on all attempts](https://db.cs.cmu.edu/papers/2024/whatgoesaround-sigmodrec2024.pdf) to replace the tables with something better. Each time, they say, the good ideas moved into the relational databases after some years, and the tables stayed.

Both of them are right, and you will see it in our numbers. For each of the six people, there is a better order than the one of a plain table. And PostgreSQL knows most of these orders, too.

## [L2] See for yourself

The programs open a database of their own, with the whole year of Rides in it, as in chapter [6.5](05-relational-databases-in-depth.md). When they end, everything is gone again:

```bash
cd part-06-backend-engineering-with-rust/code/ch6_7
uv run --frozen cards.py
```

### One card for every word

The hotel at the harbour has 148 things on our shelf, and each of them has a note. So we take a card for every word that occurs in these notes. Each thing has its own place on all cards, and there is a hole where the word stands in the note of this thing. In Python, a card can be one single number, and each 1 in it is a hole:

```python
def punch(things: Sequence[Card]) -> dict[str, int]:
    """Makes a card for every word. A card is a number, and each 1 in it is a hole."""
    cards: dict[str, int] = defaultdict(int)
    for place, one in enumerate(things):
        for word in re.findall(r"\w+", one.note.lower()):
            cards[word] |= 1 << place
    return cards
```

`1 << place` is a number with a single 1 at this place, and `|=` makes a hole there. For the lamp, one sign is enough. `&` lays two numbers on each other, and only where both have a 1, there is one in the result:

```python
def light(things: Sequence[Card], cards: Iterable[int]) -> list[Card]:
    """Lays a few cards on each other, and looks where the light still comes through."""
    through = reduce(and_, cards)
    return [one for place, one in enumerate(things) if through >> place & 1]
```

### And now with the words of the guest

These are the last fifty places of a few cards. The holes are drawn as circles:

```text
148 things, and 159 cards. The last fifty places of a few of them:

cloth                  ························○·························
button                 ························○········○··········○○····
dog                    ························○·························
purse                  ·············································○····
wallet                 ························○·························
billfold               ··○·········································○·····

one of the last three  ··○·····················○···················○○····
and dog, and cloth     ························○·························

33012, found on 2026-10-27: Yellow wallet, made of cloth, closes with a button, photo of a dog inside. Lay in the boot.
```

Look at the card *purse*. It has a hole, but at another place. Some driver has used this word for some other thing. So if Nuno holds only this card against the lamp, he sees the purse of somebody else, and not the one of his guest. This is what happened to him yesterday.

*Purse*, *wallet* and *billfold* are three words for the same thing. So we lay these three cards *next to* each other, and not on each other: a hole in one of them is enough. This is what `|` does. In these fifty places, four holes are left. With the dog and the cloth, it is one.

Three things are worth remembering from this small game:

- **Nobody has read a note.** To make the cards, we have read all of them once. For the question itself, we only looked at five numbers. If there were a hundred times as many notes, the cards would be longer, but they would still be five.
- **It takes something from whoever writes.** A new note is not only one line on the shelf any more. It needs a hole in the card of each of its words. This is the price, and somebody always has to pay it.
- **The cards do not know what words mean.** Somebody had to tell them that a purse is a wallet. We shall come back to this in the layer *A few words*.

***What do you know when you come, and what do you want to take home?*** Nuno knows three words, and he wants a thing. So the shelf has to begin with the words. And now we look at all six of them, one after the other.

## [L3] Formal setup

### Six questions, written down

A store *S* is a set of pairs. Each pair has a key *k* and a value *v*, and no key occurs twice. Then the six people at the counter want this:

| Question | It comes with | It takes home | Who asks |
| --- | --- | --- | --- |
| *get*(*k*) | A key | The value of this key, or nothing. It can be a small one, or a whole folder | Selim, Fatma |
| *range*(*a*, *b*) | Two keys | All pairs between them, in the order of the keys | Rui |
| *search*(*w*, *n*) | A few words | The *n* values that fit best, the best one first | Nuno |
| *sum up*(*a*, *b*) | Two moments | A few numbers about everything between them | Oscar |
| *reach*(*k*, *n*) | A key | All others that hang together with it over at most *n* steps | Eva |

And two more come from the other side: *put*(*k*, *v*) brings something new, and *remove*(*k*) takes it away.

### Three prices

Whatever a shelf looks like, one pays for it in three places:

```math
R = \frac{\text{blocks that were read}}{\text{questions}} \qquad
W = \frac{\text{bytes that went to the disk}}{\text{bytes that were new}} \qquad
A = \frac{\text{bytes on the disk}}{\text{bytes that still count}}
```

*R* is the price of reading. A block is what the disk hands over at once, 4 or 8 kilobytes in most cases. *W* is the price of writing. It is called **write amplification**. If *W* is 10, then ten bytes go to the disk for each byte that is new. *A* is the price of the room, or **space amplification**.

Two shelves show how far one can go. In the first one, we write everything at the end of a long book. Then *W* = 1, and it cannot be any better. But whoever is looking for something reads the whole book. In the second one, everything always stands in order, without any gap. Then one finds everything in a few steps. But whoever puts something in the middle has to move half of the shelf.

All others lie somewhere in between. In 2016, researchers [wrote down a guess about this](https://stratos.seas.harvard.edu/publications/designing-access-methods-rum-conjecture). If you want to be sure that two of the three prices never rise above a certain limit, then there is also a limit for the third one, and it cannot fall below this one. They call it the RUM conjecture, for *read, update, memory*. So there is no best shelf. There is only one that fits your questions.

### The order of a key

What does *between two keys* mean? For most of our shelves, a key is a row of bytes, and they stand in the same order as names in a phone book. The first part decides. Only where it is the same, one looks at the second part.

This sounds harmless, and it is the most important decision of this whole chapter. Here are the same four rows twice:

```text
first the car, then the moment         first the moment, then the car
  7   08:00:00                           08:00:00   7
  7   08:00:10                           08:00:03   9
  7   08:00:20                           08:00:10   7
  9   08:00:03                           08:00:20   7
```

*Where was car 7 from eight o’clock on?* On the left, this is one piece. One walks to the first row, and reads on until it is over. On the right, car 9 stands in between, and in real life, a thousand others. *Where were all cars at eight o’clock?* Now it is the other way round.

So a key is not only a name. It is an order, and with it, one says for whom the shelf is made. ***What do you know when you come?*** This belongs at the beginning of the key.

### One truth, and lists that follow from it

Whoever has two questions needs two orders. So the same facts stand on the shelf twice. In chapter [6.5](05-relational-databases-in-depth.md), this was simple. The table was the truth, every list was made out of it, and the database changed both of them in the same transaction. Nobody could ever see one without the other.

Let us keep in mind how one writes this: *L* = *f*(*S*). The list is a function of the store. As long as somebody applies *f* to every change, at the same moment, everything is fine. In this chapter, the list will leave the house, and stand in another program. Then nobody does this for us any more, and we have to think about it again. This is the layer *A second shelf is a second truth*.

## [L3] Only a number: key-value

### The cloakroom

In a theatre, you hand over your coat, and get a number. Nobody asks what is in the pockets. At the end, you bring the number, and you get your coat. If you ask the man behind the counter for all blue coats, or for the coats of all people from Porto, he shakes his head. He only knows numbers.

This is a **key-value store**. The value is closed, and the store never looks into it.

### By hand: a book and a map

Our own one needs fewer than 200 lines of Rust. Everything that comes in is written at the end of one long book on the disk. And a map in memory knows for each key at which place in the book its value stands:

```rust
    /// Hangs something up. If there was something under this key, only the new one counts from now on.
    pub fn put(&mut self, key: &[u8], value: &[u8], until: u64) -> io::Result<()> {
        let place =
            Place { at: self.end + (HEAD + key.len()) as u64, long: value.len() as u32, until };
        self.write(&entry(key, Some(value), until))?;
        self.places.insert(key.into(), place);
        Ok(())
    }

    /// What hangs there? One look into the map, and one look into the book.
    pub fn get(&self, key: &[u8], now: u64) -> io::Result<Option<Vec<u8>>> {
        let Some(place) = self.places.get(key).filter(|place| now < place.until) else {
            return Ok(None);
        };
        let mut value = vec![0; place.long as usize];
        self.book.read_exact_at(&mut value, place.at)?;
        Ok(Some(value))
    }
```

![The book keeps everything, and the map only knows what counts. Above, a map with two entries: number 17 lies at the third place of the book, and number 58 at the fourth. Below, the book with five entries in a row. The first two, a grey coat and a red scarf, are forgotten. The next two, a blue coat and an umbrella, count. The fifth one is only a note that number 42 is gone. New entries always come at the end](images/7-3-the-book-keeps-everything-and-the-map.png)

*Above, a map with two entries: number 17 lies at the third place of the book, and number 58 at the fourth. Below, the book with five entries in a row. The first two, a grey coat and a red scarf, are forgotten. The next two, a blue coat and an umbrella, count. The fifth one is only a note that number 42 is gone. New entries always come at the end*

Nothing in this book is ever changed. A new coat under the same number is a new entry at the end, and the old one is simply forgotten. If something is taken away, this is an entry, too. It says: from here on, there is nothing. So a pulled plug can only harm the very last entry. In front of each of them stands a number that is worked out from all its bytes. If it does not fit, the book ends here. One of our tests cuts the book after each single byte, and opens it again. Every entry before the cut is always there.

In 2010, a store called Bitcask was built in just this way. And this is what ours can do with a million coats of 100 bytes each:

```text
hang one up           1.0 microseconds
get one               1.2 microseconds
the book              124 MB
four million changes later
the book              620 MB
open it again         4.8 seconds
tidy up               2.5 seconds
the book              124 MB, and 1000000 coats
```

One look for each question, so *R* = 1. It hardly gets better than this. The price is the room. After four million changes, *A* = 5, and four fifths of the book are forgotten coats. From time to time, somebody has to copy everything that still counts into a new book. There are two more prices. When we open the store, the whole book has to be read once. And all keys have to fit into memory.

### Six digits at the door

What could Rides need this for? In chapter [6.9](09-authentication-and-authorization.md), a guest will log in with her phone number. We send her six digits. They are good for five minutes, and only once. Nobody will ever want to see a list of all codes, and after five minutes, nobody wants to see this one, either. This is a coat.

[Redis](https://redis.io) keeps its coats in memory. We talk to it over a line of our own. Its language is so simple that one can write it by hand. A command says first how many parts it has, and in front of each part stands how long it is:

```python
def command(words: tuple[str, ...]) -> bytes:
    """`*2` means that two parts come, and `$3` that the next one has three signs."""
    parts = [word.encode() for word in words]
    told = b"".join(b"$%d\r\n%b\r\n" % (len(part), part) for part in parts)
    return b"*%d\r\n" % len(parts) + told
```

And this is the life of a code:

```text
SET code:471108 guest 17 EX 300 NX           'OK'
SET code:471108 guest 18 EX 300 NX           None
TTL code:471108                              300
GETDEL code:471108                           'guest 17'
GETDEL code:471108                           None
```

`EX 300` means that Redis throws it away after 300 seconds, without being asked. `NX` means *only if there is none yet*. So the second guest does not get the same number, and we have to roll the dice again. `GETDEL` hands the value over, and takes it away, in one step. Redis does one command after the other, and never two at the same time. If two people type the same digits at the same moment, one of them gets in, and the other one gets nothing.

### Is it quicker?

PostgreSQL can do the same with a small table. So we asked both of them a hundred thousand times. Both have the same kind of line, and there is no network in between:

```text
microseconds for each code             the server works      the guest waits    
                                         Redis  PostgreSQL     Redis  PostgreSQL
look at a code                            24.3        26.7        45          67
the same, a hundred in one letter          0.8         7.2         3          11
keep a new one                            27.2        63.0        48         169
```

The first line is a surprise. Redis is famous for being quick, and it works 24 microseconds for a look, against 27. But both of them spend nearly all of this time on the letter. Somebody has to take it from the line, and to send another one back. The look itself costs almost nothing.

One only sees this in the second line. If a hundred questions travel in one letter, Redis needs 0.8 microseconds for each of them, and PostgreSQL nine times as much. This is the real difference, and there is no magic behind it. PostgreSQL has to find out which version of the row this transaction may see, and to walk down a tree with several steps. Redis looks into a map, and that is all. **It is quick because it does so little.**

In the third line, PostgreSQL waits. It writes the change into its log, and only says yes when the disk has it. And Redis?

```text
after 5000 codes and a pulled plug
Redis, as it comes out of its box                0
Redis, with a log, written every second       5000
PostgreSQL, as it comes out of its box        5000
```

As it comes out of its box, Redis writes everything to the disk only from time to time. After a fall, all of our 5,000 codes were gone. With one setting, it also writes a log, and brings it to the disk once a second. Then all of them were there. But our plug only stops the program, and the computer goes on. If the power of the whole building fails, the last second can still be missing.

Is this bad? It depends on what hangs there. If a code is lost, the guest asks for a new one. If a payment is lost, somebody has to apologize.

### For whom is this shelf made?

- **It fits** if you always come with the key, and if it does no great harm when something is missing: codes, badges for guests who are logged in, shopping baskets, and everything that has only been calculated once and can be calculated again. The next chapter is about this last case.
- **It does not fit** if somebody will ask one day *which of them …?* There is no list by guest, by day or by anything else.
- **It is small.** 200,000 codes need 19 megabytes in Redis, so 95 bytes for each of them. But all of them have to fit into memory.

***What do you know when you come, and what do you want to take home?*** A number, and one single thing.

## [L3] Everything at once: documents

### An umbrella has a handle

Clara wants to write down what the notes say in such a way that a program can use it, too. A wallet closes with a zip or with a button. An umbrella has a handle, and perhaps a broken rib. A phone lies in a case, and a toy can sing. What does a table for all of them look like?

There are three ways:

- **Columns.** One for every mark that any kind of thing can have. With our ten kinds, there are 24 of them, and in each row, most of them are empty.
- **Rows.** A second table with only three columns: the thing, the name of the mark, and its value. A phone with a cork case and a sticker has two rows there.
- **A folder.** One single column, and everything lies in it. In PostgreSQL, its type is `jsonb`. In a **document store** such as [MongoDB](https://www.mongodb.com/docs/manual/), the whole database consists of nothing else.

![One phone, laid down in three ways. Three drawings of the same phone. As columns: one row in a table with many narrow, empty columns, and only cork and cat are filled. As rows: two rows far from each other, cover and cork, sticker and cat, joined by a line. As a folder: kind, cover and sticker in one piece. To find all such phones, 218, 1,600 and 284 pages are read. Source: folders.out](images/7-4-one-phone-laid-down-in-three-ways.png)

*Three drawings of the same phone. As columns: one row in a table with many narrow, empty columns, and only cork and cat are filled. As rows: two rows far from each other, cover and cork, sticker and cat, joined by a line. As a folder: kind, cover and sticker in one piece. To find all such phones, 218, 1,600 and 284 pages are read. Source: folders.out*

### What it costs

We asked all three of them the same two questions. *Which phones lie in a cork case, and have a cat on the back?* And: *everything about thing 33012, please.* For the folder, the first one looks like this:

```sql
        SELECT thing FROM folders
        WHERE folder @> '{"kind": "phone", "marks": {"cover": "cork", "sticker": "cat"}}'
```

`@>` means *contains*. And here are the prices:

```text
               table     lists           some phones             one thing
columns       2.6 MB    1.0 MB     218 pages  105 µs       3 pages    4 µs
rows          5.3 MB    3.6 MB    1600 pages 1278 µs       6 pages   18 µs
folders       5.1 MB    4.3 MB     284 pages  403 µs       3 pages    8 µs
The first thing has no mark at all. Its row with 24 empty columns: 47 bytes
```

- **Empty columns are cheap.** An empty one needs a single bit. Many people are afraid of a table with many empty columns, and there is no reason for it.
- **The rows are the worst way**, although they look so tidy. Every mark lies somewhere else. For two marks, the database has to find two rows, and put them together again. This is twelve times as slow as with columns.
- **The folder brings everything about one thing in one piece.** This is what it is made for. Its list knows all marks at once, even those that nobody has thought of yet. In return, the lists need four times as much room as with columns, and the question takes four times as long.

### A folder does not complain

In December, the drivers get a new app. In the old one, the case of a phone was called `cover`. In the new one, somebody calls it `case`. Nobody tells the office:

```text
phones in a cork case, as folders: 1028
phones in a cork case, as columns: 1142
the same slip in columns: column "case" of relation "columns" does not exist
```

The table says *no* at once, and the drivers have an error on the first day. The folder says nothing. It simply counts 114 phones too few, and it will do so for years.

People often say that such a store has no schema. This is not true. The rules are still there. They only do not stand in the database any more, but in every single program that reads the folders. If the database knows them, one speaks of **schema on write**, and otherwise of **schema on read**. The question is only who finds out first that something does not fit.

### The real one

MongoDB is a database that consists of folders. We gave it the same 40,152 things, and a small file with questions. It wants to have a list for them, like everybody else:

```javascript
db.things.createIndex({ "marks.sticker": 1, "marks.cover": 1 }, { partialFilterExpression: { kind: "phone" } });
```

```text
{"_id":33012,"kind":"wallet","colour":"yellow","marks":{"made_of":"cloth","closes_with":"button","inside":"photo"}}
331 phones, and for this 40152 folders were opened
331 phones, and for this 331 folders were opened
phones in a cork case: 1028
Document failed validation
```

The first line is what a folder is good for: one question, and everything comes at once. In the second line, there is no list yet, and it opens every folder of the year. In the third line, there is one. The fourth one is the slip of the new app, and MongoDB does not notice it, either. But one can also write down for MongoDB what a folder may look like. We did this, and the last line is its answer to the next `case`. In both databases, you can decide this yourself. You should only decide it.

### What belongs in one folder?

Nuno has another idea. All that the office and the guest write to each other about a thing could lie in its folder, too. Then everything would really be in one place. So we put one short sentence after the other into the same folder, and counted what PostgreSQL has to write each time:

```text
bytes for the disk, for each new sentence of about 29 letters
 sentences   in one folder   as rows
       500          10,306       252
      1000          32,135       235
      1500          53,293       234
      2000          84,408       236
```

A folder can only be changed as a whole. So with each new sentence, all the old ones are written once more. After two thousand sentences, *W* is nearly 3,000. As rows in a table of their own, each sentence costs 236 bytes, no matter how many there are already. MongoDB has a limit, so that nobody can take this too far. We added pieces of one megabyte. After the fifteenth, the folder was full: *larger than 16777216*.

So something belongs in one folder if three things are true:

1. **It belongs to one owner.** If the name of a driver lies in ten thousand folders, somebody has to change ten thousand folders when she marries.
2. **It is always read together.** Whoever only wants the colour still has to open the whole folder.
3. **It stops growing.** The marks of an umbrella are finished on the day on which it is found. A conversation is never finished.

In chapter [5.7](../part-05-software-design-and-construction/07-domain-driven-design.md), you have met this under another name. An aggregate is what belongs together, and is changed together. A folder is a good place for exactly one aggregate.

### What Rides does

Kind and colour stay columns, because every thing has them, and everybody asks for them. All marks go into one folder, in a single column next to them. The table knows a list of the names that are allowed there, so the next slip gets an error. And the conversations get a table of their own. For all this, we do not need a new database. ***What do you know when you come, and what do you want to take home?*** One thing, and everything about it, in one piece.

## [L3] Whose, and from when till when: sorted runs

### A thousand cars that never stop talking

Every ten seconds, each car says where it is, and how fast: 28 bytes. With a thousand cars, this makes 8,640,000 rows on every day. Hardly anybody ever reads them. But if a guest complains about a detour, Rui wants to see ten minutes of one car. So for once, reading is not the problem. Writing is.

What does PostgreSQL pay for such a row? The key of its table is the car, and then the moment. We put five million rows there, and then counted what goes to the disk for the next hundred thousand:

```text
bytes for each new row of 28         log   pages     all
a thousand cars in turns             295     228     523
any of a million phones            1,627   2,086   3,713

ten minutes of one car
with the key                      60 rows   66 pages, and 521 MB in all
with a list that has everything   60 rows    4 pages, and 774 MB in all
```

In the first line, *W* is 19. The tree of the key is in the order of the cars. So a thousand cars write at a thousand different places, and the disk only takes whole pages of 8 kilobytes. In the second line, not only our cars are talking, but the phones of a million guests. Now nearly every row comes to a page where nobody has been for a long time. *W* rises to 133.

Reading is not perfect, either. The list knows where the sixty rows are. But the rows lie in the table in the order in which they came, and between two rows of car 7, there are 999 others. This makes sixty pages for sixty rows. A list that also contains everything else helps, and now nearly all of it stands on the shelf twice.

### By hand: sort first, and then write

A disk does not like many small changes in the middle. It likes long pieces, from the beginning to the end. So we do what a clever postman does. He does not carry each letter to its door as soon as it arrives. He collects them in his bag, sorts them at the table, and then goes along the street once.

1. Everything new goes into a sorted map in memory. It also goes to the end of a log, so that nothing is lost if somebody pulls the plug.
2. As soon as 8 megabytes have come together, all of it goes to the disk at once, in its order. This is a **run**. Nobody ever changes it again.
3. As soon as there are four runs of the same size, they become one. This is easy, because all four are sorted. One always takes the smallest one that lies on top, as with four piles of cards.

```rust
    /// Writes everything that waits in memory, in the right order, and then looks after the runs.
    pub fn flush(&mut self) -> io::Result<()> {
        if self.young.is_empty() {
            return Ok(());
        }
        let mut writer = self.writer(0)?;
        for (key, value) in std::mem::take(&mut self.young) {
            writer.push(&key, value.as_deref())?;
        }
        let run = writer.finish()?;
        self.costs.flushed += run.bytes;
        self.runs.push(run);
        self.log = BufWriter::new(File::create(self.folder.join("log"))?);
        self.waiting = 0;
        while let Some(same) = self.runs.len().checked_sub(self.plan.runs)
            && self.runs[same..].iter().all(|run| run.level == self.runs[same].level)
        {
            self.merge(same)?;
        }
        Ok(())
    }
```

This is a **log-structured merge tree**, or an **LSM tree**. The idea is from 1996, and today, it is at work in Cassandra, in RocksDB, and in many other stores.

![Sort in memory, write whole runs, and make one out of four. Above the dashed line is the memory, with the sorted numbers 6, 19 and 25, and one free place. An arrow leads down to the disk. There lie four short runs with three sorted numbers each. From each of them, an arrow leads to one long run with the same twelve numbers, from 1 to 30, in order. The numbers are only examples](images/7-5-sort-in-memory-write-whole-runs-and.png)

*Above the dashed line is the memory, with the sorted numbers 6, 19 and 25, and one free place. An arrow leads down to the disk. There lie four short runs with three sorted numbers each. From each of them, an arrow leads to one long run with the same twelve numbers, from 1 to 30, in order. The numbers are only examples*

And how does one find something again? It can be in memory, or in any of the runs. The youngest one who knows something is right:

```rust
    /// What stands here? The youngest one who knows something is right.
    pub fn get(&self, key: &[u8]) -> io::Result<Option<Vec<u8>>> {
        if let Some(value) = self.young.get(key) {
            return Ok(value.clone());
        }
        for run in self.runs.iter().rev() {
            if run.filter.perhaps(key)
                && let Some(value) = run.get(key, &self.costs)?
            {
                return Ok(value);
            }
        }
        Ok(None)
    }
```

`filter` is the Bloom filter from chapter [4.11](../part-04-how-software-works/11-data-structures-and-algorithms.md). Each run has one in memory, and it says *certainly not here*, or *perhaps*. So nearly nobody opens a run for nothing.

Here is our own shelf with the same five million rows:

```text
bytes for each new row of 28            log    first    again      all rows/second
a thousand cars in turns                 36       36       69      141      599454
    180 MB in 2 runs
    ten minutes of one car: 60 rows, 2.5 blocks, 34 microseconds
    a single row:           1.01 blocks, 13 microseconds

any of a million phones                  36       36       69      141      509509
```

*Log* is for the plug, *first* is the way from memory to the disk, and *again* are the merges. All together, *W* is 5. And it is the same for both kinds of guests, because the rows are sorted before the disk sees them for the first time.

![Where a tree writes 3,713 bytes, sorted runs write 141. Four bars. If a thousand cars write in turns, the tree in PostgreSQL needs 523 bytes for each row, and our sorted runs need 141. If any of a million phones writes, the tree needs 3,713 bytes, and the runs still need 141. Source: trails.out and shelves/trails.out](images/7-6-where-a-tree-writes-3-713-bytes.png)

*Four bars. If a thousand cars write in turns, the tree in PostgreSQL needs 523 bytes for each row, and our sorted runs need 141. If any of a million phones writes, the tree needs 3,713 bytes, and the runs still need 141. Source: trails.out and shelves/trails.out*

One has to be fair here. For its bytes, PostgreSQL also gives us transactions, and rows that several people can see in different versions. Our shelf can do nothing of this.

### Drawers

[Cassandra](https://cassandra.apache.org/doc/latest/) works in this way, for many computers at once. Its tables look nearly like ours. But look at the key:

```sql
CREATE TABLE rides.trails (
    car   int,
    day   date,
    at    time,
    east  int,
    north int,
    speed float,
    PRIMARY KEY ((car, day), at)
);
```

It has two parts. The one in the inner brackets is the **partition key**. It says in which drawer a row lies, and also on which computer this drawer stands. There is one drawer for each car and day. The second part, `at`, is the **clustering key**. It is the order inside the drawer (exercise 8).

Databases of this kind are called **wide-column stores**. The name is from a time when people saw a whole drawer as one single row, with thousands of columns.

*Whose, and from when till when?* This is what the drawers are made for:

```sql
SELECT at, east, north, speed FROM rides.trails
WHERE car = 7 AND day = '2026-12-30' AND at >= '08:00:10' AND at < '08:10:00';
```

This looks like SQL. But now somebody wants to know which cars were fast:

```sql
SELECT car, at, speed FROM rides.trails WHERE speed > 30;
```

```text
InvalidRequest: Error from server: code=2200 [Invalid query] message="Cannot execute this query as it might involve data filtering and thus may have unpredictable performance. If you want to execute this query despite the performance unpredictability, use ALLOW FILTERING"
```

PostgreSQL would have looked at everything, and would have given an answer in the end. Cassandra refuses. It would have to open every drawer on every computer, and it wants you to know this beforehand. If you have a second question, you make a second table, with another key, and write every row twice. So one begins at the other end here. First one writes down all questions, and then one makes a table for each of them.

Why does the day belong in the drawer? Because a drawer must not grow without end, just like a folder. Without the day, one car would fill the same drawer for years.

### Gravestones

Nobody may ever change a run. How does one take something away, then? One writes that it is gone. In our store, this is a key without a value, and everybody calls it a **tombstone**, which is a gravestone. It has to stay until it has met every older run. If one threw it away before that, the dead would come back.

This has a strange consequence. We use our shelf as a queue. New work comes at the end, and what is done is taken away at the front. At every moment, exactly ten pieces of work are waiting:

```text
        done     waiting     gravestones      microseconds
           0          10               0                 0
         100          10             100                 4
        1000          10            1000                51
       10000          10           10000               380
      100000          10          100000              7344
after tidying up
      100000          10               0                 1
```

To find the first of ten pieces of work, one needs 7 milliseconds in the end. Whoever is looking for it has to walk past all the gravestones. And this is a real Cassandra, with one single piece of work left:

```text
 work that is over     what Cassandra says to the question for the first piece
             1,000            Read 1 live rows and 1000 tombstone cells, 13 ms
            10,000           Read 1 live rows and 10000 tombstone cells, 54 ms
           100,100                                    READ_TOO_MANY_TOMBSTONES
```

After a hundred thousand gravestones, it gives up. So never use such a store as a queue. Chapter 6.11 shows what a queue needs.

### Does Rides need this?

A thousand cars make a hundred rows in each second. With 523 bytes for each of them, this is 52 kilobytes a second, and every disk can do this in its sleep. So the answer is no. If one day the phones of a million guests should talk every ten seconds, it would be a hundred thousand rows a second, and then the answer would be another one. ***What do you know when you come, and what do you want to take home?*** Whose it is, and from when till when, and a long row in the right order. And above all, somebody who writes without a break.

## [L3] A few words: search

### Three hundred guests on the phone

There are 300 guests on the phone, and we have invented all of them. Each of them has lost one of the things in our year. She knows the day roughly, up to five days before or after. She knows well what it looks like. But she has her own words for it, and some of them make a slip. One says: “my green purse, there are photos of my dog in it”. The drivers have their own words, too, and they were in a hurry. One of them has written: “Bronw glove, made of leather”.

A search is good if her thing is among the first ten that it shows. How many of the 300 do we find?

### By hand: numbers instead of holes

For the hotel, we had one card for every word, with a hole for each thing. With 40,152 things, nearly every card would be empty. So we do not punch holes any more. We write the numbers of the notes on the card, one after the other. This is called an **inverted index**. A note tells you its words, and this list tells you the notes for a word.

The numbers are in order, so it is enough to write down the gaps between them. Our notes have 2,434,296 bytes, and all 691 cards together have 491,855. This is a fifth.

### Which word says how much?

At first, every word of the guest gives one point to each note in which it occurs. The notes with the most points come first. With this, we find 84 of 300. Why not more? Because of words such as *my*, *it*, *the* and *in*. A toy that *sings when one presses it* gets a point for each guest who says *it*. So we leave the small words out, and find 108.

But the others are not worth the same, either. *Yellow* stands in more than two thousand notes, and *photo* only in a few hundred. If a note has a rare word in common with the guest, this says much more. In 1972, Karen Spärck Jones [turned this thought into a number](https://www.staff.city.ac.uk/~sbrp622/idf.html), and it has been at the heart of nearly every search since then. In the form that is mostly used today, it is called **BM25**:

```math
\text{points}(w, d) = \ln \frac{N - n + 0.5}{n + 0.5} \cdot \frac{2.2 \; t}{t + 1.2 \; (0.25 + 0.75 \; \ell / \bar{\ell})}
```

*N* is the number of all notes, and *n* says how many of them have the word *w*. This is the first part: the rarer, the better (exercise 5). *t* is how often the word stands in this note. The second time is worth something, but less than the first time. And *ℓ* is the length of the note, against the length of a usual one. In a long note, a word may be there by chance. In Rust, these are four lines:

```rust
            // BM25: a rare word says more, a second time says a little more, a long note a little less.
            let (all, usual) = (self.notes as f64, self.words as f64 / self.notes as f64);
            let rare = ((all - notes + 0.5) / (notes + 0.5)).ln().max(1e-6);
            rare * times * 2.2 / (times + 1.2 * (0.25 + 0.75 * long / usual))
```

The text search of SQLite, which is in every telephone, uses the same formula. One of our tests asks both of them the same questions, and compares the points up to the fifth digit.

### Ends, other words, and slips

Now it finds 128. And from here on, it is no longer about numbers, but about language:

```text
                                                   found    microseconds
every word gives a point                       84 of 300              42
small words give nothing                      108 of 300              18
a rare word gives more (BM25)                 128 of 300              19
the ends of the words do not matter           166 of 300              21
other words for the same count, too           236 of 300              27
a slip is forgiven                            247 of 300              63
```

- **The ends.** *Ticket* and *tickets* are two cards, and so are *wool* and *woollen*. We cut off the ends, on both sides in the same way. This is called **stemming**. What is left does not have to be a word. It only has to be the same.
- **Other words.** Somebody has to write down that *purse*, *wallet* and *billfold* are the same, and *navy* is a kind of *blue*. In our case, these are 18 short lines, and no other step helps so much. Without them, the guest with the yellow purse is lost.
- **Slips.** In 1964, Fred Damerau [looked at the slips](https://doi.org/10.1145/363958.363994) that people make when they type. More than 80 percent of them were one of four things: one letter is wrong, one is missing, one is too much, or two neighbours have changed places. So it is enough to look for words that are one such step away.

The last step went wrong at first, and we found *fewer* things than before. *Leather* and *feather* are one letter apart, and so are many other honest words. Our search forgave slips that nobody had made. The rule that helped is simple. A slip is rare. So a word only counts as one if it stands in at most one of a thousand notes, and if the right word is at least twenty times as frequent.

### And PostgreSQL?

It has all of this built in, except for the last step. A column of the type `tsvector` holds the words of a note, without their ends and without the small ones. And a list of the kind `gin` consists of cards:

```sql
CREATE TABLE notes (
    thing integer PRIMARY KEY REFERENCES things,
    note  text NOT NULL,
    words tsvector GENERATED ALWAYS AS (to_tsvector('english', note)) STORED
);
```

```text
notes            8.2 MB
notes_words      0.8 MB
notes_three      4.7 MB

                                               found    milliseconds
LIKE, the whole sentence                    0 of 300             1.0
LIKE, colour and name                      54 of 300             0.9
text search, every word                    23 of 300             0.5
text search, any word                     156 of 300             2.9
and other words for the same              242 of 300             5.5
somebody who understands everything       289 of 300             1.3
```

Look at the third line. Many people begin like this, because it sounds right: show me all notes in which *all* of her words occur. But one single word that the driver did not use is enough, and her own thing is gone. It is better to take every note with *any* of the words, and to let the points decide.

With the same 18 lines of other words, PostgreSQL finds 242. This is nearly as good as our own search, and it still takes less than 6 milliseconds.

![Other words for the same help more than any formula. Bars for eleven ways to search. By hand, 84, 108, 128, 166, 236 and 247 of 300 guests find their own thing, step by step. In PostgreSQL, it is 0, 54, 23, 156 and 242. The two bars for other words for the same are blue. A dashed line at 289 shows somebody who understands everything. Source: shelves/guests.out and search.out](images/7-7-other-words-for-the-same-help-more.png)

*Bars for eleven ways to search. By hand, 84, 108, 128, 166, 236 and 247 of 300 guests find their own thing, step by step. In PostgreSQL, it is 0, 54, 23, 156 and 242. The two bars for other words for the same are blue. A dashed line at 289 shows somebody who understands everything. Source: shelves/guests.out and search.out*

The last line is not a search. It is a program that knows for each note what is really meant. Even this one only finds 289. For eleven guests, more than ten things look just like their own, and nobody in the world could help them with this. So 289 is our limit, and not 300.

And the guest of yesterday? About the day, she only knew that it was in October. In this month, 3,472 things were found:

```text
“my yellow purse, a cloth one, there are photos of my dog in it”, among 3472 things
33146, 2026-10-28: Mustard purse, made of cloth, photo of a dog inside. Lay next to the door.
33012, 2026-10-27: Yellow wallet, made of cloth, closes with a button, photo of a dog inside. Lay in the boot.
30769, 2026-10-07: Dark billfold, made of cloth, photo of a dog inside. Lay in the boot.
```

Hers is in the second line. The first one is there because our list says that *mustard* is a kind of yellow, and this is not wrong. So a good search does not answer with one thing. It shows a few, and a person looks at them.

What is still missing between 247 and 289? The meaning. *With a signature* and *signed on the first page* are the same for us, and for our cards, they have nothing in common. There is a way to turn meanings into numbers, and to look for the nearest ones. This is chapter 17.3.

### Who needs a search engine?

Well-known ones, such as Elasticsearch and OpenSearch, are built around a library called [Lucene](https://lucene.apache.org). At their heart, there are cards like ours, and they lie in sorted runs that are merged from time to time, as in the last layer. They can do much more than we need: forty languages, the number of results for each kind of thing next to the list, and many computers at once. If searching is what your guests come for, this is worth a second program. For 40,152 notes, it is not.

***What do you know when you come, and what do you want to take home?*** A few words, and the ten best ones. From now on, Nuno types what his guests say, and not what we call it.

## [L3] The clock: time series

### Everything has a moment

Every car also says how warm it is inside, how full its battery is, and how fast it drives. Every ten seconds, there are a moment and a number. Such data are different from all others, and this is why there are **time-series databases** for them:

- The new point always comes at the end.
- Nobody ever changes an old one.
- Nobody asks for a single point. One asks for an hour, a day or a year.
- What is old may become less exact, or go away.

### By hand: only write down what is different

A moment needs 8 bytes, and a number with a point in it needs 8 more. So a single point has 16 bytes. In 2015, Facebook described its database [Gorilla](https://doi.org/10.14778/2824032.2824078), which kept the last 26 hours of all its curves in memory. In the mean, a point needed 1.37 bytes there. How is this possible?

**The moment.** The next point nearly always comes ten seconds later. So we do not write down the moment. We do not even write down the step. We only write down by how much this step is *another one* than the last one. Mostly, this is zero, and for a zero, one single bit is enough:

| Moment | Step | Difference to the last step | Bits |
| --- | --- | --- | --- |
| 0 |  |  | 64 |
| 10 | 10 | +10 | 9 |
| 20 | 10 | 0 | 1 |
| 31 | 11 | +1 | 9 |
| 41 | 10 | −1 | 9 |

**The value.** We lay two neighbours on each other, as Nuno does with his cards. But this time, we look where they are *not* the same. In Rust, this is the sign `^`. If nothing has changed, everything is zero, and again, one bit is enough. Otherwise, there are many zeros in front and behind, and we only write the piece in the middle.

If these five points always have the value 21.5, all of them together need 20 bytes, and not 80:

```rust
    /// Writes down one point. It has to be later than the last one.
    pub fn push(&mut self, at: i64, value: f64) {
        let value = value.to_bits();
        if self.points == 0 {
            self.bits.push(at as u64, 64);
            self.bits.push(value, 64);
            self.same = (64, 0);
        } else {
            let step = at - self.at;
            self.bits.push_change(step - self.step, MOMENTS);
            self.step = step;
            self.push_value(value ^ self.value);
        }
        (self.at, self.value, self.points) = (at, value, self.points + 1);
    }
```

And this is what comes out for our cars:

```text
Bytes for one point: a moment, and a value such as 21.3

                 plain   as text   as in Gorilla   in whole tenths
battery, %          16      14.9            0.42              0.41
warmth, °C          16      15.8            2.02              0.55
speed, km/h         16      15.8            8.05              1.50
```

The battery hardly ever changes, and needs about a fortieth of the room. But the speed still needs half of it. Why? For us, 31.5 and 38.2 look alike. In the memory of a computer, nearly all bits behind the point are different ones, and so there is no long row of zeros.

The last column shows the strongest trick, and it is not in the paper. Nobody needs the speed more exactly than to a tenth. So we write 315 and 382. These are whole numbers, the difference is small, and now 1.5 bytes are enough. **How exactly do you really want to know it?** This question saves more room than every clever formula.

### PostgreSQL and the clock

A hundred cars have written down for one week how warm it is. These are 6,048,000 rows of 44 bytes. How warm was it on Tuesday from eight to nine?

```text
                              size    one hour     pages
no list                       0 kB      191 ms    32,692
a tree (B-tree)          41,452 kB        4 ms       227
a few words (BRIN)           49 kB        6 ms       386
```

The third line is a list that you do not know yet. A **BRIN** (*block range index*) does not know where each row lies. For every heap of 128 pages, it only remembers the earliest and the latest moment. *Is there anything from Tuesday in this heap?* This is enough to leave nearly all heaps alone. It is nearly as quick as the tree, and more than 800 times smaller. But it only helps if the rows really lie in the order of the clock. If somebody carries them in car by car, there is something from Tuesday in every heap.

### Forgetting has to be planned

The office only wants to keep single points for six days. So once a day, the oldest day goes away. One can do this in two ways:

```text
to forget one day             time         log    free again
DELETE                      350 ms     86.8 MB          0 MB
DROP TABLE                   12 ms      0.0 MB         38 MB
```

`DELETE` goes to every row and writes down that it is dead. This makes 87 megabytes of log, and the disk is as full as before, because the place will only be used again later. For the second way, each day has a table of its own. This is called a **partition**. To everybody who asks, all of them together look like one table. And to forget a day, one throws a whole table away. Most time-series databases work like this. There is also an extension for PostgreSQL that does it by itself, and it is called TimescaleDB.

### What may one add up?

After six days, we want to keep only one line for each hour. But which numbers belong in this line?

Selim wants to know how long our guests wait for a car. A mean does not help him much, because he cares about the guests who wait for long. So for each hour, he has written down for how long 95 of 100 guests waited at most. Now he needs the same number for the whole day. He takes the mean of his 24 numbers, and gets 7.1 minutes. This sounds good. But we still have all the single points, and can look:

```text
95 of 100 guests waited less than ... minutes (3090 guests, one day)
from all guests                               11.2
the mean of the 24 hours                       7.1   17% waited longer
the worst of the 24 hours                     17.8
counted in steps of ten percent               11.9
```

![The mean of 24 right numbers is a wrong one. 24 bars, one for each hour of a day. Most of them are between 4 and 7 minutes high. In the morning, one reaches 12.3, and in the evening, with 300 guests, one reaches 17.8. A blue line at 11.2 minutes comes from all guests together. A dashed red line at 7.1 minutes is the mean of the 24 bars, and it is much too low. Source: clock.out](images/7-8-the-mean-of-24-right-numbers-is.png)

*24 bars, one for each hour of a day. Most of them are between 4 and 7 minutes high. In the morning, one reaches 12.3, and in the evening, with 300 guests, one reaches 17.8. A blue line at 11.2 minutes comes from all guests together. A dashed red line at 7.1 minutes is the mean of the 24 bars, and it is much too low. Source: clock.out*

It was 11.2 minutes. With 7.1, not five, but seventeen of a hundred guests waited longer. In his mean, the quiet hour at four in the morning with its ten guests counts as much as the evening with three hundred. And even if he gave each hour its right weight, it would still be wrong. A number such as *95 of 100* cannot be made out of other numbers of this kind.

Only a few things can be put together in this way: how many there were, their sum, the smallest and the largest (exercise 11). So there is a trick. For each hour, we count how many guests waited between 1.0 and 1.1 minutes, how many between 1.1 and 1.21, and so on, always ten percent more. Counts can be added up, for a day or for a whole year. In the end, we go through them until 95 percent are together. The answer is 11.9, and it can never be more than ten percent too large. This is a **histogram**, and in chapter 6.14, you will meet it again on every wall with curves.

### Does Rides need this?

For the warmth of our cars, PostgreSQL is enough, with one table for each day and the small list. For our own machines, it is different. They have thousands of curves, and everybody who builds services has the same ones: how many questions, how many errors, how long does it take? For this, there is a database that brings everything along, from collecting to drawing. It is called Prometheus, and it comes in chapters 6.14 and 9.9.

***What do you know when you come, and what do you want to take home?*** Two moments, and a line between them.

## [L3] A neighbour: graphs

### Fourteen names

Eva has a feeling. In the last weeks, fourteen guests asked for lost things that were not theirs. They have fourteen different names. But one of them uses the same phone as another one, and this one the same card as a third one. Do they belong together?

What she knows is one guest, number 4711. What she wants is everybody who hangs together with him, over one step, over two, or over more. Things and the ways between them are called a **graph**, as in chapter [4.11](../part-04-how-software-works/11-data-structures-and-algorithms.md). Here, there are guests, and phones, cards and doors, and there is a way between a guest and everything that he uses. We have 10,000 guests, and 30,401 such ways.

### In SQL

In a normal question, one has to write one more join for each step. So one would have to know beforehand how many there are. But SQL can also begin with something, and then go on by itself until nothing new comes:

```sql
WITH RECURSIVE ring (guest, step) AS (
    SELECT %s::integer, 0
    UNION
    SELECT other.guest, step + 1
    FROM ring
    JOIN uses AS mine ON mine.guest = ring.guest
    JOIN uses AS other ON other.what = mine.what AND other.guest <> ring.guest
    WHERE step < %s AND mine.what <> ALL (%s)
)
SELECT guest, min(step) FROM ring GROUP BY guest
```

Above `UNION` stands the beginning: this one guest, with zero steps. Below, it says how one goes on: take everybody who has been found, take what they use, and take everybody else who uses the same.

### In a graph database

In [Neo4j](https://neo4j.com/docs/), there are no tables. There are only places, and ways between them. Each place knows its own ways, so nobody has to look into a list for the next step. Its language Cypher draws the question with signs. A place stands in round brackets, and a way is an arrow:

```text
MATCH (:Guest {{number: {first}}})
      (()-[:USES]->(what)<-[:USES]-() WHERE NOT what.name IN {not_by}){{0,{steps}}}
      (other:Guest)
RETURN count(DISTINCT other) AS people;
```

The second line is one step: somebody uses something, and somebody else uses it, too. At its end stands how often this may be repeated. The double brackets are there because our program is written in Python, and fills in the names.

### Everybody belongs together

```text
through everything        people    PostgreSQL       Neo4j           walks
         1 steps               4       0.03 ms        4 ms               4
         2 steps              10       0.05 ms        4 ms              19
         3 steps             413       0.34 ms        5 ms             497
         4 steps             815      36.38 ms       11 ms         165,086
         5 steps             815      80.01 ms       18 ms      after 10 s
         6 steps             815     120.80 ms       84 ms      after 10 s
         7 steps             815     159.78 ms      280 ms      after 10 s
```

With two steps, there are ten people. With three, there are 413, and with four, 815. Has Eva found a ring of 815 people? No. She has found the hotel. One of the fourteen once slept there, and everybody who sleeps at the harbour calls us with the phone at the reception. So over this one phone, all guests of the hotel are neighbours.

In nearly every graph, there are such places: a station, an airport, the most famous person of a city. They are called **hubs** (exercise 14). Whoever walks through them reaches everybody after a few steps, and has learned nothing. So we do not go through the phone of the hotel:

```text
not through the hotel     people    PostgreSQL       Neo4j           walks
         1 steps               4       0.03 ms        3 ms               4
         2 steps              10       0.05 ms        2 ms              19
         3 steps              12       0.12 ms        3 ms              96
         4 steps              14       0.19 ms        3 ms             543
         5 steps              14       0.28 ms        2 ms           3,208
         6 steps              14       0.36 ms        2 ms          19,431
         7 steps              14       0.44 ms        2 ms         118,814
```

Now it is fourteen after four steps, and it stays fourteen. This is the ring.

![Over the phone of the hotel, fourteen people become 815. A net of blue circles and squares. On the left is guest 4711. Over one card, he hangs together with three others, one of them over a phone with six more, and so on, until there are fourteen blue circles. From one of them, a dashed line leads to a large grey square, the phone of the hotel. Behind it is a fan of grey circles, the other guests of the hotel. Only a few of them are drawn. Source: rings.out](images/7-9-over-the-phone-of-the-hotel-fourteen.png)

*A net of blue circles and squares. On the left is guest 4711. Over one card, he hangs together with three others, one of them over a phone with six more, and so on, until there are fourteen blue circles. From one of them, a dashed line leads to a large grey square, the phone of the hotel. Behind it is a fan of grey circles, the other guests of the hotel. Only a few of them are drawn. Source: rings.out*

### Remember where you have been

What does the last column mean? It counts *walks*. If I go from you to him and back to you, and then to him again, this is one more walk each time. Fourteen people can be reached on 118,814 different walks of up to seven steps. Through the hotel, we stopped counting after ten seconds.

The difference is a single word. `UNION` throws away what was found before. `UNION ALL` keeps it, and then everybody who comes a second time also goes on a second time. So whoever builds a search in a graph needs a memory of the places where he has already been. In our own version in Rust, this is `seen`:

```rust
        while let Some(&(place, step)) = found.get(next) {
            next += 1;
            if step == steps || self.neighbours(place).len() > most {
                continue;
            }
            for neighbour in self.neighbours(place) {
                if !std::mem::replace(&mut seen[*neighbour as usize], true) {
                    found.push((*neighbour, step + 1));
                }
            }
        }
```

`most` is our rule for hubs. Nobody goes on from a place that has more than fifty neighbours, whatever its name is. This program needs one microsecond for the ring, and 13 for all 815 people through the hotel. All neighbours of a place stand next to each other in memory, so one step is one look.

### Is the graph database quicker?

Here, it is not. For short ways, PostgreSQL needs less than half a millisecond, and Neo4j between two and five. For the long ones through the hotel, Neo4j is ahead with four, five and six steps, and PostgreSQL with seven. Our graph is small, and all of it fits into memory. With many millions of places, and with questions that go over many steps, the picture changes, because then each look into a list costs something. There are also questions that one can hardly write down in SQL, such as *the shortest way on which nobody occurs twice*. Whoever asks such questions all day long should look at a graph database. Eva asks once a week.

And one more thing, which is not about speed. **Fourteen names on one phone are no proof.** They can also be a family, or a home for old people where only one of them has a phone. So this list never closes a door by itself. It says to Eva: look at these. Then a person looks, and asks. ***What do you know when you come, and what do you want to take home?*** One guest, and those who stand near him. But not a verdict.

## [L4] Six questions for one PostgreSQL

### First the right list

We have built six shelves, and opened four databases of others. Each of them is made for one kind of question. Now we do what nobody likes to do, because it is so boring. We ask all six questions in one single PostgreSQL. First as it is, only with the keys that every table has. And then with the list that belongs to the question:

```text
                                               as it is     with the right list
                                            ms    pages            ms     pages
a number                                 3.420      541         0.005         3
one thing, and you want everything       0.006        6         0.002         3
whose, and from when till when           0.024       63         0.009         4
a few words                             51.749      990         0.318       427
the clock                              168.373   32,692         5.779       386
a neighbour                              9.364      713         0.193       210
```

After this, no question needs more than six milliseconds. The largest step is not the one from PostgreSQL to another database. It is the one from *no list* to *the right list*. And these are the right ones:

| What do you know? | The shelf that is made for it | The same order in PostgreSQL |
| --- | --- | --- |
| A number | Key-value: Redis | A primary key |
| One thing, and you want everything | Documents: MongoDB | A column `jsonb`, and for questions about its contents, a list of the kind `gin` |
| Whose, and from when till when | Wide-column: Cassandra | A key with two parts, first whose and then when |
| A few words | Search: Elasticsearch, OpenSearch | A column `tsvector`, and a list of the kind `gin` |
| The clock | Time series: Prometheus, TimescaleDB | A list of the kind `brin`, and a table for each day |
| A neighbour | Graph: Neo4j | A list in both directions, and `WITH RECURSIVE` |

If somebody in your team says that you need a new database, this is the first question: *have we tried the right list?*

### Four good reasons for another shelf

Sometimes, the answer is yes, and it is still not enough. There are four good reasons:

1. **It is too much for one computer.** All changes of a PostgreSQL go through one single machine. If a hundred thousand rows come in every second, or if the disk is full, one needs a shelf that stands on many of them. This is what the drawers of Cassandra are made for, and it is the topic of chapter 8.5.
2. **It lives for a short time, and it may get lost.** PostgreSQL writes every change into its log, and waits for the disk. For a code that is worth nothing after five minutes, this is a lot of care.
3. **It needs something that PostgreSQL cannot do.** Forty languages, the shortest way through a graph, or curves that are drawn at once.
4. **It must not disturb the others.** Somebody wants to count all words of the year, and at the same moment, a guest wants to pay. If both use the same machine, the guest waits.

And there are three reasons that one hears often, and that are no good. *Everybody uses it.* *We may be very large one day.* And: *with this one, we do not have to think about our data beforehand.*

![First the right list, and only then another shelf. A tree of questions. What do they know when they come? Is it quick enough with the right list? If yes, stay with PostgreSQL. If no, what is missing? Too much for one computer leads to Cassandra, a short life to Redis, something that PostgreSQL cannot do to a program that is made for it, and a disturbance to a copy on a second computer. PostgreSQL and Redis are blue, because this is what Rides has chosen](images/7-10-first-the-right-list-and-only-then.png)

*A tree of questions. What do they know when they come? Is it quick enough with the right list? If yes, stay with PostgreSQL. If no, what is missing? Too much for one computer leads to Cassandra, a short life to Redis, something that PostgreSQL cannot do to a program that is made for it, and a disturbance to a copy on a second computer. PostgreSQL and Redis are blue, because this is what Rides has chosen*

### What one more shelf costs

In this chapter, we have measured microseconds. But the largest price is not in any of our tables. One more program has to be installed and guarded, and somebody has to install its repairs. It has its own backup, its own passwords, and its own words for everything. Somebody has to know it well enough to help it at three o’clock at night. And above all, some facts stand in two places from now on.

So before you choose, answer five questions on one page:

1. **What do they know when they come?** Write down the ten questions that are asked most often, and how often. This list decides more than every comparison of databases.
2. **How much is it?** So many rows in a second, so many bytes in a year. A thousand cars sounded large, until we had done the sum: 52 kilobytes a second.
3. **What if something gets lost, or is five seconds old?** Ask the people who work with it, and not the ones who build it.
4. **Have we tried the right list?** With our real data, and with the real number of rows.
5. **Who will look after it?** A name, not a team.

If you still want the new one after that, it is a good decision. ***What do you know when you come, and what do you want to take home?*** One can ask this about a database, too.

## [L4] A second shelf is a second truth

### Nuno and Ben

Let us assume that we take a search engine after all. A hat moves from box 1 to box 4. PostgreSQL has to know this, and the search has to know it, too. So our program tells first one of them, and then the other one. This sounds harmless.

But now Nuno says *box 4*, and at the same moment, Ben says *box 9*. Each of them does two steps. As in chapter [4.5](../part-04-how-software-works/05-concurrency.md), we let a program go through every possible order:

```text
Nuno says box 4, and Ben says box 9. Each of them tells PostgreSQL first, and then the search.

who does the next step?       PostgreSQL    search    with numbers
Nuno   Nuno   Ben    Ben           box 9     box 9           box 9
Nuno   Ben    Nuno   Ben           box 9     box 9           box 9
Nuno   Ben    Ben    Nuno          box 9     box 4           box 9   for ever
Ben    Nuno   Nuno   Ben           box 4     box 9           box 4   for ever
Ben    Nuno   Ben    Nuno          box 4     box 4           box 4
Ben    Ben    Nuno   Nuno          box 4     box 4           box 4
```

In two of six orders, the two shelves say different things in the end. Nobody gets an error. And nobody will ever repair it, because for both programs, everything went well. The hat lies in box 9, and the search will say *box 4* until somebody moves it again.

This is called a **dual write**, and it is one of the most common mistakes in systems with more than one database.

![Everybody has told both of them, and they still do not agree. Four lines from above to below: Nuno, PostgreSQL, the search, and Ben. First, Nuno tells PostgreSQL that the hat lies in box 4. Then Ben tells PostgreSQL that it lies in box 9, and tells the search the same. At last, Nuno tells the search about box 4. In the end, PostgreSQL says box 9, which is right, and the search says box 4. Source: two\_truths.out](images/7-11-everybody-has-told-both-of-them-and.png)

*Four lines from above to below: Nuno, PostgreSQL, the search, and Ben. First, Nuno tells PostgreSQL that the hat lies in box 4. Then Ben tells PostgreSQL that it lies in box 9, and tells the search the same. At last, Nuno tells the search about box 4. In the end, PostgreSQL says box 9, which is right, and the search says box 4. Source: two\_truths.out*

### Numbers help against the wrong order

PostgreSQL knows who was first. So it can give each change a number, in the same transaction. The search keeps this number, too, and only takes what is newer:

```python
def tell_the_number(place: str, truth: Shelf, search: Shelf) -> Steps:
    """The first shelf counts its changes. The second one only takes what is newer."""
    truth.place, truth.change = place, truth.change + 1
    mine = truth.change
    yield
    if mine > search.change:
        search.place, search.change = place, mine
    yield
```

Look at the last column of the table. Now both shelves agree in all six orders.

### But they do not help against a fall

***What if it stops exactly here?*** This was the question of chapter [6.5](05-relational-databases-in-depth.md). Our program has told PostgreSQL, and before it can tell the search, the power goes. No number helps against this, because nobody is left who could send it (exercise 10). The other way round, it is even worse. Then the search knows something that has never happened.

Can both changes not be one transaction? They are two programs, and none of them knows the transactions of the other one. There is a way to tie them together. It is called two-phase commit, it comes in chapter 8.9, and hardly anybody likes it.

### One truth, and copies

So we need another plan. It has four rules, and you can take them along to every company:

1. **For each fact, there is one shelf that is right.** Whoever changes something changes it there, and only there. For us, this is PostgreSQL.
2. **Everything else is a copy.** It is made out of the truth, *L* = *f*(*S*), as each list in chapter [6.5](05-relational-databases-in-depth.md). One can throw it away and make it again. If you do not dare to do this, it is not a copy any more, but a second truth.
3. **The change, and the note about it, go into the same transaction.** There is one more table, *this has changed*, and it is filled together with the change itself. Somebody else reads it, and tells the search, again and again, until it has worked. This is called an **outbox**, and we build it in chapter 6.12. There is also a second way: one reads the log of the database itself.
4. **A copy is always a little late.** So ask for each of them who will notice it. Nuno has just put a hat on the shelf. He searches for it, and it is not there. For him, one second is long.

These rules are the reason why our search stays in PostgreSQL for now. There, the column `words` is worked out in the same moment in which the note is written. It is never late, and it is never wrong. We would have to give this up, in return for finding a few things more.

***What do you know when you come, and what do you want to take home?*** With two shelves, one more question belongs to it: *and which of them is right?*

## [L4] In practice

### What Rides has decided

| What | Which shelf? | Because |
| --- | --- | --- |
| Things, rides, wishes, payments | PostgreSQL, as before | It is the truth, and nobody knows what will be asked tomorrow |
| The marks of a thing | One folder in the same table, with a list of the names that are allowed | One thing, and everything about it, and the next slip gets an error |
| The conversations with a guest | A table of their own | They never stop growing |
| What the drivers write | `tsvector` and 18 lines of other words, in PostgreSQL | It finds 242 of 300, and our own search 247. For five more, we do not open a second truth |
| Where the cars were, and how warm it was | PostgreSQL, a table for each day, and the small list | A hundred rows in a second are not many |
| Who belongs together | `WITH RECURSIVE`, but not through large places | Eva asks once a week |
| Codes for the door, and everything that has only been calculated | **Redis. This one is new** | It lives for minutes, it may get lost, and the next chapters need it, too |
| The curves of our own machines | Prometheus, in chapter 6.14 | It brings everything along |

So out of six shelves, one new program has come into the house. And it only gets things that we can afford to lose.

### What goes wrong

| What one sees | What is behind it | What helps |
| --- | --- | --- |
| After every restart, all guests have to log in again | Redis, as it comes out of its box | Switch the log on, or accept it knowingly |
| Redis is full | Keys without an end | Each key gets an end when it is written, and Redis a limit for its memory |
| It is quick for everybody, except for the largest customer | His drawer is a hundred times as large as the others | One more part in the partition key, such as the day |
| Reading gets slower every day, although hardly anything is there | Gravestones | No queue on such a shelf. Throw away whole drawers, or whole tables |
| There are three names for the same mark | Folders, and nobody who looks | A rule in the database |
| A small change writes a megabyte | A folder that never stops growing | A table of its own |
| The search finds things that are long gone | Two truths | One truth, an outbox, and a way to build the copy again |
| The search finds nothing, although everything is there | It wants every word, or it does not know the right one | Any word, with points. And once a week, read the questions that found nothing |
| The curve looks good, and the guests complain | A mean of percentiles | Count in steps, and add up the counts |
| Everybody is a neighbour of everybody | Large places in the graph | Do not go through them |
| Strangers read our data | A database that can be reached from outside | A closed network, and a password for each program |

The last line is not a joke. Of the four databases in this chapter, three let everybody in, as they come out of their boxes. Only Neo4j asked for a password, and we had to switch this off for our experiment. This is meant for the first evening on your own computer. In a real house, it is the first thing that has to be changed.

### Read the licence first

In March 2024, Redis got [another licence](https://www.theregister.com/2025/05/01/redis_returns_to_open_source/). Whoever offered it to others as a service could not do this freely any more. Eight days later, others had made a copy of the last free version. It is called Valkey, it belongs to the Linux Foundation, and it still speaks the same language. In May 2025, Redis got a free licence again, one more next to the others. With the search engine Elasticsearch, a very similar story had happened before.

For us, not much has changed in all this time, because we use only a dozen simple commands, and both of them know these. But this is the lesson. Before you build your house on something, read what you are allowed to do with it. And use it in such a way that you could move.

### This really happens

**The folders move.** The website of the newspaper The Guardian consisted of folders in MongoDB: articles, live blogs, galleries, about 2.3 million of them. By April 2018, [all of them had moved to PostgreSQL](https://www.theguardian.com/info/2018/nov/30/bye-bye-mongo-hello-postgres). Nobody made tables out of these folders. They went into a column `jsonb`, as ours did. So the shape of the data and the program that keeps it are two decisions, and one can change one of them without the other.

**One message, and millions of gravestones.** At first, the chat service Discord kept all its messages in MongoDB. In November 2015, there were a hundred million of them, they did not fit into memory any more, and it became slow. So [they went to Cassandra](https://discord.com/blog/how-discord-stores-billions-of-messages). In each drawer lie the messages of one channel, for ten days. One day, everything stood still, again and again. Somebody had opened a channel in which there was one single message. Millions of others had been deleted before. To find this one, Cassandra walked past all their gravestones, for 20 seconds. Since then, a gravestone lives for two days there, and not for ten. And for each channel, they remember which drawers are empty.

**The same shelf, once more.** Seven years later, it was [177 computers](https://discord.com/blog/how-discord-stores-trillions-of-messages), and trillions of messages. When something exciting happened in a large channel, everybody opened the same drawer, and the computer behind it was at its limit. So they moved again, to a store that works in the same way as Cassandra, but was written in another language. For this, they wrote a program in Rust, and it carried everything over in nine days. Afterwards, [72 computers](https://www.infoq.com/news/2023/06/discord-cassandra-scylladb/) were enough. The order of their key is still nearly the same as on the first day. It was the best decision of all.

## [L4] Guarantees and limits

### What we can rely on

| The promise | When is it true? |
| --- | --- |
| A code opens the door only once | Always. Redis does one command after the other, and `GETDEL` is a single one |
| What has been written is still there after a fall | PostgreSQL: always, as soon as it has said yes. Redis: only with its log, and even then, the last second can be missing |
| Of a book, everything before the fall is there | Yes, for everything that has really reached the disk. Our own store does not wait for this after each coat |
| *Certainly not here* | Always true. *Perhaps* is wrong in about one of 120 cases, with ten bits for each key |
| Whoever asks for a row gets the youngest one | Yes, as long as only one shelf writes. If the same drawer stands on three computers, this becomes a question of its own (chapter 8.6) |
| What has been taken away stays away | Only if the gravestones live longer than the oldest run that has not met them yet |
| A strip gives back every number, to the last bit | Yes. Whoever writes whole tenths has decided beforehand that a tenth is enough |
| *95 of 100 waited less than …* | With counts in steps of ten percent, never more than ten percent too large |
| The search finds what is there | No. It finds 242 of 300. A search is never finished |

### What our own shelves cannot do

They are here to be understood, and not to be used:

- **The sorted shelf cannot be opened again.** It writes a log for the case that somebody pulls the plug. But nobody has written the part that reads it (exercise 7).
- **There is only one person at each of them.** No locks, no versions, and no changes that belong together.
- **They stand on one computer.** This leaves out the most difficult part of the real ones. Part VIII is about nothing else.

### And our own numbers

- **All of them share two cores.** The databases, our programs and Docker work on the same small computer. In a real house, there is also a network in between, and then the differences between them become smaller.
- **Everything fits into memory.** Most databases only show what they are worth when this is not true any more. For forty thousand notes, they are all quick.
- **We have invented the notes, and the list of other words, too.** So this list knows every word that one of our drivers can use. In real life, it is never finished, and one finds fewer things at first.
- **We took them out of their boxes, and hardly turned a screw.** Somebody who knows one of them well would get better numbers out of it. So do not read our tables as a race. Look for what is ten or a hundred times as large, and forget the rest.
- **Our ring is small.** With ten million guests, we would have to measure again.

### Four names for one thing

In the brochures, the borders between the six kinds are clear. In the real programs, they have become blurred. Redis can keep folders and search in them. MongoDB has transactions over several folders. PostgreSQL can do a little of everything. So do not ask *what kind of database is this?* Ask what it is really good at: in which order do the bytes lie on the disk? This rarely changes in the whole life of a database, and everything else is built around it.

## [L5] Reading, writing, room

### What a merge costs

Why are 141 bytes written for a row of 28, and not 100 or 1,000? We can calculate this. Let *m* be the room in memory, and *N* everything that has ever come. Then *N* / *m* runs have gone from memory to the disk. Each time when *T* runs of the same size are together, they become one, which is *T* times as large. So we need so many levels until everything is in one run:

```math
L = \log_T \frac{N}{m} \qquad W = \frac{e}{r} \cdot (1 + 1 + L)
```

A row has *r* bytes, and on the disk, it has *e*, because each entry says first how long it is. Every row is written once into the log, once in its first run, and then once more on every level.

In our program, *r* = 28 and *e* = 36. 299,594 rows fit into memory, so five million rows make 16 full runs and a short one. With *T* = 4, 16 runs are two levels. So 16 · 299,594 rows are written twice more, and spread over all five million rows, this makes 69 bytes for each. This is exactly what our program has counted.

The logarithm is the good news. With a hundred times as many rows, there are not a hundred times as many merges, but log₄ 100 = 3.3 more levels.

### Two ways to merge

Our plan waits until four runs are the same size. In between, up to three of them stand on each level, and whoever is looking for something may have to ask all of them. This is called **size-tiered**.

There is a second plan. On each level, there is only one single run, and whatever comes from above is merged into it at once. Then a question only meets one run on each level. But the run is up to *T* times as large as what comes, and all of it is written once more each time. This is called **levelled**.

| Plan | How often is a row written on each level? | How many runs may a question meet on each level? |
| --- | --- | --- |
| Size-tiered | Once | Up to *T* − 1 |
| Levelled | Up to *T* times | One |

Whoever mostly writes takes the first one, and whoever mostly reads takes the second one. In Cassandra, one can choose this for every single table. And for points of time, there is a third way. One merges only runs of the same day. Then a whole run can go away when the day is too old, as a whole table did in PostgreSQL.

### Where do the filters belong?

Now for something that almost all stores did wrong for a long time, until somebody did the sum.

Each run has a filter in memory. With *b* bits for each key, it says *perhaps* by mistake with this probability:

```math
p = e^{-c\,b} \qquad c = (\ln 2)^2 = 0.48
```

With ten bits, this is 0.0082. Somebody asks for a key that does not exist. Then he asks the filters of all runs, one after the other, and each mistake costs one block that is read for nothing. With five runs, these are 5 · 0.0082 = 0.041 blocks for each question.

For a long time, nearly every store gave each key the same number of bits, no matter in which run it lay. This looks fair. But is it clever? Our largest run has five million keys, and the smallest one has 8,000. A mistake in the smallest one costs just as much as one in the largest: one block. But to avoid it is six hundred times cheaper.

So we look for the best plan for the same memory *B*. The run number *i* has *nᵢ* keys, and *bᵢ* bits for each of them:

```math
\text{minimize } \sum_i e^{-c\,b_i} \quad \text{with} \quad \sum_i n_i\, b_i = B
```

In chapter [1.9](../part-01-mathematical-foundations/09-optimization.md), there is a tool for this, the Lagrange multiplier. In the best plan, one more bit is worth the same everywhere. A bit for each key of run *i* costs *nᵢ*, and it brings *c · pᵢ*. So these two have to be in the same proportion in every run:

```math
c\, e^{-c\,b_i} = \lambda\, n_i \quad \Longrightarrow \quad p_i \;\propto\; n_i
```

**The mistakes should be as rare as the run is small.** If one run has only a fifth of the keys, its filter may only be wrong a fifth as often. For this, each of its keys needs ln 5 / *c* = 3.35 bits more. We have built both plans, and counted a million questions:

```text
keys              the same the best plan
5000000         10.00 bits     9.17 bits
1000000         10.00 bits    12.52 bits
200000          10.00 bits    15.87 bits
40000           10.00 bits    19.22 bits
8000            10.00 bits    22.57 bits
together           7.81 MB       7.81 MB

blocks that were read for nothing, for each question
calculated          0.0410        0.0153
counted             0.0410        0.0151
no filter           5.0000
```

![The same memory, and 2.7 times fewer blocks are read for nothing. Two long bars, put together from five pieces, one for each run. If every run gets ten bits for each key, all five pieces are the same, and 1,000 questions read 41.0 blocks for nothing. In the best plan, the largest run gets 9.17 bits, and the four smaller ones get 12.52 to 22.57. Their pieces are so small that one hardly sees them, and it is 15.3 blocks. Source: shelves/useless.out](images/7-12-the-same-memory-and-2-7-times.png)

*Two long bars, put together from five pieces, one for each run. If every run gets ten bits for each key, all five pieces are the same, and 1,000 questions read 41.0 blocks for nothing. In the best plan, the largest run gets 9.17 bits, and the four smaller ones get 12.52 to 22.57. Their pieces are so small that one hardly sees them, and it is 15.3 blocks. Source: shelves/useless.out*

The largest run gives away less than one bit for each of its keys. With this, all others get up to twelve more. The memory is the same, and there are 2.7 times fewer blocks that were read for nothing.

And there is something even more beautiful in it. With the same bits for everybody, the sum grows with every new level. In the best plan, each level only adds a fifth of the one before it. So *p₁* · (1 + 1/5 + 1/25 + …) never becomes more than 1.25 · *p₁*, no matter how many levels there are. This is from [a paper from 2017](https://cs-people.bu.edu/mathan/publications/sigmod17-dayan.pdf), and the store in it is called Monkey. Such stores had been in use for more than ten years by then, and the change is a few lines long.

### Our shelves, side by side

Now we can put the three prices next to each other. *R* is the number of blocks or pages for a single key, and all numbers come from our programs:

| Shelf | *R* | *W* | *A* | And it also needs |
| --- | --- | --- | --- | --- |
| The book with a map | 1 | 1.2 | 5 after four million changes, 1.2 after tidying up | Memory for every single key |
| Sorted runs | 1.01 | 5 | 1.3 | A few bits for every key, and somebody who merges |
| A tree in PostgreSQL, a thousand cars in turns | 4 (chapter [6.5](05-relational-databases-in-depth.md)) | 19 | 3.6 | Nothing. Every change is a transaction |
| A tree in PostgreSQL, any of a million phones | 4 (chapter [6.5](05-relational-databases-in-depth.md)) | 133 |  | The same |

There is no line in which all three are small. This is what the RUM conjecture from our formal setup says. ***What do you know when you come, and what do you want to take home?*** Whoever knows this also knows which of the three prices he can pay most easily.

## Summary

- A shelf can only have one order, and this order is an answer that somebody has prepared. So no database is quick. It is only quick for a certain question. ***What do you know when you come, and what do you want to take home?***
- There are six common ways to come: with a number, with one thing, with a name and a span of time, with a few words, with two moments, and with a neighbour. For each of them, there is a kind of database.
- One pays in three places: reading, writing and room. No shelf is good in all three of them.
- **Key-value.** One look into a map, and one into a book. In a single look, Redis is hardly quicker than PostgreSQL, because the way costs more than the work. If many questions travel together, it is nine times as quick.
- **Documents.** One thing, and everything about it, in one piece. A folder does not complain about a wrong name, and it must not grow for ever.
- **Wide-column.** Sort in memory, write long runs, and merge them later. This makes writing cheap: 5 bytes for each new byte, against 19 or 133. Whoever takes something away leaves a gravestone.
- **Search.** A card for every word, points for rare words, no ends, other words for the same, and slips. A list of 18 lines brought more than any formula.
- **Time series.** Write down only what is different. Ask how exactly you really want to know it. Throw away whole days. And never take the mean of a percentile.
- **Graphs.** Remember where you have been, and do not walk through large places.
- In one PostgreSQL, the right list made every one of our six questions quick. So first try the right list, and only then another shelf.
- Two shelves with the same facts are not the same after a while, even if nobody makes a mistake. One of them is the truth, and all others are copies that one can make again.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **NoSQL** | All databases that do not have tables as their first idea |
| **Key-value store** | Whoever has the key gets the value. The store does not look into it |
| **Document store** | It consists of folders. Each of them holds everything about one thing |
| **Wide-column store** | Drawers with rows in a fixed order, spread over many computers |
| **Search engine** | It finds the texts that fit best, and shows them in the order of their points |
| **Time-series database** | It is made for points with a moment, which nobody ever changes |
| **Graph database** | It knows places and the ways between them |
| **Write amplification** | So many bytes go to the disk for each byte that is new |
| **Space amplification** | So many bytes lie on the disk for each byte that still counts |
| **Log-structured merge tree** | Sort in memory, write whole runs, and merge them later |
| **Tombstone** | A gravestone: a note that something is gone |
| **Partition key** | It says in which drawer a row lies, and on which computer |
| **Clustering key** | The order inside a drawer |
| **Schema on read** | The rules do not stand in the database, but in every program that reads |
| **Inverted index** | For each word, the notes in which it occurs |
| **BM25** | Points for a word: more if it is rare, less if the text is long |
| **Stemming** | To cut off the ends of words, so that *ticket* and *tickets* are the same |
| **BRIN** | For each heap of pages, only the smallest and the largest value |
| **Hub** | A place in a graph that has very many neighbours |
| **Dual write** | One program tells two databases the same, one after the other |

## Exercises

1. **L2.** What does each of them know, and which shelf is made for it? (a) Is this e-mail address already taken? (b) All messages in this conversation since yesterday evening. (c) Recipes with tomatoes and rice, please. (d) How many rides were there in each hour of last month? (e) Who among my friends knows somebody at the hotel? (f) The settings of my app. (g) Which drivers from Porto had fewer than ten rides last week, and a rating above 4.8?
2. **L2.** There are four things: a yellow wallet, a brown hat, a yellow hat and a brown wallet. Write down the cards for *yellow* and *wallet* as numbers of four bits, with the first thing on the right. What do `&` and `|` say?
3. **L3.** Write down what goes over the line for `GET code:471108`, sign by sign. How many signs are this? And how many has the answer `guest 17`?
4. **L3.** In our cloakroom, there are a million coats with 124 bytes each. Every second, a hundred of them are replaced. The disk has 10 gigabytes, and nobody ever tidies up. When is it full? And how much room must be free while somebody tidies up?
5. **L3.** There are three notes: *yellow wallet*, *yellow hat* and *brown hat*. Work out the first part of BM25 for *wallet* and for *yellow*. What is strange about one of them? And what does our program do about it?
6. **L3.** Our sorted shelf has five runs of very different sizes, and each filter gets the same number of bits for each key. Of a hundred questions for something that does not exist, only one may read a block for nothing. How many bits does each key need?
7. **L3.** Our sorted shelf writes a log, but it cannot be opened again after a fall. What is missing? In which order must everything be read? And what if the plug is pulled in the middle of a merge?
8. **L3.** In our key, numbers are written with their largest part first (`to_be_bytes`). What would happen if it were the smallest part? And how do you build a key so that the *newest* row of a car comes first?
9. **L3.** What belongs in the folder of its owner, and what in a table of its own? (a) The opening hours of a restaurant. (b) The ratings of a driver. (c) The address on an invoice. (d) The members of a group with at most fifty people. (e) The last ten searches of a guest.
10. **L4.** Nuno and Ben tell both shelves, as in the layer about two truths. But now each of them may fall after his first step, or not. There are six orders, and four cases for the falls, so 24 ends. In how many of them do the shelves say different things?
11. **L4.** For each hour, you have one number. From which of them can you make the right one for the whole day? The number of rides, the sum of all fares, the mean fare, the longest wait, the middle one of all waits, the number of different guests.
12. **L4.** Redis keeps the codes for the door, without its log. On Saturday evening at eight, it falls, and is back after ten seconds. What do the guests notice? Now somebody proposes to keep the numbers of all paid wishes there, too, so that nobody pays twice. What do you say?
13. **L4.** A guest wants all her data to be deleted, and she has the right to this. In which places of this chapter could something about her still be lying?
14. **L4.** How could a program find the hubs in a graph by itself? What goes wrong if we leave out every place with more than five neighbours? And what if there is no limit at all?
15. **L4.** A friend founds a company. “We take MongoDB”, he says, “because we do not know yet what our data will look like.” What do you answer?
16. **L5.** In our example, each run is five times as large as the one before it, and the best plan makes 2.7 times fewer mistakes than the plan with the same bits for all. What if each run is only twice as large? And ten times? Explain why.

### Answer sketches

1. (a) A number: a key, or simply a list without doubles in PostgreSQL. (b) Whose, and from when till when. (c) A few words. (d) The clock. (e) A neighbour. (f) One thing, and everything about it. (g) None of the six. There are several things to know, and tomorrow it will be others. This is a question for tables.
2. *Yellow* is 0101, and *wallet* is 1001. Both together, `&`, are 0001: only the first thing. One of the two, `|`, is 1101: all but the brown hat.
3. `*2`, `$3`, `GET`, `$11`, `code:471108`, and behind each of them the two signs for a new line. Together 31. The answer is `$8` and `guest 17`, with 14 signs.
4. 12,400 bytes in a second are about 1.07 gigabytes on every day. There is room for 9.9 gigabytes more, so it is full after a little more than nine days. While somebody tidies up, the new book is written, and the old one is still there. So one needs 124 megabytes more, as much as everything that still counts.
5. *Wallet* stands on one of three notes: ln(2.5 / 1.5) = 0.51. *Yellow* stands on two of them: ln(1.5 / 2.5) = −0.51. A word that stands on more than half of all notes would take points away from the ones that have it. Our program says that it is worth almost nothing, but never less than nothing.
6. With five runs, each filter may be wrong once in 500 questions. ln 500 / 0.48 = 12.9 bits, instead of 10.
7. The shelf has to know which runs there are, and in which order. Then it reads the log, puts everything from it into memory, and goes on. If the plug is pulled during a merge, the old runs and a part of the new one are on the disk. So there must be a small file that says which runs count. It is written anew after each merge, and put in the place of the old one in a single step, as our cloakroom does it with its new book.
8. Then 256 would come before 1, because its smallest part is 0. The moments of a car would lie all over the place, and *from when till when* would not be one piece any more. For the newest one first, one writes the largest possible number minus the moment.
9. (a) In the folder: small, always read together, and it hardly grows. (b) A table: it grows for ever. (c) In the folder, and as a copy. The address on an invoice must not change if the guest moves. (d) In the folder, as long as the limit holds. (e) In the folder. It never becomes more than ten.
10. In 14 of 24. Without a fall, it is two of six, and with at least one fall, twelve of eighteen. With numbers, twelve are left. They repair a wrong order, and nothing else.
11. The number of rides, the sum and the longest wait. For the mean fare, one needs the sum and the number of each hour. The middle wait and the number of different guests cannot be made out of the hours at all. For the second one, there are tricks that come close.
12. Some guests have a code in their hands that is not good any more. They ask for a new one, and grumble. This is all right. The numbers of the paid wishes are another matter. If they are lost, somebody pays twice, and nobody notices it at once. They belong in the truth, next to the wish.
13. In the row and in old versions of it, in the lists, in the notes of the drivers, in the search, in the log of the database, in every backup, in Redis until its time is over, and on a sorted shelf below a gravestone until the next merge. In the counts of the hours, she cannot be found any more. So one needs a list of all places *before* somebody asks.
14. It can count the neighbours of each place, and show the largest ones to a person. With five, we would also leave out every flat in which six people live, and the ring could hide there. Without a limit, everybody belongs together.
15. That he will find out soon enough what they look like, and that his old folders will then still look as before. The question is not whether there are rules, but where they stand. If he wants to stay free for some time, he can put a folder into a table. And one should ask him the other question: what will your guests know when they come?
16. With 2, 1.4 times fewer. With 10, 3.5 times. If all runs were the same size, there would be nothing to win, because a bit would cost the same everywhere. The more different they are, the cheaper it is to be careful with the small ones. With very large steps, hardly anything is left but the mistakes of the largest run. So with five runs, one can never win more than a factor of five.

## Interview questions

- **L2. What does NoSQL mean?** All databases that do not begin with tables. It is not one kind, but at least six: key-value, document, wide-column, search, time series and graph. I would never ask for *a NoSQL database*. I would say which question it has to answer.
- **L2. When do you take a key-value store?** If I always come with the key, and want one value: codes, sessions, or something that was calculated once. It does not know any other question, so nobody can ask it for all codes of one guest.
- **L2. What is an inverted index?** A list that begins with the words. For each word, it knows the texts in which it occurs. So a search does not read any text. It only looks at the lists of the words in the question.
- **L3. How does an LSM tree write?** Everything goes into a log and into a sorted map in memory. When the map is full, it goes to the disk as one sorted run, and is never changed again. Later, several runs become one. So the disk only sees long pieces, and no small changes in the middle.
- **L3. And how does it read?** First in memory, and then in the runs, the youngest one first. Each run has a Bloom filter that says *certainly not here*. So for a single key, nearly always one block is enough. For a span, it has to look into every run.
- **L3. What is a tombstone, and why can it be a problem?** If nothing may be changed, taking away is a new entry, too: it is gone. It stays until it has been merged with every older run. Whoever deletes a lot at the front and reads at the front walks past all of them. So I do not build a queue on such a store.
- **L3. Partition key and clustering key: what is the difference?** The first one says in which drawer a row lies, and on which computer. The second one is the order inside. I choose the first one so that each question needs only one drawer, and no drawer grows without end.
- **L3. When does something belong in the same document, and when in a table of its own?** In the same one, if it belongs to one owner, is always read together, and stops growing. A list that never ends needs a table of its own, because the whole document is written again for each change.
- **L3. Why does a point in a time-series database need fewer than two bytes?** Because one only writes down what is different. The step is nearly always the same, and the value hardly changes. If the value has a point in it, rounding it to whole tenths helps more than any formula.
- **L4. A colleague wants to bring in Elasticsearch for the search field. What do you ask?** How many texts there are, and whether he has tried the text search of PostgreSQL, with points and a list of other words. How late may a new text appear? And how does each change get there, even if our program falls in between?
- **L4. What is wrong with writing to the database and to the search one after the other?** Two people at the same time can end in different orders on both sides, and nobody gets an error. And if the program falls in between, the second one never hears of it. One of them has to be the truth, and the change goes into an outbox in the same transaction.
- **L4. PostgreSQL or a second database: how do you decide?** I write down the most frequent questions, and how much it is. I try the right index with real data. I take a second one if it is too much for one machine, if it may get lost and has to be quick, if PostgreSQL cannot do it at all, or if it would disturb the others.
- **L4. Is Redis quicker than PostgreSQL?** For a single look over the network, hardly, because both of them spend most of the time on the message. If many questions travel together, it can be nine times as quick. And it forgets what it has not written down. So the question is rather what I can afford to lose.
- **L4. You have the 95th percentile for each hour. How do you get the one for the day?** Not at all. It cannot be made out of the hours. I would have to keep counts in buckets for each hour, because these can be added up. Then I read the percentile from the sum, and know how wrong it can be.
- **L4. Our graph query finds nearly everybody after three steps. What is going on?** There is a hub in between, such as the phone of a hotel. I would look at the places with the most neighbours, and not walk through them. And I would check that the query remembers where it has already been.
- **L4. How do you find the right search result if the user makes a typing mistake?** I look for words that are one slip away: one letter wrong, missing or too much, or two neighbours swapped. But I only believe it if the word is very rare, and the other one is frequent. Otherwise, I correct people who were right.
- **L5. You have ten bits of filter memory for each key, and five levels. How do you share it out?** Not equally. A mistake costs the same in every run, but it is much cheaper to avoid in a small one. So the probability of a mistake should be in proportion to the size of the run. In our experiment, this made 2.7 times fewer useless reads, with the same memory.

## Further reading

- **For everybody.** [Selective Device](https://patents.google.com/patent/US1165465) by Horace Taylor, 1915. A few pages, with drawings. Read them, and then look out of the window.
- **For everybody.** [What Goes Around Comes Around … And Around …](https://db.cs.cmu.edu/papers/2024/whatgoesaround-sigmodrec2024.pdf) by Michael Stonebraker and Andrew Pavlo, 2024. Fifty years of new databases, by two people who have an opinion about each of them.
- **L3.** [Designing Data-Intensive Applications](https://martin.kleppmann.com/2026/03/24/designing-data-intensive-applications-2e.html) by Martin Kleppmann and Chris Riccomini, second edition, 2026. The best book about everything in this chapter, and in Part VIII. If you only read one, read this one.
- **L3.** [The documentation of Redis](https://redis.io/docs/latest/), [of MongoDB](https://www.mongodb.com/docs/manual/), [of Cassandra](https://cassandra.apache.org/doc/latest/) and [of Neo4j](https://neo4j.com/docs/). In each of them, there is a chapter about how to lay out your data. Read these four chapters one after the other.
- **L3.** [Full Text Search](https://www.postgresql.org/docs/19/textsearch.html) and [JSON Types](https://www.postgresql.org/docs/19/datatype-json.html), from the documentation of PostgreSQL. Two chapters that have made many a second database unnecessary.
- **L4.** [Bye bye Mongo, Hello Postgres](https://www.theguardian.com/info/2018/nov/30/bye-bye-mongo-hello-postgres), by The Guardian. How one moves two million folders while the newspaper goes on.
- **L4.** [How Discord Stores Billions of Messages](https://discord.com/blog/how-discord-stores-billions-of-messages), and then [Trillions](https://discord.com/blog/how-discord-stores-trillions-of-messages). First the key, then the gravestones, and then everybody in the same drawer.
- **L4.** [A Decade of Dynamo](https://allthingsdistributed.com/2017/10/a-decade-of-dynamo.html) by Werner Vogels. Why a shop that lived on its databases built another one.
- **L4.** [The probabilistic relevance framework: BM25 and beyond](https://doi.org/10.1561/1500000019) by Stephen Robertson and Hugo Zaragoza, 2009. Where our formula comes from, and why its strange numbers are not so strange.
- **L5.** [Gorilla](https://doi.org/10.14778/2824032.2824078) by Tuomas Pelkonen and others, 2015. Twelve pages, and afterwards, one can build it. We did.
- **L5.** [Monkey: Optimal Navigable Key-Value Store](https://cs-people.bu.edu/mathan/publications/sigmod17-dayan.pdf) by Niv Dayan, Manos Athanassoulis and Stratos Idreos, 2017. Where the bits belong.
- **L5.** [Designing Access Methods: The RUM Conjecture](https://stratos.seas.harvard.edu/publications/designing-access-methods-rum-conjecture) by Manos Athanassoulis and others, 2016. Six pages about why there is no best shelf.

The guest came in the afternoon, and the dog came along. She opened the yellow wallet and showed Nuno the photo. It was really this dog, only much younger.

“What did you type in the end?”, she asks.

“What you said”, says Nuno.

In the office, there is one new program since today. It stands in a corner, it knows nothing but numbers, and it forgets everything after five minutes. We did not need any of the others, but now we know how each of them is built. If the phones of a million guests should talk to us one day, we know where to go.

Horace Taylor’s sheet with the birds would still work. It has one weakness, and he could not do anything about it. If a new bird comes to Massachusetts, somebody has to make a new sheet, and a new hole in each of the masks that fit. Until then, the masks are a little bit wrong, and nobody can see it.

Oscar has watched the counter of our database for an hour. “Do you know who asks most?”, he says. “The page of the hotel. They leave it open all day, and it asks every five seconds. In this one hour, we have put the same 148 things together 720 times. And not one of them has changed.”

Clara looks at the program in the corner.

“Then we could remember the answer”, she says.

“And who tells it when something has changed?”

***What do you know when you come, and what do you want to take home?*** The hotel wants to take home what it had a moment ago. This is the cheapest wish in the world, and there is hardly another one with which one can make so many mistakes. Chapter [6.8](08-caching.md) is about caching: what one may remember, for how long, and who has to know when it is not true any more.

---

[Contents](../README.md) · [Part VI](README.md) · [← 6.6 Data access in Rust](06-data-access-in-rust.md) · [6.8 Caching →](08-caching.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
