# 6.8 Caching

[Contents](../README.md) · [Part VI](README.md) · [← 6.7 Beyond relational](07-beyond-relational.md) · [6.9 Authentication and authorization →](09-authentication-and-authorization.md) · [Code](code/)

In October 2012, the research ship *Southern Surveyor* was on its way through the Coral Sea, between Australia and New Caledonia. The scientists on board wanted to know how the sea floor had come into being there. In front of them lay Sandy Island. It is 25 kilometres long and five wide, about as large as Manhattan. It stood in the data with which they worked, and in Google Earth, everybody could see it as a black spot. Only the chart beside the wheel knew nothing about it. There was water, and more than a thousand metres of it.

So they went and looked. Nobody saw a beach. The sounder said 1,300 metres. Half a year later, four of them wrote an obituary: [*Sandy Island (1876–2012)*](https://www.earthbyte.org/Resources/Pdf/Seton_etal_SandyIsland_EOS2013.pdf).

It had been a long life for an island that has never existed. In 1876, a whaling ship reported it. Perhaps the crew had made a mistake with the position, or they had seen a raft of pumice, a stone from volcanoes that swims. In 1908, it came onto a British chart, and other charts took it over. Whoever looked for it later found nothing. So somebody wrote two letters next to it: *ED*, existence doubtful. In 1974, the French office for sea charts took it out, and in 1985, the Australian one did the same.

With this, everything should have been fine. But nobody had told the others. When the old paper charts were turned into data, an American office made a list of all the coasts of the world, and the island came along. More and more maps took their coasts from this list. And then something happened that is really strange. Satellites measured the sea from above, and they seemed to confirm the island. But whoever makes a map from such measurements first has to cut out the land. And where is land? They all looked it up in the same list.

![One sighting, and for 136 years, everybody copies it. Four boxes in a row: a whaling ship sees the island in 1876, it is on a British chart in 1908, later on many charts, and at last in a list of all coasts, which was made from the charts. From this list, arrows lead to three maps: the sea floor from satellites, the temperature of the sea, and Google Earth. France takes the island out in 1974, and Australia in 1985, but no line leads from them to the list. Below: in October 2012, a ship finds 1,300 metres of water](images/8-1-one-sighting-and-for-136-years-everybody.png)

*Four boxes in a row: a whaling ship sees the island in 1876, it is on a British chart in 1908, later on many charts, and at last in a list of all coasts, which was made from the charts. From this list, arrows lead to three maps: the sea floor from satellites, the temperature of the sea, and Google Earth. France takes the island out in 1974, and Australia in 1985, but no line leads from them to the list. Below: in October 2012, a ship finds 1,300 metres of water*

In 2012, half a dozen maps agreed about an island that is not there. “The interdependencies of data sets on each other give errors wider reign”, the obituary says.

A chart is an answer that somebody has remembered. Nobody can measure the sea before every journey. So one ship goes and looks, and ten thousand others use its answer for a hundred years. This is one of the best ideas that people have ever had. It has a single weak point: the sea does not know who has a chart of it.

Since yesterday, there is something at Rides, too, that does not exist. It is a grey hat.

The page of the hotel asks our shelf every five seconds, and nearly always, nothing has changed. So Clara wrote twelve lines. Whoever asks for a page gets the same answer as before, if it is not older than a minute. The shelf became quiet at once, and for an hour, everybody was happy.

Then Ben called. Somebody from the hotel had left a grey hat in his car. Nuno typed it in, and looked at the page. There was no hat. He waited a moment, and looked again. There was still no hat. So he had probably made a mistake. He typed it in once more.

Now the hotel has lost two grey hats.

“Your page has lied to him”, says Oscar.

“It has not”, says Clara. “It was right. Fifty seconds ago.”

This is the question of this chapter: ***how old may this answer be, and who tells it when it is wrong?***

It has two halves, because there are two ways to live with a copy. We can throw it away after a while, no matter whether it is wrong. Or somebody tells it. The first way is simple, and always a little bit wrong. The second way is right, and it is so easy to get it wrong that whole companies have fallen over it.

First, we calculate whether it pays at all to remember something. Then we build a small memory by hand, and see who has to go when it is full. We talk to Redis from Rust, and learn how a hundred guests who hang up can give strange pages to 74,000 others. We play all 3,646 orders in which somebody reads while somebody else writes. And then it is January 1, eleven o’clock in the morning, and the whole town looks for its gloves. The tests of the last chapters look at our new house, too. They must not notice that it remembers anything.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself | Say for any answer whether it pays to remember it, for how long, and who would have to know when it changes |
| L3 | + Formal setup, a small room, Redis from Rust, how old may it be | Calculate hits and mistakes, build a cache by hand, talk to Redis over one line for everybody, and choose times that fit |
| L4 | + Who tells it, everybody at once, when the board falls, the other way round, in practice, guarantees and limits | Keep a cache right while others write, survive a stampede and an empty cache, and say what your guests can rely on |
| L5 | + A full room is a clock, and the best time | Calculate the hits of a cache before you build it, and find the time at which work and mistakes cost the least |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [6.6 Data access in Rust](06-data-access-in-rust.md) | The house of Rides, its shelf in PostgreSQL, ten lines and 300 ms of patience, the bell | L2 |
| [6.7 Beyond relational](07-beyond-relational.md) | Redis as a cloakroom, two shelves with one truth | L3 |
| [4.8 HTTP and the web](../part-04-how-software-works/08-http-and-the-web.md) | How a browser remembers a page, and what `max-age` and `private` mean | L3 |
| 6.2 Asynchronous Rust in depth | Tasks, and what happens when somebody hangs up in the middle | L3 |
| [6.5 Relational databases in depth](05-relational-databases-in-depth.md) | Transactions, and when a change is stored | L4 |
| [4.5 Concurrency](../part-04-how-software-works/05-concurrency.md) | Two people who do something at the same time, in every possible order | L4 |

The programs were run with Rust 1.100.1, Python 3.15.2, PostgreSQL 19.0 and Redis 8.12.2, on Linux, on a virtual machine with two cores. One library is new in our house: `redis` 1.8.5, the client for Rust.

## [L2] The big idea

### A note beside the telephone

“Until when can I pick up my umbrella tonight?” Nuno hears this twenty times a day. The first time, he goes to the back room and asks. Then he writes the answer on a small piece of paper, and puts it beside the telephone. From now on, he is quicker than anybody else in the house.

This is a **cache**: a place for answers that somebody may need again. The word comes from the French *cacher*, to hide. When IBM built the first computer with such a memory, its engineers wanted to call it *muffer*, and then *high-speed buffer*. It was the editor of a journal who [proposed the word cache](https://www.tuhs.org/pipermail/coff/2020-July/000766.html), and in 1968, it [stood in the title](https://www.andrew.cmu.edu/course/15-440-sp15/assets/READINGS/liptay1968.pdf).

We need five more words, and then we can talk about everything in this chapter:

- **Hit**: there is a note, and we use it. **Miss**: there is none, and somebody has to walk to the shelf.
- **Fresh**: the note says the same as the shelf. **Stale**: the shelf has changed in the meantime, and the note has not.
- **Invalidate**: to tell a note that it is wrong. We simply say that we *wipe* it.

### Two questions before the first note

In chapter [6.1](01-the-backend-engineers-job.md), we counted pieces of pie behind small glass doors. A piece that is made before only pays if somebody comes for it in time. With a note, it is the same, and there are the same two questions: how often does somebody ask, and how quickly does it get old? Here, a third one joins them: what happens if somebody gets an old answer?

| Somebody asks | How often? | It changes | If the answer is old | So we |
| --- | --- | --- | --- | --- |
| What does a kilometre cost? | At every ride | Once a year | We take the wrong price | Remember it, and somebody has to tell us |
| What has the hotel lost? | Every five seconds | A few times a week | Nuno types it in twice | Remember it, and somebody has to tell us |
| What lies on the shelf, in which district? | Many times a second | All the time | Nobody notices it | Remember it for a minute |
| What has Ana lost? | Twice a day | Nearly never | She does not find her umbrella | Do not need a note |
| Has the bank taken her money? | Once | Once | She pays twice | Always ask |

Look at Ana’s line. Her answer nearly never changes, so it would be perfect for a note. But nobody comes for it. **A note does not pay because the answer is slow. It pays because somebody asks again before it is old.**

### Five places

Where does the note lie? There are five places on the way from the guest to the shelf:

![Five places for a note, on the way from the guest to the shelf. Five boxes from left to right. Her phone, for one guest: nobody of us can wipe it. The CDN, for a whole region: we call, and others wipe it. Our own desk, for one house: each house wipes its own one. The board, for all houses: wiped once, gone for all. The database with its own memory: it wipes itself, and is always right. The last three belong to this chapter. Below, an arrow goes from left to right, to the shelf](images/8-2-five-places-for-a-note-on-the.png)

*Five boxes from left to right. Her phone, for one guest: nobody of us can wipe it. The CDN, for a whole region: we call, and others wipe it. Our own desk, for one house: each house wipes its own one. The board, for all houses: wiped once, gone for all. The database with its own memory: it wipes itself, and is always right. The last three belong to this chapter. Below, an arrow goes from left to right, to the shelf*

The nearer a note lies to the guest, the quicker she has it. And the nearer it lies to her, the harder it is for us to reach it when it is wrong. If something on our own desk is wrong, we wipe it. If it lies in the phones of ten thousand guests, nobody can. The first two places are those of chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md). This chapter is about the other three.

### Is it a note, or is it the truth?

There is a simple test. Throw it away. Is anything lost?

If nothing is lost, it was a copy, and we only have to walk once more. If something is lost, it was no cache, no matter in which program it lies. The six digits that let a guest in stand in Redis (chapter [6.7](07-beyond-relational.md)), but they are no copy of anything. If they are gone, she has to ask for new ones.

There is a second test, and it is much harder. Throw away all notes at the same moment. Is the house still standing? Many houses only learn the answer when it happens. We come back to it.

## [L2] See for yourself

A day has 86,400 seconds, so the page of the hotel asks 17,280 times. On this day, nine things change on it. The program `hotel.py` plays the whole day, and it needs nothing but Python. For each way, it counts how often somebody walks to the shelf, how many answers are wrong, and how old the oldest mistake is.

Before you start it, make a guess. How often is the page wrong if we remember it for one minute? And who walks less: somebody who looks again after an hour, or somebody who waits for a bell?

```bash
python3.15 hotel.py
```

```text
what the hotel has lost: 17,280 questions a day, and 9 changes
  we remember it             walks   wrong answers    oldest mistake
  not at all                17,280               0               0 s
  for 10 seconds             8,640               4               5 s
  for 1 minute               1,440              36              55 s
  for 10 minutes               144             420             482 s
  for 1 hour                    24           2,056           2,282 s
  until the bell rings          10               0               0 s
```

One minute saves 11 of 12 walks. It costs 36 wrong answers of 17,280, and one of them made Nuno type in a second hat. After an hour, we walk only 24 times, but then every eighth answer is wrong.

The last line is the best one in both columns. Somebody walks ten times: once in the morning, and once after each change. Nobody ever sees anything old. So why does not everybody wait for a bell?

### Another page

The same program looks at a second page: how many cars are free at the harbour? Here, something changes 20,000 times a day:

```text
how many cars are free at the harbour: 40,000 questions a day, and 20,000 changes
  we remember it             walks   wrong answers    oldest mistake
  not at all                40,000               0               0 s
  for 10 seconds             7,093          20,178              10 s
  for 1 minute               1,391          35,784              60 s
  for 10 minutes               144          39,635             599 s
  for 1 hour                    24          39,934           3,599 s
  until the bell rings      13,395               0               0 s
```

Now the bell rings all day long. Whoever wipes his note each time walks 13,395 times. With a clock and one minute, it is 1,391 times. Nearly every answer is wrong then. But it is wrong by one car or two, and never by more than a minute. For a guest who looks out of the window anyway, this is good enough.

![What rarely changes wants a bell. What changes all the time wants a clock. Two charts. To the right go the walks to the shelf in a day, and up the wrong answers. For the page of the hotel, a clock leads from 17,280 walks without a mistake to 24 walks with 12 wrong answers of 100. The bell stands in the best corner, with 10 walks and none. For the free cars, one minute means 1,391 walks and 89 wrong answers of 100, and the bell needs 13,395 walks. Source: hotel.out](images/8-3-what-rarely-changes-wants-a-bell-what.png)

*Two charts. To the right go the walks to the shelf in a day, and up the wrong answers. For the page of the hotel, a clock leads from 17,280 walks without a mistake to 24 walks with 12 wrong answers of 100. The bell stands in the best corner, with 10 walks and none. For the free cars, one minute means 1,391 walks and 89 wrong answers of 100, and the bell needs 13,395 walks. Source: hotel.out*

So the two ways count different things. **The clock counts how much time goes by, and it does not care whether anything has changed. The bell counts changes, and it does not care how much time goes by.** What rarely changes and has to be right wants a bell. What changes all the time and may be a little old wants a clock.

***How old may this answer be, and who tells it when it is wrong?*** For the page of the hotel, the answer is: not at all, and somebody has to ring. For the free cars, it is: one minute, and nobody.

## [L3] Formal setup

### One number decides

A note is good for *τ* seconds. How many questions come in this time? If *λ* questions come in a second, there are

```math
x = \lambda \tau
```

of them. The first question finds no note. Somebody walks, and writes one. Then *x* others come, and all of them find it. So of *x* + 1 questions, only one has to walk, and the **hit ratio** is

```math
h = \frac{x}{1 + x}
```

This is all. Neither the speed of the shelf nor the size of the answer stands in this formula. The program `old.py` puts four pages of Rides into it. Each time, a note is good for one minute:

```text
                                     questions in a minute  of 100 find a note
the page of the whole town                          12,000               99.99
the page of the hotel                                   12               92.31
a guest who waits for her umbrella                       2               66.67
Ana, twice a day                                    0.0014                0.14
```

One question while the note is good means that every second one finds it. Nine mean 90 of 100, and 99 mean 99 of 100. Before you build a cache, estimate *x*. If it is smaller than one, stay at home.

### Count the misses, not the hits

A hit ratio of 98 of 100 or of 99 of 100: this sounds like nearly the same. For the shelf, it is half the work. It only sees the misses, and there are two of them, or one.

The same is true for the time that somebody waits. If a look at the note takes *n*, and a walk to the shelf *s*, then on average, a question takes

```math
T = n + (1 - h) \, s
```

In our house, a walk for the page of the hotel takes 2,193 microseconds. A note in Redis takes 144, and one on our own desk 0.05. (We shall measure this in a moment.)

| Of 100 questions, so many find a note | Redis | Our own desk |
| --- | --- | --- |
| 0 | 2,337 µs | 2,193 µs |
| 90 | 364 µs | 219 µs |
| 99 | 166 µs | 22 µs |
| 99.9 | 146 µs | 2.2 µs |

Our own desk is nearly three thousand times quicker than Redis. But with 90 hits of 100, this makes hardly any difference, because the ten walks take nearly all of the time. **First more hits, and only then a quicker note.**

### How wrong is it?

Now something changes on the shelf, *μ* times a second and by chance. So while one note is good, there are *c* = *μτ* changes. A note of the age *a* is still right if nothing has changed since then, and this has the probability e^(−*μa*). The questions come at all ages between 0 and *τ*. If we take the mean over all of them, we get the part of all answers that are wrong:

```math
w = h \left( 1 - \frac{1 - e^{-c}}{c} \right) \approx h \cdot \frac{c}{2}
```

The short form on the right is good as long as *c* is small. It says something simple: if a change comes, it comes on average in the middle of the life of a note, and from then on, the note is wrong. The program compares the formula with 400,000 questions that come by dice:

```text
while one note is good, so many ... come       of 100 answers
   questions   changes               find a note         are wrong
                               formula      dice   formula    dice
           1      0.01            50.0      50.0      0.25    0.24
           1       0.1            50.0      50.0      2.42    2.41
           1       1.0            50.0      50.0     18.39   18.37
          12      0.01            92.3      92.3      0.46    0.46
          12       0.1            92.3      92.3      4.47    4.48
          12       1.0            92.3      92.3     33.96   33.95
          99      0.01            99.0      99.0      0.49    0.48
          99       0.1            99.0      99.0      4.79    4.57
          99       1.0            99.0      99.0     36.42   36.91
```

Look at the column with the formula for wrong answers. With 12 questions or with 99, it is nearly the same. More questions do not make a cache worse. Only more changes do.

### The hotel, by hand

The page of the hotel asks every five seconds, and nine things change in a day. A note is good for a minute.

1. In a minute come *x* = 60 / 5 = 12 questions. So *h* = 12 / 13 = 0.923, and of 17,280 questions a day, about 1,330 have to walk. (In `hotel.py`, it was 1,440, because its questions do not come by chance, but exactly every five seconds. Then only 11 others find the note, and not 12.)
2. In a minute come *c* = 9 · 60 / 86,400 = 0.00625 changes.
3. So of 100 answers, 100 · 0.923 · 0.00625 / 2 = 0.29 are wrong. In a day, these are 50. In our program it was 36, and with other dice it will be another number.

And what do we win? A walk keeps PostgreSQL busy for 2 milliseconds. 720 walks in an hour are 1.4 seconds of work. “For one single hotel”, says Oscar, “this is nothing. Leave it as it is.”

“And for a thousand hotels?”

He calculates. It is more than 1,400 seconds of work in every hour, two fifths of a processor, and all of it for pages on which nothing has changed. Clara may go on.

## [L3] By hand: a small room

A note has a name, an answer, and a time until which it is good. In the computer, this is a map from names to answers, and so far, it is ten lines of code. Two questions make it interesting. What belongs in the name? And who has to go when the room is full?

### What belongs in the name?

The name of a note is called its **key**. The rule is short: **everything on which the answer depends belongs in the key.** Who asks, for which page, with which filter, on which day, in which language? If one of these is missing, then two different questions share one note, and somebody gets the answer to a question that he has never asked.

If the missing part is the guest, strangers read her page. This has happened to the shop of Steam on a Christmas Day (chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md)).

