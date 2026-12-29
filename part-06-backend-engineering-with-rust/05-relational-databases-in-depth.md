# 6.5 Relational databases in depth

[Contents](../README.md) · [Part VI](README.md) · [← 6.4 REST and gRPC APIs in Rust](04-rest-and-grpc-apis-in-rust.md) · [6.6 Data access in Rust →](06-data-access-in-rust.md) · [Code](code/)

The only old copy of *Beowulf* lies in the British Library in London. The poem tells of a hero who fights with monsters, and the book is about a thousand years old. Its name is [Cotton MS Vitellius A XV](https://searcharchives.bl.uk/catalog/040-001102971). Vitellius was a Roman emperor. He ruled for eight months, and he has nothing to do with the poem.

The name comes from a bookcase. Four hundred years ago, the book belonged to Sir Robert Cotton. His library was [one narrow room](https://en.wikipedia.org/wiki/Cotton_library), about eight metres long and less than two metres wide, and on every bookcase stood a head: twelve Roman emperors, and two famous women. Whoever wanted to read *Beowulf* went to Vitellius, looked at the highest shelf, which was A, and counted to fifteen. The name of a book was the way to it, and nobody needed a list.

This worked as long as nothing moved. But a library lives longer than a room. In 1731, [a fire broke out](https://www.uky.edu/~kiernan/Bib10/ajp-pms.htm) in the house where the books were kept. Thirteen of them were gone for ever, and the edges of *Beowulf* were burnt. And in the Easter week of 1827, everything was carried into a new building of the British Museum. There, the books were put on the shelves by their size. Since that week, the name does not say any more where the book stands. Whoever wants to find it has to look into a list, with the names on one side, and the places on the other.

![First, the name was the place. Then the books moved, and the name stayed. On the left, a bookcase with the head of the emperor Vitellius on top. On its highest shelf, A, the fifteenth book is blue. On the right, the same book stands on another shelf, where all books are ranked by their size. Between its name and its new place, there is a list](images/5-1-first-the-name-was-the-place-then.png)

*On the left, a bookcase with the head of the emperor Vitellius on top. On its highest shelf, A, the fifteenth book is blue. On the right, the same book stands on another shelf, where all books are ranked by their size. Between its name and its new place, there is a list*

The strange thing is that nobody has given the book a new name. It is still called after a bookcase that has been gone for two hundred years. This looks like a mistake, but it is the best thing that could happen. As long as the name was a place, a book that moved needed a new name, and everybody who had written down the old one had to hear about it. Now it can stand anywhere. Only one list has to know.

In June 1970, Edgar Codd, who worked for IBM, published [a paper about large data banks](https://doi.org/10.1145/362384.362685). At that time, most programs had to know on which way they could reach a piece of data. The first sentence of the paper says that users “must be protected from having to know how the data is organized”. All databases of this chapter have grown out of this sentence.

At Rides, this is not history. At the end of chapter [6.4](04-rest-and-grpc-apis-in-rust.md), Clara stood in front of a shelf of the old kind. It is a list in the memory of one program, and a thing stands where it stands because it came in at this moment. The hotel at the harbour has asked her: which things have our guests forgotten in the whole year, and which of them did nobody ever ask for? To answer this, she has to walk along the whole shelf. And since the power was gone for a moment, nobody knows any more at which bell the couriers should ring.

“Where do the things of the hotel stand?”, she asks.

“I do not know”, says Oscar. “And we should build it in such a way that nobody ever has to know it.”

So here is the question of this chapter: ***where does it stand, and who has to know?***

It comes back on every step. A list has to know where a row stands, so that we do not have to. If the row moves, who has to hear about it? If two people want to change the same row, who has to wait? If somebody is in the middle of his work, who may already see it? And if it stops exactly here, how does anybody know that it has never happened?

We build a small database by hand, in three files of Rust. Then we take a real one, PostgreSQL 19, and give both of them the same tasks. We let them fall in the middle of their work, and we play small scenes in every order that is possible. On the way, we shall find out that a harmless question like *is it still free?* has promised the same umbrella to more than one guest, in 996 of 1,000 cases.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself | Say what a database takes off your hands, and ask it a question without knowing where anything stands |
| L3 | + Formal setup, by hand, the formula, the tree, the lists, the plan | Design tables in which every fact stands once, choose the right lists, and read how the database has found an answer |
| L4 | + The guess, the fall, the versions, all orders, the locks, the numbers, in practice, guarantees and limits | Find out why something is slow, wrong or stuck, and choose a level of protection with a good reason |
| L5 | + What is still open | Read research and test reports about databases, and know what nobody has promised you |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [3.2 Getting and storing data](../part-03-data/02-getting-and-storing-data.md) | The language SQL: `SELECT`, joins and `NULL` | L2 |
| 0.9 Your workstation | PostgreSQL in a container | L2 |
| [4.11 Data structures and algorithms](../part-04-how-software-works/11-data-structures-and-algorithms.md) | The B-tree, there still in memory | L3 |
| [6.1 The backend engineer’s job](01-the-backend-engineers-job.md) | First stored, then told, and two servers that promise the same umbrella | L3 |
| [4.3 Operating systems](../part-04-how-software-works/03-operating-systems.md) | Pages, and what `fsync` really promises | L4 |
| [4.5 Concurrency](../part-04-how-software-works/05-concurrency.md) | Races, locks and deadlocks inside of one program | L4 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Enums, borrowing and `Result` | L3 |

The programs were run with PostgreSQL 19.0, Rust 1.100.1 and Python 3.15.2 with `psycopg` 3.3.10, on Linux, on a virtual machine with two cores. PostgreSQL 19 came out in November 2026. If something here is newer than version 17, the text says so.

## [L2] The big idea

### Say what you want, and not how to find it

Here are two ways to find the things of the hotel. The first one knows the way. It walks along the whole shelf, and takes every thing into its hand:

```python
def walk(things: Things, guest_of: dict[object, object]) -> Things:
    """Along the whole shelf, one thing after the other."""
    mine: Things = []
    for thing, ride, what in things:
        if guest_of[ride] == HOTEL:
            mine.append((thing, what))
    return mine
```

The second one is a sentence in **SQL**, the language of chapter [3.2](../part-03-data/02-getting-and-storing-data.md). The hotel is guest number 9:

```sql
SELECT thing, what
FROM things JOIN rides USING (ride)
WHERE guest = 9
```

Both of them find the same 148 things. But the first one says *how*: take one thing after the other, look up its ride, and compare. If somebody puts a list with the rides of the hotel next to the shelf tomorrow, this program will still walk. It only knows its own way. The second one says *what*. There is no word in it about where to begin. So somebody else can choose the way, and he can choose a better one tomorrow, without telling us.

This is what a **relational database** does. We give it tables and names. Where everything stands, and how one gets there, is its own business.

### One fact, one place

The hotel has booked 3,544 rides in this year. For each of them, we want to know how far it is from our office to its door. If we write this next to every ride, there are 3,544 places that have to hear about it when the hotel moves. So we write it only once, into a table with all guests, and give the hotel a name: 9. Every ride only says *guest 9*.

*Vitellius A XV* is such a name today. It says nothing about the book, and nothing about the place. It belongs to one book alone, and it never changes. In a table, such a name is called a **key**.

Five words are enough for the beginning:

- A **table** has rows and columns. Each row is one fact: *ride 21 belongs to guest 9*.
- A **key** is a name that belongs to one row only.
- An **index** is a list that knows for every name where its row stands. We shall often simply say: a list.
- A **transaction** is a handful of changes that belong together. All of them happen, or none.
- A **query** is a question in SQL.

### What it takes off our hands

Until now, our house has done all of this by itself:

| What has to be done | So far | From now on |
| --- | --- | --- |
| Find a thing | Somebody walks along the shelf | Lists, and the database keeps them in order |
| Choose the way | Whoever writes the program | The planner, anew for every question |
| Keep together what belongs together | One line in a file for each deed | Transactions |
| Survive a fall | The truck to the disk, from chapter [6.1](01-the-backend-engineers-job.md) | The log |
| Work with many people at once | One lock around the whole shelf, inside of one server | Versions, and locks for single rows, for any number of servers |

![A new room for our house, and any number of servers can use it. Two servers of Rides send their questions into one house, the database. Inside, a planner looks for the shortest way, locks say who has to wait, and pages lie in memory with all versions of the rows. Below a line, on the disk, lie the tables, the lists and the log](images/5-2-a-new-room-for-our-house-and.png)

*Two servers of Rides send their questions into one house, the database. Inside, a planner looks for the shortest way, locks say who has to wait, and pages lie in memory with all versions of the rows. Below a line, on the disk, lie the tables, the lists and the log*

The last line of the table is the reason why nearly every backend has a database. In chapter [6.1](01-the-backend-engineers-job.md), we have opened our house twice, with the same folder, and two couriers went off with one umbrella. Each of the two servers had the shelf in its own memory, and none of them could know what the other one had promised. Now, both of them ask the same room.

***Where does it stand, and who has to know?*** For the tables, we can already answer it: only the database has to know. The rest of this chapter shows how it does this, what it costs, and where it still needs us.

## [L2] See for yourself

The programs of this chapter need one package, the driver `psycopg`, and `uv` brings it along. If PostgreSQL 19 is on your computer, one command opens a database with a whole year of Rides. It lives in a folder of its own, it opens no port, and when you leave it, everything is gone:

```bash
uv run --frozen own.py
```

If you use the container of chapter [0.9](../part-00-orientation/09-your-workstation.md) instead, fill it with the same year:

```bash
docker compose up --detach --wait db
uv run --frozen year.py postgresql://postgres:rides@127.0.0.1/postgres
docker compose exec db psql --username postgres
```

The year is invented, but it is always the same one: 10,000 guests, a million rides, and 40,152 forgotten things. In both cases, you are now in `psql`, a program in which one can talk to the database. Ask it what the hotel wants to know:

```sql
SELECT count(*) AS forgotten, count(*) FILTER (WHERE deliveries.thing IS NULL) AS nobody_asked
FROM guests
JOIN rides USING (guest)
JOIN things USING (ride)
LEFT JOIN deliveries USING (thing)
WHERE badge = 'hotel-harbour';
```

```text
 forgotten | nobody_asked 
-----------+--------------
       148 |           78
(1 row)
```

Read it from the middle: take the guest with this badge, his rides, and the things that were left in them. A `LEFT JOIN` also keeps the things for which there is no delivery, and next to them, the column of the delivery is empty. So more than half of the things, nobody has ever asked for.

### Where does it stand?

Every table of PostgreSQL has a column that nobody has made. It is called `ctid`, and it is the place of the row: the page, and the line on this page.

```sql
SELECT ctid, * FROM guests WHERE badge = 'hotel-harbour';
UPDATE guests SET metres = 3100 WHERE badge = 'hotel-harbour' RETURNING guest, metres;
SELECT ctid, * FROM guests WHERE badge = 'hotel-harbour';
```

```text
 ctid  | guest |     badge     | metres 
-------+-------+---------------+--------
 (0,9) |     9 | hotel-harbour |   3000
(1 row)
...
   ctid   | guest |     badge     | metres 
----------+-------+---------------+--------
 (63,110) |     9 | hotel-harbour |   3100
(1 row)
```

`(0,9)` is Vitellius A XV: the first page, line 9. Then the hotel has moved to another house, and its row has moved, too, from the first page of the table to the last one. We shall see later why. 3,544 rides belong to this row, and none of them has noticed anything. They only know the name 9.

The documentation [says it plainly](https://www.postgresql.org/docs/19/ddl-system-columns.html): do not use this place as the name of a row, because it changes. Use a key.

### It keeps its rules itself

Try to do two things that make no sense:

```sql
INSERT INTO deliveries VALUES (6, '2026-12-29', 'Costa', 3, 720, 'Rui');
INSERT INTO things VALUES (50000, 1000001, '2026-12-29', 'grey hat');
```

```text
ERROR:  duplicate key value violates unique constraint "deliveries_pkey"
DETAIL:  Key (thing)=(6) already exists.
...
ERROR:  insert or update on table "things" violates foreign key constraint "things_ride_fkey"
DETAIL:  Key (ride)=(1000001) is not present in table "rides".
```

Thing 6 is already on its way, and there has never been a ride with the number 1,000,001. Nobody has written a program for these two answers. They come out of a few words in `shelf.sql`, where the tables are described:

```sql
CREATE TABLE deliveries (
    thing    integer PRIMARY KEY REFERENCES things,    -- so nothing can go home twice
    day      date    NOT NULL,
    ring     text    NOT NULL,                         -- the name at the bell
    floor    integer,                                  -- nothing here means: he did not say it
    cents    integer NOT NULL CHECK (cents >= 0),
    courier  text    REFERENCES couriers               -- nothing here means: nobody is on his way yet
);
```

A **primary key** can stand there only once. A **reference** (or foreign key) must point to a row that is there. And a `CHECK` has to be true. The two couriers of chapter [6.1](01-the-backend-engineers-job.md) cannot happen any more, no matter how many servers there are. This is also true for the program that somebody will write in three years, without reading ours.

The price stands there in whole cents. The usual numbers with a point cannot hold ten cents exactly (chapter [1.12](../part-01-mathematical-foundations/12-numerical-computing.md)). If whole cents are not enough, there is the type `numeric`, which counts as we do on paper.

The name at the bell and the floor stand on the disk now. After the next power cut, we shall still know where to ring.

## [L3] Formal setup

### Tables are sets

Take a few names, such as *ride*, *guest* and *day*, and for each of them a set of allowed values. A **tuple** gives every name one value. A **relation** is a set of tuples with the same names. The relational model has its name from this word. In daily life, we say *row* and *table*.

Two things follow from the word *set*. No row can be there twice. And there is no first row and no last one, because a set has no order.

Questions are formulas over such sets. For the question of the hotel, four operations are enough:

| Operation | Sign | In `algebra.py` | What it does |
| --- | --- | --- | --- |
| Selection | σ | `where` | Keeps the rows for which something is true |
| Projection | π | `only` | Keeps some of the columns |
| Natural join | ⋈ | `join` | All pairs of rows that agree about every name that both of them have |
| Difference | − | `minus` | The rows of the first table that are not in the second one |

This is called **relational algebra**. Every operation takes tables, and gives back a table. So one can put them into each other, like numbers in a calculation. These are the things of the hotel that nobody has ever asked for:

```math
\pi_{\text{thing}}\bigl(\sigma_{\text{badge} = \text{hotel}}(\text{guests}) \bowtie \text{rides} \bowtie \text{things}\bigr) \;-\; \pi_{\text{thing}}(\text{deliveries})
```

And as with numbers, there are laws. If the condition p only speaks about columns of R, then this is true:

```math
\sigma_p(R \bowtie S) = \sigma_p(R) \bowtie S
```

The left side puts everything together, and throws most of it away. The right side throws away first. Both of them give the same set, but the second way is much shorter. The planner of a database lives from such laws.

SQL has taken over this idea, with two differences. The answer of a `SELECT` may contain the same row twice, as long as nobody writes `DISTINCT`. And a value can be missing, which is called `NULL`. Chapter [3.2](../part-03-data/02-getting-and-storing-data.md) shows the traps behind this word.

### Rules between columns

A **functional dependency** X → Y is a rule about the world: whenever two rows agree in the columns X, they also agree in the columns Y. For example, *ride → guest* says that whoever knows the ride also knows the guest.

```math
X \to Y \quad\Longleftrightarrow\quad \forall\, t, u \in R:\; t[X] = u[X] \;\Rightarrow\; t[Y] = u[Y]
```

Such a rule comes from the world, and not from the data. In a table with five rows, many rules are true by accident. Data can only show that a rule is wrong.

One rule leads to the next one. The **closure** X⁺ is everything that somebody knows in the end, if he knows X at the beginning. X is a **key** if its closure contains all columns, and if no smaller part of X already does this.

Now comes the most useful definition of this section. A table is in **Boyce-Codd normal form** (BCNF) if every rule in it begins with a whole key:

```math
X \to Y \;\text{ in } R, \quad Y \not\subseteq X \qquad\Longrightarrow\qquad X^{+} = \text{all columns of } R
```

In plain words: every row tells something about its key, and about nothing else. The **third normal form** (3NF) is older and a little weaker. It also allows a rule that begins with something else, if its right side is a part of some key. Exercise 5 shows when one needs it.

### Changes that belong together

A **transaction** is a list of questions and changes, and it ends in one of two ways: with `COMMIT`, or with `ROLLBACK`. Its four promises have had [a common name since 1983](https://doi.org/10.1145/289.291), **ACID**:

| Letter | The promise | Where we look at it |
| --- | --- | --- |
| **Atomicity** | All of it happens, or nothing | What if it stops exactly here? |
| **Consistency** | In the end, all rules of the tables are true | The keys, references and checks from above |
| **Isolation** | Nobody notices that others work at the same time. How far this is true depends on the level | In which order has it happened? |
| **Durability** | After the commit, it stays, even if everything falls over | What if it stops exactly here? |

***Where does it stand, and who has to know?*** The normal form gives the first exact answer. If every fact stands in one row only, then only this row has to know when it changes.

## [L3] By hand: Clara’s long list

Before Clara has read anything about databases, she writes down what the new shelf has to know. She does what everybody does first, and makes one long list. It is easy to read, and nothing in it is wrong.

“And if Rui gets a new phone?”, asks Oscar.

Three bad things can happen to such a list. They are called **anomalies**:

- **When something changes.** Rui gets a new phone, and three rows have to hear about it. If somebody forgets one of them, or if it stops exactly there, Rui has two numbers, and nobody knows which one is right.
- **When something is new.** Selim will be a courier from tomorrow on. But his number cannot be written down before he has carried something.
- **When something goes.** Ana’s umbrella comes home, and its row is deleted. With it goes the only place that knew how far it is to Ana’s door.

All three have the same reason. The list tells us about things. But in the same rows, it also tells us about couriers, rides and guests.

![One list tells eight facts again. Four tables tell every fact once. Above, one long list with five things. The number of Rui stands in it three times, and the way to the hotel four times. Below, the same facts in four small tables. Every fact stands once, and arrows lead from a thing to its ride, from the ride to its guest, and from the thing to its courier. Source: clara.out](images/5-3-one-list-tells-eight-facts-again-four.png)

*Above, one long list with five things. The number of Rui stands in it three times, and the way to the hotel four times. Below, the same facts in four small tables. Every fact stands once, and arrows lead from a thing to its ride, from the ride to its guest, and from the thing to its courier. Source: clara.out*

**Step 1: which rules are there?** Clara writes them down. She does not take them from the five rows, she asks the people who know:

- thing → what, ride, courier
- ride → guest
- guest → metres
- courier → phone

**Step 2: what does one know in the end?** We begin with *thing*, and use the rules until nothing new comes in:

| What we know | Because of |
| --- | --- |
| thing | This is where we begin |
| thing, what, ride, courier | thing → what, ride, courier |
| thing, what, ride, courier, guest | ride → guest |
| thing, what, ride, courier, guest, metres | guest → metres |
| thing, what, ride, courier, guest, metres, phone | courier → phone |

These are all columns, so *thing* is the key. If we begin with *ride*, we only reach *guest* and *metres*. So the rule *ride → guest* begins with something that is no key. The same is true for *guest → metres* and for *courier → phone*. For one table, these are three rules too many.

**Step 3: cut.** Take one of these rules, for example *courier → phone*. Its columns get a table of their own. In the old table, only the left side stays, as a name that points to the new one. We repeat this until every rule begins with a key. In `clara.py`, this is one function that calls itself:

```python
def split(table: Names, rules: Rules) -> list[Names]:
    """As long as a rule begins with something that is no key, its facts get a table of their own."""
    for size in range(1, len(table)):
        for left in map(frozenset, combinations(sorted(table), size)):
            knows = closure(left, rules) & table
            if left < knows < table:
                return split(knows, rules) + split(left | (table - knows), rules)
    return [table]
```

```text
the tables:
    courier phone                2 rows
    guest metres                 2 rows
    ride guest                   3 rows
    thing what ride courier      5 rows
put together again: 5 rows, the same: True
```

Now, the number of Rui stands in one row. Selim gets a row before he carries anything. And Ana’s umbrella can go home without taking her door along.

**Step 4: is it still the same?** If we join the four tables, we get back our five rows. This does not go without saying. A cut is only safe if the columns that both halves have in common are a key of one half. Clara also tries a cut where only *guest* stands on both sides:

```text
taken apart at the wrong place: 9 rows, 4 are invented
    for example: grey hat Inês
```

There are more rows, and we know less. One half says that the hotel has lost a grey hat. The other half says that Inês has carried something for the hotel. Whether these two belong together, nobody can say any more. In truth, Rui had the hat.

### When may something stand there twice?

In our real table `deliveries`, there is a column `cents`, although we could calculate the price from the metres. Is this a copy? No. It is another fact: it is what we have promised to this guest on this day. If our prices change in January, the old deliveries must not hear about it.

So do not look at the values. Ask the question of this chapter: ***who has to know, if it changes?*** If the answer is *both places*, one of them is a copy. If the answer is *only the new ones*, these are two facts that look the same today.

Now and then, somebody makes a copy on purpose, because a question would be too slow without it. Then write down which of the two is the original, and how the copy can be made again. An index is such a copy, too. But there, the database itself makes sure that both say the same.

## [L3] One question, written in two ways

In `algebra.py`, each of the four operations needs only a few lines, because Python has sets. The join is the most interesting one:

```python
def join(left: Table, right: Table) -> Table:
    """All pairs that agree about everything that both of them know."""
    global pairs
    pairs += len(left) * len(right)
    return frozenset(
        one | other
        for one in left
        for other in right
        if len(dict(one | other)) == len(one | other)
    )
```

A row is a set of pairs here, such as `("ride", 21)`. We throw two rows together. If they do not agree about a name, it stands there with two values. A dictionary keeps only one of them, and so it becomes shorter than the set.

Now we write down the question of the hotel twice, for a small evening with 100 guests, 2,000 rides and 80 things:

```python
    everything = join(join(guests, rides), things)
    late = only(where(everything, is_hotel), "thing")
# ...
    ours = only(join(where(guests, is_hotel), rides), "ride")
    early = only(join(ours, things), "thing")
```

```text
first join, then choose: 3 things, 360,000 pairs
first choose, then join: 3 things,   5,440 pairs
the same answer: True
nobody has asked for: 2
```

The answer is the same, and the second way holds 66 times fewer rows next to each other. This is the law from above as a program. A test checks it with 300 tables that come from dice. The same test also tries a rule that sounds just as good: *first take away, then choose the columns, or the other way round*. It is wrong, and a few small tables are enough to show it.

A database does this work for us. It makes a formula out of our sentence, and writes it anew with such laws, until it is cheap. So we may write the sentence in the way in which a person can read it best.

### Three ways to join

Our `join` holds every row next to every other one. With a million rows, nobody can do this. Databases know three better ways:

| Way | How it works | Good if |
| --- | --- | --- |
| **Nested loop** | For each row on the left, look up its partners on the right | There are few rows on the left, and there is a list on the right |
| **Hash join** | Put the smaller table into a hash table (chapter [4.11](../part-04-how-software-works/11-data-structures-and-algorithms.md)), and then walk along the larger one once | Both are large, and we look for equal values |
| **Merge join** | Walk along both of them at the same time, like a zip | Both are already in the right order |

All three give the same rows. ***Who has to know*** which one it was? Not we. But we can ask for it, and soon, we shall do so.

## [L3] A list that knows the way

An index is a list with names on one side, and places on the other. But a list with a million names is long, too. If we had to walk along it, we would have won nothing. So it has to be a list in which one can find the way quickly, and this is the **B-tree** of chapter [4.11](../part-04-how-software-works/11-data-structures-and-algorithms.md). There, it lay in memory, and we chose the size of its nodes. In a database, every node is one **page**.

### How high is it? By hand

A page of PostgreSQL has 8,192 bytes, in a table and in a list. It is always read and written as a whole. How many names fit on it?

1. The head of the page needs 24 bytes, and the foot 16. This leaves 8,152.
2. One entry needs 8 bytes for the place and a few marks, 8 bytes for the name, and 4 bytes in a small table on the page. This makes 20.
3. 8,152 / 20 = 407 entries, if the page is full. If names come in order, PostgreSQL [fills a leaf to 90 percent](https://www.postgresql.org/docs/19/sql-createindex.html) and goes on to the next one. This makes 366.
4. A million names need 1,000,000 / 366 = 2,733 pages. These are the **leaves**.
5. Somebody has to know where each leaf begins. Pages with such signposts are filled to 70 percent, so they hold 285. For 2,733 leaves, 10 pages are enough.
6. And for these 10, one page is enough: the **root**.

Three steps, for a million names. Each step more makes the tree a few hundred times larger. So four steps are enough for a thousand million names (exercise 6).

![Four pages are enough to find one ride in a million. The way to ride 654,321 in four boxes, from left to right. The root sends us to the signposts from 625,861 on. These send us to the leaf from 654,043 on. The leaf says that the ride stands at the place 4167, 102. And on page 4167 of the table, line 102 is this ride. Source: tree.out](images/5-4-four-pages-are-enough-to-find-one.png)

*The way to ride 654,321 in four boxes, from left to right. The root sends us to the signposts from 625,861 on. These send us to the leaf from 654,043 on. The leaf says that the ride stands at the place 4167, 102. And on page 4167 of the table, line 102 is this ride. Source: tree.out*

### The same in Rust

In `small/src/tree.rs`, a page is one of two things:

```rust
enum Page {
    /// Names and their places, in order. And which page comes next?
    Leaf { entries: Vec<Entry>, right: Option<usize> },
    /// Only signposts. Before the first of them, take the first way.
    Inner { signs: Vec<Entry>, ways: Vec<usize> },
}
```

Two things are different from the tree of chapter [4.11](../part-04-how-software-works/11-data-structures-and-algorithms.md). The places stand in the leaves only. And every leaf knows its neighbour on the right. Such a tree is often called a **B+ tree**. Whoever wants all names from 5,000 to 9,000 goes down only once, and then to the right:

```rust
    /// All places of the names between `first` and `last`. We go down once, and then to the right.
    pub fn find(&self, first: u64, last: u64) -> Vec<Place> {
        let start = (first, Place { page: 0, line: 0 });
        let (mut at, mut found) = (self.root, vec![]);
        loop {
            match self.look(at) {
                Page::Inner { signs, ways } => {
                    at = ways[signs.partition_point(|sign| *sign <= start)];
                }
                Page::Leaf { entries, right } => {
                    let from = entries.partition_point(|entry| *entry < start);
                    for (name, place) in &entries[from..] {
                        if *name > last {
                            return found;
                        }
                        found.push(*place);
                    }
                    let Some(next) = *right else { return found };
                    at = next;
                }
            }
        }
    }
```

`look` counts how many pages somebody has to look at:

```text
     names  pages on each step   to find one       to walk
       100  1                              1             1
      1000  1 3                            2             7
     10000  1 28                           2            64
    100000  1 274                          2           637
   1000000  1 10 2733                      3          6370
  10000000  1 96 27323                     3         63695
```

The last column is the table itself, with 157 rows on a page. It grows with the number of rows. The column before it hardly moves.

Now we ask the real one. With the extension `pageinspect`, PostgreSQL shows us its own pages. This is its list of our million rides:

```text
 steps_above_the_leaves | pages | entries 
------------------------+-------+---------
                      2 |     1 |      10
                      1 |    10 |     274
                      0 |  2733 |     367
(3 rows)
```

1, 10 and 2,733. Our few lines have built the same tree, page for page. (The entry number 367 is a signpost that says where the leaf ends.)

### If names come in a mess

If new names are always the largest ones, only the last leaf grows, and all others stay behind nearly full. If they come in a mess, a full leaf has to be cut in the middle, and both halves are half empty:

```text
one after the other    2733 leaves, 90 of 100 places in them are used
in a mess              3767 leaves, 65 of 100 places in them are used
```

The same names, and a third more pages. We shall meet this again in a moment, because many people choose names that come in a mess.

***Where does it stand, and who has to know?*** The leaf knows it, and the way to the leaf is three pages long. This is the list of the British Museum. But it is so long that it has a list of its own, and this one has a list, too.

## [L3] Which list for which question?

So far, there are lists only for the keys of our tables. PostgreSQL makes them by itself, because it could not watch over a key without them. Now we take the question of the hotel, and the same question from Ana. `plans.py` counts how many different pages they need, if none of them is in memory yet. And it measures the time, if all of them are:

| Which lists are there? | The hotel, 148 things | Ana, 6 things |
| --- | --- | --- |
| Only the ones for the keys | 6,681 pages, 90.35 ms | 6,644 pages, 90.43 ms |
| And *things by ride* | 6,633 pages, 93.03 ms | 6,449 pages, 86.74 ms |
| And *rides by guest* | 2,976 pages, 5.51 ms | 196 pages, 0.26 ms |
| Instead: *rides by guest and ride* | 273 pages, 2.95 ms | 79 pages, 0.16 ms |

Every line of this table teaches something:

1. **Without a list, everybody pays the same.** Ana asks for 6 things, and waits as long as the hotel. In both cases, somebody walks along the whole table of the rides.
2. **One list alone can be no help at all.** *Things by ride* knows what was left in each ride. But nobody knows yet which rides we are talking about.
3. **The second list ends the walk.** Now PostgreSQL goes down the tree to guest 9, gets 3,544 places, and visits them. But they lie everywhere in the table, and so it still needs 2,976 pages.
4. **A list can carry more than a name.** *Rides by guest and ride* is sorted by guest, and behind each guest stand his rides. For this question, we only need the number of the ride, and it stands in the list already. So nobody has to go to the table any more. This is called an **index-only scan**, and such a list is a **covering index**.

So the shelf of Rides gets two lists of its own. They stand in `lists.sql`, and each of them is there because of a question:

```sql
CREATE INDEX rides_guest_ride ON rides (guest, ride);    -- what belongs to this guest?
CREATE INDEX things_ride ON things (ride);               -- what was left in this ride?
```

### The order of the columns

A list with two columns is sorted like a telephone book: by the last name, and only then by the first name. All people called *Silva* stand next to each other. People called *Maria* stand everywhere. So put the columns into this order:

1. First, the columns for which the question knows one exact value, like `guest = 9`.
2. Then the column by which the answer shall be sorted, or for which the question knows a range, like `day >= '2026-12-25'`.
3. In the end, if it is worth it, columns that only ride along, so that nobody has to go to the table. For these, there is the word `INCLUDE`.

Since version 18, PostgreSQL knows [a trick for the wrong order](https://www.postgresql.org/docs/19/indexes-multicolumn.html). If the first column has only a few different values, it can jump from one to the next, and still use the list. This is called a **skip scan**. Be glad if it helps, but do not build on it.

### What a list costs

Whoever puts in a row has to put its name into every list. `lists.py` brings 100,000 new rides into a table that already has a million:

| Lists | Seconds | Written into the log | Size of all lists |
| --- | --- | --- | --- |
| 0 | 0.07 | 8 MB | 0 MB |
| 1 | 0.11 | 14 MB | 25 MB |
| 2 | 0.35 | 29 MB | 34 MB |
| 4 | 0.56 | 42 MB | 50 MB |
| 6 | 1.38 | 81 MB | 117 MB |

With six lists, the same work takes about twenty times as long, and the lists are twice as large as the table itself, which has 58 MB. So a list that nobody uses does harm. ***Who has to know*** that there is a new row? Every single list. The view `pg_stat_user_indexes` tells you how often each of them was used. Look at it before you add another one.

### Names that come in a mess

Numbers come in order. But many systems give a row a long random name, a **UUID**, because then several servers can make names without asking each other. In version 4 of these names, everything is chance. Version 7 begins with the time, and so new names are always the largest ones. PostgreSQL can make both, `uuidv7()` since version 18. This is what a million new rows cost:

| The name of a row | Seconds | Written into the log | Size of the list | Places that are used |
| --- | --- | --- | --- | --- |
| 1, 2, 3, ... | 1.31 | 139 MB | 22 MB | 90% |
| `uuidv7()` | 2.76 | 156 MB | 32 MB | 90% |
| `uuidv4()` | 4.96 | 299 MB | 40 MB | 71% |

This is the mess of our small tree, in a real one. And here, the whole list still fits into the memory. Once it does not, nearly every new row needs another page from the disk. So if your rows need such names, take version 7.

## [L3] Reading a plan

The planner chooses a way, and it also tells us which one. Write `EXPLAIN` in front of a question, and you get the plan. Write `EXPLAIN (ANALYZE)`, and PostgreSQL also goes this way, and counts. This is one step out of the plan of the hotel:

```text
              ->  Index Scan using things_ride on things  (cost=0.29..0.31 rows=1 width=23) (actual time=0.001..0.001 rows=0.04 loops=3544)
                    Index Cond: (ride = rides.ride)
                    Index Searches: 3544
                    Buffers: shared hit=7045 read=152
```

| What stands there | What it means |
| --- | --- |
| `Index Scan using things_ride` | The way: go down this list, and fetch the row from the table |
| `cost=0.29..0.31` | What the planner expects, until the first row, and until the last one. This is no time. The unit is a page that is read in order |
| `rows=1` | So many rows are expected each time |
| `actual time=0.001..0.001` | Milliseconds, each time |
| `rows=0.04 loops=3544` | So many rows have come on average, and so many times it was done. Together, these are 148 |
| `shared hit=7045 read=152` | So many times, somebody has looked at a page that was in memory, and so many pages had to be fetched |

The last line comes by itself since version 18. Before, one had to write `EXPLAIN (ANALYZE, BUFFERS)`.

A plan is a tree. Rows are born at the lines that stand farthest to the right, and climb up to the first line. So read a plan from the inside to the outside.

![Rows are born at the bottom of a plan, and climb to its top. The plan for the question of the hotel as a tree. At the bottom, one guest is found by his badge, and then his rides, where 121 were expected and 3,544 came. For each of them, somebody looks into the list of things by ride, and this needs 7,197 of all 7,510 looks. 148 things are left, 4 were expected. In the end, each of them is looked up in the deliveries, and all are sorted. Source: plans.out](images/5-5-rows-are-born-at-the-bottom-of.png)

*The plan for the question of the hotel as a tree. At the bottom, one guest is found by his badge, and then his rides, where 121 were expected and 3,544 came. For each of them, somebody looks into the list of things by ride, and this needs 7,197 of all 7,510 looks. 148 things are left, 4 were expected. In the end, each of them is looked up in the deliveries, and all are sorted. Source: plans.out*

In most cases, three questions are enough:

1. **Where are the most looks?** Here, 7,197 of 7,510 go into *things by ride*. If this question ever becomes too slow, we have to begin there.
2. **Where are the guess and the truth far apart?** The planner has expected about 100 rides, and 3,544 have come. This time, it did no harm. The next section shows when it does.
3. **What was thrown away?** Without a list, the plan for the rides of Ana looks like this:

```text
Seq Scan on rides  (cost=0.00..18884.00 rows=112 width=19) (actual time=0.370..32.824 rows=118.00 loops=1)
  Filter: (guest = '1'::smallint)
  Rows Removed by Filter: 999882
```

Somebody has taken a million rows into his hand, and put 999,882 of them back. This is a **sequential scan**, our walk along the shelf. There, a list is missing.

A plan is also a small program. PostgreSQL goes through it step by step, like an interpreter (chapter [4.2](../part-04-how-software-works/02-how-a-computer-runs-a-program.md)). For long calculations, it can first [turn parts of it into machine code](https://www.postgresql.org/docs/19/jit.html). In version 19, this is switched off, until somebody asks for it with `jit = on`.

One warning: `EXPLAIN (ANALYZE)` really does what stands behind it. In front of a `DELETE`, it deletes. Put such a question into a transaction, and end it with `ROLLBACK`.

## [L4] It has to guess

Is it better to go down the tree for each row, or to walk along the whole shelf once? This depends on how many rows will come. But the planner has to choose before anybody has looked. So it guesses.

### How many pages will it be?

This part of the guess, we can do by hand. There are 157 rows on a page, and each row is wanted with the chance p. A page is *not* needed if none of its 157 rows is wanted. The chance for this is (1 − p) multiplied by itself 157 times. So out of N pages, we need this many:

```math
N \cdot \bigl(1 - (1 - p)^{157}\bigr)
```

For 8,843 rows out of a million, the formula says 4,791 of our 6,370 pages. `exercises.py` has counted them: it is 4,788. With the 7 pages of the list that show the way, this makes 4,795. Not even one row in a hundred, and three quarters of all pages.

![If rows lie everywhere, one in a hundred already needs three quarters of all pages. A chart of the pages that are needed for more and more rows out of a million. If the rows lie next to each other, 1 percent of them needs 91 pages, and 10 percent needs 913. If they lie everywhere, 0.9 percent of them already needs 4,795 pages, and 2.5 percent nearly as many as the whole table, which has 6,370. Source: fractions.out](images/5-6-if-rows-lie-everywhere-one-in-a.png)

*A chart of the pages that are needed for more and more rows out of a million. If the rows lie next to each other, 1 percent of them needs 91 pages, and 10 percent needs 913. If they lie everywhere, 0.9 percent of them already needs 4,795 pages, and 2.5 percent nearly as many as the whole table, which has 6,370. Source: fractions.out*

But this is only true if the rows lie everywhere. The rides lie on the shelf in the order of their numbers. Whoever wants 10 percent of them *in this order* needs 913 pages, and not 6,464. So the same kind of list can be excellent or useless. It depends on how the rows lie. PostgreSQL knows this, too, and keeps a number for it, called `correlation`, for every column.

Between the tree and the walk, there is a third way, and PostgreSQL has taken it in most of these cases. In a **bitmap scan**, it only collects the places at first. Then it sorts them by page, and visits every page once. For 105,942 rows that lie everywhere, this takes 30.9 milliseconds. One row after the other takes 61.9, and the walk 49.4.

### Where does the planner get its numbers from?

Now and then, `ANALYZE` takes a sample of about 30,000 rows. For every column, it writes down the most common values with their shares, the borders between all others, and how many different values there are. From this, the planner guesses. The sample is another one each time, and so the guesses also change a little. Three times, it guesses wrong in `guesses.py`:

| The question | Expected | Found | Pages | ms |
| --- | --- | --- | --- | --- |
| All rides of the hotel | 3,833 | 3,544 | 2,719 | 2.67 |
| All rides that began at the harbour | 56,700 | 58,602 | 6,421 | 16.27 |
| Rides of the hotel that began at the harbour | 217 | 3,454 | 2,718 | 3.17 |
| All rides of the badge `hotel-harbour` | 100 | 3,544 | 2,716 | 2.28 |
| The first ride of Ana | 1 | 1 | 85 | 0.92 |
| The first ride of a new guest | 1 | 1 | 8,333 | 75.71 |

**Two facts that belong together.** 0.4 percent of all rides belong to the hotel, and 6 percent begin at the harbour. The planner multiplies these two numbers, as if one had nothing to do with the other. But the hotel stands at the harbour. For such cases, one can ask PostgreSQL to count two columns together:

```sql
CREATE STATISTICS live_here (mcv) ON guest, district FROM rides;
```

After the next `ANALYZE`, it expects 3,067.

**Somebody who is not like all others.** If we ask for guest 9, the planner knows that this is a special one. If we ask for his badge, it only finds out on the way which guest this is. When it makes its plan, it can only take the average: a million rides and 10,000 guests, so 100 for each of them.

**The first one in a row.** This is the most dangerous one, because it looks so harmless. When was the first ride of this guest?

```sql
SELECT ride, day FROM rides WHERE guest = %s ORDER BY ride LIMIT 1
```

There is a list *by guest*. It would give us about a hundred places, and we would have to visit and sort them. But there is also the list *by ride*. One could walk along it from the first of January on, until this guest comes for the first time. If his rides lie everywhere, this happens after some 9,000 rows, and this is cheaper. For Ana, the plan is right: 85 pages. But one of our guests has only come to the city in December. For her, PostgreSQL walks through eleven months, and finds her after 8,333 pages.

With the list *by guest and ride*, there is nothing to guess. The first entry of a guest is the answer. It needs 4 pages, and 0.01 milliseconds.

### What can one do?

1. **Look first.** `EXPLAIN (ANALYZE)` shows the guess and the truth next to each other.
2. **Give it the right list.** Then a wrong guess often does no harm any more.
3. **Let it count.** Run `ANALYZE` after large changes, and `CREATE STATISTICS` for columns that belong together.
4. **Hold on to a plan** only in an emergency. Since version 19, the extension [`pg_plan_advice`](https://www.postgresql.org/docs/19/pgplanadvice.html) can do this. But a plan that never changes is a program that only knows its own way. This is where we have come from.

***Who has to know*** how many rows will come? The planner, and nobody can really tell it. In the last section, we shall come back to this. It is one of the open questions of the whole field.

## [L4] What if it stops exactly here?

Rui takes an umbrella. In the database, two rows have to change: the thing is on its way, and there is one thing more in the bag of the courier. These two belong together. If only one of them is there in the morning, Rui looks for a thing that he does not have, or he has one that nobody knows about. So both go into one transaction:

```python
def deliver(line: Line, thing: int, courier: int) -> None:
    """Two rows change, and they belong together."""
    with line.transaction():
        line.execute("INSERT INTO deliveries VALUES (%s, %s)", [thing, courier])
        more = "UPDATE bags SET things = things + 1 WHERE courier = %s"
        line.execute(more, [courier])
```

### First the log

A disk writes one thing after the other. How can two changes happen at once?

The database does not change the tables on the disk at first. It writes down *what has been changed*, line after line, into a file that only grows at its end. This is the **log**. PostgreSQL calls it WAL, for *write-ahead log*. The changes of many transactions stand there mixed with each other. When a transaction ends, it gets one more line: this one is complete. As soon as the disk has said that it has this line, the guest gets her answer. The pages of the tables are written much later, by somebody who has time.

![One moment decides: the answer of the disk. A time line of one transaction. First come two changes and the commit, and all of them go into the log. Then the disk says that it has the log. Then Ana is told. Much later, the pages of the tables are written. If everything stops before the disk has answered, it has never happened. If it stops between the disk and Ana, it has happened, but nobody was told. After that, it has happened, and she knows it. Source: crash.out](images/5-7-one-moment-decides-the-answer-of-the.png)

*A time line of one transaction. First come two changes and the commit, and all of them go into the log. Then the disk says that it has the log. Then Ana is told. Much later, the pages of the tables are written. If everything stops before the disk has answered, it has never happened. If it stops between the disk and Ana, it has happened, but nobody was told. After that, it has happened, and she knows it. Source: crash.out*

If everything stops, there is nothing to repair. In the morning, the database reads its log again, up to the first line that is broken. What has an end has happened. What has no end has never happened. In `small/src/log.rs`, this is the whole function:

```rust
pub fn open(mut bytes: &[u8], morning: Morning) -> BTreeMap<u32, i64> {
    let mut lines = vec![];
    while let Some((line, rest)) = Line::read(bytes, morning == Morning::Trusting) {
        lines.push(line);
        bytes = rest;
    }
    let complete: BTreeSet<Transaction> = lines
        .iter()
        .filter_map(|line| if let Line::Commit(who) = line { Some(*who) } else { None })
        .collect();
    let mut rows = BTreeMap::new();
    for line in lines {
        if let Line::Change(who, name, value) = line
            && (complete.contains(&who) || morning == Morning::TakesEverything)
        {
            rows.insert(name, value);
        }
    }
    rows
}
```

If a line is not whole, `Line::read` gives back nothing. For this, every line carries a checksum. It is the same kind that PostgreSQL uses [for its own log](https://www.postgresql.org/docs/19/wal-reliability.html).

### We cut the power

Does this work? Our disk in `log.rs` is a bad one, and this is on purpose. What we write is only floating, until somebody asks for a sync. If the power goes, only some of the floating bytes have arrived. And perhaps there are zeros where the others should be.

The example `stops` plays an evening with 30 transactions, always three at the same time. It stops at every single byte, opens the house again, and looks what is there:

```text
                                                  stops told, lost  half  strange
first the disk, then the guest                    13980          0     0        0
first the guest, then the disk                    17580       3509     0        0
takes changes without an end                      13980          0 10050        0
does not look at the checksums                    13980          0     0     1944
```

The first line is the rule from above. There are 13,980 ways to fall. After each of them, everything is there that somebody was told, and nothing is there by half. The other three lines are the same program, and each time, one idea is left out:

- **Told, lost.** We have told the guest *yes* before the disk has answered. In 3,509 cases, nobody knows about it in the morning.
- **Half.** We take every change, also if its transaction has no end. Then there are deliveries without a bag, and bags without a delivery.
- **Strange.** We believe every line, and take zeros for a number. Now there are values that nobody has ever written.

### And the real one

The extension `pg_walinspect` shows us the log of PostgreSQL. This is what it writes for one delivery:

```text
the next one
    Heap         INSERT         73 bytes 
    Btree        INSERT_LEAF    64 bytes 
    Heap         HOT_UPDATE     71 bytes 
    Transaction  COMMIT         34 bytes 
    242 bytes
```

The row, its entry in the list, the bag, and the end. The very first delivery after a **checkpoint** has needed 19,487 bytes. At a checkpoint, all changed pages go to the disk, and the old part of the log is not needed any more. But a page has 8,192 bytes, and a disk writes [smaller pieces](https://www.postgresql.org/docs/19/wal-reliability.html). A fall can leave a page behind that is half old and half new. So whoever changes a page for the first time after a checkpoint puts the whole page into the log.

Now we let the real one fall, too. `crash.py` lets eight people write at the same time. In the middle of it, it kills all processes of the database, twenty times with each setting:

```text
synchronous_commit      told  lost  half  not told  open again
on                    19,923     0     0        10       0.1 s
off                   18,048 4,648     0         0       0.1 s
```

Look at the column *not told*. Ten times, the fall came after the answer of the disk, and before the answer to the guest. It has happened, and she does not know it. No database in the world can close this gap. Whoever gets no answer has to ask again, with the same number for the same wish (chapter [5.10](../part-05-software-design-and-construction/10-api-design.md)).

The second line is a switch. With `synchronous_commit = off`, PostgreSQL [does not wait for the disk](https://www.postgresql.org/docs/19/wal-async-commit.html). There are still no halves. But every fall has taken the last moment with it, and 4,648 promises were lost. For a line in a diary, this may be fine. One can choose it for every single transaction. For an umbrella, leave it on.

There is also a way to save time without breaking a promise. While the disk is busy with one sync, the lines of all others collect, and the next sync takes them along together. This is the **group commit** of chapter [6.1](01-the-backend-engineers-job.md). Our disk is so quick that it hardly matters: with 16 writers, two transactions share one sync. On a slow disk, it decides how many guests a house can serve (exercise 15).

We have to be honest here. To kill a program is not the same as a power cut. The computer has gone on, and has kept everything that it was given. Only our small disk has really lost its power. Whether yours tells the truth when it says *I have it*, is a question of chapter [4.3](../part-04-how-software-works/03-operating-systems.md).

***Who has to know?*** The disk, and before anybody else.

## [L4] Nobody writes over anything

Marta adds up all prices of the year, and this takes a while. In the middle of it, Rui changes one of the rows. Should she see the new value, or the old one? And does one of them have to wait for the other?

Many programs answer this with a lock: either Marta reads, or Rui writes. PostgreSQL has a better answer. Whoever changes a row does not write over it. He writes a new **version** of the row next to the old one. Marta goes on reading what was true when she began, and nobody has to wait. This is called **MVCC**, for *multiversion concurrency control*.

Now we also know why the hotel has moved from `(0,9)` to `(63,110)`, only because its address has changed. It was a new version, and there was no room left on the first page.

### Who sees which version?

Every transaction that changes something has a number. Every version carries two of them: who has written it, and who has replaced it. And whoever begins to read first takes a picture, a **snapshot**: which transactions had ended at this moment? Then, one rule is enough. In `small/src/versions.rs`, it looks like this:

```rust
    /// Has this happened, as far as I can see?
    fn sees(&self, me: Transaction, picture: &Snapshot, other: Transaction) -> bool {
        other == me || (picture.had_finished(other) && self.state(other) == State::Committed)
    }

    /// The one rule of this file: I see a version if I see its birth, and not its end.
    fn is_there(&self, me: Transaction, picture: &Snapshot, version: &Version) -> bool {
        self.sees(me, picture, version.born)
            && !version.gone.is_some_and(|gone| self.sees(me, picture, gone))
    }
```

This is also the reason why nothing has to be cleaned up after a `ROLLBACK`, or after a fall. The versions still stand on the page. But nobody sees the birth of something that was never committed.

In PostgreSQL, the two numbers are called `xmin` and `xmax`. Like `ctid`, they are there in every table. In `versions.py`, somebody begins to read, and then the hotel moves twice:

```text
after two changes, for everybody
       ctid  xmin  xmax  guest          badge  metres
    (0,101)   669     0      9  hotel-harbour    3200
for somebody who has begun before
     ctid  xmin  xmax  guest          badge  metres
    (0,9)   664   668      9  hotel-harbour    3000
what really stands on the page
    line  born  gone     next
       9   664   668  (0,100)
     100   668   669  (0,101)
     101   669     0  (0,101)
```

Three versions stand on the same page, and each of them points to the next one.

![Three versions of one row, and everybody sees exactly one of them. Three versions of the row of the hotel as bars over time. The first one says 3,000 metres, and ends when Rui writes 3,100. The second one ends when he writes 3,200. Marta has taken her picture before the first change, and sees the first version until she has ended. Nuno takes his picture after the second change, and sees the third one. The version in the middle, nobody can see any more. Source: versions.out](images/5-8-three-versions-of-one-row-and-everybody.png)

*Three versions of the row of the hotel as bars over time. The first one says 3,000 metres, and ends when Rui writes 3,100. The second one ends when he writes 3,200. Marta has taken her picture before the first change, and sees the first version until she has ended. Nuno takes his picture after the second change, and sees the third one. The version in the middle, nobody can see any more. Source: versions.out*

### Which list has to know?

A new version stands at a new place. So do all lists have to hear about it, even the list of the badges, although the badge is still the same?

PostgreSQL tries to avoid this. If the new version fits on the same page, and if no list has one of the changed columns, then the lists go on pointing to the old line. From there, one finds the new version. This is called [a **HOT** update](https://www.postgresql.org/docs/19/storage-hot.html), and we have already seen this word in the log, next to the bag of Rui. Let 1,000 guests move, 20 times:

```text
    only the two lists for the names    4,196 of 20,000: no list has to know
    and every page has some room       20,000 of 20,000: no list has to know
    but there is a list by metres           0 of 20,000: no list has to know
```

So if many rows of a table change again and again, leave some room on every page (`fillfactor = 80`). And think twice before you make a list by a column that changes all the time.

### Who cleans up?

Old versions need room. Once nobody can see them any more, they are rubbish. From time to time, a worker called *autovacuum* goes through the tables, and runs `VACUUM`. It makes the places of old versions free for new ones.

But when does nobody see them any more? PostgreSQL asks who is reading the oldest picture. Everything that was replaced after it has to stay. So one single sleeper is enough, and nothing can be cleaned up any more, in no table of this database. In `versions.py`, all 10,000 guests move again and again, and somebody cleans up after each time. The third column shows the same evening, but at its beginning, somebody has started to read, and has not ended yet:

```text
 moves   pages  with an old reader  looks for one guest
     0      64                  64                    3
    10     128                 701                   13
    20     128                1338                   23
    30     128                1975                   34
    40     128                2612                   44
    50     128                3249                   54
the reader has gone, and VACUUM: 3249 pages, 3172 of them are empty
REPACK: 64 pages
```

The table has become 50 times as large. To find one single guest, one has to look at 54 pages instead of 3. This is called **bloat**. After the reader has gone, `VACUUM` finds 3,172 pages that nobody needs. But it only makes them free, and they stay where they are. To give them back, the table has to be built anew. Since version 19, there is [the command `REPACK`](https://www.postgresql.org/docs/19/sql-repack.html) for this, and with the word `CONCURRENTLY`, all others can go on working meanwhile.

So the most dangerous guest of a database is not somebody who works a lot. It is somebody who has begun something, and then falls asleep. The setting `idle_in_transaction_session_timeout` sends him home.

***Who has to know*** the old version? Everybody whose picture is older than the change, and after him, nobody.

## [L4] In which order has it happened?

Reading never waits. This sounds as if all problems were solved. But most programs look first, and then they act: *is it still free? Then it is mine.* Between the look and the act, there is a moment. And in this moment, somebody else can do the same.

![Both look first, and then both act. Do they change the same row, or two different ones? Two scenes with Rui and Inês. On the left, both read 100 from the same box. Rui writes 130, and then Inês writes 150, so his 30 are lost. On the right, both of them see that two people are on duty, and both go home. Each one has changed only his own row, and in the end, nobody is on duty](images/5-9-both-look-first-and-then-both-act.png)

*Two scenes with Rui and Inês. On the left, both read 100 from the same box. Rui writes 130, and then Inês writes 150, so his 30 are lost. On the right, both of them see that two people are on duty, and both go home. Each one has changed only his own row, and in the end, nobody is on duty*

What does *wrong* mean here? There is an exact answer. Let everybody come one after the other, in every possible order. What comes out then is right. If they work at the same time, the result is only right if it could also have come out of one of these orders. Then it is called **serializable**. Nobody asks which order it was. There only has to be one.

### Three levels

How much PostgreSQL protects us from the others is called the **isolation level**. SQL has four of them, and [in PostgreSQL, three are really different](https://www.postgresql.org/docs/19/transaction-iso.html):

| Level | Which picture do I see? | And if somebody has changed the same row? |
| --- | --- | --- |
| `READ COMMITTED`, if we say nothing | A new one for every question | I wait until he has ended, and go on with his version |
| `REPEATABLE READ` | One for the whole transaction | I wait, and then I am refused |
| `SERIALIZABLE` | One for the whole transaction | The same. And PostgreSQL also remembers who has looked at what |

On all of them, nobody ever sees something that is not committed. In research, the second level has [a name of its own](https://arxiv.org/abs/cs/0701157), **snapshot isolation**.

### All orders

How good are the three levels? We could look for bad examples. It is better to try everything. In `orders.txt`, there are seven small scenes, in a language that people can read, too:

```text
two bring money
    1=100
    Rui: x=read 1 | write 1 x+30
    Inês: x=read 1 | write 1 x+50
```

Together with the commit, each of them has three steps, and nobody can overtake himself. This makes 20 orders. In the largest scene, with three people, there are 560. We play every one of them on every level, and compare the result with the ones that are right. Whoever is refused begins again when all others have gone. Our small database has played it, and then PostgreSQL:

```text
                                             orders   ReadCommitted  RepeatableRead  Serializable
                                                       wrong  again  wrong  again  wrong  again
two bring money                                  20       18      0      0     18      0     18
two bring money, in one statement                 6        0      0      0      4      0      4
somebody counts while money moves                20        3      0      0      0      0      0
one of them has to stay on duty                  20       18      0     18      0      0     18
a bag has room for two things                    20       18      0     18      0      0     18
each of them holds what the other one needs      20        0     12      0     18      0     18
the sum of the day                              560       20      0     27      0      0    359
```

On the first two levels, there are 1,332 plays. Both databases agree about every single one: what is in the boxes in the end, who had to wait, and who was refused. A test compares them line by line. So if we want to understand the large one, we may look into the small one.

What does the table say?

1. **Look, then write: 18 of 20 are wrong.** This is no rare accident. Only two orders are right, and in these, one of them comes after the other. As soon as they overlap, somebody’s money is gone. This is called a **lost update**.
2. **In one statement: 0.** `UPDATE boxes SET value = value + 30` looks and writes at once. Whoever comes second waits, and adds his money to the new value. This is the best cure, and it costs nothing.
3. **Somebody counts while money moves: 3 of 20.** Marta looks into one box, then money moves, and then she looks into the other box. She has counted the same 50 twice. From the second level on, she has one picture for both looks.
4. **On duty, and the bag: 18 of 20, and also on the second level.** Both look at something, and then each of them changes *another* row. This is called **write skew**. In real life, it hides behind sentences like *at most three for each guest*, or *the room is free from Monday to Friday*.
5. **The sum of the day: the higher level is worse.** Rui looks which day is open, to write a payment into it. Oscar closes this day. Marta sees that it is closed, and adds it up. And then comes the payment of Rui, into a day that has already been added up. Marta has only read, and still, without her, everything would be right. Even researchers were surprised by this, [in 2004](https://sigmodrecord.org/?p=5164). An older picture is no help here, and so the second level goes wrong more often than the first one.
6. **The highest level: 0 everywhere.**

### How does the highest level do this?

It also remembers what everybody has *looked at*. If Rui has looked at something, and Inês has changed it without his knowing, then he has to stand before her in every possible order. One such pair does no harm. But if somebody stands in the middle, with one person before him and one after him, then he can be a part of a circle. And in a circle, nobody is the first one. In our small database, this is the rule:

```rust
        self.life(first).somebody_after = true;
        self.life(second).somebody_before = true;
        for who in both {
            let life = &self.lives[who as usize];
            if life.is_in_the_middle() && (who == me || life.state == State::Committed) {
                return self.refuse(me, Why::NoOrder);
            }
        }
```

This is called **serializable snapshot isolation**. PostgreSQL [was the first one to bring it into a real database](https://arxiv.org/abs/1208.4179), in 2011. Nobody waits for it. But it is careful, and refuses somebody before it can be sure. For the sum of the day, our small database refuses 27 orders, and these are exactly the ones that would go wrong. PostgreSQL refuses 359. It often remembers whole pages, and not single rows, and our tiny table fits on one page. With large tables and good lists, this becomes much better.

### Whoever can be refused has to begin again

This is the price of both higher levels. The program has to understand this *no*, and do everything again. Not the last statement, but everything from the first look on, because it was the look that is out of date. From `promise.py`:

```python
def begin_again(line: Line, level: str, deed: Callable[[], bool]) -> tuple[bool, int]:
    """If somebody was faster, we do everything again, from the first look on. How often?"""
    for tries in count():
        try:
            with line.transaction():
                line.execute(f"SET TRANSACTION ISOLATION LEVEL {level}".encode())
                return deed(), tries
        except SerializationFailure, DeadlockDetected:
            continue
    raise AssertionError("nobody can come here")
```

Which level is the right one?

- **A report that asks several questions:** `REPEATABLE READ`, and say that it is `READ ONLY`. Then all numbers fit together, and it is never refused.
- **Rules about several rows, and it matters:** `SERIALIZABLE`. But everybody has to take part who touches these rows, or it cannot protect them.
- **Everything else:** `READ COMMITTED`, as nearly everybody does. Then you have to look after every *look, then act* yourself. The next section shows how.

***Who has to know*** what I have looked at? On the highest level, the database. On all others, you.

## [L4] Who holds what?

Now we come to the umbrella. In chapter [6.1](01-the-backend-engineers-job.md), two servers have said yes. In `promise.py`, eight servers get the same wish at the same moment, for 1,000 things, one after the other. Only one of the eight may say yes. First, they do it like most programs:

```python
def ask_then_write(line: Line, thing: int, server: int) -> bool:
    """Is there already a note about it? If not, we write one."""
    asked = line.execute("SELECT FROM notes WHERE thing = %s", [thing])
    if asked.fetchone() is not None:
        return False
    line.execute("INSERT INTO notes VALUES (%s, %s)", [thing, server])
    return True
```

```text
1,000 things, 8 servers want each  one yes  more  none  again     ms
ask, then write                          4   996     0      0   3.01
the same, REPEATABLE READ                6   994     0      0   3.10
the same, SERIALIZABLE                1000     0     0  5,114   4.21
hold it: FOR UPDATE                   1000     0     0      0   6.71
one statement: UPDATE ... WHERE       1000     0     0      0   3.18
a key: INSERT ... ON CONFLICT         1000     0     0      0   1.69
```

Look at the first line. 996 of 1,000 umbrellas were promised more than once, although every server has put its look and its note into one transaction. A transaction keeps together what *one* person does. It does not keep the others away.

The last four lines are right, and each of them is another cure:

- **Begin again.** On the highest level, PostgreSQL notices it, and somebody has to begin again. For 1,000 things, this has happened 5,114 times.
- **Hold it.** `SELECT ... FOR UPDATE` takes the row into the hand. This is a **lock**. Whoever comes later waits until the first one has ended, and only then he looks.
- **One statement.** The question and the change are one and the same thing, and nobody can come between them.
- **A key.** The table itself does not allow a second row with the same name.

```python
def one_statement(line: Line, thing: int, server: int) -> bool:
    """Question and change are one and the same statement."""
    mine = "UPDATE things SET promised_by = %s WHERE thing = %s AND promised_by IS NULL"
    return line.execute(mine, [server, thing]).rowcount == 1


def a_key(line: Line, thing: int, server: int) -> bool:
    """The table itself does not allow a second one."""
    mine = "INSERT INTO promises VALUES (%s, %s) ON CONFLICT DO NOTHING"
    return line.execute(mine, [thing, server]).rowcount == 1
```

The key is the fastest one here, and also the safest. The other three only help if every program knows about them. The key belongs to the table. It also protects us from the program that somebody will write next year. This is why `thing` is the primary key of our real `deliveries`.

### Everybody waits for somebody else

Rui takes money from box 1, and wants to put it into box 2. Inês takes some from box 2, and wants to put it into box 1. Now each of them holds what the other one needs, and both would wait for ever. This is a **deadlock** (chapter [4.5](../part-04-how-software-works/05-concurrency.md)). In our table of all orders, it was the sixth scene, and in 12 of 20 orders, somebody was sent home.

How does the database find it? Whoever has to wait goes along the chain: for whom does he wait, and for whom does this one wait? If the chain comes back to him, there is a circle. Our small database looks at once. PostgreSQL waits for a second first (`deadlock_timeout`), because most waits are over by then.

The cure is an order for everybody. If both of them take box 1 first, and then box 2, no circle can arise. Exercise 9 plays it: 0 of 20.

### A change that closes the door

A lock on a row only disturbs somebody who wants to change the same row. But there are also locks for whole tables. The strongest one keeps everybody out, even the readers, and `ALTER TABLE` [needs it](https://www.postgresql.org/docs/19/explicit-locking.html), for example to add a column. This only takes a moment. What can go wrong?

![One change waits at the door, and behind it waits everybody else. The longest wait of the guests who came in each tenth of a second. As long as somebody only reads, nobody waits. At 0.3 seconds, a change wants the whole table, and has to wait for the reader. From now on, every guest waits behind it, the first ones 911 milliseconds long. If the change gives up after 20 milliseconds, and tries it again later, no guest waits longer than 22 milliseconds. Source: waiting.out](images/5-10-one-change-waits-at-the-door-and.png)

*The longest wait of the guests who came in each tenth of a second. As long as somebody only reads, nobody waits. At 0.3 seconds, a change wants the whole table, and has to wait for the reader. From now on, every guest waits behind it, the first ones 911 milliseconds long. If the change gives up after 20 milliseconds, and tries it again later, no guest waits longer than 22 milliseconds. Source: waiting.out*

Marta reads the table for one second, and disturbs nobody. Then Oscar wants to add a column. He needs the table for himself, so he waits for Marta. And here is the trap: whoever comes now has to wait *behind Oscar*, although he would get along with Marta very well. 83 of 150 guests have waited longer than a tenth of a second. If the report of Marta takes ten minutes, our house is closed for ten minutes.

The cure is one line in front of the change:

```python
        line.execute("SET lock_timeout = '20ms'")
```

Oscar gives up after 20 milliseconds, lets the others pass, and tries it again a little later. Now, no guest waits longer than 22 milliseconds. Do this for every change of a table in a house that is open. We shall need it again in chapter [6.6](06-data-access-in-rust.md), when we talk about migrations.

***Who has to know*** that I am changing something? For a row, only those who want to change the same one. For a table, everybody.

## [L4] Number 3 is here before number 2

In chapter [6.4](04-rest-and-grpc-apis-in-rust.md), the program of the hotel has a bookmark. It asks again and again for *everything with a larger number than last time*. Our office was careful with these numbers. Now the database hands them out, from a **sequence**. And a sequence [waits for nobody](https://www.postgresql.org/docs/19/transaction-iso.html). Somebody gets his number when he begins to write. All others can see it only when he has committed:

```text
Rui gets number 2
Inês gets number 3 and ends
Nuno sees [1, 3] and his bookmark is 3
Rui ends. Is there anything after 3? []
```

Number 2 is there now, but Nuno will never ask for it. Could he watch out for gaps? This does not help either. A gap can stay for ever, because somebody has taken a number, and then changed his mind.

This is not rare. In `gap.py`, eight people write 4,000 pieces of news, and somebody asks for new ones all the time:

```text
    larger number             3985 seen,   15 never
    nobody older is writing   4000 seen,    0 never
```

The second line is the cure. Every row also says which transaction has written it. And the question ends where the oldest transaction begins that is still open:

```sql
SELECT number, written::text::bigint FROM news
WHERE (written, number) > (%s::text::xid8, %s)
  AND written < pg_snapshot_xmin(pg_current_snapshot())
ORDER BY written, number
```

Below this border, nothing new can come any more. This is the rule from chapter [6.4](04-rest-and-grpc-apis-in-rust.md): *only as far as there is no gap*. But now, the database knows where this is. The price is the same, too. If one single person falls asleep in his transaction, all news have to wait for him.

***Who has to know*** that number 2 is still missing? Everybody who reads with a bookmark. In chapter 6.12, we shall find another way. There, the database reads us its own log, and in the log, everything stands in the order in which it was committed.

## [L4] In practice

### The new shelf of Rides

Clara and Oscar write down what they have decided:

| Question | Decision | Because |
| --- | --- | --- |
| Where do the facts stand? | In five tables, and each fact once | The hotel moves, and one row has to know |
| What are the rows called? | Numbers. UUIDs of version 7 only where several servers make names themselves | New names go to the end of every list |
| Which lists are there? | The ones for the keys, *rides by guest and ride*, and *things by ride* | Every other list needs a question first |
| Which level do we use? | `READ COMMITTED`. And whatever may happen only once gets a key | 996 of 1,000 umbrellas |
| And the reports of Marta? | `REPEATABLE READ`, `READ ONLY` | All of her numbers fit together |
| Who may take how long? | Nobody may work, wait or sleep for ever | One sleeper is enough to stop the cleaning |

The last line stands in `busy.sql`:

```sql
ALTER ROLE rides SET statement_timeout = '5s';
ALTER ROLE rides SET lock_timeout = '2s';
ALTER ROLE rides SET idle_in_transaction_session_timeout = '10s';
```

Our house in Rust moves to this shelf in chapter [6.6](06-data-access-in-rust.md).

### If something is slow

1. **Which question is it?** Do not guess. The extension `pg_stat_statements` adds up what each question has cost. In our small test, one single question has cost more than 200 others:

```text
 calls | ms | rows |                  question                   
-------+----+------+---------------------------------------------
     1 | 35 |    1 | SELECT count(*) FROM rides WHERE guest = $1
   200 |  1 |  200 | SELECT * FROM guests WHERE guest = $1
```

2. **What does its plan say?** Look for the most looks, for guesses that are far from the truth, and for rows that are thrown away.
3. **Does it work, or does it wait?** `pg_stat_activity` shows for every line what it is waiting for, and `pg_blocking_pids` for whom.
4. **Is the table full of old versions?** `pg_stat_user_tables` counts them. Then look for whoever has the oldest picture.
5. **Is it one question, or are there a thousand?** Often, every single one is fast. Chapter [6.6](06-data-access-in-rust.md) calls this the N+1 problem.

### What goes wrong

| What one sees | What is behind it | What helps |
| --- | --- | --- |
| Something is promised twice, but only on busy days | Somebody looks, and then acts | A key, or one single statement |
| A question was fast for a year, and is slow since this morning | The guess has tipped over, and PostgreSQL takes another way | `EXPLAIN (ANALYZE)`, then `ANALYZE`, or a better list |
| Deleting a hundred guests takes seconds | A reference has no list by itself. For each guest, somebody walks along all rides. In our test, this took 3,370 milliseconds, and with a list, 3 | A list by the column that points somewhere |
| Somebody adds a column, and the whole house stands still | The change waits behind a long reader, and everybody else waits behind the change | `lock_timeout`, and try it again |
| A table grows and grows, although nothing is added | Somebody sleeps in the middle of a transaction | The last of the three lines in `busy.sql`. It sends him home |
| *could not serialize access* in the log | This is no mistake. Somebody was faster | Begin again, from the first look on |
| *too many clients already* | Every line to PostgreSQL is a process of its own | A few lines for all, in a pool (chapter [6.6](06-data-access-in-rust.md)) |
| There is a list, and nobody uses it | It is a list by `badge`, and the question asks for `lower(badge)` | A list by the expression |
| Writing becomes slower every year | Lists that somebody has made *to be on the safe side* | `pg_stat_user_indexes`, and away with them |
| A program with a bookmark misses something now and then | Numbers are handed out before the commit | Stop before the oldest one who is still writing |

### This really happens

In 2017, two researchers from Stanford [looked at twelve programs for online shops](https://blog.acolyer.org/2017/08/07/acidrain-concurrency-related-attacks-on-database-backed-web-applications/), which were running on more than two million websites. They only asked one thing: what happens if two requests come at the same moment? They found 22 serious mistakes. One could spend the same gift card more than once, or buy what was not there any more. Behind them was the same thing as in our scenes: somebody looks first, and then he acts.

Another group has collected [93 mistakes of this kind](https://par.nsf.gov/servlets/purl/10431671) from 46 real programs, and looked how people have repaired them. The most frequent cure was *hold it*, with `SELECT ... FOR UPDATE`, in 22 cases. In 11 cases, somebody has built a lock of his own, and in 8, a key was the answer. A higher level was chosen only 7 times.

## [L4] Guarantees and limits

### What the database promises

| The promise | When is it true? |
| --- | --- |
| What somebody was told is stored | If `synchronous_commit` and `fsync` are on, and if the disk tells the truth |
| A transaction happens as a whole, or not at all | Always |
| Nobody sees what is not committed | Always, except for the numbers of a sequence |
| A key stands there only once, and a reference points to something | Always, on every level |
| All questions of one transaction fit together | From `REPEATABLE READ` on |
| It is as if everybody had come one after the other | On `SERIALIZABLE`, if everybody takes part, and [not on a copy](https://www.postgresql.org/docs/19/mvcc-caveats.html) of the database |
| The same question gets the same rows, no matter which way was taken | Always. But their order can be another one, as long as there is no `ORDER BY` |

### What it does not promise

- **How long it takes.** A plan can change overnight, although nobody has touched the question.
- **That your guest knows it.** Between the disk and the guest, there is a gap, and only the guest can close it, by asking again.
- **That it protects you from yourself.** If somebody forgets the `WHERE` behind a `DELETE`, all rows are gone, and this is stored with all promises. Against this, only a copy in another place helps, and only if you have tried out how to bring it back.
- **That two databases agree.** A transaction ends at the wall of its house. Our bank is not in it. This is what chapters 6.11 and 6.12 are about.

### And our own numbers

- **1,332 plays are all orders of seven scenes, on two levels. They are not all scenes.** With two tables, or with four people, other things can happen.
- **Our small database is there to understand the large one.** It keeps everything in memory, only one person can touch it at a time, and nobody has ever woken up at night because of it. PostgreSQL has had thirty years of such nights.
- **All times come from one small computer, and all pages were in its memory.** If your tables are larger than your memory, do not look at our milliseconds. Look at the pages.
- **We have killed programs, and no computers.** Only the small disk of `log.rs` has really lost its power.

## [L5] What is still open

### How many rows will come?

In 2015, researchers from Munich and Amsterdam [asked a simple question](https://ir.cwi.nl/pub/24379/24379D.pdf): how good are planners, really? They did not take invented data. They took a real collection of facts about films, where everything has to do with everything else, and compared the guesses of several databases with the truth. All of them were wrong, and often by far. Ten years later, [they have looked back](https://ir.cwi.nl/pub/35880). A wrong guess about the number of rows is still the most important reason for a bad plan, more than everything else in a planner.

Since then, many people have tried to let models learn these guesses. This helps in some tests, but it is not solved. In [a harder test from 2025](https://arxiv.org/html/2507.07471v1), old and learned planners needed up to eleven times as long as the best possible plan.

Our question about the hotel and the harbour shows why this is so hard. That the hotel stands at the harbour is written in no table.

### Who tests the promise?

`SERIALIZABLE` has been in PostgreSQL since 2011. In 2020, the tester Kyle Kingsbury [did what we have done](https://jepsen.io/analyses/postgresql-12.3), but on a much larger scale. His program plays transactions out of dice, and then looks for circles in the answers. It found some, in every version that was still alive. Nobody had noticed it for nine years. Somebody was blamed for a change that another one had made, and this was repaired in the same summer.

In 2025, he looked at a service in the cloud that runs PostgreSQL [with copies on other computers](https://jepsen.io/analyses/amazon-rds-for-postgresql-17.4). Now, two readers on two computers could see two changes in different orders. The company [has explained the reason](https://aws.amazon.com/blogs/database/understanding-transaction-visibility-in-postgresql-clusters-with-read-replicas). On the first computer, the order in which others can see something is not always the order in which it stands in the log. A copy only knows the log. Each of them is right by itself, and together, they do not fit.

Both cases ask the same question about our `orders.txt`: who finds the scenes that nobody has thought of? In 2026, a group has shown [a program called Isolde](https://arxiv.org/abs/2604.00159) that invents them. It looks for the smallest scene that one level allows, and another one forbids. All by itself, it has also found the surprise of 2004, our *sum of the day*.

### Where should the old versions stand?

PostgreSQL leaves them in the table, and cleans up later. Others, like Oracle and MySQL, write over the row, and put the old version aside, into a log of its own. Then the table does not grow, and no list has to hear about a new place. But an old reader has to walk back through this log, step by step, and a `ROLLBACK` is real work.

Perhaps PostgreSQL will be able to do both one day. Since October 2026, [OrioleDB](https://supabase.com/blog/orioledb-public-beta), a storage that works in the second way, is open for everybody to try. And in September, somebody has sent [a proposal for PostgreSQL itself](https://www.postgresql.org/message-id/arqXLBgCg9oZWldi@floki) to the developers.

### If you want to go on yourself

- Write a program that invents new scenes for `orders.txt`, and let it play them on both databases. Where do they disagree?
- For the sum of the day, our small database refuses 27 orders, and PostgreSQL 359. Which part of this is the price for remembering pages and not rows, and which part comes from other shortcuts?
- Let the planner write down how wrong it was, and learn from it the next time. What can go wrong with this?

***Where does it stand, and who has to know?*** For one computer, this is nearly answered. As soon as there is a second one, the question begins anew. Part VIII is about this.

## Summary

- A name is not a place. A row has a key, and only the database knows where it stands. So it can move, and nobody else has to hear about it.
- Say what you want, and not how to find it. A question in SQL is a formula, and the database may write it anew and choose another way every day.
- Every fact stands in one place. Write down the rules, look for the ones that do not begin with a key, and cut there. Ask of every value that stands there twice: ***who has to know, if it changes?***
- A B-tree finds one name in a million with three pages, and the row with a fourth. The price for this is paid by whoever writes.
- In a list with several columns, the order decides. First comes what the question knows exactly, and then what it sorts by.
- The planner guesses before it looks. If something is slow, compare its guess with the truth.
- First the log, then the guest. What has an end in the log has happened. What has no end has never happened.
- Nobody writes over anything. So readers and writers do not wait for each other. But one single sleeper keeps all old versions alive.
- A transaction keeps together what one person does. It does not keep the others away. *Look, then write* was wrong in 18 of 20 orders. The best protection is a key.
- A change of a table waits behind the longest reader, and everybody else waits behind the change. Let it give up, and try again.
- Numbers are handed out before the commit. Whoever reads with a bookmark has to stop before the oldest one who is still writing.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Relation**, table | A set of rows with the same columns |
| **Primary key** | The name of a row. It belongs to one row only, and never changes |
| **Foreign key**, reference | A name that points to a row in another table. The row has to be there |
| **Functional dependency** | Whoever knows the ride also knows the guest |
| **Normal form** (BCNF) | Every row tells something about its key, and about nothing else |
| **Index** | A list that knows for every name where its row stands |
| **Covering index** | A list that already carries the whole answer. Then, an *index-only scan* is enough |
| **Sequential scan**, **bitmap scan** | The walk along the whole table, or a visit to all pages that are needed, each of them once |
| **Planner** | It chooses the way, and guesses how many rows will come |
| **Transaction** | A handful of changes. All of them happen, or none |
| **WAL** | The log. Every change stands there before anybody hears about it |
| **Checkpoint** | All changed pages go to the disk, and the old part of the log is not needed any more |
| **MVCC** | A change makes a new version of a row, and the old one stays |
| **Snapshot** | Which transactions had ended when I took my picture? |
| **HOT update** | The new version stands on the same page, and no list has to hear about it |
| **VACUUM**, **bloat** | Somebody takes away old versions. If he cannot, the table grows |
| **Isolation level** | How much we are protected from the others |
| **Serializable** | The result could also have come out if everybody had come one after the other |
| **Lost update** | Two people change the same row, and one of the changes is gone |
| **Write skew** | Two people look at the same thing, and then change two different rows |
| **Lock** | Whoever comes later has to wait |
| **Deadlock** | Everybody waits for somebody else, in a circle |
| **Sequence** | It hands out numbers, and waits for nobody |

## Exercises

1. **L2.** A small library has one long list: book, title, author, reader, phone of the reader, day. Every row says who has borrowed what. What happens if a reader gets a new phone? What happens if the last book of a reader comes back? Draw better tables.
2. **L2.** Who has forgotten the most things in the whole year? Write the question, and ask it in `psql`.
3. **L2.** The hotel stood at `(0,9)`, and after its change at `(63,110)`. Now somebody runs `REPACK guests USING INDEX guests_pkey`, which builds the table anew, in the order of its keys. Where does the hotel stand now? And who has to know?
4. **L3.** With the rules from Clara’s list, what does somebody know in the end who knows *ride* and *courier*? Do it by hand.
5. **L3.** A courier only works in one district. In every district, a guest always gets the same courier. So there are two rules: *guest, district → courier*, and *courier → district*. Which keys does the table (guest, district, courier) have? What does `split` do with it, and what is lost?
6. **L3.** How high is the tree for a thousand million names?
7. **L3.** Somebody often asks for the rides from the harbour in the last week of the year. Three lists are possible: `(day)`, `(day, district)` and `(district, day)`. Guess how many pages each of them needs.
8. **L3.** Of 18,000 deliveries, 50 have no courier yet. The office asks for these 50 every second. Which list would you make?
9. **L4.** Write two scenes for `orders.txt`. In the first one, two people carry money between two boxes, but both of them take box 1 first. In the second one, two people put in a new box with the same number. What will the table say?
10. **L4.** One of them has to stay on duty, and we want to stay on `READ COMMITTED`. Oscar has an idea: there is a third box, and everybody has to change it before he goes. Does it matter whether one does this first, or in the end?
11. **L4.** Three people have fallen asleep in the middle of a transaction. The first one has read something on `READ COMMITTED`. The second one has written one row, also on `READ COMMITTED`. The third one has read something on `REPEATABLE READ`. Who of them keeps old versions alive?
12. **L4.** Eight workers take the next open job from a table, with `SELECT ... LIMIT 1 FOR UPDATE`. Each job needs two milliseconds. Why are eight of them not faster than one? Which two words help?
13. **L4.** The example `stops` lets the power go at every byte. Which mistakes would it still not find?
14. **L4.** Ten times, the house fell after the answer of the disk, and before the answer to the guest. What does Ana’s phone have to do? And what does the database need for this?
15. **L4.** On our computer, one writer alone manages some 7,000 transactions a second. Another disk needs 5 milliseconds for every sync. How many can one writer do there? And how many can 64 writers do?
16. **L5.** Look at the sum of the day. Who has not seen what? Draw the pairs, and find the circle. Then find a cure that works on `READ COMMITTED`.

### Answer sketches

1. If the phone changes, every open loan of this reader has to change. If the last book comes back, nobody knows the reader any more. Better are books (book, title, author), readers (reader, phone) and loans (book, reader, day), where *book* is the key of the loans, as long as a book can only be with one person.
2. The hotel, with 148 things in 3,544 rides. The next two guests have 116 and 94. The question is in `more.sql`: a `GROUP BY` with `count(thing)`, sorted by it, and `LIMIT 3`.
3. At `(0,9)` again, because it is the ninth guest. The lists of this table have to know it, and `REPACK` builds them anew at the same time. The rides do not have to know anything.
4. ride and courier, then guest, then metres and phone. *thing* and *what* are missing, so this is no key.
5. The keys are (guest, district) and (guest, courier). `split` makes (courier, district) and (guest, courier). Now every rule in each table begins with a key, but the rule *guest, district → courier* stands in none of them any more. Nobody notices if a guest gets two couriers in the same district. The third normal form lets the table stay as it is, because *district* is a part of a key. Here, this is the better choice.
6. Four steps: 2,732,241 leaves, 9,587 pages above them, then 34, and then the root.
7. 140, 10 and 5. In the first list, all rides of this week stand next to each other, and for each of them, one has to look into the table. The second one also has the district, so nobody goes to the table, but one walks through the whole week. In the third one, the rides from the harbour stand next to each other, and in them the days.
8. A list that only holds the open ones: `CREATE INDEX open ON deliveries (thing) WHERE courier IS NULL`. It has 2 pages, and a list of all deliveries has 62. Nobody has to write into it when a delivery with a courier changes.
9. In the first scene, nothing goes wrong on `READ COMMITTED`, and nobody has to begin again. On the two higher levels, 18 of 20 have to, because the second one meets a row that has changed after his picture. In the second scene, the second one always gets a *no*, on every level. The key does this, and not the level. Both scenes are in `orders.exercises.txt`.
10. It matters a lot. If they change the third box first, 0 of 70 orders are wrong. The second one waits there, and looks only when the first one has ended. If they change it in the end, 68 of 70 are wrong. They still wait for each other, but both have already looked. So first take the lock, and then look.
11. The second and the third one. On `READ COMMITTED`, the picture is thrown away after each question. But whoever has written has a number, and as long as it is open, nothing that is younger can be cleaned up. In `exercises.py`, 10,000 old versions stay for each of these two, and none for the first one.
12. All eight want the same first row, and seven of them wait for it. With `FOR UPDATE SKIP LOCKED`, everybody takes the first row that nobody holds. For 400 jobs, this needs 221 milliseconds instead of 1,260.
13. A disk that says *I have it*, although this is not true. Bytes that arrive in another order, so that the end is there and the middle is not. (Our checksum would notice many of these, but we have not tried it.) And damage in a part of the log that was already there for a long time.
14. The phone asks again, with the same number for the same wish. The database needs a table for these numbers, with a primary key, and it has to write the number in the same transaction as the delivery. Then the second try finds it, and gives the same answer. If both were written one after the other, there would be a new gap between them.
15. One writer has to wait for his own sync each time: 200 a second. With 64 writers, all others collect while one sync is running, and the next sync takes all of them together. In the best case, this makes 64 for each sync, and 12,800 a second. This is what group commit is good for. On our disk, a sync is so short that only two of them share one.
16. Marta has not seen the payment of Rui, so she stands before him. Rui has not seen that Oscar has closed the day, so he stands before Oscar. And Marta has seen that the day is closed, so Oscar stands before her. This is the circle. The cure: whoever pays into a day takes a lock on this day before he looks, for example with `SELECT ... FOR SHARE`. Then Oscar can close it only when all payments have ended. In our language, `add 1 +0` does the same. There are 1,260 orders, and 0 of them are wrong.

## Interview questions

- **L2. What is a primary key?** The name of a row. It belongs to one row only, it is never empty, and it should never change. All other tables point to this name, and not to a place.
- **L2. Why do we normalize tables?** So that every fact stands in one place only. Otherwise, one change has to be made in many rows, something new cannot be written down, and a fact is lost together with another one. I keep a copy only on purpose, and then I know which of the two is the original.
- **L2. What does a transaction give you?** All of its changes happen, or none. After the commit, they stay. How much I am protected from other transactions is another question, and the level decides it.
- **L3. How does a B-tree find one row among a thousand million?** Every page holds some hundreds of names, so four steps are enough. The upper pages are nearly always in memory. In the end, there is one more page, for the row itself.
- **L3. There is an index on (guest, day). Which questions does it help?** All that know the guest, also together with a day or a range of days, and it can sort by day for each guest. A question that only knows the day gets little help. Since version 18, PostgreSQL can sometimes jump from guest to guest, but only if there are few of them.
- **L3. What is a covering index?** It already holds all columns that the question needs. Then, nobody has to go to the table. I pay for it with a larger index, and with every write.
- **L3. A question is slow. What do you do?** First, I look which question it really is, with `pg_stat_statements`. Then I read its plan with `EXPLAIN (ANALYZE)`: where are the most pages, where are the guess and the truth far apart, and what is thrown away? Often a better index is enough. I measure again afterwards.
- **L3. Nested loop, hash join or merge join?** A nested loop is good if there are few rows on one side, and an index on the other one. A hash join is good for two large tables and equal values. A merge join is good if both are already sorted.
- **L4. There is an index, but PostgreSQL does not use it. Why?** Perhaps the question wants too many rows. If they lie everywhere, one percent of the rows can already need most of the pages. Or the question asks for an expression that the index does not know. Or the statistics are old. Then the planner guesses wrong.
- **L4. What is MVCC, and what does it cost?** A change makes a new version, and the old one stays for whoever is still reading it. So readers and writers do not wait for each other. The price is the cleaning. One transaction that is open for hours keeps all old versions, and the tables grow.
- **L4. What are the levels in PostgreSQL?** On `READ COMMITTED`, every question sees a new picture. On `REPEATABLE READ`, there is one picture for the whole transaction, and I am refused if somebody has changed the same row. `SERIALIZABLE` also finds the cases in which people have looked at the same thing and changed different rows. On the two higher ones, my program has to be able to begin again.
- **L4. Two servers must not sell the same seat. How do you do this?** With a unique key on the seat, and `INSERT ... ON CONFLICT DO NOTHING`. Whoever has put in the row has the seat. A `SELECT` before the `INSERT` helps nobody, also not inside of a transaction.
- **L4. What is write skew?** Two people look at the same facts, and each of them then changes another row. Alone, each change is right, but together, they break a rule. For example, the last two doctors on duty both go home. Only `SERIALIZABLE` finds this, or a lock on something that both have to touch first.
- **L4. What happens if the database is killed in the middle of a transaction?** After the start, it reads its log from the last checkpoint on. What has a commit there is brought back, and everything else is never seen. A guest who got no answer has to ask again, because it could have happened.
- **L4. You have to add a column to a large table, and the service must not stop.** The change itself is quick, but it needs the whole table for a moment. So I set a short `lock_timeout`, and try it until it works. Before that, I look for transactions that are open for a long time.
- **L4. How do you avoid deadlocks?** Everybody takes the locks in the same order, for example by the number of the row, and holds them for a short time. And the program begins again if it still happens.
- **L5. How would you test whether a database is really serializable?** I let many small transactions run at the same time, whose answers show what they have seen. From this, I draw who has to stand before whom, and look for circles. If there is one, no order fits. I do this under load, and while computers fall over.

## Further reading

- **For everybody.** [Their Present Miserable State of Cremation](https://www.uky.edu/~kiernan/Bib10/ajp-pms.htm) by Andrew Prescott. It tells what happened to the books of Sir Robert Cotton in the fire, and in the hundred and fifty years after it. It is a long text, and better than many novels.
- **L2.** [The tutorial](https://www.postgresql.org/docs/19/tutorial.html) of the PostgreSQL documentation. It is short, and it begins with nothing.
- **L3.** [A Simple Guide to Five Normal Forms](https://mail.bkent.net/Doc/simple5.htm) by William Kent, 1982. Twelve pages, and hardly a formula.
- **L3.** [Use The Index, Luke](https://use-the-index-luke.com) by Markus Winand. A whole book on the web that is only about lists, for people who write programs.
- **L3.** [Using EXPLAIN](https://www.postgresql.org/docs/19/using-explain.html), from the documentation. Read it with one of your own plans next to it.
- **L4.** [Concurrency Control](https://www.postgresql.org/docs/19/mvcc.html), chapter 13 of the documentation. All levels and all locks, and one table that says who gets in the way of whom.
- **L4.** [PostgreSQL 14 Internals](https://postgrespro.com/community/books/internals) by Egor Rogov, free as a PDF. Pages, versions, the log, locks and plans, with many small experiments that you can repeat. Nearly all of it is still true.
- **L4.** [Designing Data-Intensive Applications](https://martin.kleppmann.com/2026/03/24/designing-data-intensive-applications-2e.html) by Martin Kleppmann and Chris Riccomini, second edition, 2026. Chapter 4 is about storage, and chapter 8 about transactions. If you only buy one book about data, take this one.
- **L4.** [Database Systems](https://15445.courses.cs.cmu.edu), the course of Carnegie Mellon University. Slides, videos, and exercises in which one builds a database.
- **L5.** [A Relational Model of Data for Large Shared Data Banks](https://doi.org/10.1145/362384.362685) by Edgar Codd, 1970. Eleven pages, and the first one is the best.
- **L5.** [A Critique of ANSI SQL Isolation Levels](https://arxiv.org/abs/cs/0701157) by Hal Berenson and others, 1995, and [Serializable Snapshot Isolation in PostgreSQL](https://arxiv.org/abs/1208.4179) by Dan Ports and Kevin Grittner, 2012. After our seven scenes, both are easy to read.
- **L5.** [The analyses of Jepsen](https://jepsen.io/analyses). Reports about what databases really do, compared with what they promise.

The fire of 1731 only touched the edges of *Beowulf*. But burnt parchment becomes brittle. For more than a hundred years, small pieces broke off whenever somebody opened the book, and there were letters on them. In the 1780s, two copies were made for a scholar from Iceland, Grímur Thorkelin, who was looking for old stories about the Danes. When somebody finally put every leaf into a frame, in 1845, much was gone. [More than 1,900 letters](https://www.uky.edu/~kiernan/Bib10/ajp-pms.htm) of the poem now stand only in these two copies.

So a part of *Beowulf* is still there because somebody took a picture before the change, and because nobody wrote over it.

On this evening, the program of the hotel asks our new shelf for the first time. The answer needs three milliseconds. 148 things, and nobody has ever asked for 78 of them. Nuno reads down the list. A red wallet from January 13. A yellow scarf, one day later.

“Why has nobody asked for them?”, asks Clara on the telephone.

“Perhaps nobody knows that they are here”, says Nuno. ***Who has to know?*** In this whole chapter, we have not thought of the people who have lost something. He has a long night in front of him, and a list of all his guests. He begins to dial.

The next morning, Clara opens the code of our house. The office still believes in its own shelf, a list in memory with one lock around it. The new room is ready, but there is no door to it yet. In chapter [6.6](06-data-access-in-rust.md), we build this door in Rust. It has a few lines that are always open, it checks our questions before anybody asks them, and one can change the tables while the guests come and go.

---

[Contents](../README.md) · [Part VI](README.md) · [← 6.4 REST and gRPC APIs in Rust](04-rest-and-grpc-apis-in-rust.md) · [6.6 Data access in Rust →](06-data-access-in-rust.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