It also happens to people who build caches for others. The crate `redis`, which we shall use soon, can keep answers by itself. Until December 26, 2026, it made its keys by writing all words of a question one behind the other. So `HMGET h a b`, which asks for the two fields *a* and *b*, [had the same key](https://docs.rs/crate/redis/1.8.6/source/src/caching/cache_manager.rs) as `HMGET h ab`, which asks for one field *ab*. We have already met this mistake on a wall in Rome: in chapter [6.3](03-http-service-from-scratch.md), nobody knew where the words of COLLECTAMEXILIOPVBEM end. (Rides does not use this part of the crate.)

And it has happened to us, while we were writing this chapter. A program copied all our files into an empty folder, broke one of them there, and let the tests look at it. Then it began again with a fresh copy, in which nothing was broken, and nine tests said no. The compiler of Rust keeps what it has compiled before. Its key for a file is not the content, but the time at which somebody has changed it. Our copies had kept the old times. So Cargo took the broken crate of the run before for the untouched one.

There is a second rule: **the fewer different questions, the more often one of them comes again.** The page of the hotel has a filter for the kind of thing, a bookmark for the next page, and a limit for its length. We could write a note for each of these mixtures. Instead, there is one single note for each guest, with everything that he has ever left behind. All pages come out of it:

```rust
    pub async fn mine(
        &self,
        guest: Guest,
        after: Thing,
        since: Date,
        wanted: &Wanted,
        most: i64,
    ) -> Result<Vec<Lying>, Fault> {
        let list = self.list(guest).await?;
        let page = list
            .iter()
            .filter(|lying| lying.thing > after.0.cast_signed())
            .filter(|lying| is_here(lying, since) && is_wanted(lying, wanted))
            .take(usize::try_from(most).unwrap_or(0));
        Ok(page.cloned().collect())
    }
```

What was SQL in chapter [6.6](06-data-access-in-rust.md) now stands here a second time, in Rust. This is the price, and it is a dangerous one. So a test asks both for the same pages, for 300 guests, with every filter and every bookmark. PostgreSQL and our note agree on all 27,509 pages.

### Who has to go?

Ten thousand notes have room on our desk. When one more comes, another one has to go. Which one? The best answer would be: the one that nobody will need for the longest time. But for this, one has to know the future. Laszlo Belady [wrote this down in 1966](https://doi.org/10.1147/sj.52.0078). Nobody can be better than such a prophet, so we use him as a yardstick.

Everybody else has to guess from the past. There are three simple ways to do it:

- **First in, first out** (**FIFO**): whoever has been here for the longest time goes. For this, a row is enough. But it also sends home the note that everybody needs, only because it is old.
- **Least recently used** (**LRU**): whoever has not been asked for the longest time goes. This is what most caches do. After every single question, the note has to move to the front of the row. So even somebody who only reads has to change something, and many readers stand in each other’s way.
- **With a hand** (**SIEVE**): whoever is asked for gets a mark, and stays where he is. If somebody has to go, a hand walks along the row, from the oldest note to the newest one. It takes away the marks. The first one without a mark goes home, and there, the hand waits until the next time.

The third way is from [a paper of 2024](https://www.usenix.org/conference/nsdi24/presentation/zhang-yazhuo) by Yazhuo Zhang and others. The hand itself is old. Operating systems have cleared their memory with it since the sixties, under the name **CLOCK**. New is one small thing: whoever survives keeps his place in the row, and a new note always goes to the end of it. So the old ones that are needed stand together, and the hand soon comes to the new ones.

![A hand walks along the row, and sends home whoever has no mark. Three rows with four notes each, from the oldest to the newest. At the beginning, there are a, b, c and d. The notes a and c have a mark, and the hand points at a. Then e comes: a loses its mark and stays, b goes, and the hand points at c. Then f comes: c loses its mark and stays, d goes, and the hand points at e. Now there are a, c, e and f](images/8-4-a-hand-walks-along-the-row-and.png)

*Three rows with four notes each, from the oldest to the newest. At the beginning, there are a, b, c and d. The notes a and c have a mark, and the hand points at a. Then e comes: a loses its mark and stays, b goes, and the hand points at c. Then f comes: c loses its mark and stays, d goes, and the hand points at e. Now there are a, c, e and f*

There are four notes in the room, and *d* is the newest one. Somebody has asked for *a* and *c*, so they have a mark. Now *e* comes, and the room is full. The hand begins at *a*: it has a mark, so it loses it, and stays. The next one is *b*. It has no mark, and goes. Then *f* comes. The hand is at *c* now: it has a mark, and stays. Then *d* goes, although it was the newest one a moment ago. Nobody had asked for it.

This is the trick. A note that nobody needs goes quickly, and one that has been asked for once gets a second chance. In Rust, it is these few lines:

```rust
    pub fn get<Q: Eq + Hash + ?Sized>(&mut self, key: &Q) -> Option<&V>
    where
        K: Borrow<Q>,
    {
        let note = &mut self.notes[*self.places.get(key)?];
        note.asked = true;
        Some(&note.answer)
    }
```

```rust
    fn send_one_home(&mut self) -> (K, V) {
        let mut place = if self.hand == NOBODY { self.oldest } else { self.hand };
        while mem::take(&mut self.notes[place].asked) {
            place = self.notes[place].newer;
            if place == NOBODY {
                place = self.oldest; // the hand has seen everybody, and begins again
            }
        }
        self.hand = place;
        self.take(place)
    }
```

`mem::take` reads the mark and takes it away in one step. The rest of the file `room.rs` only looks after the row: every note knows its two neighbours. A second version of the same room is as simple and as slow as possible. A test plays 200,000 random steps with both of them, and they always have to say the same.

### How good is the hand?

For this, we need questions, and real ones. In March 2020, Twitter [wrote down what its caches were asked](https://github.com/twitter/cache-trace), for a week, and gave it away without the names. We take one million questions to one of these caches. They came within 509 seconds, and they ask for 143,542 different things.

```text
twitter: 1000000 questions for 143542 pages, 64516 of them only once
    room for    of 100      first in     longest quiet with a hand   prophet
         143       0.1          53.0              49.5        48.8      36.3
         430       0.3          44.2              41.2        40.3      30.0
        1435         1          36.4              33.8        32.2      23.9
        4306         3          30.0              27.5        25.7      18.7
       14354        10          23.0              20.7        19.7      15.0
       43062        30          18.0              16.3        16.2      14.4
```

The table shows misses: of 100 questions, so many find nothing. The second column says for how many of 100 things there is room. And the picture shows the same for the million rides of our own year. At every ride, somebody looks at the page of this guest.

![Room for a tenth of our guests: 65 misses with the hand, and 77 with LRU. Four lines that fall from the left to the right, from room for one of 1,000 guests to room for 30 of 100. The more room, the fewer questions find no note. First in, first out and LRU lie close together at the top, the hand lies clearly below them, and the prophet, who knows the future, lowest. With room for 10 of 100 guests, LRU misses 76.5 and the hand 64.9 of 100. Source: rides/room.out](images/8-5-room-for-a-tenth-of-our-guests.png)

*Four lines that fall from the left to the right, from room for one of 1,000 guests to room for 30 of 100. The more room, the fewer questions find no note. First in, first out and LRU lie close together at the top, the hand lies clearly below them, and the prophet, who knows the future, lowest. With room for 10 of 100 guests, LRU misses 76.5 and the hand 64.9 of 100. Source: rides/room.out*

- **A little room helps a lot.** Room for one thing of a hundred is enough for two of three questions. People do not ask for everything equally often.
- **The hand is always better than LRU**, in every row of the table and at every point of the picture, although it does less work. In our own year, room for a tenth of the guests means 65 misses with the hand, and 77 with LRU.
- **Ten times as much room is worth more than the best way to choose.** From 1 to 10 of 100, the misses fall from 32 to 20.
- **Even the prophet misses 14 of 100.** These are the questions that somebody asks for the first time. No cache in the world can help against them.

## [L3] Redis from Rust

A note on our own desk is the quickest one. But each house has a desk of its own, and when a house closes at night, its notes are gone. If four houses need the same expensive answer, four of them have to walk. So there is also a board in the corridor that all houses can see. For us, this is Redis, the cloakroom of chapter [6.7](07-beyond-relational.md).

### One line for everybody

In `cloakroom.py`, one person asked, waited for his answer, and asked again. In our house, hundreds of guests ask at the same moment. For PostgreSQL, we have a box of ten lines, and everybody takes one out. With Redis, there is something better: everybody talks on one single line.

This works because of two promises. Redis answers every question within microseconds, so nobody holds up the line. And it gives its answers in the order of the questions. So we only have to know who has asked first. In the crate `talk`, there is one task that looks after the line, and whoever wants to know something lays a letter on its table:

```rust
async fn serve(mut phone: UnixStream, mut letters: mpsc::Receiver<Letter>) -> io::Result<()> {
    let mut waiting: VecDeque<oneshot::Sender<Answer>> = VecDeque::new();
    let (mut hand, mut out, mut come) = (vec![], vec![], Vec::with_capacity(64 << 10));
    loop {
        tokio::select! {
            many = letters.recv_many(&mut hand, TABLE) => {
                if many == 0 {
                    return Ok(()); // nobody needs this line any more
                }
                out.clear();
                for Letter { told, tell } in hand.drain(..) {
                    out.extend(told);
                    waiting.push_back(tell);
                }
                phone.write_all(&out).await?;
            }
            more = phone.read_buf(&mut come) => {
                if more? == 0 {
                    return Err(io::ErrorKind::UnexpectedEof.into());
                }
                let mut rest = come.as_slice();
                while let Some(answer) = Answer::read(&mut rest)? {
                    let next = waiting.pop_front().ok_or(io::ErrorKind::InvalidData)?;
                    let _ = next.send(answer); // perhaps he has gone home. But it was his answer
                }
                let read = come.len() - rest.len();
                come.drain(..read);
            }
        }
    }
}
```

Whatever lies on the table goes out in one letter, whether it is one question or a hundred. This is called **multiplexing**: many talk on one line. And it has a nice effect. The more people ask, the more questions travel in one letter, and the cheaper each of them gets.

![Many guests, one line, and a list of who has asked first. On the left, four guests want four pages: Ana, Nuno, Eva and Selim. In the middle, one task looks after the line, with a list of who has asked first. On the right stands Redis. All four questions go there in one letter, and the four answers come back in the same order. Nuno has hung up, but he still stands on the list. So his answer is thrown away, and Eva gets her own one](images/8-6-many-guests-one-line-and-a-list.png)

*On the left, four guests want four pages: Ana, Nuno, Eva and Selim. In the middle, one task looks after the line, with a list of who has asked first. On the right stands Redis. All four questions go there in one letter, and the four answers come back in the same order. Nuno has hung up, but he still stands on the list. So his answer is thrown away, and Eva gets her own one*

### Somebody hangs up

Look at the comment in the middle: *perhaps he has gone home*. A guest asks, and closes her app before the answer is here. In Rust, her future is dropped (chapter [6.2](02-async-rust.md)). The answer still comes, and the task throws it away. It does not give it to somebody else.

What happens if one does not think of this? The type `Careless` has a box of lines. Everybody takes one, asks, waits, and puts it back. Whatever happens, the line goes back into the box, even if he hangs up in the middle. But then an answer is still on its way on this line. The next one takes the line, asks for his own page, and reads the first thing that comes.

The program `gone.rs` lets 100,000 guests ask, each one for his own page, and always fifty of them at the same time. Every thousandth one hangs up:

```text
                                                    own page   somebody else's   hung up
a box of lines, and every line goes back               25499             74401       100
one line for everybody, by hand                        99900                 0       100
one line for everybody, with the crate `redis`         99900                 0       100
```

A hundred guests have hung up, and 74,401 others got a page that was not their own. As soon as somebody has hung up on a line, it is one answer behind, and it never catches up. Each guest on it gets the page of the one before him. After half of the evening, this has happened to every line in the box, and from then on, nobody sees his own page any more.

This is not invented. On March 20, 2023, users of ChatGPT saw the titles of other people’s conversations. The company [has explained how](https://openai.com/index/march-20-chatgpt-outage/): it kept information about its users in Redis, and in the client for Python, a line went back into the box after somebody had hung up. As long as this was rare, nobody noticed it. Then a change of the server made many more people hang up. For 1.2 percent of the paying customers who were active in nine hours, a stranger may have seen some of their payment data.

This is the worst mistake that a cache can make. A miss costs time, and an old answer costs trust. The answer of somebody else costs both, and it does not come with an error. In chapter [6.6](06-data-access-in-rust.md), our box for PostgreSQL only took back a line if nothing was open on it any more. Here, one line for everybody does it better: there is no moment at which somebody holds it.

### With the crate, and what it costs

Of course, nobody has to build this himself. The crate `redis` does the same, and more: it knows all commands, encrypts the line, finds its way in a cluster, and opens a new line if the old one is cut. People have loaded it 155 million times. In the table above, it stands in the last line, and gives nobody a wrong page.

Now we can measure. The page of the hotel has 148 things. As a text, it has 15,689 bytes. What does it cost to look at it once?

```text
microseconds for one look                          we wait  the server works
PostgreSQL puts it together                        2193.07            1988.2
Redis has the text, and we read it                  144.31              34.1
Redis has the text, and we only hand it on           83.11              35.4
the same, with our line by hand                      75.41              31.0
the same, a hundred people on one line                7.03               4.2
a note on our own desk                                0.05
```

- **PostgreSQL** has to put the page together, and works for 2 milliseconds.
- **Redis** works for about 34 microseconds, nearly 60 times less. But then a text lies in front of us, and to read it takes 60 microseconds more. Whoever only hands it on, as a finished page, saves this.
- **On one line together**, a look costs 7 microseconds instead of 83.
- **On our own desk**, nobody travels and nobody reads. The note is there, in the form in which we need it.

So the desk is for what one house needs again and again. The board is for what all houses need, and what is expensive to make.

### And if nobody answers?

A cache is there so that things go quickly. So it would be sad if somebody had to wait for it. What happens if Redis is gone?

```text
milliseconds until we go to the shelf          first guest  second guest
the crate, as it comes out of its box                 9449          9450
our board, with a patience of its own                   51          0.01
```

Out of its box, the crate tries to open a new line, six more times, with longer and longer pauses. This is friendly, and for many programs it is right. But our guest waits for nine seconds, only to hear that there is no note. The shelf would have needed two milliseconds.

So every question to our board has a patience of its own. After 50 milliseconds, we go on without it. And then nobody asks it any more for one second:

```rust
    async fn tell<T: FromRedisValue>(&self, told: &Cmd) -> Option<T> {
        if now() < self.pause.load(Relaxed) {
            return None;
        }
        let mut line = self.line.clone();
        let answer =
            timeout(self.patience, told.query_async(&mut line)).await.ok().and_then(Result::ok);
        if answer.is_none() {
            self.pause.store(now() + PAUSE.as_millis() as u64, Relaxed);
        }
        answer
    }
```

There is no error in this signature. If the board does not answer, this is the same as if nothing stood on it. **A cache that is gone may make the house slower, but it may never give it a new way to fail.** Keep this sentence in mind. It is not as true as it sounds, as we shall see on January 1.

## [L3] How old may it be?

### A watch by the name of Arnold

In the early 19th century, the right time stood on a hill in Greenwich. If a clockmaker in London needed it, he had to go up there. In 1836, John Henry Belville, an assistant at the observatory, began to [bring the time to them](https://www.rmg.co.uk/stories/time/greenwich-time-lady-ruth-belville). He carried a very good pocket watch, and he called it Arnold, after the man who had made it. Later, his widow Maria did the same, and from 1892 on, their daughter Ruth. Once a week, she went up the hill, had Arnold compared with the clock of the observatory, and got a certificate. Then she went from door to door, to 30 or 40 customers who paid for a look at her watch. She did this until 1940. At the end, she was over eighty.

Arnold was a note. Nobody had to go up the hill any more, and the astronomers could work in peace. Between two visits, nobody told the clockmakers anything. But everybody knew how wrong their clocks could become in a week. For a shop, this was good enough. For an astronomer, it would not have been.

So the time for which a note is good does not follow from the note. It follows from whoever uses it. **Ask what goes wrong if the answer is an hour old, a minute old, a second old. As soon as you do not like the answer any more, stop.** This time is called **time to live**, or **TTL**.

### How does Redis forget?

In Redis, one says it together with the note: `SET town … EX 60`. What happens after sixty seconds? The program `forget.py` writes 200,000 notes that all get too old at the same moment:

```text
                               notes in the room   megabytes   one note says
before                                         0         1.6         nothing
all of them are written                  200,000        40.4      its answer
a moment after the time                  199,999        38.2         nothing
0.2 seconds later                        134,338        27.6         nothing
0.5 seconds later                         66,759        16.7         nothing
1.0 seconds later                              0         1.7         nothing
2.0 seconds later                              0         1.7         nothing
```

For whoever asks, a note is gone at the exact moment. Its room comes back a little later, because Redis cleans up in small steps, while it keeps on answering.

### All at the same moment

Look at the second line again. If 200,000 notes are written in the same minute, then they also get too old in the same minute. In the morning, the house opens, everybody comes, and all notes are new. An hour later, all of them are gone at once, and the shelf has to answer everything in the same second. Whoever draws a curve of it sees a peak, exactly every hour.

The remedy is a little chance, which is called **jitter**:

```rust
/// Nearly so long, but not for all notes the same. Otherwise, all of them get too old in the same
/// moment.
fn about(time: Duration) -> u64 {
    let dice = RandomState::new().hash_one("dice") % 201; // from 0 to 200
    u64::try_from(time.as_millis()).unwrap_or(u64::MAX / 2_000) * (900 + dice) / 1_000
}
```

An hour becomes something between 54 and 66 minutes. If 10,000 notes were written at eight o’clock, they do not go at nine o’clock sharp, but one after the other for twelve minutes, 14 in each second.

### Nothing is an answer, too

“Is there a thing with the number 999999?” No. And if somebody asks again? If we only keep what we have found, he walks to the shelf every time, for nothing. So one also keeps the *nothing*. This is called **negative caching**, and there are two traps.

First, a *nothing* gets wrong in a special way. Somebody asks for his umbrella, and it is not there yet. If we remember this for an hour, he does not find it for an hour, although Ben has brought it a minute later. So a *nothing* is kept for a shorter time than an answer. Second, there are infinitely many things that do not exist. Whoever wants to annoy us asks for a million of them, and fills the whole room with *nothing*.

In our house, we need no such notes. There is one note for each guest, with all his things. Whoever has the whole list also knows what does not stand on it. And a badge that we do not know gets no note at all.

### Fresh, usable, gone

So far, a note is good, and one moment later it is gone. Then somebody has to wait until a new one is written, and it is always the unlucky one who comes first. For many answers, this is too strict. The page of the whole town may be a minute old. If it is 63 seconds old, nobody gets hurt.

So we give a note two times instead of one. As long as it is **fresh**, nobody asks. After that, it is still **usable**: everybody gets it at once, and one of us goes for a new one in the meantime. Only when both times are over, somebody has to wait.

![As long as a note is usable, nobody has to wait. A bar in three parts, from left to right. For the first minute, the note is fresh: everybody gets it at once, and nobody asks the shelf. Then, until an hour is over, it is usable: everybody still gets it at once, and an arrow leads back to the beginning, because one of us goes for a new note. After the hour, it is gone, and whoever comes has to wait](images/8-7-as-long-as-a-note-is-usable.png)

*A bar in three parts, from left to right. For the first minute, the note is fresh: everybody gets it at once, and nobody asks the shelf. Then, until an hour is over, it is usable: everybody still gets it at once, and an arrow leads back to the beginning, because one of us goes for a new note. After the hour, it is gone, and whoever comes has to wait*

```rust
        let there: Option<String> = self.tell(cmd("GET").arg(key)).await.flatten();
        let renew = || self.clone().renew(key.to_owned(), (fresh, usable), ask());
        let Some((until, text)) = there.as_deref().and_then(|note| note.split_once(' ')) else {
            return renew().await;
        };
        let rest = until.parse::<u64>().unwrap_or(0).saturating_sub(now());
        if rest == 0 && self.is_mine(key).await {
            tokio::spawn(renew()); // nobody waits for it
        }
        Ok((text.to_owned(), Duration::from_millis(rest)))
```

On the note, the time until which it is fresh stands in front of the text. Who is the one who goes? Whoever is first to put a slip on the board, with `SET town? … NX`: only if there is none yet. Browsers and CDNs know the same idea [under a long name](https://www.rfc-editor.org/rfc/rfc5861), `stale-while-revalidate`.

The second time has another good side. If the shelf does not answer at all, there is still an old page for an hour. For the page of the town, this is much better than nothing. For the price of a ride, it is not.

There is also a trap in it. One of us only goes for a new page if somebody comes. After a quiet night, the first visitor gets the page of the last one before him, and it can be nearly an hour old. The second one gets a new one. So the second time is a promise as well: **choose it so that you would still show the oldest page to anybody.**

### Ages add up

Our page is good for a minute. The browser of the guest may keep it, too, for a minute. How old can it be, when she looks at it? Two minutes. If there is also a reception in between that keeps pages (chapter [4.10](../part-04-how-software-works/10-what-a-server-is.md)), or a CDN, three.

A copy of a copy begins its life when the first one is already old. This is the mistake of Sandy Island: every map was new, and what stood on it was from 1876. So whoever hands on a note has to say how much of its time is left. This is why `roughly` also gives back the rest, and our door writes it into the letter:

```rust
        let keep = format!("public, max-age={}", fresh.as_secs());
```

If the page has been on the board for 40 seconds, the browser may only keep it for 20 more. If it is already too old, there stands `max-age=0`, and the browser asks again next time. So no matter how many copies there are, nothing is ever older than we have promised.

## [L4] Who tells it?

“There are only two hard things in Computer Science: cache invalidation and naming things.” [Phil Karlton said this](https://martinfowler.com/bliki/TwoHardThings.html) in the nineties, and everybody who builds caches quotes it. What is so hard about it? Nuno types in a hat, and we wipe the note. This is one line of code.

It is one line. But while Nuno is typing, others are reading, and they do not stop for him.

### Three things that seem to be the same

Whoever changes something on the shelf has to do something with the note, too. There are a few ways to do this, and all of them look reasonable:

- He **wipes the note, and then changes** the shelf. Then nobody can see the old note after the change.
- He **changes the shelf, and then wipes the note**.
- He **changes the shelf, and then writes the new answer** on the note. Then nobody even has to walk.

On the other side stands somebody who reads. He looks for a note. If there is none, he asks the shelf, and writes one. This is called **cache-aside**, because the cache stands beside the shelf, and whoever asks looks after both of them.

Each of them does two or three steps, and between two steps, anything can happen. The program `scenes.py` plays every possible order, as in the chapters [6.5](05-relational-databases-in-depth.md) and [6.7](07-beyond-relational.md). At the end, when everybody has gone home, it compares the note with the shelf:

```text
so many orders, and after so many of them, the note is wrong

whoever changes something ...           one change     two changes     two readers  somebody falls
says nothing                                2 of 4        14 of 20       62 of 136          2 of 4
wipes the note, then changes               6 of 10      144 of 210      328 of 538          0 of 4
changes, then wipes the note               1 of 10       24 of 210       70 of 534          2 of 4
changes, then writes the note              1 of 10       64 of 188       70 of 476          2 of 4
line 3, and the reader has a slip          0 of 10        0 of 210        0 of 256          2 of 4
changes, and the shelf rings               0 of 10        0 of 280        0 of 534         0 of 10
```

*Wrong* means here: wrong until the note gets too old. If it has no time to live, it is wrong for ever.

- **First wiping and then changing** is the worst way, although it sounds so careful. Between the two steps, somebody comes, finds no note, reads the old answer, and writes it down again.
- **First changing and then wiping** is wrong in one single order of ten. This is how most houses do it.
- **Writing the new answer** is as good, as long as only one person changes something. With two of them, the slower one can win, and it is wrong three times as often as wiping.

So: first the shelf, and then the note, and wipe it instead of writing it. There is one more reason for this. To wipe something twice does no harm. To write something twice may bring back an old answer.

### The one order

What happens in this one order of ten? The program shows it:

```text
the only bad order of line 3
1. the reader    looks: no note
2. the reader    asks the shelf
3. the colleague changes the shelf
4. the colleague wipes the note
5. the reader    writes the note
the shelf says 1, and the note says 0
```

![Nobody has made a mistake, and the note is wrong. Four columns: the reader, the note, the shelf and the colleague. From top to bottom, the reader looks at the note and finds nothing, and asks the shelf, which says 0. While he is on his way back, the colleague changes the shelf to 1 and wipes the note. Then the reader writes 0. At the end, the note says 0, and the shelf says 1. Source: scenes.out](images/8-8-nobody-has-made-a-mistake-and-the.png)

*Four columns: the reader, the note, the shelf and the colleague. From top to bottom, the reader looks at the note and finds nothing, and asks the shelf, which says 0. While he is on his way back, the colleague changes the shelf to 1 and wipes the note. Then the reader writes 0. At the end, the note says 0, and the shelf says 1. Source: scenes.out*

Nobody has made a mistake. The reader has read what stood there. The colleague has wiped the note after his change. But the reader was slow on his way back, and his answer is old by now. He writes it down after the wiping, and there is nobody left who could wipe it once more.

“How often does something like this happen?”, asks Clara.

“One order of ten”, says Oscar. “But the reader has to be slower than a whole change. I would say, once in a million.”

“With a thousand hotels, we have seventeen million questions a day.”

### A slip of paper

The reader does not know that something has changed while he was away. So he has to leave something behind that can tell him. Before he goes, he puts a slip with his own number where the note will be. Whoever changes something wipes everything that lies there, also a slip. And when the reader comes back, he only writes his answer if his own slip is still there.

This idea is called a **lease**. Facebook described it in 2013, in [a paper about its caches](https://www.usenix.org/conference/nsdi13/technical-sessions/presentation/nishtala) that everybody should read who builds one. In Redis, one needed a small program for it for a long time. Since version 8.4, two plain commands are enough:

```rust
    /// Looks, and puts our slip there if there is nothing. For Redis, this is one single step.
    async fn look(&self, key: &str, slip: &str) -> Option<Found> {
        let mut told = cmd("SET");
        told.arg(key).arg(slip).arg("NX").arg("GET").arg("PX").arg(SLIP.as_millis() as u64);
```

`NX` means: only if there is nothing. `GET` means: tell me what was there before. So with one question, we learn whether there is a note, or the slip of somebody else, or nothing, and in the last case, our own slip lies there already. When we come back, we say:

```rust
        // Only if our slip is still there. If not, something has changed in the meantime, and our
        // answer may be older than that.
        let told = match &answer {
            Ok(text) => cmd("SET")
                .arg(key)
                .arg(format!("={text}"))
                .arg("IFEQ")
                .arg(&slip)
                .arg("PX")
                .arg(about(good_for))
                .take(),
            Err(_) => cmd("DELEX").arg(key).arg("IFEQ").arg(&slip).take(),
        };
```

`IFEQ` means: only if exactly this stands there. And `DELEX` takes the slip away again if the shelf has said no. If the reader never comes back, his slip gets too old after three seconds, and somebody else may go.

The fifth line of the table shows the result: no order is wrong any more, neither with two changes nor with two readers. And the slip has a second good side. Whoever finds it knows that somebody is on his way already. We shall need this soon.

Is all this also true outside of our paper world? The program plays every scene a second time, with a real PostgreSQL and a real Redis:

```text
PostgreSQL and Redis: 3646 of 3646 orders end as on paper
```

### And if somebody falls?

There is one column left, and here, the slip does not help. The colleague changes the shelf. Then his program falls, or the line to Redis is cut, and nobody wipes the note. This is the old mistake with two shelves from chapter [6.7](07-beyond-relational.md): there is no transaction that belongs to both of them.

So every note needs a time to live, even if somebody always wipes it. The time is not there because the answer gets old. It is there for the day on which nobody tells us. One can also try to wipe it again and again, until it has worked. But who does this if the whole house has fallen? We need somebody who cannot forget it.

## [L4] The table rings

Who cannot forget to tell us? Not Nuno, not our program, and not the colleague who types something into the database by hand on a Sunday. All of them can be interrupted. There is only one who certainly knows that something has changed: the shelf itself.

### A bell that hangs on the table

PostgreSQL has a bell, and we have used it already (chapter [6.6](06-data-access-in-rust.md)). Whoever changes something can ring it with `pg_notify`, and every house that listens hears it. In a transaction, this has a wonderful property: the bell only rings if the change is stored. So here, both things do belong to one transaction.

We go one step further, and hang the bell on the table. A **trigger** is a small function that the database calls by itself, whenever a row changes:

```sql
CREATE FUNCTION ring() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF tg_table_name = 'things' THEN
        PERFORM pg_notify('changed', guest::text)
        FROM rides WHERE ride IN (new.ride, old.ride);
    ELSIF tg_table_name = 'deliveries' THEN
        PERFORM pg_notify('changed', guest::text)
        FROM things JOIN rides USING (ride) WHERE thing IN (new.thing, old.thing);
    ELSE
        PERFORM pg_notify('changed', guest::text)
        FROM (VALUES (new.guest), (old.guest)) AS both_of_them (guest) WHERE guest IS NOT NULL;
    END IF;
    RETURN NULL;
END $$;

CREATE TRIGGER things_ring AFTER INSERT OR UPDATE OR DELETE ON things
    FOR EACH ROW EXECUTE FUNCTION ring();
```

The bell carries the number of the guest whose page is wrong now. The documentation of PostgreSQL recommends exactly this, because then “the application programmer cannot [accidentally forget to do it](https://www.postgresql.org/docs/19/sql-notify.html)”.

Which tables need a bell? This is the same question as with the key: everything on which the answer depends. On the page of the hotel stand things, and also the promised price of a wish. So `things` and `deliveries` have to ring. But the page also depends on whose ride it was, and on the distance to the guest’s door. If one of these is forgotten, no program complains. The page is simply wrong one day.

Large houses do the same without triggers. They read the log of the database, in which every stored change stands anyway (chapters [6.5](05-relational-databases-in-depth.md) and 6.12). At Facebook, a program called `mcsqueal` sits beside every database, reads along, and wipes the notes.

![The table rings, no matter who has changed it. On the left, three who change something: house one, where Nuno types in a hat, house two, where Ana wants her umbrella, and somebody who does it by hand on a Sunday. All arrows lead to the table in the middle, which has a bell and says: guest 9 has changed. From there, two arrows lead to both houses on the right. Each of them first wipes its note, and then wakes up whoever waits](images/8-9-the-table-rings-no-matter-who-has.png)

*On the left, three who change something: house one, where Nuno types in a hat, house two, where Ana wants her umbrella, and somebody who does it by hand on a Sunday. All arrows lead to the table in the middle, which has a bell and says: guest 9 has changed. From there, two arrows lead to both houses on the right. Each of them first wipes its note, and then wakes up whoever waits*

### Remembering in our house

Now our house may remember the pages of its guests. The notes lie on its own desk, and not in Redis, because they are needed there again and again. In front of the shelf of chapter [6.6](06-data-access-in-rust.md) stands a new crate with the same name and the same functions. Upstairs, nobody notices anything:

```rust
    async fn list(&self, guest: Guest) -> Result<List, Fault> {
        let notes = &self.notes.lists;
        if let Some(list) = notes.get(&guest.0) {
            return Ok(list);
        }
        let heard = notes.heard();
        let (all, begin) = (Wanted::default(), Date::from_ordinal_date(1, 1));
        let begin = begin.unwrap_or(Date::MIN);
        let list: List = self.old.mine(guest, Thing(0), begin, &all, i64::MAX).await?.into();
        notes.keep(heard, guest.0, Arc::clone(&list));
        Ok(list)
    }
```

Where is the slip? Inside of one house, there is a simpler form of it. We count how often somebody has wiped anything. Whoever goes to the shelf looks at this number first, and when he comes back, he only writes his note if it is still the same:

```rust
    pub fn keep(&self, since: Heard, key: K, answer: V) -> bool {
        let mut desk = self.desk();
        let quiet = desk.awake && desk.heard == since.0;
        if quiet {
            desk.room.keep(key, Until { answer, until: Instant::now() + self.good_for });
        }
        quiet
    }
```

Sometimes, he throws away a good answer, because the bell has rung for another guest. This costs one more walk. The other mistake would cost a wrong page.

### Nobody listens

`desk.awake` stands there as well. What does it mean? The bell only helps as long as somebody listens. If the line to PostgreSQL is cut, we hear nothing, and we do not even know what we have missed. **Whoever cannot be told that he is wrong must not remember anything.** So the house forgets all of its notes in this moment, and writes no new ones, until somebody listens again:

```rust
    loop {
        if let Ok(Some(ring)) = bells.try_recv().await {
            let number = ring.payload().parse().ok();
            match ring.channel() {
                // First the note, and then whoever waits for it. The other way round, he would wake
                // up, read the old note, and go to sleep again.
                "found" => {
                    shelf.has_changed(number);
                    let _ = found.send(number); // perhaps nobody is listening
                }
                "brought" => drop(brought.send(number)),
                _ => shelf.has_changed(number),
            }
            continue;
        }
        shelf.sleep();
        while bells.execute("SELECT 1").await.is_err() {
            sleep(AGAIN).await;
        }
        shelf.wake_up();
```

One has to look closely at the library here. If the line is cut, the listener of `sqlx` opens a new one, and only then says that something was wrong. In between, nobody listens, and nobody knows it. So we told it to say it first, with `eager_reconnect(false)`.

### We leave something out

Is all of this really needed? We have tried it out. The program `missing.py` copies the whole house, takes a few lines away, and lets all tests look at it: those of the chapters [6.4](04-rest-and-grpc-apis-in-rust.md) and [6.6](06-data-access-in-rust.md), which know nothing about notes, the new ones, and those inside of the crates.

```text
so many tests say no                                       6.4 and 6.6     6.8  the crates
nothing                                                              0       0           0
nobody wipes a note, it only gets too old                            3       6           2
the bell: only the house that changes something wipes                2       4           0
the order: first whoever waits, and then the note                    1       0           0
the same, and a millisecond in between                               0       1           0
our own wipe: also here, only the bell says it                       1       0           1
the sleep: the line is cut, and we go on                             1       1           0
the count of the rings                                               0       1           2
the guest: one note for everybody                                    2       4           1
```

- **Clara’s first version** is the second line: a note for a while, and nobody says anything. Even the old tests notice this. If you put a cache into a house, the best tests for it are those that you already have.
- **Without the bell**, everything looks fine, as long as there is only one house, and nobody changes anything by hand.
- **The order** is a mistake that we had made ourselves. In our first version, there were two lines, one for the notes, and one for the people who wait for news. Sometimes, the second one was quicker. Then somebody woke up, read the old note, found nothing new, and went to sleep again until the next find. This table has shown it to us. With one line, the gap is so narrow that a test only falls into it by luck. If we make it a millisecond wide, the new test finds it. **What a test only finds by luck needs a sentence beside the code.** There, it stands now.
- **Our own wipe** can hardly be seen from the door, because the bell comes nearly as quickly. So there is a test in which nobody listens to the bell at all. In it, only the house itself can know that its note is wrong.

### What does the bell cost?

```text
milliseconds until the note is gone in the other house
the middle one 0.000, the longest one 3.643

microseconds for one find                we wait  server works
the table says nothing                       253           114
the table rings                              270           132
```

When house one says that it is done, the note in house two is usually gone already. In 1,000 finds, it never took more than four milliseconds longer. During this time, house two may still show the old page. In our own house, not even this can happen: whoever changes something wipes the note himself, before he says that it is done.

The trigger itself costs 18 microseconds of work for each find. For a table in which somebody writes ten times a minute, nobody will ever notice it.

And what do we win? In an hour, the page of the hotel asks 720 times. PostgreSQL hears six of these questions, because even a note with a bell gets too old, after ten minutes. We keep this for the day on which something goes wrong that we have not thought of. ***How old may this answer be, and who tells it when it is wrong?*** For the hotel, we can answer this now: hardly ever a millisecond, and the table itself.

## [L4] Everybody at once

### January 1, eleven o’clock

The night was long, and it was cold. Now the whole town wakes up, and looks for its gloves. For this, Rides has a page that everybody may open, even without a badge: what lies on the shelf, and in which district? It is the most expensive question of our house. PostgreSQL has to look at everything that was left behind in 90 days, and has to count it by district and kind.

“Nobody minds if this page is a minute old”, says Clara. “So this one is easy. A note on the board, a time to live, and we are done.”

She lets the program `rush.rs` play the morning. 200 visitors come every second, and there are two houses with ten lines each. The note is good for only four seconds here, so that we can see the end of a note five times in twenty seconds:

```text
200 visitors a second for 20 seconds, 2 houses with 10 lines each,
and a note is fresh for 4 seconds

as PostgreSQL finds it alone            visitors   no page   shelf asked   99 of 100   longest
nobody remembers anything                   4012      3332           680        1221      1609
a note, and whoever finds none goes         3973        94           109         550       751
a note and a slip: one goes                 4012         0             4          12        58
the old page is better than none            3906         0             5           0         3
```

- **Nobody remembers anything**: PostgreSQL works for 80 milliseconds on each question, and there are two processors. This makes about 25 pages a second, and 200 visitors want one. So most of them wait for a line for 300 milliseconds, and go home with nothing.
- **A note**: this is what Clara has built, and it is much better. But 94 people still get no page, and the shelf is asked 109 times. Five times would have been enough.

What happens there? Most of the time, everything is quiet. Then the note gets too old. The first one finds nothing, and walks to the shelf. While he is on his way, sixteen others come. All of them find nothing, and all of them walk. With so many questions at once, each of them takes longer, so even more people come in the meantime. This is a **stampede**. Others call it a *thundering herd*.

How large is it? If *λ* people come in a second, and one walk takes *w* seconds, then *λw* others come before the first one is back: here, 200 · 0.080 = 16. So there are two ways out. We can make the walk shorter, or we can see to it that only one goes.

### First, look at the question

“Before you put a note in front of something slow”, says Oscar, “ask why it is slow.”

```text
the page has 200 lines and 10,168 bytes

as it comes out of its box          79.5 ms   seq scan on rides and seq scan on things
one page costs what it really costs  10.7 ms   seq scan on things and index scan on rides_pkey
and with a list by day              10.2 ms   index scan on things_day_idx and index scan on rides_pkey
```

PostgreSQL reads the whole table of all rides, and there are a million of them. Why does it not look up those few that it needs? Because it believes that this is more expensive. Out of its box, it assumes that a page somewhere in the middle costs four times as much as the next one (`random_page_cost`). This is the price for a disk that turns. Ours does not turn, and nearly everything lies in the memory anyway. We say so, with one line in the settings, and the same question takes a seventh of the time. After that, a list by day, in the last line, hardly helps any more.

**A note in front of a bad question hides it. But the question is still there, and it comes out in the worst moment: when the note is gone.** So first the question, and then the note. With the better way, the morning looks like this:

```text
with the better way                     visitors   no page   shelf asked   99 of 100   longest
nobody remembers anything                   4006       566          3440         440       508
a note, and whoever finds none goes         3978         0            21           0        49
a note and a slip: one goes                 4015         0             4           0        23
the old page is better than none            4098         0             4           0         2
```

The stampede is smaller. A whole walk takes about 12 milliseconds now, and 200 · 0.012 is only 2.4. But it is still there.

### One goes, and the others wait

The third line of the table uses the slip of paper from above. The first one who finds nothing puts it on the board, and goes. Whoever finds a slip waits, and looks again after ten milliseconds. Now the shelf is asked as often as it has to be, and nobody goes home without a page.

Inside of one house, there is an even simpler way. Everybody can see on the desk who is on his way already, and for what:

```rust
        let mut answer = {
            let mut way = self.way.lock().unwrap_or_else(PoisonError::into_inner);
            if let Some(answer) = way.get(&key) {
                answer.clone()
            } else {
                let (tell, answer) = watch::channel(None);
                way.insert(key.clone(), answer.clone());
                let gone = Gone { way: Arc::clone(&self.way), key };
                let go = go();
                tokio::spawn(async move {
                    let answer = go.await;
                    drop(gone); // whoever comes from now on goes himself
                    let _ = tell.send(Some(answer));
                });
                answer
            }
        };
        answer.wait_for(Option::is_some).await.ok()?.clone()
```

This is often called **single flight**. Two details make it safe:

- Whoever goes is a task of its own. If the first guest went himself and hung up in the middle, his walk would stop there, and hundreds of others would wait for nothing (chapter [6.2](02-async-rust.md)).
- If whoever goes falls, his name still has to disappear from the list. Otherwise, everybody would wait for him until the end of time. So `Gone` takes it away when it is dropped, no matter why.

### Nobody waits

The last line of the table uses the two times from above: *fresh* and *usable*. When the note is not fresh any more, everybody still gets it at once. One of all houses goes, and nobody waits for him.

Look at the two columns on the right. With the slip, nobody goes home with nothing, but whoever comes in the wrong moment waits for a whole walk. With the old page, the longest that anybody has waited is 3 milliseconds. And the price? For a moment, some visitors see a page that is 4.1 seconds old, and not 4.0.

![When a note gets too old: 17 walks, or only one. Three rows over the same 160 milliseconds. Above, every visitor who finds no note goes himself: 17 long lines, one below the other, each beginning a little later. In the middle, only the first one goes, and 16 others wait until he is back after 80 milliseconds. Below, only the first one goes, and all others get the old page in the moment in which they come. The picture is calculated for 200 visitors a second and a walk of 80 milliseconds](images/8-10-when-a-note-gets-too-old-17.png)

*Three rows over the same 160 milliseconds. Above, every visitor who finds no note goes himself: 17 long lines, one below the other, each beginning a little later. In the middle, only the first one goes, and 16 others wait until he is back after 80 milliseconds. Below, only the first one goes, and all others get the old page in the moment in which they come. The picture is calculated for 200 visitors a second and a walk of 80 milliseconds*

At Facebook, there were a few keys that were famous for their stampedes. [In one week](https://www.usenix.org/conference/nsdi13/technical-sessions/presentation/nishtala), they sent up to 17,000 questions a second to the databases. With leases, it was 1,300.

## [L4] When the board falls

There were two tests at the beginning. The first one was: throw a note away, and nothing is lost. Here is the second one: **throw away all notes at the same moment. Is the house still standing?**

### The better the cache, the deeper the fall

If 99 of 100 questions find a note, then the shelf only sees one of them. This sounds good, and it is. But over the months, more guests come, and nobody buys a larger shelf, because it has so little to do. And one day, the board is empty. Now the shelf sees all 100 questions, a hundred times as many as yesterday.

| Of 100 questions, so many find a note | Without the notes, the shelf has to do |
| --- | --- |
| 50 | 2 times as much |
| 90 | 10 times as much |
| 99 | 100 times as much |
| 99.9 | 1,000 times as much |

So a cache is not only something that makes a house quick. From a certain day on, the house cannot live without it any more. Nobody has decided this, and nobody notices the day.

### We pull the plug

It is still January 1. Now 1,000 visitors come in a second, and PostgreSQL still takes the slow way. After five seconds, we take the board away. After five more seconds, it is there again, and it is empty. The program `cold.rs` tries this with five houses, one after the other. For every second, the picture shows how many of a hundred visitors got their page:

![The board comes back after five seconds. Three of the five houses stay on the ground. Five rows of bars, one for each house, over 20 seconds. In the first five seconds, all visitors get their page. From second 6 to 10, there is no board, and four houses give out next to nothing. After that, the first and the second house stay below 9 of 100, and the third one jumps between 0 and 64. The fourth one has 52 of 100 in second 11, and then everybody. In the fifth house, one goes for all, and everybody always gets a page. Source: rides/cold.out](images/8-11-the-board-comes-back-after-five-seconds.png)

*Five rows of bars, one for each house, over 20 seconds. In the first five seconds, all visitors get their page. From second 6 to 10, there is no board, and four houses give out next to nothing. After that, the first and the second house stay below 9 of 100, and the third one jumps between 0 and 64. The fourth one has 52 of 100 in second 11, and then everybody. In the fifth house, one goes for all, and everybody always gets a page. Source: rides/cold.out*

**The first house** has a hundred lines to PostgreSQL, and whoever finds no line waits for one, for up to a minute. As long as the board is there, this is wonderful. Then it falls, and 1,000 questions a second go to a shelf that can answer 25. This has to go wrong, and it does.

But look at second 11. The board is there again. And hardly anybody gets a page, not now, and not ten seconds later. Why?

A hundred questions are being worked on at the same time, and they share two processors. So each of them needs four seconds. But every visitor hangs up after two. So nobody is there any more when his answer comes, and nobody writes it on the board. Without a note, the next hundred go to the shelf, and hang up as well. The shelf works as hard as it can, and nearly all of its work is thrown away.

This is called a **metastable failure**. Something has pushed the house, and it has fallen. What pushed it has gone long ago. But the house stays on the ground, because it holds itself down there. The only way out is to send nearly everybody home for a while.

**The second house** has learned from this. If a visitor hangs up, his walk still goes to its end, so there should be a note soon. It does not help. Thousands of old walks still stand in line, and they keep both processors busy. Now the board needs more than 50 milliseconds for an answer, although nothing is wrong with it. So our house believes that it is gone, and sends everybody to the shelf for a whole second. This gives the processors even more to do. Our own patience was meant to protect our guests, and now it holds the house down.

**The third house** waits for the board for a whole second instead. This is a little better. In some seconds, half of the visitors get a page, and in the next one, nobody does. The house staggers. **Every protection can also be the thing that pushes.**

(In our experiment, the shelf and the board share the same two processors. If each of them had a computer of its own, the second house would probably stand up. The first one would not.)

**The fourth house** has the box of chapter [6.6](06-data-access-in-rust.md): ten lines, and a patience of 300 milliseconds. Of course it cannot help 1,000 visitors either. But ten questions at once are done in less than half a second, so somebody is still there who can write the note. When the board comes back, everything is good again within a second. **A small door is the best insurance for a house that has fallen.** Whoever makes the box larger because it is always full takes this insurance away.

**In the fifth house**, one goes for all, even if there is no board. First we look who is on his way already in our own house, then what stands on the board, and only then, somebody goes to the shelf. So it does not matter any more how often we are wrong about the board. No visitor notices that something is missing.

### September 23, 2010

On this day, Facebook was gone for two and a half hours. It was the worst outage in more than four years. Afterwards, the company [explained why](https://engineering.fb.com/2010/09/23/uncategorized/more-details-on-today-s-outage/). There was a program that looked after certain settings. If a value in the cache was wrong, it threw it away, and took the right one from the database. This is a good idea, as long as the value in the database is right. On this day, somebody had changed it, and the new value was itself taken for a wrong one.

So every single house saw a wrong value, threw it away, and asked the database. Hundreds of thousands of questions a second arrived there. And when the database could not answer any more, the houses took this error for a wrong value, too, and threw away the next note. Even after the setting had been repaired, it did not stop: as long as some questions got no answer, more notes were thrown away, and there were more questions. At the end, there was only one way out of this circle. They switched off the whole site, and let the people back in slowly.

Researchers have collected [22 such failures](https://www.usenix.org/conference/osdi22/presentation/huang-lexiang) from eleven organisations. Of 15 major outages at Amazon’s cloud in ten years, at least four were of this kind.

### What helps

- **One goes for all**, in every house, and also without the board.
- **A small box, and little patience.** Whoever cannot be served should hear it at once.
- **An old page is better than none**, if nobody gets hurt by it. So keep it longer than it is fresh.
- **An error is not an answer.** Never wipe a note because the shelf did not answer, and never write an error on it as if it were true.
- **Open the doors slowly.** Fill the board first, and then let the people in. A new house in the row, or a new Redis, begins with an empty desk, too.
- **Pull the plug yourself**, on a quiet morning, when everybody is awake. Then you know the answer to the second test.

## [L4] The other way round

So far, we have only remembered what stands on the shelf. One can also turn it round: first write it on the note, and let it wander to the shelf later. For this, there are three names, and people mix them up all the time:

| Name | Whoever writes | When is it done? | What is lost if the house falls? |
| --- | --- | --- | --- |
| **Write-around** | changes the shelf, and wipes the note | When it stands on the shelf | Nothing |
| **Write-through** | gives it to the cache, and the cache puts it on the shelf at once | When it stands in both places | Nothing |
| **Write-behind** (or *write-back*) | writes the note, and goes home | When it stands on the note | Everything that is still on its way |

The first way is what Rides does with everything that belongs to a guest. The second one has the note ready before anybody asks for it. This is good if everything that is written is also read soon. Otherwise, the desk is full of notes that nobody needs. And it needs somebody who stands in front of both places, because we have seen what happens when two people write at the same time.

The third way is the dangerous one. So why does anybody want it?

### A thousand cars

Every car of Rides says every four seconds where it is. With a thousand cars, these are 15,000 signs in a minute. What does it cost to write them down?

```text
1,000 cars, and 14,991 signs in a minute

for each sign                     the server works  bytes in the log  lost at most
a row for every sign                       45.4 µs               112       nothing
a row for every car and minute              1.1 µs                16      a minute
only the last one, on the board            21.7 µs                 -     the board
```

If every sign gets a row of its own, PostgreSQL works 45 microseconds for each, because each of them is a question and a transaction of its own. If we keep the signs in our hand, and write one row for every car and every minute, each sign costs forty times less, and needs a seventh of the room. This is write-behind. And the price stands on the right: if our house falls, a minute is gone.

May this minute get lost? It depends on who needs it. For the bill, somebody wants to know which way a car has taken. If a minute is missing there, one can still draw a line from the last sign before it to the first one after it. For a wish, or for money, the answer would be no. **Write-behind is for things that may get lost: places, counters, the time when somebody was last seen.** For all others, we have promised something that is not true yet.

### Who is near the harbour?

A guest at the harbour does not want to know the way that a car has taken. She wants to know where it is now. For this, the last sign is enough, and nobody needs an older one. So it does not have to go to the shelf at all. Chapter [0.10](../part-00-orientation/10-from-app-to-model.md) has promised us a dictionary with the places of the drivers. Here it is:

```text
GEOSEARCH cars FROMLONLAT -9.136 38.707 BYRADIUS 1 km ASC COUNT 3 WITHDIST
[['car:796', '0.0122'], ['car:978', '0.0277'], ['car:508', '0.0815']]
38 µs of work for this question
```

`GEOADD` puts a car on a map, and `GEOSEARCH` finds those that are near a place, together with the distance in kilometres. Is this a cache? If the board falls, the map is empty. But after four seconds, every car has said again where it is. So nothing is lost that does not come back by itself. **What renews itself needs no shelf.**

### Car 7 has gone home

There is a trap in this map, and it is the oldest one of this chapter. The driver of car 7 went home at second 20, and he told nobody. What does our map say?

```text
nothing heard since second 40: ['car:7']
but the board still knows a place for 1000 cars
```

The map still shows him, at the place where he was last. He stands there like Sandy Island, until somebody notices that nobody ever gets into this car. A whole key can have a time to live, but a single car on the map cannot. So we need a second list on which stands when each car was last heard. Whoever has said nothing for twenty seconds goes from both.

We have seen the same with the bell. Silence can mean that everything is as it was. It can also mean that there is nobody any more who could say something. **One cannot hear the difference. So somebody has to say from time to time that he is still there.**

## [L4] In practice

### What Rides remembers

At the end of the week, Oscar and Clara write down what they have decided. For each answer, there are the same four questions: where does the note lie, how old may it be, who tells it, and what happens if it is gone?

| Answer | Where | How old? | Who tells it? | If it is gone |
| --- | --- | --- | --- | --- |
| Whose badge is this? | Own desk | Hardly ever a millisecond, and in the worst case ten minutes | The table | Ask the shelf |
| The page of a guest | Own desk | The same | The table | Ask the shelf |
| The page of the whole town | Board | A minute, as long as many people ask, and an hour at most | Nobody. One goes for all | Ask the shelf, but only one |
| Where is each car? | Board only | Four seconds | The car itself | Wait for four seconds |
| The digits with which a guest comes in | Board only | They are the truth, and no copy | – | She asks for new ones |
| A wish, a price, money | No note | – | – | – |

The last line is a decision, too. Nobody wins anything there, because everybody asks only once. And whoever remembers money will sooner or later pay it twice.

Notice that most of our notes lie on our own desk. For a house with a few thousand guests, PostgreSQL and a bell are enough. Redis is there for only two things: for an answer that is expensive for all houses, and for things that come and go. If somebody asks us whether we need it at all, we can say what for.

### Two kinds of things in one room

On the board stand notes, which are copies. The digits of our guests stand there, too, and in many houses also the badges of everybody who is logged in. These are no copies of anything. This is dangerous, and one only sees it when the room is full. We write down a thousand badges for a month, and then notes come until Redis has to send somebody home. It can choose in different ways, and one line in its settings says how:

```text
who has to go         badges that are left     notes   Redis said no
noeviction                           1,000    27,275          32,725
allkeys-lru                             19    27,111               0
allkeys-lfu                            367    27,165               0
volatile-lru                            38    27,098               0
volatile-ttl                         1,000    27,046               0
```

- **noeviction** is how Redis comes out of its box. Nobody has to go. But it says no to every new note, and also to every new badge.
- **allkeys-lru** is what one often reads as advice for a cache. It is right if there are only notes. Here, it has thrown out 981 of a thousand guests, only because they had not been there for a moment.
- **volatile-ttl** begins with whatever would go soonest anyway. This has saved all badges here, because a note lives for a minute, and a badge for a month. With other times, it would be different.

The best answer is not in the table: **two rooms**. One Redis for copies, which may be full and may forget, and one for everything else, which may not. Then nobody has to think about it any more.

### What others do

How long do others keep their notes, and how many questions find nothing? In 2020, Twitter gave away more than questions. There is also a table with 54 of its caches. For two of them, something is missing, and the other 52 look like this:

```text
52 caches of Twitter in March 2020

they keep an answer for       caches     of 100 questions find nothing
a minute or less                   8    0.22 to 59, the middle one 3.5
up to an hour                     11    0.43 to 53, the middle one 4.9
up to a day                       20   0.20 to 99, the middle one 12.7
longer                            13    0.02 to 37, the middle one 0.8

the middle one of all: 3.2 of 100, and it keeps an answer for 8 h
at most 1 of 100: 18 caches, more than half: 6
at least 30 of 100 questions write something: 19
the shortest time is 20 s, the longest 30 d
```

![There is no normal cache. A cloud of 52 dots, one for each cache. To the right goes the time for which it keeps an answer, from 20 seconds to 30 days, and up goes the part of all questions that find nothing, from 0.02 to 99 of 100. The dots lie everywhere, and one can see no line. Six of them lie in the band at the top, where more than half of all questions find nothing. The middle is at 3.2 of 100 and at 8 hours. Source: clusters.out](images/8-12-there-is-no-normal-cache.png)

*A cloud of 52 dots, one for each cache. To the right goes the time for which it keeps an answer, from 20 seconds to 30 days, and up goes the part of all questions that find nothing, from 0.02 to 99 of 100. The dots lie everywhere, and one can see no line. Six of them lie in the band at the top, where more than half of all questions find nothing. The middle is at 3.2 of 100 and at 8 hours. Source: clusters.out*

There is no such thing as a normal cache. The middle one keeps an answer for eight hours, and 3 of 100 questions find nothing. But in six of them, more than half of all questions find nothing, and somebody has still decided that they pay. And in 19 of them, at least 30 of 100 visitors do not want to read anything. They write. This surprises many people. [The authors of the paper](https://www.usenix.org/conference/osdi20/presentation/yang) ask everybody who builds caches to think of them, too.

### What goes wrong

- **Something is missing in the key.** The guest, the language, the filter, the day. The result is somebody else’s page. Test it with two guests who ask for the same thing.
- **The version is missing in the key.** On Monday, the note has three fields, and on Tuesday, the new program expects four. During the change, both programs run side by side, and read each other’s notes. So the number of the format belongs in the key: `town:2`.
- **No time to live.** “We always wipe it.” Until one day, somebody forgets it, and the note stays for ever.
- **An error on a note.** The shelf was down for a second, and the note says for an hour that there is nothing.
- **A page for one guest that everybody may keep.** If `public` stands on it, a CDN shows it to strangers (chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md)).
- **The note as the truth.** Somebody reads a number from a note, adds one, and writes it to the shelf. Whoever wants to change something asks the shelf (chapter [6.5](05-relational-databases-in-depth.md)).
- **One note for everybody.** If all of Lisbon wants the same note, then one Redis has to answer all of these questions, and ten others stand beside it with nothing to do. Such a **hot key** belongs on the desk of each house, if only for one second.
- **A cache in front of a cache in front of a cache.** Each one is good for a minute. Nobody knows any more why the page is wrong.

### What to watch

Four numbers are enough for the beginning. **Misses in a second**: this is the work of the shelf, and the hit ratio hides it. **Walks at the same moment**: how many people are on their way for the same answer? **The age** of what we hand out. And **how many notes had to go because the room was full**, and how many because they were too old. If nobody ever goes because the room is full, then more room does not help.

And how does one notice that a note is wrong? Nobody complains about an old page. He thinks that he has made a mistake himself, as Nuno did. So a program has to complain. At Facebook, [one of them](https://engineering.fb.com/2022/06/08/core-infra/cache-made-consistent/) behaves like a guest who has heard the news already, and says something if he still gets the old answer. With this, and with better bells, the part of wrong notes in one of their caches fell from one in a million to one in ten billion. In our house, a small version of it is enough: for one question of a thousand, ask both the note and the shelf, and compare.

## [L4] Guarantees and limits

What may our guests rely on? Whoever puts a note between a guest and the truth should be able to say it in a few sentences.

### What we promise

1. **Whoever changes something sees it at once**, if he asks the same house again. This has a name, too: *read your own writes*. The house wipes its note before it says that something is done.
2. **All other houses know it at nearly the same moment**, as soon as the bell has rung. In our measurement, it never took more than four milliseconds longer. If the bell is broken and nobody notices it, it takes ten minutes at most.
3. **If a house cannot hear the bell, it remembers nothing.** It gets slower, but it does not say anything that is old.
4. **The page of the town is never older than an hour.** As long as the shelf answers, and visitors come all the time, it is 66 seconds at most, plus one walk. And this is also true for whoever has kept it in his browser.
5. **If the board is gone, nobody gets an error for this.** Everything stands on the shelf, except the places of the cars and the digits, for which somebody has to ask again.

### What we do not promise

- **Time can run backwards.** A guest asks at house one, which has heard the bell already, and sees her umbrella. A moment later, she asks at house two, which has not, and the umbrella is gone again. With us, this gap is hardly ever as wide as a millisecond, so nobody will notice it. With a page that is good for a minute in each house, everybody sees it. This is a reason to keep such a page on the board, where all houses see the same one.
- **Two notes need not fit together.** One is from ten o’clock, and the other one from one minute past. Whoever adds up numbers from two notes gets a sum that was never true. Put what belongs together on one note.
- **A line can be dead without saying so.** We forget everything when the line of the bell is cut. But if somebody pulls out a cable in the middle, there is nobody who tells us, and for a while, the line only looks quiet. For this day, there are the ten minutes. A house that wants to know it sooner has to ring itself from time to time, and listen if it hears anything.
- **Not everything rings.** A trigger for each row does not notice when somebody empties the whole table with `TRUNCATE`, or when he has switched the triggers off. Whoever does this has to restart the houses, or to ring by hand.
- **One line of the ten only listens.** This is the rent for the bell.

### Things that look the same

A cache has many relatives. All of them are copies of something. One can tell them apart with three questions: who writes them, how do they hear of a change, and may one throw them away?

|  | Who writes it? | How does it hear of a change? | May it be thrown away? |
| --- | --- | --- | --- |
| **Cache** | Whoever asked for it | A clock or a bell, or not at all | At any time |
| **Buffer** | Whoever produces something, and somebody else is slower | It holds the only copy | Never |
| **Index** (6.5) | The database | In the same transaction, always | Yes, but building it takes a while |
| **Materialized view** (11.6) | The database, when somebody asks for it | Only when somebody says `REFRESH` | Yes |
| **Replica** (8.4) | The database, all of it | From the log, a moment later | Yes, as long as there is another one |
| **CDN** (4.8) | It is a cache that belongs to somebody else | A clock, and somebody whom we can call | At any time |

An index is the most careful of them. It is always right, because it is changed together with the table. And every change has to wait for it. A cache is right most of the time, and nobody waits for it. Between these two ends lies everything that we have built in this chapter.

## [L5] A full room is a clock

There are two reasons why a note goes: its time is over, or the room is full. For the first one, we have had a formula since the beginning of this chapter. For the second one, we had to play a million questions. Can we calculate this as well, before we buy the room?

### Every note has the same time

Look at the row of LRU. A note begins at the front. Whenever somebody asks for another one, it moves back a little, and when it has reached the end, it goes. How long does this take? This depends on what all the others are asked for. And it hardly depends on the note itself, if there are many of them. So all notes have nearly the same time *T*.

From here, everything is simple. In LRU, a note is still here if somebody has asked for it within the last *T* seconds. If the questions for page *i* come by chance, *λ*ᵢ times a second, this has the probability

```math
h_i = 1 - e^{-\lambda_i T}
```

In FIFO, a question does not give a note any more time. So it lives for *T*, no matter how often somebody needs it. This is exactly our note with a time to live, and we know its formula already:

```math
h_i = \frac{\lambda_i T}{1 + \lambda_i T}
```

But what is *T*? We do not know it yet. We do know how many notes have room. And the sum of all probabilities is the number of notes that are here on average. So we look for the time at which the sum fits the room *C*:

```math
\sum_i h_i(T) = C
```

The larger *T* is, the larger is the sum. So we can halve the interval again and again, until we have it. This is called **Che’s approximation**, after [Hao Che and two others](https://doi.org/10.1109/JSAC.2002.801752), who described it in 2002.

### Is it right?

`full.py` takes the million rides of our year. For three rooms, it calculates the misses from nothing but the number of rides of every guest. Then it plays all of them:

```text
the million rides of our year: of 100 questions, so many find no note

                  longest quiet goes (LRU)              first in goes (FIFO)
  room for            time   formula    played            time   formula    played
       100           0.9 h      97.2      97.2           0.9 h      97.2      97.3
     1,000          10.1 h      76.4      76.5          11.2 h      78.2      78.3
     3,000          40.2 h      45.1      45.4          52.9 h      49.7      50.0
```

The formula is never wrong by more than 0.3 of 100. It has needed no program that plays anything, and no order of the questions, only how often everybody comes.

Look at the columns with the time. In a room for 1,000 guests, a note stays for ten hours, although nobody has said anything about ten hours. **A room is a clock that nobody has set.** This helps in practice:

- If our notes are good for a minute, and the room gives them ten hours, then the room is never full. A larger one changes nothing.
- If they are good for a day, and the room gives them ten hours, then the day is never reached. A longer time changes nothing.

So before you change one of the two numbers, find out which of them decides. In Redis, two counters tell you: `expired_keys` and `evicted_keys`.

Where does the formula fail? It believes that the questions for a page come by chance, at any time. If everybody asks for the news of today, and tomorrow for others, this is not true. And it knows nothing about our hand.

## [L5] The best time

“A minute”, Clara said at the beginning. Why a minute? Because it is a round number. Can one calculate the best time?

### Two costs

If a note is good for a long time, we walk rarely, but many answers are wrong. If it is good for a short time, it is the other way round. For this, one has to say how bad a wrong answer is, compared with a walk. Let a walk cost *C*, and a wrong answer *S*, both in the same unit. This is a decision of the house, and not of the computer.

There are *λ* questions in a second, and *μ* changes. If a note is good for *τ* seconds, then somebody walks about 1/*τ* times in a second. And of the *λ* questions, the part *μτ*/2 is wrong, as we have calculated above. So one second costs

```math
K(\tau) \approx \frac{C}{\tau} + \lambda S \cdot \frac{\mu \tau}{2}
```

The first part falls, and the second one rises. At the lowest point, the derivative is zero:

```math
-\frac{C}{\tau^2} + \frac{\lambda \mu S}{2} = 0 \qquad\Rightarrow\qquad \tau^{*} = \sqrt{\frac{2C}{\lambda \mu S}}
```

This is an old friend. In 1913, Ford Harris asked himself [how many parts a factory should make at once](https://doi.org/10.1287/opre.38.6.947). If it makes many, the machine rarely has to be set up, but the parts lie around in the store. He found the same root. A note is a store of answers, and getting old is its rent.

### For the page of the town

A walk costs 12,000 microseconds of work. 200 people ask in a second, and the page changes 900 times a day. How bad is it if somebody sees one umbrella too few? Hardly at all. Clara says: as bad as 10 microseconds of work.

![At the best time, the walks cost as much as the wrong answers. Three lines over the time for which a note is good, from 4 to 544 seconds. The cost of the walks falls from 2,996 to 22 microseconds in a second, and the cost of the wrong answers rises from 41 to 1,648. They cross near 34 seconds. There, both together are lowest, with 669 microseconds. With 17 seconds it is 873, and with 68 it is 743. Source: full.out](images/8-13-at-the-best-time-the-walks-cost.png)

*Three lines over the time for which a note is good, from 4 to 544 seconds. The cost of the walks falls from 2,996 to 22 microseconds in a second, and the cost of the wrong answers rises from 41 to 1,648. They cross near 34 seconds. There, both together are lowest, with 669 microseconds. With 17 seconds it is 873, and with 68 it is 743. Source: full.out*

- **The best time is about half a minute.** The formula says 34 seconds. The program has also tried out all times, and has found 39. So Clara’s minute was not bad at all.
- **Around the best point, the curve is flat.** With twice the time, a second costs 11 percent more, and with half of it 30. So do not look for the third digit. The size has to be right: seconds, minutes or hours.
- **The root makes everything mild.** If four times as many people ask, the best time is not a quarter as long, but half as long. If a wrong answer is a hundred times as bad, it is a tenth.

At the best point, both costs are the same. This is a test that one can make without any formula: if your house spends far more on walks than on wrong answers, then the notes may live longer.

And what if nobody can say what a wrong answer costs? Then turn the question round. “We have chosen a minute.” What must a wrong answer cost, so that a minute is the best time? The formula says: 3 microseconds of work. If somebody in the house now shouts “It is much worse than that!”, then a minute was too long.

## Summary

- **A cache is a place for answers that somebody may need again.** It does not pay because the answer is slow. It pays because somebody asks again before it is old. If *x* more questions come while a note is good, then *x* of *x* + 1 find it.
- **Count the misses, not the hits.** From 98 to 99 hits of 100, the shelf has half as much to do.
- **Everything on which the answer depends belongs in the key**: the guest, the filter, the day, the number of the format. If the guest is missing, strangers read her page.
- **A room that is full has to send somebody home.** To mark whoever is asked for, and to let a hand walk along the row, is simpler than LRU, and it was better in all of our rows.
- **There are two ways to live with a copy.** A clock throws it away after a while. A bell says that it is wrong. What changes rarely and has to be right wants a bell. What changes all the time and may be a little old wants a clock. And whoever has a bell needs a clock as well, for the day on which the bell is broken.
- **First the shelf, and then the note, and wipe it instead of writing it.** Even then, one order of ten is wrong: somebody has read the old answer, and writes it down after the wiping. A slip of paper or a count of the rings closes this gap.
- **The table should ring, and not the program.** A trigger does not forget anything, it also rings when somebody types something by hand, and it only rings if the change is stored. First the notes, and then whoever waits for news.
- **Whoever cannot be told that he is wrong must not remember anything.**
- **One goes for all.** When a note gets too old, everybody comes at the same moment. Inside of a house, `Together` holds them back, and between houses, a slip on the board. If the page may be a little old, nobody has to wait at all.
- **First the question, and then the note.** One line in the settings made our most expensive question seven times as quick.
- **Throw away all notes, and see whether the house is still standing.** The better a cache is, the deeper is the fall. A small box of lines and little patience let a house stand up again.
- **On one line for everybody, nobody gets somebody else’s answer.** In a careless box of lines, a hundred visitors who hung up gave strange pages to 74,000 others.
- **Two kinds of things need two rooms**: copies that may get lost, and things that may not.

### Words

| Word | Meaning |
| --- | --- |
| **Cache** | A place for copies of answers that somebody may need again |
| **Hit**, **miss** | There is a note. There is none, and somebody has to walk |
| **Fresh**, **stale** | The note says the same as the shelf. It does not any more |
| **Key** | The name of a note, with everything on which the answer depends |
| **Time to live** (**TTL**) | So long, a note is good |
| **Jitter** | A little chance, so that not all notes get too old at the same moment |
| **Invalidate** | To tell a note that it is wrong. We wipe it |
| **Evict** | To send a note home because the room is full |
| **FIFO**, **LRU**, **SIEVE** | Who goes? The oldest. Whoever has been quiet for the longest time. The first one without a mark |
| **Cache-aside** | Whoever asks looks for the note himself, walks, and writes one |
| **Write-around**, **-through**, **-behind** | Only the shelf. Both at once. First the note, and the shelf later |
| **Lease** | A slip. Only whoever still has it may write the note |
| **Stampede** | Everybody walks at the same moment, because a note is gone |
| **Single flight** | One walks, and all others wait for him |
| **Stale while revalidate** | Everybody gets the old page, and one goes for a new one |
| **Negative caching** | To remember that there is nothing |
| **Metastable failure** | What has pushed the house is gone, and it still does not stand up |
| **Hot key** | One note that everybody wants |
| **Multiplexing** | Many talk on one line |

## Exercises

1. **L2.** Would you remember these answers? For how long, and who tells the note when it is wrong? (a) The opening hours of the reception. (b) Where is the car that is coming to me? (c) How many guests does Rides have? The number stands on our first page. (d) How many cars are free? This is for the colleague who sends them. (e) Is this the right code for the door?
2. **L2.** In `hotel.py`, a note for ten seconds leads to exactly 8,640 walks. Why? And how many walks are there if it is only good for four seconds? What does the formula say, and why is it wrong here?
3. **L2.** Nuno has typed in two hats. Three colleagues have a proposal. (a) A note is only good for five seconds. (b) After Nuno has typed something, his page shows it, without asking anybody. (c) The house wipes the note as soon as it has stored something. What does each of them help, and against what does it not help?
4. **L3.** You can choose between two caches. One lies on your own desk: 0.01 milliseconds for a look, and 95 of 100 questions find a note. The other one stands in the corridor: 1 millisecond, and 99 of 100, because all houses share it. A walk takes 20 milliseconds. Which one is quicker for the guests? And which one would the shelf choose?
5. **L3.** Somebody opens a page three times an hour, by chance. How long must a note be good, so that 9 of 10 questions find one? And how many answers are wrong then, if the page changes once a day?
6. **L3.** There is room for three notes. Somebody asks for *a b c d d c e f d c*, one after the other. Who finds a note with LRU, and who with the hand? Which notes does LRU throw away by mistake?
7. **L3.** “Which cars are free near me?” The phone sends its place with five digits behind the point. A colleague makes this place a part of the key, and remembers the answer for a minute. In a day, 40,000 people ask, from everywhere in Lisbon. The city has 100 square kilometres. What goes wrong? Does it help to round the place to 0.001 degrees, or to 0.01?
8. **L3.** In one night, somebody asks for a million things that do not exist, each time with another number. What does this do to a cache that also remembers *nothing*? Name three remedies.
9. **L4.** “We wipe the note twice”, somebody proposes, “once before the change, and once after it.” Is this better than once after it? Count the orders, first without a fall, and then with somebody who falls after the change.
10. **L4.** A program changes the shelf and writes the new answer on the note, all inside of one transaction: first `UPDATE`, then `SET` in Redis, then `COMMIT`. What can go wrong?
11. **L4.** If the line of the bell is cut, our house forgets everything. But if the line is dead and nobody says so, the house goes on for up to ten minutes. Build something that notices it within three seconds. What does it cost, and why should it not be 50 milliseconds?
12. **L4.** A guest sees her umbrella on the page. She opens the page again, another house answers, and the umbrella is gone. How do you prevent this, without the houses talking to each other?
13. **L4.** There is a way without any slip. Shortly before the end of a note, every visitor throws dice. He goes for a new one if −*wβ* ln *u* is larger than the time that is left. Here, *u* is a random number between 0 and 1, *w* is the length of a walk, and *β* is 1 or 2. How often does nobody go before the end, if 200 visitors come in a second, and a walk takes 12 milliseconds?
14. **L4.** The board has fallen, and we have twenty houses. In each of them, one goes for all. A walk needs 12 milliseconds of work, and PostgreSQL has two processors. How long does a visitor wait at most? What if everybody went himself, with 1,000 visitors a second?
15. **L5.** A shop has 100,000 articles, and people ask for each of them equally often, by chance. There is room for 10,000 notes. How many questions find one with LRU? With FIFO? With the hand? You do not need to play anything.
16. **L5.** For the page of the town, the best time was 34 seconds. What is it if four times as many people ask? If a wrong answer is a hundred times as bad? If a walk takes 80 milliseconds instead of 12?

### Answer sketches

1. (a) For a day, and somebody rings if they change. (b) No. She looks at it because it changes. The last sign on the board is no copy, it is all that anybody knows. (c) For an hour or for a day. Nobody will count them after you. (d) No. Whoever sends a car has to know the truth. For a guest, the same number may be a minute old. (e) Never. A code is good for one single time, and a note would let it in twice.
2. The questions come exactly every five seconds. The one after five seconds finds the note, and for the one after ten seconds, it is too old. So every second one walks. With four seconds, no question ever finds anything, and there are 17,280 walks. The formula says that 0.8 of 1.8 questions find a note, so 44 of 100, because it believes that they come by chance.
3. (a) makes the gap smaller, and does not close it. Whoever is quick still sees nothing. (b) helps Nuno, on this one page. His colleague at the next desk does not see the hat. (c) helps everybody who asks this house. If there are several houses, the bell has to ring.
4. On the desk: 0.01 + 0.05 · 20 = 1.01 milliseconds. In the corridor: 1 + 0.01 · 20 = 1.20. So the desk is a little quicker. But the shelf has five times as much to do with it. One can also have both: first the desk, then the corridor, then the shelf.
5. Nine questions have to come while a note is good, so three hours. In this time, there are 3 / 24 = 0.125 changes, and 5.4 of 100 answers are wrong. This is a high price for a page that hardly anybody opens.
6. LRU: only the second *d* and the second *c* find something. When *e* and *f* come, *d* and *c* have to go, although everybody needs them. With the hand, both have a mark. It takes away the marks, and sends *e* home, for which nobody has asked twice. So the last *d* and the last *c* find their notes, too: four instead of two.
7. With five digits, nearly every question has a key of its own, and no note is ever found. With 0.001 degrees, a square is 111 by 87 metres. Then there are 10,400 keys, and 0.3 of 100 questions find a note. With 0.01, there are 104 keys and 21 of 100. But now a square is a kilometre long, and *near me* is not true any more. This question does not want a note. It wants a quick map, such as the one with the thousand cars.
8. It fills the room, and the notes that somebody needs have to go. Remedies: a small room of its own for *nothing*, with a short time. A Bloom filter that knows all numbers (chapter [4.3](../part-04-how-software-works/03-operating-systems.md)). And here, the simplest one: our numbers go up one by one, so whoever asks for one that is higher than the last one gets his answer without any walk.
9. No. 3 of 20 orders are wrong. It is still the same mistake: the reader asks before the change, and writes after the last wiping. If whoever changes something falls after the change, then only the first wiping has happened. This is the second line of our table, and 6 of 10 orders are wrong. It would help to wipe a second time after a few seconds, when all slow readers are back. This does not close the gap, but it makes it very narrow.
10. The `COMMIT` can say no. Then something stands on the note that has never happened. Between `SET` and `COMMIT`, everybody reads something that is not true yet. And if one turns it round, the program can fall between `COMMIT` and `SET`. The two shelves have no common transaction.
11. Once a second, the house rings itself, on another line. If it has heard nothing for three seconds, it goes to sleep, as if the line had been cut. This tests the whole way, from the database to our ear. It costs one short message a second for each house. With 50 milliseconds, a database that is only slow for a moment would make us forget everything, and then it would have even more to do.
12. Every page carries a number: the last change that it knows. The phone sends it along next time. A house with an older note does not use it, and walks. Or the same guest always comes to the same house. This is simpler, until this house falls.
13. Whoever comes *g* seconds before the end goes with the probability e^(−*g* / (*wβ*)). If one adds this up for all visitors, then on average *λwβ* of them go early, here 2.4. By chance, it is nobody with the probability e^(−2.4), in 9 of 100 cases. With *β* = 2, it is 0.8. In our program, it was 8.8 and 0.9. This way is [from 2015](https://doi.org/10.14778/2757807.2757813). It needs no slip, but sometimes two or three go at once.
14. Twenty walks share two processors, so each of them takes 20 · 12 / 2 = 120 milliseconds. Whoever comes shortly after one has set out waits for him, 120 milliseconds at most. More houses make it slower, but nobody falls. If everybody goes himself, every second brings 12 seconds of work, and there are only two seconds to do it.
15. In all three, 10 of 100. The sum of all probabilities is the number of notes, and here, all of them are the same: 10,000 / 100,000. If everybody wants everything equally often, there is nothing to learn from the past. Only the prophet would be better.
16. Half as long, 17 seconds. A tenth, 3.4 seconds. And √(80 / 12) = 2.6 times as long, 88 seconds. Whoever makes the question quicker can also afford younger answers.

## Interview questions

- **L2. When does a cache pay?** When somebody asks the same question again before the answer is old. I would first estimate how many questions come while a note is good. If it is fewer than one, I need no cache, no matter how slow the answer is.
- **L2. Your hit ratio goes from 98 to 99 percent. Is this worth any work?** Yes. The shelf only sees the misses, and there are half as many now. This is why I look at misses in a second, and not at the ratio.
- **L2. Expiry or invalidation?** Expiry counts time, and invalidation counts changes. If something changes rarely and has to be right, I want to be told. If it changes all the time and may be a little old, a clock is simpler. And a note with a bell still gets a time to live, for the day on which the bell is broken.
- **L3. What belongs in the key?** Everything on which the answer depends: who asks, for what, with which filter, in which language, and the version of the format. I test it with two users who ask for the same page. And I try to have few different keys, because otherwise nobody ever finds a note.
- **L3. What is wrong with LRU?** Two things. Every hit has to change the order, so many readers wait for the same lock. And one long walk through things that nobody needs twice throws out everything good. SIEVE only sets a mark for a hit, and sends home quickly what nobody has asked for again.
- **L3. Explain cache-aside, write-through and write-behind.** In the first one, whoever asks looks for the note, walks if there is none, and writes one. Whoever changes something wipes it. In the second one, every change goes through the cache to the shelf at once. In the third one, it goes to the cache, and to the shelf later. This is the quickest one, and it can lose things.
- **L3. How long should a note be good?** I ask what goes wrong if the answer is an hour old, a minute old, a second old. This is a question for the people who use it, and not for me. And I add a little chance, so that not all notes end at the same moment.
- **L3. Why one line to Redis, and not a pool?** Redis answers in the order of the questions, and it is quick. So hundreds of tasks can share one line, and their questions travel in one letter. There is also no moment at which a task owns the line. With a pool, somebody who hangs up in the middle can leave an answer behind, and the next one reads it.
- **L4. Database first or cache first? Delete or update?** The database first, and then delete. If I delete first, somebody reads the old value in between and writes it back. If I update instead, two writers can overtake each other. To delete twice does no harm.
- **L4. And now everything is right?** Not quite. Somebody can miss, read the old value, and write it down after my delete. A lease closes this: he may only write if his token is still there. And my process can fall between the two steps. So I would rather let the database say what has changed, with a trigger or from its log.
- **L4. What is a stampede, and what do you do?** A popular note ends, and everybody walks at the same moment. I let one go for all: in the process with single flight, between processes with a lease. If the answer may be a bit old, I hand out the old one, and renew it behind the scenes. But first, I look at why the question is so slow.
- **L4. Redis is down. What happens to your service?** This must not be answered on the day itself. If 99 of 100 questions find a note, the database now gets a hundred times as many. I need a small pool with little patience, one walk for all, and an old answer where it is allowed. And I would have tried it before, on a quiet morning.
- **L4. What is a metastable failure?** The house stays down, although the reason has gone. For example, every request takes longer than the users wait. So all work is thrown away, no note is written, and the next ones have to walk again. Only less load helps. So I let most people go at once, and open the doors slowly.
- **L4. A cache in the process, or Redis?** In the process, a look costs a fraction of a microsecond, but each process has its own notes, and all of them have to be told. In Redis, all see the same, and a new process does not begin with nothing. I take the process for what is needed again and again, and Redis for what is expensive to make.
- **L4. Sessions and cached pages lie in the same Redis. Good idea?** No. When it is full, one setting decides who has to go, for both. Either users are logged out because of some pages, or nobody can log in because the pages take all the room. I would take two of them, one that may forget, and one that may not.
- **L4. How do you find out that your cache is wrong?** Users do not report it. They think that it is their own mistake. So a program has to look: for one question of a thousand, it asks both, compares, and counts. I also watch the age of what we hand out.
- **L5. Can you calculate the hits of an LRU cache without playing the requests?** Yes, if I know how often each page is asked for. In a full cache, each note stays for nearly the same time. I look for the time at which the expected number of notes fits the room. Then a page has a hit with the probability 1 − e^(−*λT*). This is Che’s approximation, and for our data, it was right to within half a percent.

## Further reading

- **For everybody.** [Obituary: Sandy Island (1876–2012)](https://www.earthbyte.org/Resources/Pdf/Seton_etal_SandyIsland_EOS2013.pdf) by Maria Seton and others, 2013. Two pages about how a mistake lives on in copies. The best text about caches that never mentions the word.
- **For everybody.** [Ruth Belville](https://www.rmg.co.uk/stories/time/greenwich-time-lady-ruth-belville), from the museums in Greenwich. How one sells a time that is good for a week.
- **L3.** [Key eviction](https://redis.io/docs/latest/develop/reference/eviction/) and [Client-side caching](https://redis.io/docs/latest/develop/reference/client-side-caching/), from the documentation of Redis. The second one is our bell, built into Redis.
- **L3.** [HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111), RFC 9111, and [the two extensions](https://www.rfc-editor.org/rfc/rfc5861) for old pages, RFC 5861. What you may tell the browser of your guest.
- **L3.** [SIEVE is Simpler than LRU](https://www.usenix.org/conference/nsdi24/presentation/zhang-yazhuo) by Yazhuo Zhang and others, 2024, and [FIFO queues are all you need for cache eviction](https://doi.org/10.1145/3600006.3613147) by Juncheng Yang and others, 2023. How much one can still find in a question that is sixty years old.
- **L4.** [Scaling Memcache at Facebook](https://www.usenix.org/conference/nsdi13/technical-sessions/presentation/nishtala) by Rajesh Nishtala and others, 2013. Leases, bells from the log of the database, and a small spare board for the day on which the large one falls. If you only read one of them, read this one.
- **L4.** [Cache made consistent](https://engineering.fb.com/2022/06/08/core-infra/cache-made-consistent/), from Meta, 2022. Nine years later, in the same house: how one finds the last wrong notes.
- **L4.** [More Details on Today’s Outage](https://engineering.fb.com/2010/09/23/uncategorized/more-details-on-today-s-outage/) by Robert Johnson, 2010. One page, written on the evening of the same day.
- **L4.** [Metastable Failures in the Wild](https://www.usenix.org/conference/osdi22/presentation/huang-lexiang) by Lexiang Huang and others, 2022. What has pushed the house has gone, and it still lies on the ground.
- **L4.** [A large scale analysis of hundreds of in-memory cache clusters at Twitter](https://www.usenix.org/conference/osdi20/presentation/yang) by Juncheng Yang, Yao Yue and K. V. Rashmi, 2020. Our real questions come from here.
- **L5.** [Hierarchical Web Caching Systems](https://doi.org/10.1109/JSAC.2002.801752) by Hao Che, Ye Tung and Zhijun Wang, 2002. In the middle stands the formula that makes a clock out of a full room.
- **L5.** [How Many Parts to Make at Once](https://doi.org/10.1287/opre.38.6.947) by Ford Harris, 1913. The root for the best time, invented for a factory.

On the maps of the world, Sandy Island is gone now. Those who look after the data have taken it out, and in the next version, there was only water. Somewhere, somebody still has an old one.

The guest has picked up his grey hat. But on the page of the hotel, there is still another one, and Nuno has looked for it in the back room for a whole evening. It is there because somebody has typed it in, and it will stay until somebody says that it has never existed.

This will not happen again. The page of the hotel still asks every five seconds, but PostgreSQL only hears six of these questions in an hour. If somebody types in a hat, it stands there at once. Oscar looks at his counter, and for the first time this week, he has nothing to say.

On the evening of January 1, Clara sits at home on her sofa. She wants to know whether it is really as quick as everybody says. So she takes her own phone. In the settings of the app, there is a line for the badge. She deletes her own one, and types in the word that she has seen a hundred times in our tests: `hotel-harbour`.

A moment later, she has the whole list in front of her. A black umbrella. A child’s glove. And a grey hat that does not exist.

She calls Oscar.

“It is quick”, she says. “But I am not the hotel.”

For a while, there is silence on the line.

“A badge is only a word”, says Oscar then. “Whoever knows the word is the hotel.”

“And who knows it?”

***How old may this answer be, and who tells it when it is wrong?*** For everything that we remember, we can say this now. But there is a question that comes before all of our notes, and we have never really asked it: who is standing at the door? Chapter [6.9](09-authentication-and-authorization.md) is about this. How does somebody prove who he is? How does a house remember it? And what may he do, once he is inside?

---

[Contents](../README.md) · [Part VI](README.md) · [← 6.7 Beyond relational](07-beyond-relational.md) · [6.9 Authentication and authorization →](09-authentication-and-authorization.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
