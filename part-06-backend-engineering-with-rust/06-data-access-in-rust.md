# 6.6 Data access in Rust

[Contents](../README.md) · [Part VI](README.md) · [← 6.5 Relational databases in depth](05-relational-databases-in-depth.md) · [6.7 Beyond relational →](07-beyond-relational.md) · [Code](code/)

In June 1948, all roads and railways into the western half of Berlin [were closed](https://apps.dtic.mil/sti/pdfs/ADA433271.pdf). One way was left, and this was the air. So everything that a large city needs had to come by plane, hour after hour, for nearly a year.

In the beginning, the pilots did what pilots do. They landed, got out, and went into a building. There, they had forms to fill out, and there was coffee. Meanwhile, an empty plane stood around. One day, General Curtis LeMay saw it. From then on, the forms, the coffee and the snacks came to the plane, and the crew stayed there.

What was on board had to be worth the flight, too. A potato is mostly water. If somebody dries it first, it weighs only about a fifth, and so potatoes came to Berlin dried.

Then came a Friday, August 13. The clouds hung low over the city, and the planes were coming in three minutes apart. One of them missed the runway and burned. The next one burst its tyres. A third one spun around on the second runway. Now nobody could land any more, and new planes arrived every three minutes. They were told to wait. So they flew in circles, one above the other, from 3,000 up to 12,000 feet. In one of them sat General William Tunner, who was responsible for all of this. He took the radio: “Send every plane in the stack back to its home base.”

![Nine planes in a stack need as long as thirty planes with one try. On the left, five planes fly in circles, one above the other, from 3,000 to 12,000 feet, and one after the other lands. In ninety minutes, nine planes come down. On the right, the planes come in one behind the other. One of them has missed the runway, and flies home with everything on board. In the same ninety minutes, thirty planes land, with 300 tons](images/6-1-nine-planes-in-a-stack-need-as.png)

*On the left, five planes fly in circles, one above the other, from 3,000 to 12,000 feet, and one after the other lands. In ninety minutes, nine planes come down. On the right, the planes come in one behind the other. One of them has missed the runway, and flies home with everything on board. In the same ninety minutes, thirty planes land, with 300 tons*

After this day, there was a new rule. Every plane had one single try. Whoever missed the runway did not go round once more. He flew home with his full plane, and joined the stream again. This looks like waste. But the book about the airlift has done the sum. Nine planes out of such a stack needed ninety minutes until all of them were on the ground. In the same ninety minutes, thirty planes could have landed that came one after the other, with 300 tons on board.

On the best day, in April 1949, 1,383 flights brought 12,941 tons. Some weeks later, the roads were open again.

Rides has no planes. But since the end of chapter [6.5](05-relational-databases-in-depth.md), the things that people forget in our cars lie in another room. Until now, Clara only had to stretch out her hand, because the shelf was a list in the memory of our own program. Now, somebody has to go to the database and come back, for every single question.

Clara has already tried it out. The hotel at the harbour wants to see its whole year: 148 things, and what has become of each of them. Both functions for this are there, and each of them is quick. The page works at once, and on her own computer it needs 36 milliseconds. Then Oscar puts a wire between the program and the database that is as long as the one to another city. Now the same page needs more than three seconds.

“How often do you go there?”, asks Oscar.

Clara counts. “Once for the list, and then once for each thing. 149 times.”

“And what do you carry?”

“One number.”

So here is the question of this chapter: ***how often do we go, and what do we carry?***

It comes back on every step. A page that goes 149 times could go once. Somebody who holds a line to the database in his hand while he waits for the bank is an empty plane that stands around. If more guests come than the database can serve, who is sent home, and when? And what do we do if the runway itself has to be rebuilt, while the planes go on landing?

First we build the way by hand: one line to PostgreSQL, sign by sign, and then a box with lines that stay open. Then we take the library sqlx, and the whole house of chapter [6.4](04-rest-and-grpc-apis-in-rust.md) moves to its new shelf. Its 23 old tests must not notice anything. A small tower stands between our programs and the database, and counts every flight, in Rust, Python, C# and Java. In the end, we change the tables while two versions of our program are open at the same time. There are twenty orders in which one can do this, and exactly one of them is right.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself | Say why a page can be slow although every single question is quick, and count how often a program goes to its database |
| L3 | + Formal setup, by hand, the box, the shelf in sqlx, one question or a thousand | Write questions that the compiler checks, keep lines open in a pool, and bring a whole page home in one flight |
| L4 | + What the library does, who blocks the runway, two houses, changing the rails, plain SQL or an ORM, other stacks, in practice, guarantees and limits | Choose the size and the patience of a pool, change tables while the service is open, and choose a library with a good reason |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [3.2 Getting and storing data](../part-03-data/02-getting-and-storing-data.md) | The language SQL: `SELECT` and joins | L2 |
| [6.5 Relational databases in depth](05-relational-databases-in-depth.md) | The shelf of Rides with its five tables, transactions, and the lock that closes the door | L2 |
| [4.3 Operating systems](../part-04-how-software-works/03-operating-systems.md) | Why every line to PostgreSQL costs a process | L3 |
| [6.4 REST and gRPC APIs in Rust](04-rest-and-grpc-apis-in-rust.md) | Our house with its two doors, and its 23 tests | L3 |
| [6.2 Async Rust](02-async-rust.md) | Tasks, channels, and what happens if somebody hangs up in the middle | L4 |
| [4.5 Concurrency](../part-04-how-software-works/05-concurrency.md) | Deadlocks, and bells for people who wait | L4 |
| [5.10 API design](../part-05-software-design-and-construction/10-api-design.md) | Expand and contract, there with the fields of an answer | L4 |

The programs were run with PostgreSQL 19.0, Rust 1.100.1, sqlx 0.9.1, Diesel 2.4.1 with diesel-async 0.10.1, and SeaORM 2.0.4, on Linux, on a virtual machine with two cores. For the other languages, there are Python 3.15.2 with SQLAlchemy 2.1.10, .NET 10 with Entity Framework Core 10.0.16, and Java 25 with Spring Boot 4.2.0. The section about other stacks says more.

## [L2] The big idea

### The shelf stands in another room

As long as the shelf was a list in memory, a look at one thing cost next to nothing. Our old house from chapter [6.4](04-rest-and-grpc-apis-in-rust.md) gives the whole answer to a guest in 0.11 milliseconds. With the database behind it, the same answer needs 0.59 milliseconds. This is five times as long, and nobody will ever notice it. But what is it made of?

Hardly any of it is work. The database finds a row by its key in a small part of a millisecond. Everything else is the way: a question goes there, and an answer comes back. We shall call this a **flight**. On one and the same computer, an empty flight takes 0.05 milliseconds here. If the database stands in the next building, it can be half a millisecond, and if it stands in another city, ten.

So if a page is slow, the first question is not *which question is slow?* It is *how often do we go?* A thousand quick questions are slower than one that is slow.

![The way of a question: out of the box, past the tower, and back. In a house of Rides, a guest takes a line out of a box. His question goes past a tower to PostgreSQL, and the answer comes back on the same line. The tower counts every flight, and it can make the way longer. In PostgreSQL, there is one process for each line](images/6-2-the-way-of-a-question-out-of.png)

*In a house of Rides, a guest takes a line out of a box. His question goes past a tower to PostgreSQL, and the answer comes back on the same line. The tower counts every flight, and it can make the way longer. In PostgreSQL, there is one process for each line*

### Four decisions

Everything in this chapter is an answer to one of four questions:

- **How often do we go?** One question for each thing on a page, or one for the whole page.
- **What do we carry?** Only the columns that we need, as with the potatoes. Or whole rows, because it is easier to write.
- **Who holds the plane meanwhile?** The lines to a database are few. Whoever has one in his hand should not do anything else.
- **Who else is under way?** While we change a table, another program still believes that it looks as it did yesterday.

### Five words

- A **driver** is a library that speaks the language of a database. We shall build a small one ourselves.
- A **connection** is an open line to the database. Mostly, we shall simply say: a line.
- A **connection pool** is a box with lines that stay open. Whoever needs one takes it out, and puts it back afterwards.
- An **ORM** (*object-relational mapper*) turns the rows of a table into objects of a programming language, and writes the SQL itself.
- A **migration** is a change of the tables that stands in a file. So every database goes through the same changes, in the same order.

***How often do we go, and what do we carry?*** Before we build anything, we let somebody count.

## [L2] See for yourself

The programs open a database of their own, as in chapter [6.5](05-relational-databases-in-depth.md), with the whole year of Rides in it. When they end, everything is gone again:

```bash
cd part-06-backend-engineering-with-rust/code/ch6_6
uv run --frozen shelf.py sh -c 'cd rides && cargo run -q --release --example hotel'
```

### The page of the hotel

Here is what Clara has written. `shelf.mine` brings the list of all things, and `shelf.delivery` says what has become of one of them:

```rust
    let mut asked = 0;
    for lying in shelf.mine(HOTEL, Thing(0), new_year(), &Wanted::default(), 1_000).await? {
        let thing = Thing(lying.thing.cast_unsigned());
        if shelf.delivery(HOTEL, thing).await?.is_some() {
            asked += 1;
        }
    }
    Ok(asked)
```

There is nothing wrong with any of these lines. One question brings 148 things, and then the loop asks once for each of them. This makes 1 + 148 questions, and so it is called the **N+1 problem**. In chapter [5.10](../part-05-software-design-and-construction/10-api-design.md), you have met it at the counter of an API. Here it is at home.

The program asks in five ways, and a tower in front of the database counts:

```text
                                           flights    there    back      ms
one after the other                            447    11226   15834    35.6
all together, on ten lines                     447    10906   15709    12.0
one after the other, but in two flights          2    16847   13846    11.3
two questions                                    6     1430   10131     9.8
one question                                     3      211    9468     5.3
```

The first line is the page of Clara. The last one asks the database to put everything together itself, and brings the same 148 things, and the same 70 deliveries. Three more ways lie between them, and we shall come to each of them. *There* and *back* are bytes.

But why are there 447 flights for 149 questions, and three for a single one? The library flies three times for every question, and it has told nobody. This is a story of its own, and it comes in the layer *What the library does when nobody looks*.

### And now farther away

35.6 milliseconds against 5.3: Clara would not have noticed this on her own computer. So the tower can also make the way longer. `hotel far` does the same with six ways, from *next to us* to *another city*:

![Ten milliseconds away, one question is 86 times as fast. The time for the page of the hotel, for six ways of different length. Whoever asks one question after the other needs 3,167.2 milliseconds if one flight takes 10.54. With one question, it is 36.8. Two questions, and 149 questions in two flights, lie close to this. If all go together on ten lines, it takes 257.8 milliseconds for flights of 5.41, and farther away, nobody gets a line any more. Source: hotel.far.out](images/6-3-ten-milliseconds-away-one-question-is-86.png)

*The time for the page of the hotel, for six ways of different length. Whoever asks one question after the other needs 3,167.2 milliseconds if one flight takes 10.54. With one question, it is 36.8. Two questions, and 149 questions in two flights, lie close to this. If all go together on ten lines, it takes 257.8 milliseconds for flights of 5.41, and farther away, nobody gets a line any more. Source: hotel.far.out*

Look at three points:

- **A millisecond away.** This is another building of the same data centre. The page of Clara needs 415 milliseconds, and the one question needs 9.
- **Ten milliseconds away.** The page of Clara needs 3.2 seconds. With one question, it is 37 milliseconds.
- **All together.** If ten people ask at the same time, it is faster, but not better. The 149 questions are still there. And on the longest way, nobody gets the page at all. The ten lines are busy for so long that somebody waits for one in vain. All other guests of our house wait with him.

This is the trap. The N+1 problem cannot be seen in the place where one writes the program. It shows itself when the database moves to another building, or when a guest comes who has not three things, but 148.

## [L3] Formal setup: flights, work and lines

Three small formulas are enough for this chapter. All of them only need numbers that one can measure.

### How long does a page take?

```math
T = F \cdot w + \sum_{i} s_i
```

Here, *F* is the number of flights for which somebody has to wait, one after the other. *w* is the time of one flight with nothing on board, and *s* is the work of each question in the database.

Let us try it with Clara’s page. She asks 149 questions, and for each of them, she waits for two flights: one only asks *are you still there?*, and the other one is the question. (The third one flies after the answer, and nobody waits for it.) So *F* is 298. Next to us, *w* is 0.05 milliseconds. So 15 of the 34.9 milliseconds in this second run are the way, and 20 are work. The way can change, but the work stays the same:

| Way *w* | 298 · *w* + 20 | Measured |
| --- | --- | --- |
| 1.30 ms | 407 ms | 415.0 ms |
| 5.41 ms | 1,632 ms | 1,654.9 ms |
| 10.54 ms | 3,161 ms | 3,167.2 ms |

With one question, *F* is 3, because a line has to learn a new question first. Three times 10.54 and 5 milliseconds of work make 36.6. We have measured 36.8.

So we can say it before we build it. If *w* is large, only one thing helps: a smaller *F*. A faster computer for the database changes nothing about the first part.

### How many lines are in somebody’s hand?

You know this law from chapter [4.10](../part-04-how-software-works/10-what-a-server-is.md). It is Little’s law, and it also holds for a box of lines:

```math
L = \lambda \cdot W
```

*λ* is the number of questions a second, *W* is the time for which each of them holds a line, and *L* is the number of lines that are in somebody’s hand. If 60 guests a second want something, and each of them holds a line for 250 milliseconds, then 15 lines are always in use. A box with ten lines is not enough for this, no matter how fast the database is.

One can also turn it round. How many lines should be in the box? As many as are in use when the database is just busy enough:

```math
N = X \cdot W
```

*X* is the most that the database can do in a second. More lines do not make it faster. They only wait inside instead of outside.

### What happens in a rush?

For some time *t*, more guests come than the database can serve: *λ* a second instead of *X*. The queue grows, and whoever comes last waits the longest:

```math
W_{\text{last}} = \left(\frac{\lambda}{X} - 1\right) \cdot t
```

If 60 percent too many come for three seconds, the last one waits for 1.8 seconds. And this is not over when the rush is over. The queue is still there, and everybody who comes now stands behind it, although there is room again. This is the stack over Berlin.

We shall measure each of these three. But first, we want to see what is on board.

## [L3] By hand: one question, sign by sign

What is on board when somebody asks a small question? We build the smallest line to PostgreSQL that works, in the crate `line`. It needs nothing but the standard library, and it has some 250 lines. The question is: how far is it to Ana’s door?

```text
SELECT metres FROM guests WHERE badge = $1
    $1 = ana-17

P  00 00 00 32 00 SELECT metres FROM guests WHERE badge = $1 00 00 00
B  00 00 00 16 00 00 00 00 00 01 00 00 00 06 ana-17 00 00
E  00 00 00 09 00 00 00 00 00
S  00 00 00 04
```

These are four letters. Each of them begins with one sign that says what it is. After it, four signs say how long it is. `32` is hexadecimal, so the first one is 50 signs long, and the length counts itself. The PostgreSQL documentation describes [all of these letters](https://www.postgresql.org/docs/19/protocol-message-formats.html):

| Letter | Its name | What it says |
| --- | --- | --- |
| `P` | *Parse* | Please understand this question. There is a gap in it, and it is called `$1` |
| `B` | *Bind* | Here is what belongs in the gap: one value, six signs long, `ana-17` |
| `E` | *Execute* | Go, and bring all rows |
| `S` | *Sync* | This was everything. Now I am waiting |

We do not wait between these letters. All four are in the air together, so this is one flight, with 89 bytes there and 45 back. The answer also comes in letters: *understood*, *taken*, one row, *done*, and in the end `Z`, which means *I am ready for the next question*.

![Four letters there, five letters back, and only one flight. Above, four letters travel from the program to the database, with 89 bytes. P carries the question, B the value ana-17, E says go, and S says that we are waiting. Below, five letters come back, with 45 bytes: understood, taken, one row with 2000 in it, done, and Z. Its last sign says that we may ask something new. Source: signs.out](images/6-4-four-letters-there-five-letters-back-and.png)

*Above, four letters travel from the program to the database, with 89 bytes. P carries the question, B the value ana-17, E says go, and S says that we are waiting. Below, five letters come back, with 45 bytes: understood, taken, one row with 2000 in it, done, and Z. Its last sign says that we may ask something new. Source: signs.out*

### A value is no part of the question

Look at the place where `ana-17` stands. It is not in the question. It travels in a letter of its own, and its length stands in front of it. What if somebody has a strange badge?

```text
' OR true --: []
```

Nobody has this badge, so nobody is found. But what happens if a program puts its question together by hand? Then the database reads this:

```text
glued together by hand: SELECT metres FROM guests WHERE badge = '' OR true --'
```

The first sign of the badge has ended the text. After it, the guest has written a part of our question himself, and it says *or true*. Now every row fits, and we tell him about somebody else. This attack is called **SQL injection**. It is an old one, and it still works wherever a program glues texts together.

One does not have to clean the values for this. One only has to send them separately. In our `letters`, there is no place where they could meet:

```rust
pub fn letters((question, values): Question<'_>) -> Vec<u8> {
    let understand = [b"\0", question.as_bytes(), b"\0", b"\0\0"].concat();
    let mut take = vec![0, 0, 0, 0]; // no names, and all values are written as text
    take.extend(&size(values.len())[2..]);
    for value in values {
        take.extend(size(value.len()));
        take.extend(value.as_bytes());
    }
    take.extend([0, 0]); // the answer, too, please
    let go = [0; 5]; // no name, and all rows
    [letter(b'P', &understand), letter(b'B', &take), letter(b'E', &go), letter(b'S', &[])].concat()
}
```

### A hundred questions in one flight

Nobody forces us to wait after the first question. We can also send a hundred questions at once, and then read a hundred answers:

```text
100 questions, 100 answers
all at once: Count { lines: 0, flights: 1, there: 8900, back: 4500 }
```

This is called a **pipeline**. It is the third way on the page of the hotel: the same 149 questions, but only two flights, one for the list, and one for all the rest. It carries the most of all five ways, and still it is hardly slower if the database is far away. ***How often do we go*** is worth more than ***what do we carry***, as long as the plane is not full.

### How do we stand with each other?

The last letter of every answer, `Z`, carries one more sign, and we need it right away:

```rust
pub enum State {
    /// `I`: we may ask something new.
    Free,
    /// `T`: we are in the middle of a transaction. Or the answer is not here yet.
    InTheMiddle,
    /// `E`: we are in the middle of a transaction, and something in it went wrong.
    Broken,
}
```

So a line has a memory. Whoever has said `BEGIN` on it is in the middle of something, until he says how it ends. If he gives this line to somebody else now, that one continues a story that is not his.

Four things are missing in our line, and a real driver has them: passwords, encryption, values that are not written as text, and questions that the database has already understood once.

## [L3] A box of open lines

To open a line is expensive. PostgreSQL starts [a process of its own](https://www.postgresql.org/docs/19/connect-estab.html) for each of them, as you know from chapter [4.3](../part-04-how-software-works/03-operating-systems.md), and this one has to look around first. Eight people ask 4,000 small questions. First, everybody opens a line for each question, and then they take their lines out of a box:

```text
a new line for every question          490 answers a second, 16.325ms each
lines out of our box                 45077 answers a second, 176µs each
the box afterwards                       8 lines are open, 8 of them are free
```

This makes a factor of 92. Nearly everything that the first way does is to say hello and goodbye. In chapter [5.8](../part-05-software-design-and-construction/08-application-architecture.md), we have promised to build such a box ourselves. It is called a **pool**, and it is shorter than one would think.

### Take one out

```rust
    pub fn take(&self, patience: Duration) -> Result<Borrowed<'_>, NoLine> {
        let until = Instant::now() + patience;
        let mut inside = self.inside();
        loop {
            if let Some(line) = inside.free.pop() {
                return Ok(Borrowed { line: Some(line), lines: self });
            }
            if inside.open < self.most {
                inside.open += 1; // this place is ours now
                drop(inside); // to open a line takes time, and meanwhile, others can come back
                let mut ours = Borrowed { line: None, lines: self };
                ours.line = Some(Line::open(&self.place).map_err(NoLine::Fault)?);
                return Ok(ours);
            }
            let left = until.saturating_duration_since(Instant::now());
            if left.is_zero() {
                return Err(NoLine::TooLate);
            }
            let woken = self.somebody_is_back.wait_timeout(inside, left);
            inside = woken.expect("nobody falls over while he holds the box").0;
        }
    }
```

There are three cases. Either a line lies in the box, and we take it. Or there is still room for a new one, and we open it. Or all of them are in somebody’s hand. Then we wait until somebody comes back, but not for ever. `patience` is the most important word in this function, and we shall see why.

One detail is easy to miss. We let go of the box *before* we open a new line. Otherwise, everybody else would have to wait for PostgreSQL to start its process, also those who only want to bring something back.

### Put it back, but not every one

In Rust, nobody can forget to bring his line back. `Borrowed` does it by itself, when it goes out of scope. This also happens if somebody leaves a function in the middle with `?`, or falls over. But may this line really go back into the box?

```rust
impl Drop for Borrowed<'_> {
    fn drop(&mut self) {
        // Is it clean? Whoever comes next must not find himself in the middle of something.
        let clean = self.line.take().filter(|line| line.state() == State::Free);
        let mut inside = self.lines.inside();
        match clean {
            Some(line) => inside.free.push(line),
            None => inside.open -= 1, // it is closed, and there is room for a new one
        }
        drop(inside);
        self.lines.somebody_is_back.notify_one();
    }
}
```

![Only a clean line goes back into the box. A line lies in the box, and somebody takes it out. When he lets go of it, the last sign of the last answer decides. If it is I, the line is free, and goes back into the box. If it is in the middle of something, if something went wrong in it, or if there was no answer at all, we close it. Then the database forgets what was not finished, and there is room for a new line](images/6-5-only-a-clean-line-goes-back-into.png)

*A line lies in the box, and somebody takes it out. When he lets go of it, the last sign of the last answer decides. If it is I, the line is free, and goes back into the box. If it is in the middle of something, if something went wrong in it, or if there was no answer at all, we close it. Then the database forgets what was not finished, and there is room for a new line*

This is why we needed the last sign of the last letter. If somebody has begun a transaction and gone away, the next one would write into it. His change would be gone if somebody else says `ROLLBACK` one day, and he would never know why. So such a line is closed. The database notices this, and forgets everything that was not finished.

There is something that our box does not see. Whoever has said `SET lock_timeout = '50ms'` on a line has changed it, and its state is still *free*. The next one gets a line with somebody else’s habits. So whoever needs special settings opens a line of his own, and does not take one out of the box. We shall do this ourselves for our migrations.

Four tests hold on to all of this, against a real database: ten questions need only one line, nobody waits longer than his patience, nobody gets a line that is in the middle of something, and a dead line does not come back.

## [L3] The shelf in sqlx

For our house, we do not take the line that we have built ourselves. We take [sqlx](https://github.com/launchbadge/sqlx), which most people use for this in Rust. One goes on writing plain SQL with it. But it looks at every question *before* anybody asks it.

### Somebody asks the database while we compile

Here is the smallest question of our shelf. Whose badge is this?

```rust
    pub async fn who(&self, badge: &str) -> Result<Option<Account>, Fault> {
        let row = query!("SELECT guest, metres FROM guests WHERE badge = $1", badge)
            .fetch_optional(&self.lines)
            .await?;
        Ok(row.map(|row| Account {
            guest: Guest(row.guest.cast_unsigned()),
            metres: row.metres.cast_unsigned(),
        }))
    }
```

`query!` is a macro, so it runs while the program is compiled. It goes to a real database, shows it the question, and asks: *do you understand this? What does it need, and what will come back?* From the answer, it makes a type. So `row.guest` is an `i32`, and `row.badge` does not exist, because nobody has asked for it. If Clara forgets a letter, she does not get a program at all. This is what the compiler says, as `mistakes.py` has written it down:

```text
a letter is missing in the name of a column | sqlx, checked | error: error returned from database: column "metre" does not exist at line 3852
```

(Line 3852 is not in her program. It is one in the source code of PostgreSQL.)

But who has a database standing around when somebody builds the program on another computer? sqlx can write down the answers, one file for each question, into a folder `.sqlx`. This folder belongs in the repository, next to the code. From then on, the compiler reads the files, and needs no database. In our folder, `prepare.sh` does this. It opens a new database, brings the tables up to date, and lets it answer everything.

When we changed a question for this chapter and forgot the script, the compiler said so at once: *set DATABASE\_URL, or run cargo sqlx prepare*.

### One flight that brings back everything

Ana taps *bring it home*. The office has to know three things: Is this thing hers? Is she the first one who asks? And is somebody on his way already? These could be three questions. We have made one out of them:

```rust
            r#"INSERT INTO deliveries (thing, day, ring, floor, cents)
               SELECT thing, $3, $4, $5, $6
               FROM things
               JOIN rides USING (ride)
               LEFT JOIN deliveries USING (thing)
               WHERE thing = $1 AND guest = $2
                 AND (things.day > $7 OR deliveries.thing IS NOT NULL)
               ON CONFLICT (thing) DO UPDATE SET ring = excluded.ring, floor = excluded.floor
               RETURNING old.thing IS NULL AS "first!", courier"#,
```

If nothing comes back, the thing is not hers. `old.thing IS NULL` means that there was no row before, so she is the first one. (`old` in a `RETURNING` is new since PostgreSQL 18.) And `courier` says who is on his way. In chapter [6.5](05-relational-databases-in-depth.md), the key was the best protection against two couriers for one umbrella. Here, it does this work, and no matter how many houses are open, only one tap can be the first one.

The exclamation mark in `"first!"` belongs to sqlx. It means: *believe me, there is always something in it*. A question mark means the opposite, and with this one, we have learned something.

### A mark that we had forgotten

The list of the hotel also shows what we have promised for each thing. If nobody has asked for it, there is no delivery, and so there is no price. This is what the `LEFT JOIN` is for. sqlx knows this, and makes an `Option<i32>` out of such a column. Usually.

Our first version compiled, and nobody saw anything wrong with it. Then came the first thing that nobody had asked for, and the whole page was gone. In `mistakes.py`, we have made the same mistake once more, in a smaller question:

```text
... and the question ends with LIMIT | sqlx, checked | no error occurred while decoding column 1: unexpected null; try decoding as an `Option`
```

What had happened? To find out what can be missing, sqlx looks at the plan of the question. If the outer join is at the top of it, it sees it. But our list has an `ORDER BY` and a `LIMIT`. Now they are at the top, and in the file in `.sqlx`, it says for all four columns: `"nullable": false`. The database has never promised that something is there. The library has guessed.

The cure is one sign, and it stands in the question itself:

```rust
            r#"SELECT thing, what, things.day, cents AS "promised?"
             FROM rides
             JOIN things USING (ride)
             LEFT JOIN deliveries USING (thing)
```

So the check while compiling is worth a lot, but it is no proof. This is why our crate also has a test with the name `every_question_once`. It asks every question once, against a real database, with a row where something is missing.

### A transaction in two forms

In chapter [5.8](../part-05-software-design-and-construction/08-application-architecture.md), we have asked who holds the brackets of a transaction. Here are both answers. In sqlx, the transaction is a thing in our hand:

```rust
pub async fn moves(lines: &PgPool, guest: i32, metres: i32) -> Result<(), Error> {
    let mut work = lines.begin().await?;
    let change = query("UPDATE guests SET metres = $2 WHERE guest = $1");
    change.bind(guest).bind(metres).execute(&mut *work).await?;
    work.commit().await
}
```

`commit` takes `work` away from us. So the compiler does not let anybody write into a transaction that has ended. And if we leave the function before this line, for example with `?`, `work` is dropped, and sqlx says `ROLLBACK`.

In Diesel, the transaction is a function that we hand over:

```rust
pub async fn moves(line: &mut AsyncPgConnection, guest: i32, metres: i32) -> QueryResult<()> {
    line.transaction(async |line| {
        let hers = guests::table.find(guest);
        diesel::update(hers).set(guests::metres.eq(metres)).execute(line).await?;
        Ok(())
    })
    .await
}
```

If it ends well, Diesel says `COMMIT`, and if it ends with an error, `ROLLBACK`. Nobody can forget either of them, because nobody writes them.

There is a third form, and nobody should use it. One can also write `BEGIN` as a question of one’s own. What if somebody does this, writes something, and goes away in the middle? We have tried it out with our own box, and with the one of sqlx. In the table, it is 2,000 metres to Ana’s door, and he has made one metre out of it:

```text
our box: the next one sees Some("2000")
sqlx, BEGIN by hand: the next one sees 1
sqlx, begin(): the next one sees 2000
and everybody else has always seen Some("2000")
```

Our box looks at the last sign of the last letter, and closes the line. The one of sqlx only asks *are you still there?*, and the line says yes. So the next guest is in the middle of a story that is not his. He sees something that nobody has ever committed, and whatever he writes will be gone one day. With `begin`, sqlx knows about it, and takes everything back. So never say `BEGIN` by hand.

Transactions cost flights. `BEGIN`, the change and `COMMIT` are three, and with the library around them, we have counted five. So it is worth thinking about whether a transaction is needed at all. A single statement is one by itself. All changes of our shelf are single statements, and so there is no `begin` in it.

## [L3] One question or a thousand

The page of the hotel has five ways. Now we can look at them with open eyes.

### Let the database put it together

```rust
            r#"SELECT thing, what, things.day,
                      ring AS "ring?", floor, cents AS "cents?", courier
               FROM rides
               JOIN things USING (ride)
               LEFT JOIN deliveries USING (thing)
               WHERE guest = $1
               ORDER BY thing"#,
```

This is the shortest way: one question, and everything comes at once. The price is that the rows are flat. If there is no wish, the last four columns are empty, and we have to turn this back into a thing with or without a delivery. In our code, these are four lines.

This is right as long as each thing has at most one delivery. What if we also want to show five photos of each thing? Then a join makes five rows out of every thing, and each of them repeats its name, its day and its bell. With two such lists, five photos and four messages, there are twenty rows. In such a case, the next way is better.

### Collect first, and then ask once

```rust
    let mine = shelf.mine(HOTEL, Thing(0), new_year(), &Wanted::default(), 1_000).await?;
    let numbers: Vec<i32> = mine.iter().map(|lying| lying.thing).collect();
    Ok(shelf.deliveries(HOTEL, &numbers).await?.len())
```

The first question brings the things. We collect their numbers, and the second question brings all deliveries for all of them, with `WHERE thing = ANY ($1)`. Two questions, no matter whether there are three things or 148. In chapter [5.10](../part-05-software-design-and-construction/10-api-design.md), the counter of our GraphQL API has done the same with its small helper: first collect, and then ask once.

### Do not wait in between

Sometimes one really needs 149 different questions. Then one can still send them in one flight, as we have done by hand. Most libraries hide this. `tokio-postgres` does it by itself if several futures are awaited together on one line. sqlx has no function for it yet.

And *all together, on ten lines*? This only spreads the flights. It is the right way for three questions that have nothing to do with each other. For 149, it takes all lines out of the box, and all other guests stand in front of an empty one.

### Dry the potatoes first

The same page, always one question, and still very different amounts of baggage:

```text
sqlx, together                                             3      65    6797
diesel-async, together                                     2      86    6820
SeaORM, together                                           3      65   12307
SeaORM, with the loader                                    3      65   17483
```

The numbers are flights, bytes there, and bytes back. The first two questions name four columns. The third one brings all columns of two tables, and the last one all columns of three, because this is easier to write. For 148 things, nobody notices the difference. But one day, somebody puts a column with photos into one of these tables, and then every list carries them along, and nobody has asked for them. So we never write `SELECT *` in a program. We name what we need.

There is a second reason for this. Whoever names his columns also says which ones he does *not* need. When we change our tables later in this chapter, we shall be glad about it.

***How often do we go, and what do we carry?*** For one page, this is answered: once or twice, and only what stands on the page.

## [L4] What the library does when nobody looks

One question, one flight: this was true for the line that we have built by hand. What do the real libraries do? The tower knows it:

![The same small question: one flight, or two, or three. One row for each library, and one box for each flight. For one small question, tokio-postgres, sqlx, SeaORM, psycopg and SQLAlchemy need three flights. Diesel with deadpool needs two, and so does sqlx if its test is switched off. tokio-postgres with types needs one, and so do Dapper, Entity Framework Core, JdbcClient and JPA. Source: count.out and stacks.out](images/6-6-the-same-small-question-one-flight-or.png)

*One row for each library, and one box for each flight. For one small question, tokio-postgres, sqlx, SeaORM, psycopg and SQLAlchemy need three flights. Diesel with deadpool needs two, and so does sqlx if its test is switched off. tokio-postgres with types needs one, and so do Dapper, Entity Framework Core, JdbcClient and JPA. Source: count.out and stacks.out*

For the same small question, there is anything between one flight and three. None of these libraries does anything wrong. Each of them has made a decision for us, and most people never hear about it. There are three reasons for a flight more.

### Are you still there?

A line can die while it lies in the box. The database was opened anew, or somewhere on the way, a device has forgotten it. So sqlx asks every line whether it is still alive, before it gives it to us, and then once more when it comes back. These are the two flights that carry nothing.

One can switch off the first one. Then there are only two flights. But what does one lose? We let ten lines lie in the box, cut all of them, and then thirty guests come:

```text
do we ask the line first?              flights      errors after the cut
before every question (this is usual)        3    0 of 30, later 0 of 30
if it has slept for half a second            2   10 of 30, later 0 of 30
never                                        2  10 of 30, later 10 of 30
```

If nobody asks, ten guests get an error, one for each dead line. *Later* means that a second has passed since the cut. The way in the middle is a good compromise. It only asks if the line has slept for a while, and HikariCP, the pool that Spring Boot brings along for Java, [does the same](https://github.com/brettwooldridge/HikariCP/blob/dev/src/main/java/com/zaxxer/hikari/pool/HikariPool.java). In sqlx, one can write it down oneself:

```rust
    let sometimes = options().test_before_acquire(false).before_acquire(|line, about| {
        Box::pin(async move {
            if about.idle_for > Duration::from_millis(500) {
                line.ping().await?; // it has slept for a while, so we ask it first
            }
            Ok(true)
        })
    });
```

Our database stands next to us, and a flight takes 0.05 milliseconds. So we leave it as it is, and nobody gets an error. If it was five milliseconds away, we would think again.

### Please understand this first

Before the database can answer a question, it has to read it, and make a plan for it. If it has done this once on a line, it can keep the result under a name. This is a **prepared statement**. All of these libraries use it, but in different ways:

- **tokio-postgres** first sends the question, waits until the database has understood it, and learns which types it wants. Then it sends the values. In the end, it throws the name away. This makes three flights. With `query_typed`, we say the types ourselves, and there is only one.
- **sqlx** and **Diesel** keep the names. So a line only learns each question once. But *every line learns it for itself*, because the names live in the process behind it. If there are ten lines in the box, the first ten guests pay one flight more. This was the third flight of our single question in *hotel far*.

Keep this in mind when you measure. The first round is always different.

### Who has asked for a transaction?

A change in a transaction needs five flights with sqlx and with Diesel: the question to the line, `BEGIN`, the change, `COMMIT`, and one more. SeaORM needs six, because it first looks at the row, and then changes it. Some libraries for other languages also put a transaction around every single question, and we shall see this in the layer about other stacks.

### And if nobody says anything?

Every pool has two numbers that decide a lot. If nobody sets them, others have done it. We have read them out of the libraries, in the versions of this chapter:

| Pool | Lines at most | How long does somebody wait for one? |
| --- | --- | --- |
| sqlx | 10 | 30 seconds |
| deadpool, for tokio-postgres and Diesel | Two for each core | For ever |
| HikariCP, for Java | 10 | 30 seconds |
| psycopg\_pool, for Python | 4 | 30 seconds |
| SQLAlchemy, for Python | 5, and 10 more if needed | 30 seconds |
| Npgsql, for C# | 100 | 15 seconds |

Thirty seconds are a long time for somebody who looks at an empty page. What happens to a house in which everybody may wait so long, we shall see now.

## [L4] Who blocks the runway?

The lines are the runway. There are only a few of them, and everything has to pass over them. So there are three questions: how many of them should there be, who may stand around on them, and what happens if too many come?

### How many lines?

Two hundred guests want something all the time. We give them a box with one line, then with two, and so on, up to 256:

![Next to the database, eight lines are enough. A millisecond away, one needs more. Answers a second, with 1 to 256 lines in the box. If the database is next to us, eight lines give 9,359, and more of them hardly help. If every flight takes a millisecond more, the most are 4,981, with 64 lines. With 256 lines, both are slower again. Source: size.out](images/6-7-next-to-the-database-eight-lines-are.png)

*Answers a second, with 1 to 256 lines in the box. If the database is next to us, eight lines give 9,359, and more of them hardly help. If every flight takes a millisecond more, the most are 4,981, with 64 lines. With 256 lines, both are slower again. Source: size.out*

Look at the blue line first, where the database stands next to us. One line alone gives 4,026 answers a second. Eight give 9,359. After this, there is not much to gain, and with 256 lines, it is slower again. Our computer has two cores. If more than a handful of people want to work at the same time, they only get in each other’s way. The time that a question spends in the database shows it, too: 0.23 milliseconds with 8 lines, and 7.61 with 256.

Our formula says the same. One line gives 4,026 answers a second, so each question holds it for a quarter of a millisecond. The database can do about 10,400. Then *N = X · W* makes 2.6 lines. A few more do no harm. A hundred more do.

Now the orange line. Here, every flight takes one millisecond more. One line only gives 198 answers a second, because it is on its way nearly all the time. So each question holds it for 5 milliseconds, and the formula says: 25 lines. We have measured the best value with 64, but with 32 lines, we are already at 80 percent of it.

> **The rule.** The number of lines depends on how long somebody holds one, and not on the number of guests. Begin with a small number, such as twice the cores of the database, and measure. If the database is far away, one needs more.

The wiki of HikariCP has [a page about this](https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing) that is worth reading. It shows a demonstration by the performance group of Oracle. They only made the pool smaller, from 2,048 lines to 96, and changed nothing else. The time for an answer fell from about 100 milliseconds to about 2.

### Who may hold a line?

In the airlift, the crew stayed at the plane, and somebody else brought the papers. So no plane had to wait. For us, this means that a line may not wait for anybody, either. Here is the most common mistake, and it looks very tidy:

```rust
async fn all_in_one(shelf: &Shelf, bank: &Bank, thing: Thing) -> Result<Duration, Fault> {
    let mut work = shelf.lines().begin().await?;
    let begin = Instant::now();
    let wish =
        "INSERT INTO deliveries (thing, day, ring, cents) VALUES ($1, '2026-12-31', 'Ana', 720)";
    sqlx::query(wish).bind(thing.0.cast_signed()).execute(&mut *work).await?;
    let _hold = bank.hold(thing, Cents(720)).await;
    let done = "UPDATE deliveries SET courier = 'Rui' WHERE thing = $1";
    sqlx::query(done).bind(thing.0.cast_signed()).execute(&mut *work).await?;
    work.commit().await?;
    Ok(begin.elapsed())
}
```

Everything happens, or nothing. But in the middle, we ask the bank, and the bank thinks for 250 milliseconds. During all this time, we hold a line in our hand, and do nothing with it. (And we also hold a lock on a row.) What does this do to all others?

```text
10 lines, 60 wishes and 300 lists a second, and a bank that needs 250 ms

                                wishes  no line in the hand   lists  no line    they take
the bank in the transaction        203       97         9.4     697      803     296.8 ms
the bank between two pieces        300        0         0.2    1500        0       1.2 ms
```

Little’s law has told us: 60 wishes a second, and a quarter of a second for each of them, make 15 lines. We have ten. So 97 of 300 wishes get no line. But look at the lists! 300 guests a second only want to see what they have forgotten. They have nothing to do with the bank. And more than half of them get nothing, and all others wait for 300 milliseconds.

![While the bank thinks, the line belongs in the box. If the bank stands in the transaction, a line is in somebody’s hand for 250 milliseconds. Of ten lines, 9.4 are in use, and only 697 of 1,500 lists came. If the bank stands between two short pieces, the line lies in the box meanwhile. Then 0.2 lines are in use, and all 1,500 lists came. Source: hold.out](images/6-8-while-the-bank-thinks-the-line-belongs.png)

*If the bank stands in the transaction, a line is in somebody’s hand for 250 milliseconds. Of ten lines, 9.4 are in use, and only 697 of 1,500 lists came. If the bank stands between two short pieces, the line lies in the box meanwhile. Then 0.2 lines are in use, and all 1,500 lists came. Source: hold.out*

The second way makes two short pieces out of it. First the wish is written down, and the line goes back into the box. Then we ask the bank. And when it has answered, we take a line once more, for a moment. Now 0.2 lines are in use, instead of 9.4.

The price is that the wish stands in the table for a while, and nobody knows yet what becomes of it. We need a word for this, and our promise from chapter [6.4](04-rest-and-grpc-apis-in-rust.md) already has it: *asked*. If two pieces of work belong together, but a slow neighbour stands between them, then a transaction is not the right tool. In chapter 6.11, we shall build a better one for this.

> **The rule.** While you hold a line, talk only to the database. No bank, no letter, no file, no other service.

### Who is sent home?

Now to August 13. Four lines can give 736 answers a second. On a quiet evening, 294 guests come in every second. But between the second and the fifth second, there are 1,178, so 60 percent too many. We play this evening twice. The first time, everybody may wait for 30 seconds, as it is usual. The second time, whoever has got no line after 300 milliseconds is sent home at once, with a friendly *please try again*:

![The rush takes three seconds. The stack takes six. The longest wait in every half of a second. Between the second and the fifth second, too many guests come. If everybody may wait, the wait grows to 1,814 milliseconds, and it is over only three seconds after the rush. If everybody goes home after 300 milliseconds, nobody waits for longer than 331, and more guests get a quick answer, 3,483 instead of 2,356. Source: rush.out](images/6-9-the-rush-takes-three-seconds-the-stack.png)

*The longest wait in every half of a second. Between the second and the fifth second, too many guests come. If everybody may wait, the wait grows to 1,814 milliseconds, and it is over only three seconds after the rush. If everybody goes home after 300 milliseconds, nobody waits for longer than 331, and more guests get a quick answer, 3,483 instead of 2,356. Source: rush.out*

If everybody may wait, a stack arises. The last ones wait for 1.8 seconds, exactly as the formula has said. And it goes on when the rush is over. For three more seconds, guests come into a house that has room again, and still stand in a queue. In the end, 3,238 of 5,594 people have waited for longer than half a second, and most of them have probably gone away before. The database has worked for them nevertheless.

In the second house, nobody waits for longer than 331 milliseconds. One second after the rush, everything is as before. 2,111 guests have been sent home. This sounds hard. But 3,483 have got a quick answer, and in the first house, there were only 2,356. This is the sum from the book about the airlift: ninety minutes for nine planes, or for thirty.

In our house, it is a single word:

```rust
    pub async fn open(address: &str, most: u32) -> Result<Self, Fault> {
        let lines = PgPoolOptions::new().max_connections(most).acquire_timeout(PATIENCE);
        Ok(Self { lines: lines.connect(address).await? })
    }
```

And whoever is sent home has to know it. He gets the number 503, and he may come back in a moment. In chapter 6.13, we shall go on from here.

## [L4] Two houses, one shelf

The house of chapter [6.4](04-rest-and-grpc-apis-in-rust.md) has two doors, one for REST and one for gRPC. Between them stands a counter, and behind it an office with a shelf in memory. Now this shelf goes away, and the office asks the database. What has to change?

At the doors, hardly anything. The promise stays the same, and so do the letters. We could even keep the files. In the new workspace, `letters.rs`, `fields.rs`, `refused.rs` and `line.rs` are still the old ones from chapter [6.4](04-rest-and-grpc-apis-in-rust.md). Only three things are new inside:

- **Every look takes a while.** So nearly every function of the counter is `async` now, and there is an `await` in front of every answer.
- **Every look can fail.** There is a new *no*: the shelf does not answer. In REST, it becomes a 503, and in gRPC *UNAVAILABLE*. Our paper has allowed such numbers from the beginning.
- **Nobody may remember anything.** Whatever others have to know has to stand in the table, because there can be a second house.

Then we let the 23 tests of chapter [6.4](04-rest-and-grpc-apis-in-rust.md) loose on it. They do not know that anything has happened. We only open another house for them:

```text
...............................                                          [100%]
31 passed
```

23 of these 31 are the old ones. Seven are about two houses with one shelf, and one counts flights.

### A tap must not get lost

In chapter [6.4](04-rest-and-grpc-apis-in-rust.md), there was no `await` between Ana’s tap and the beginning of the work. This was on purpose. If somebody hangs up in Rust, his future is thrown away at the next `await` (chapter [6.2](02-async-rust.md)). Now there is one, because the wish has to get into the table. If Ana hung up exactly there, her wish would stand in the table, and nobody would work on it.

So the wish and the work are in one task. Ana’s request only waits for its first word:

```rust
        let hand = Arc::clone(&self.hands).try_acquire_owned().map_err(|_| No::Full)?;
        let (tell, asked) = oneshot::channel();
        tokio::spawn(Arc::clone(self).work(account, thing, ring, floor, tell, hand));
        asked.await.unwrap_or(Err(No::Down))
```

And this is what the task does:

```rust
        let asked = self.shelf.bring(account.guest, thing, (&ring, floor), cents, days).await;
        let first = matches!(&asked, Ok(Some(asked)) if asked.first);
        let _ = tell.send(asked.map_err(|_| No::Down).and_then(|asked| asked.ok_or(No::Nothing)));
        if !first {
            return; // somebody is already working on it, here or in another house
        }
        // Here, we hold no line. The bank may think as long as it likes.
        let (hold, courier) = tokio::join!(self.bank.hold(thing, cents), self.couriers.ask(thing));
```

`asked.first` is the most important word here. The key of the table has decided who is the first one. If somebody taps at another house in the same moment, that house hears *you are not the first one*, and does nothing. In a test, a hundred people tap for the same thing, fifty in each house. One of them gets a 201, and 99 get a 200. One courier comes.

### The bell

Ana taps at house 1, and house 1 asks the bank. Meanwhile, her phone asks again, and this time, it comes to house 2. How does house 2 hear that a courier is on his way?

It could look every few milliseconds. This is the program that asks again and again, and most of its flights carry nothing. PostgreSQL has something better, [a bell](https://www.postgresql.org/docs/19/sql-notify.html). Whoever changes something rings it, and all lines that listen can hear it. It rings only when the change has been committed:

```rust
            "UPDATE deliveries SET courier = $2 WHERE thing = $1
             RETURNING pg_notify('brought', thing::text)",
```

Every house keeps one single line that listens, and tells everybody inside. This also works for the news of chapter [6.4](04-rest-and-grpc-apis-in-rust.md). A driver reports a hat at house 1, and a guest who is connected to house 2 hears about it.

![House 1 does the work, and house 2 hears the bell. Ana taps, and her tap comes to house 1. It writes the wish into the table, and then asks the bank and the couriers, without a line in its hand. Meanwhile, Ana taps again, and this tap comes to house 2. House 1 writes down that Rui brings it, and the bell rings for thing 5. House 2 hears it, and looks into the table](images/6-10-house-1-does-the-work-and-house.png)

*Ana taps, and her tap comes to house 1. It writes the wish into the table, and then asks the bank and the couriers, without a line in its hand. Meanwhile, Ana taps again, and this tap comes to house 2. House 1 writes down that Rui brings it, and the bell rings for thing 5. House 2 hears it, and looks into the table*

### What does a bell carry?

In our first version, the bell said: *something was found*. Everybody who listened went and looked whether it was something for him. A hundred guests listen, and somebody finds one hat:

```text
one find, and 100 guests are listening:
the bell says: something is here     303 flights
... and for whom                       3 flights
```

This is the N+1 problem once more, and we had not recognised it, because there is no loop in it. The loop is made of people. Now the bell carries the number of the guest, and whoever is not meant stays where he is. ***How often do we go, and what do we carry?*** One more number on board has saved 300 flights.

There is one more case. The line on which we listen can be cut. Then nobody knows what he has missed. So when it is open again, the bell rings once for everybody, and everybody looks. A bell is a hint, and not a message. What is true stands in the table.

### What does one wish cost?

```text
                                          old house  new house  flights
look at one thing                           0.11 ms    0.59 ms        6
the first page of the hotel                 0.10 ms    1.14 ms        6
bring it home, for the first time                                    12
... and she taps once more                                            9
somebody finds something                                              3
... and 100 guests are listening, but it is not theirs                3
```

Divide each of these numbers by three, and you get the questions. A look at one thing asks twice: *whose badge is this?*, and *what lies there?* A new wish needs four: the badge, the wish, *a courier is on his way*, and what we tell Ana in the end.

The old house was faster. But if the power was gone, a part of what it knew was gone, too, and there could only be one of it. Of the new ones, there can be several, and if one of them closes, nobody notices it. For this, half a millisecond is a good price.

And if the database itself falls? We have tried it out. Everybody gets his 503, and nobody is left standing without an answer. When it is open again, the next guest gets his thing, and nobody has to open our house anew.

## [L4] Changing the rails while trains are running

In 1886, most railways in the south of the United States still had a wider track than those in the north. Then they agreed on a day. On May 31 and June 1, on [more than 11,000 miles of track](https://kottke.org/25/01/the-days-they-changed-the-gauge-1), men moved one of the two rails by three inches. On the evening of the second day, [trains were running again](https://conference.nber.org/conf_papers/f95143/f95143.pdf).

One cannot do this in two days if one begins on the first day. The new spikes had been hammered in long before, at the new place, next to a rail that was still in use. This did not disturb a single train. In the end, only the rail had to move.

The railways could stop their trains for a day. We cannot. But the first half of their trick is all that we need.

### Every change is a file

A **migration** is a file with SQL and a number. Ours lie in the crate `shelf`: `1_shelf.sql` with the five tables, and `2_numbers.sql` with a sixth one. The program carries them inside, and looks when it opens:

```rust
pub static TABLES: Migrator = sqlx::migrate!();
```

The database remembers in a table, `_sqlx_migrations`, which files it has seen, each with a checksum. New files are applied in their order, each in a transaction. If somebody changes a file that was already used, sqlx stops with an error. And if four houses open at the same moment, one of them does it, and the others wait. A lock in the database makes sure of this.

Two things in our `renew` are not in the examples of most books. The first one: the database of chapter [6.5](05-relational-databases-in-depth.md) is already there, and Clara and Oscar have built it by hand. So we do not run the first file. We only write down that it is done:

```rust
    if query_scalar(by_hand).fetch_one(&mut *line).await? {
        TABLES.skip(&mut *line, Some(1)).await?;
    }
```

The second one is the promise from chapter [6.5](05-relational-databases-in-depth.md). Whoever wants to change a table has to wait for everybody who uses it, and all others wait behind him. So he should give up after a moment, let them pass, and try it again:

```rust
        // A line of our own. Its settings must not get into the box.
        let mut line = PgConnection::connect_with(&self.lines.connect_options()).await?;
        // Whoever changes a table waits until nobody uses it, and all others wait behind him. So he
        // only waits for a moment, lets them pass, and tries it again.
        query("SET lock_timeout = '50ms'").execute(&mut line).await?;
        for _ in 1..TRIES {
            match change(&mut line).await {
                Err(no) if is_busy(&no) => sleep(Duration::from_millis(100)).await,
                done => return done,
            }
        }
```

### What does a change cost?

[Some changes](https://www.postgresql.org/docs/19/sql-altertable.html) only write a word into the catalogue of the database. Others write the whole table anew, and as long as this takes, nobody can use it. How can one know which is which? We try it out, with a million rides. Two guests go on asking all the time. One only reads, and the other one also writes. What is the longest that each of them has to wait, in milliseconds?

```text
                                    takes   reader   writer  the table lies
a new column, still empty               2        2        1  where it was
a new column, the same for all          2        1        2  where it was
a new column, for each its own       2026     1991     1991  in a new file
integer becomes bigint               1262     1252     1252  in a new file
never empty, at once                  147      147      147  where it was
never empty, first new rows             1        1        2  where it was
... and then the old ones              84        1        2  where it was
a reference, at once                  157        1      158  where it was
a reference, first new rows             2        0        2  where it was
... and then the old ones             116        1        3  where it was
a list                                210        5      209  where it was
a list, CONCURRENTLY                  389        3        4  where it was
a column gets another name              2        1        1  where it was
```

With a million rows, two seconds are the worst case. With a thousand million, they are more than half an hour. So read the table like this:

- **Harmless.** A new column that may be empty, or has the same value for everybody. This only takes a moment, no matter how large the table is.
- **It has to be split.** A rule for all rows, and a reference. At once, somebody walks along the whole table while others wait. In two steps, `NOT VALID` first protects all new rows, and this takes a moment. Then `VALIDATE` looks at the old ones, and nobody has to wait. An index has a word of its own for this, `CONCURRENTLY`. It takes longer, and disturbs nobody. (It cannot run in a transaction. For such a file, sqlx wants `-- no-transaction` in its first line.)
- **Better not at all.** Another type, or a value of its own for each row. The whole table is written anew, and the door stays closed. For this, one takes the long way, with a new column. We shall walk it now.
- **Quick, and dangerous.** Another name costs two milliseconds. But every program that still knows the old one falls over at once. This table does not show it.

### There is a second Rui

On Monday, a new courier begins, and his name is Rui. This is a problem. In chapter [6.5](05-relational-databases-in-depth.md), we have made the name of a courier his key, because it was so convenient. *A name is not a place*, we said there. Now we learn that a name is not a key, either. Two people can have the same one. So a courier needs a number, and each delivery has to point to this number.

There are three changes of the tables for this, and three new versions of our program:

|  | The tables |  | The program |
| --- | --- | --- | --- |
| **1** | Only names, as today | **A** | Writes and reads names, as today |
| **2** | There is room for numbers, and they are still empty | **B** | Writes both, and reads the name |
| **3** | All old rows have their number, too | **C** | Writes both, and reads the number |
| **4** | The names are gone from the deliveries | **D** | Writes and reads only the number |

Nobody can change the tables and all houses in the same moment. While house 2 gets a new program, house 1 still has the old one. So we have to know which of them get along with each other. We have written all four, and let each of them work on each state of the tables:

```text
                        1               2               3               4
program A           right           right           right        an error
program B        an error           right           right        an error
program C        an error  a wrong answer           right        an error
program D        an error  a wrong answer           right           right
```

An error is bad, but one notices it. Worse is the *wrong answer*. Program C asks for the number of the courier in an old row, and nothing stands there yet. For our program, this means: *nobody is on his way*. Nobody gets an error, and Ana hears something that is not true.

### Twenty orders

Three changes of the tables and three new programs: there are twenty orders in which one can do this. We let a program try all of them. After every step, every version that is open writes something, and reads everything that was ever written. While a new version comes, the old one is still open for a while.

```text
  tptptp  an error       begins with an error: C on 4
  tptppt  right
  tppttp  a wrong answer begins with a wrong answer: B and C on 2
```

These are three of the twenty lines. *t* is a change of the tables, and *p* a new program. In the end, there is this sum:

```text
   1 orders: right
   5 orders: an error
  14 orders: a wrong answer
```

![One safe way leads through sixteen rooms. Four programs and four states of the tables make sixteen rooms. In eight of them, everything is right. In six, there is an error, and in two, a wrong answer: programs C and D, as long as the old rows are not filled. One way leads through rooms that are right: program A on 1 and 2, program B on 2 and 3, program C on 3, and program D on 3 and 4. Source: orders.out](images/6-11-one-safe-way-leads-through-sixteen-rooms.png)

*Four programs and four states of the tables make sixteen rooms. In eight of them, everything is right. In six, there is an error, and in two, a wrong answer: programs C and D, as long as the old rows are not filled. One way leads through rooms that are right: program A on 1 and 2, program B on 2 and 3, program C on 3, and program D on 3 and 4. Source: orders.out*

Only one order is right: `tptppt`. In words:

1. **Make room.** The couriers get numbers, and the deliveries get an empty column.
2. **Write both.** The new program fills both columns, and still reads the old one. Now nobody makes rows any more that have no number. But this is only true when the *last* house with program A is closed.
3. **Fill the old rows.**
4. **Read the new one.** We still write both, because program B may be open somewhere.
5. **Write only the new one.**
6. **Take the old one away.** Only now, there can be a second Rui.

This is *expand and contract* from chapter [5.10](../part-05-software-design-and-construction/10-api-design.md). There, it was the field of an answer. Look at how close the wrong orders are. If somebody fills the old rows *before* the last program A is closed (`ttpppt`), this program writes a few more rows without a number in the meantime. Then everything looks fine, all tests are green, and a few guests hear that nobody is on his way to them.

### Fill the old rows

The third step looks like the easy one, and it has two traps.

The first one is its size. If one single change writes a note to all million rides, it takes 7.5 seconds, and somebody who wants to change one of these rides waits for 6.9 of them. In pieces of 5,000, it takes 5.9 seconds, and nobody waits for longer than 32 milliseconds. So this step is no migration. It is a small program that one can stop, and start again.

We have only seen the second one while writing an exercise. The filler reads: *Rui brings thing 1, and his number is 1.* In this moment, Inês takes the delivery over, and program B writes both her name and her number. The filler has to wait for her, and then he writes what he has read before. Now it says *Inês*, and next to it stands the number of Rui:

```text
with the last line: ('Inês', 2)
without the last line: ('Inês', 1)
```

This is *look, then write* from chapter [6.5](05-relational-databases-in-depth.md), in a place where nobody had expected it. The cure is the end of the last line. The question asks once more whether the row is still empty:

```rust
                 UPDATE deliveries SET carrier = number FROM piece
                 WHERE deliveries.thing = piece.thing AND deliveries.carrier IS NULL";
```

### And back?

Many tools want a second file for each change, one that takes it back. Think twice before you trust it. In our house, wishes have arrived in the meantime. A `DROP COLUMN` cannot be undone, because the values are gone. The six steps give us something better. After each of them, except for the last one, the program from one step before still works. So one can go one step back, without touching the tables at all.

## [L4] Plain SQL, a builder or an ORM?

There are three schools. In the first one, one writes SQL, and a library brings the rows. In the second one, one puts the question together out of functions, and the compiler knows the tables. In the third one, one works with objects, and the library writes the SQL. In Rust, sqlx, Diesel and SeaORM stand for them.

### The same question, three times

The year of a guest, with the bell of each delivery, if there is one. This is sqlx:

```rust
pub async fn better_year(lines: &PgPool, guest: i32) -> Result<Vec<Row>, Error> {
    let question = "SELECT thing, what, things.day, ring
                    FROM rides JOIN things USING (ride) LEFT JOIN deliveries USING (thing)
                    WHERE guest = $1 ORDER BY thing";
    query_as(question).bind(guest).fetch_all(lines).await
}
```

This is Diesel:

```rust
    things::table
        .inner_join(rides::table)
        .left_join(deliveries::table)
        .filter(rides::guest.eq(guest))
        .order(things::thing)
        .select((Thing::as_select(), deliveries::ring.nullable()))
        .load(line)
        .await
```

And this is SeaORM:

```rust
    let mine = things::Entity::find().inner_join(rides::Entity);
    let mine = mine.filter(rides::COLUMN.guest.eq(guest)).order_by_asc(things::COLUMN.thing);
    mine.find_also_related(deliveries::Entity).all(db).await
```

In Diesel, one can read the SQL through the Rust. If somebody forgets `.nullable()`, it does not compile, because behind a `left_join`, the bell can be missing. In SeaORM, one says *also the related one*, and gets a pair of two objects. All three fly just as often.

### Twelve mistakes

People often argue about this with feelings. We have made twelve mistakes, each of them in every way, and given them to the compiler. If there was a program, we started it, first with a usual question, and then with a rare one. Who notices the mistake, and when?

![Who notices the mistake? Two of twelve are noticed by nobody, in any way. Twelve mistakes, each of them made in four ways. If the question is only a text, the compiler notices one of them. With the checked questions of sqlx, it is eight, with Diesel seven, and with SeaORM six. All others come out at the first question, at the first rare row, or not at all. Two mistakes are noticed by nobody, in all four ways. Source: mistakes.out](images/6-12-who-notices-the-mistake-two-of-twelve.png)

*Twelve mistakes, each of them made in four ways. If the question is only a text, the compiler notices one of them. With the checked questions of sqlx, it is eight, with Diesel seven, and with SeaORM six. All others come out at the first question, at the first rare row, or not at all. Two mistakes are noticed by nobody, in all four ways. Source: mistakes.out*

A first version of this test was wrong, and it is worth telling. All programs failed because of a silly mistake in our own setup, and so the table said: *the compiler notices everything, in all four ways*. We only saw it because it was too beautiful. Since then, the first line of the test has no mistake in it, and this one has to pass. If you ever test a guard, also send somebody past him who is allowed to pass.

Now the table is worth something:

- **Text without a check** is the weakest way. The compiler only notices one of twelve mistakes. This one is the glued question from the guest. Since version 0.9, sqlx does not take a text any more that was put together while the program runs.
- **Checked questions, Diesel and SeaORM** are close to each other. The first one asks the database itself, so it also knows a forgotten `GROUP BY`. Diesel knows it as well, out of its types. In exchange, both libraries keep a copy of the tables in the program, and somebody has to keep this copy up to date.
- **Some mistakes come later**, at the first question, or at the first row in which something is missing. One test that asks every question once, against a real database, finds nearly all of them.
- **Two mistakes are noticed by nobody.** Somebody joins two numbers that do not belong together, *thing 5* with *ride 5*, and the compiler is happy, because both are numbers. Or somebody forgets the `WHERE guest = ...`, and Ana sees the wallet of João. Against this, only a test with two guests helps, and somebody who reads the question.

### What we take, and when

| Way | Good for | What one has to know |
| --- | --- | --- |
| Checked SQL (sqlx) | Services whose questions are known beforehand. Questions with windows, `WITH` and `ON CONFLICT` | The build needs a database, or the folder `.sqlx`. One has to write down what can be missing if the question is not simple |
| A builder (Diesel) | Questions that are put together from parts, such as a search with ten filters | The messages of the compiler can be long. The tables stand in the program once more |
| An ORM (SeaORM) | Many tables that are all treated in the same way: show, change, store. The back office | One has to look at the SQL that comes out of it. It carries more than one needs |

For Rides, we stay with sqlx. We have eleven questions, all of them are known, and `bring` with its `ON CONFLICT` and its `RETURNING old` would hardly fit into another form. It is not forbidden to use two of them in one house. SeaORM is built on sqlx, and takes the same box of lines.

There is a fourth way that is still young. With [Toasty](https://github.com/tokio-rs/toasty), the people behind tokio are building an ORM that begins with the types of the program, and not with the tables. We watch it, and wait.

## [L4] Other stacks

In a company, not everybody writes Rust. How do the same questions fly in Python, in C# and in Java? The programs are in the folder `stacks`, and the same tower counts. *Found* says how many deliveries the program has seen. 70 is right:

```text
                                             flights   there    back   found
one: psycopg                                       3      78     107    2000
year: psycopg, one question                        3      74    7913      70
one: SQLAlchemy                                    3     182     177    2000
year: SQLAlchemy, and nobody thinks of it        154    9269   21965      70
year: SQLAlchemy, selectinload                     4    4322   10260      70
one: Dapper                                        1     119     100    2000
year: Dapper, one question                         1     191    2343      70
one: EF Core                                       1     146     166    2000
year: EF Core, and nobody thinks of it             1     193    6869       0
year: EF Core, lazy loading is switched on       149   21949   24665      70
year: EF Core, Include                             1     257    9010      70
one: JdbcClient                                    1      45      40    2000
year: JdbcClient, one question                     1      41    2285      70
one: JPA                                           1      49      58    2000
year: JPA, and nobody looks at a delivery        149    6709   12402     148
year: JPA, join fetch                              1      53    8836      70
```

(In the lines with *one*, the last number is the way to Ana’s door. In the one with *nobody looks*, it is the number of things.)

### A flight behind a dot

In all three ORMs, a thing knows its delivery. One only writes a dot. This is SQLAlchemy:

```python
    def year() -> int:
        with Session(engine) as session:
            return sum(thing.delivery is not None for thing in session.scalars(his))
```

Can you see the 154 flights? They are behind `thing.delivery`. The library notices that nobody has brought the delivery along, and goes to fetch it, for each thing anew. This is called **lazy loading**. It is meant well, and it is the most common reason for the N+1 problem.

In Rust, one can also write a loop with an `await` in it, as Clara did. But one can *see* it. Whoever goes to the database has to write `.await`. sqlx, Diesel and SeaORM know no dot that flies in secret. This is one of the quiet advantages of async Rust: every flight stands in the text.

### Three surprises

**Entity Framework Core finds nothing.** Without lazy loading, there are no secret flights. But nothing is brought along either. `thing.Delivery` is `null` for all 148 things, and the program says: nobody has asked for anything. One flight, no error, and a wrong answer. With `Include`, it is right:

```csharp
Count("year: EF Core, and nobody thinks of it", () => Bells(usual, his => his));
Count("year: EF Core, lazy loading is switched on", () => Bells(lazy, his => his));
Count("year: EF Core, Include", () => Bells(usual, his => his.Include(thing => thing.Delivery)));
```

**Hibernate flies although we have said LAZY.** In Java, we have written next to the delivery: please fetch it only if somebody asks for it. The program never asks. It only counts the things. And still there are 149 flights:

```java
    /** We say LAZY: please fetch it only if somebody asks for it. */
    @OneToOne(mappedBy = "thing", fetch = FetchType.LAZY) Delivery delivery;
```

The reason is small. In our tables, the delivery points to the thing, and not the other way round. So Hibernate cannot see in the row of a thing whether there is a delivery. But it has to know whether it should put an object there, or `null`. So it goes and looks, for each one. With `join fetch` in the question, there is one flight again.

**Python opens a transaction for each question.** psycopg and SQLAlchemy begin one before the first question, and end it afterwards. This makes three flights out of one, and one can change it with `autocommit=True`. Something else is hidden in the 154. After a `ROLLBACK`, psycopg forgets which questions the database has already understood, and SQLAlchemy ends every session with a `ROLLBACK`, if nobody has changed anything. So the line has to learn them anew, every time.

### What one can do in each of them

| Library | Bring it along | Notice it if somebody forgets it |
| --- | --- | --- |
| SQLAlchemy | `selectinload` for lists, `joinedload` for single ones | `relationship(lazy="raise")`: the dot raises an error instead of flying |
| Entity Framework Core | `Include`, or `Select` with only what one needs | Do not switch on lazy loading, and test with real data |
| Hibernate | `join fetch`, or an entity graph | `hibernate.generate_statistics` counts the questions |
| Dapper, psycopg, JdbcClient | A join, written by hand | One sees the loop |

The advice is the same in all languages. Look at the SQL that is really sent. Every one of these libraries can write it into a log, and most people see for the first time then what their page does.

## [L4] In practice

### What Rides has decided

| Question | Decision | Because |
| --- | --- | --- |
| Which library? | sqlx, with checked questions, and `.sqlx` in the repository | Our questions are known, and the compiler asks the database for us |
| Where does SQL stand? | Only in the crate `shelf`. No other one knows the database | If a table changes, we look in one place |
| How many lines? | 10 for each house | We have measured that 8 are enough next to the database |
| How long does somebody wait for one? | 300 milliseconds, and then there is a 503 | Whoever waits longer has gone away, and holds up all others |
| May somebody hold a line and wait for something else? | Never | 97 of 300 wishes got no line |
| Who changes the tables? | The program itself, when it opens, with a `lock_timeout` of 50 milliseconds. Large changes by hand before that, with `house tables` | Every database goes through the same files |
| How do we change a column? | In six steps, over several days | One of twenty orders is right |
| Do we ask a line whether it is alive? | Yes, as long as the database stands next to us | 0.05 milliseconds, and nobody gets an error |

### Two tests that every service should have

**Every question once.** The compiler sees a lot, but it does not see everything. `every_question_once` opens a real database, brings the tables up to date, and calls every function of the shelf at least once. Some of the rows have no wish, one wish has no floor, and one guest asks for something that is not his. All of this needs less than a second.

**So many flights, and no more.** The N+1 problem always comes back, because nobody sees it in the program. So we have written down how often a page may fly:

```python
                # who is asking, and what is his: two questions, and sqlx pings twice for each
                assert flights(1) == flights(10) == 2 * 3
```

A page with ten things may not cost more than one with a single thing. If somebody puts a question into a loop one day, this test turns red, long before a hotel comes with 148 things.

### If a page is slow

1. **Count first.** The extension `pg_stat_statements` from chapter [6.5](05-relational-databases-in-depth.md) has a column `calls`. If one question was asked 148 times as often as another one, you have found it. Its own time does not matter.
2. **Is anybody waiting for a line?** Every pool can say how many lines are in use, and how long somebody waits for one. This wait belongs on the wall, next to the time of the questions. A question that takes one millisecond, and waits for 300 before that, looks quick in the database.
3. **Who holds the lines?** `pg_stat_activity` shows a state for each of them. *idle in transaction* means that somebody has a line in his hand, and is doing something else.
4. **Only now, look at the question itself**, as in chapter [6.5](05-relational-databases-in-depth.md).

### What goes wrong

| What one sees | What is behind it | What helps |
| --- | --- | --- |
| A page is quick for everybody, and slow for the largest customer | One question for each thing on it | A join, or collect first, and then ask once |
| It was quick on my computer | There, a flight costs nothing | Make the way longer in a test |
| *PoolTimedOut*, and the database has nothing to do | Somebody holds a line while he waits for something else | Take the line later, and give it back earlier |
| Nothing moves any more, and nobody has an error | Everybody holds one line, and waits for a second one (exercise 8) | One line for each request, and hand it on |
| More lines in the box, and everything is slower | The database has two cores | Fewer lines |
| *too many clients already* during a deployment | Old and new houses are open at the same time, each with its own box | Count the lines of all houses, twice |
| Errors for some seconds after a new version | It has changed the tables, and the old one is still open | Expand and contract |
| *unexpected null*, but only for some guests | An outer join, and the library has guessed | `AS "name?"`, and a row in the test where something is missing |
| The change of a small table stops the whole house | It waits for a long reader, and everybody waits behind it | `lock_timeout`, and try it again |
| Somebody sees a change that was never committed | `BEGIN` was written by hand, and the line went back into the box | Only `begin` and `commit` of the library |
| The list is empty, and nobody has asked for a delivery | The ORM has not brought it along | `Include`, and a test with a number in it |

### This really happens

**Fifteen seconds.** One January, the payment company GoCardless [changed some tables](https://gocardless.com/blog/zero-downtime-postgres-migrations-the-hard-parts/) that were empty, and that nobody used yet. Nothing could go wrong. But a part of the change was a reference to another table, and this one was in use all the time. For such a reference, PostgreSQL needs a lock on both of them. Somebody was just reading for a long time. The change waited behind him, and everybody else waited behind the change. For about fifteen seconds, their API gave no answers. Their advice since then: let a change give up after a short while.

**Five hours.** On November 8, 2018, the busiest table of the project tool Basecamp [ran out of numbers](https://signalvnoise.com/svn3/update-on-basecamp-3-being-stuck-in-read-only-as-of-nov-8-922am-cst/). Its key was an `integer`, and after 2,147,483,647, there is nothing more. After eight minutes, they knew the reason. But the cure was *integer becomes bigint*, and you have seen this line in our table. They believed that it would take an hour and forty minutes. After three hours, it was still running. For [almost five hours](https://signalvnoise.com/svn3/postmortem-on-the-read-only-outage-of-basecamp-on-november-9th-2018/), one could read everything and change nothing. Our own keys are `integer`, too. With 40,152 things a year, we have time. But it is written on our list, because one makes this change as long as the table is small.

**Five lines.** In 2018, researchers [looked at twelve well-known programs](https://par.nsf.gov/servlets/purl/10067547) that are built with the ORM of Ruby on Rails. In their slowest pages, they found 64 mistakes, and repaired them. Half of these pages were at least twice as fast afterwards, and one of them 39 times. The most surprising number is another one: [for more than 78 percent of these repairs, fewer than five lines were enough](https://blog.acolyer.org/2018/06/28/how-_not_-to-structure-your-database-backed-web-applications-a-study-of-performance-bugs-in-the-wild/). Among the mistakes were questions in a loop, columns that nobody needed, and lists without an end.

## [L4] Guarantees and limits

### What we can rely on

| The promise | When is it true? |
| --- | --- |
| A value never becomes a part of the question | Always, if it travels as `$1`. Never, if somebody glues texts together |
| The question fits the tables | At the moment when the answers in `.sqlx` were written down. If the tables change afterwards, only the first question notices it |
| What can be missing is an `Option` | For simple questions. If an outer join stands below something else, one has to write it down oneself |
| Nobody gets a line in the middle of something | Always, with our box. With sqlx, if nobody writes `BEGIN` by hand |
| A tap begins the work only once | Always, because the key of the table decides it |
| Whoever listens misses nothing | Yes, because he looks into the table after every ring, and after every line that was cut. The bell alone promises nothing |
| Every database goes through the same changes | If nobody changes a file afterwards, or a table by hand |

### What is still open in our house

- **A house can fall between two pieces of work.** The wish stands in the table as *asked*, the bank has kept the money, and exactly here, the power goes. When the house opens again, nobody works on this wish. ***What if it stops exactly here?*** So far, we have no answer. We need somebody who looks after such wishes, and this is what chapters 6.11 and 6.12 are about.
- **An answer can get lost.** We send a change, the line is cut, and nobody knows whether it has happened. `on_its_way` may be repeated, because the second time changes nothing. `find` may not, because there would be a second hat.
- **One room is still one room.** There can be many houses now, but only one database. If it stands still, all of them say 503. Part VIII builds more than one.

### Many houses, and many boxes

An ordinary PostgreSQL has room for 100 lines, and three of them are kept for the administrator:

```text
97 lines, and then: remaining connection slots are reserved for roles with the SUPERUSER attribute
```

With ten lines for each house, nine houses fit. During a deployment, when old and new ones are open together, there are only four. One can allow more lines, but we have seen that this makes nothing faster.

For large companies, there is a box in front of the database, for all houses together. The best-known one is called [PgBouncer](https://www.pgbouncer.org/features.html). Mostly, it lends a line only for the length of one transaction. So a few dozen real lines are enough for thousands of programs. But a line has no memory any more. Whoever says `SET`, or listens to a bell, needs a line that belongs to him alone. Our houses would still have to call the database directly for their one line with the bell.

### At most two versions

Why do our six steps work? Because at every moment, at most two versions are open, and each step only has to fit the one before it. In 2013, Google [described the same for its database F1](https://research.google/pubs/online-asynchronous-schema-change-in-f1/). There, many servers learn of a change at different times. A change that could do harm is taken apart into several small steps. Nothing gets lost on this way, as long as no server is more than one step behind. Some of these steps have [names of their own](https://blog.acolyer.org/2015/01/07/online-aysnchronous-schema-change-in-f1), such as *write-only*: one may write something already, but not read it yet. This is our program B.

So there is a rule behind the rule. Before you begin a new step, make sure that nobody is still two steps behind. In our game, a program did this for us. In a real house, somebody has to look.

### And our own numbers

- **The way was made longer by a program.** Our tower waits a little, and then hands everything on. A real network also loses something now and then, and its times go up and down.
- **Our bank and our couriers are stand-ins.** The bank needs 250 milliseconds because we have said so.
- **All programs share two cores with the database.** So the best number of lines is only right for this computer. The shape of the curve is the same everywhere.
- **Twelve mistakes are not all mistakes.** We have chosen them because they are common. If somebody chooses others, the columns will look different.

## Summary

- A question to the database is a flight. If a page is slow, first ask ***how often do we go***, and only then how long one question takes.
- One question for a list, and one more for each thing on it: this is the N+1 problem. Let the database put it together, or collect first, and then ask once. Loops can also be made of people.
- Values travel in a letter of their own. Whoever glues texts together lets strangers write a part of his question.
- To open a line takes about ninety times as long as to ask a small question. So lines stay open, in a box. Only clean ones may go back into it.
- A box needs few lines: as many as the database can use, times the time for which each of them is held. Our two cores need fewer than ten.
- While you hold a line, talk only to the database. A bank in the middle of a transaction takes the lines away from people who have nothing to do with it.
- Give everybody one try. Whoever has got no line after a short time goes home. More people get a quick answer in this way, and not fewer.
- `query!` asks the database while the program is compiled. This is worth a lot. But it does not see everything, and a test that asks every question once sees most of the rest.
- Several houses need one place that says who was first. This is a key, and not a lock in one of the houses. A bell tells the others, and it should say for whom it rings.
- Change the tables in small steps: make room, write both, fill the old rows, read the new one, write only the new one, take the old one away. Of twenty orders, one is right.
- In Rust, every flight has an `await` in front of it. In other languages, it can hide behind a dot.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Driver** | A library that speaks the language of a database |
| **Connection** | An open line to the database. In PostgreSQL, there is a process behind each of them |
| **Connection pool** | A box with open lines. Whoever needs one takes it out, and puts it back |
| **Round trip** | A flight: something goes there, and an answer comes back |
| **Acquire timeout** | How long somebody waits for a line before he goes home |
| **Prepared statement** | A question that the database has already understood, on this line |
| **SQL injection** | A guest has written a part of our question |
| **Pipeline** | Many questions in one flight, without waiting for the first answer |
| **N+1 problem** | One question for a list, and then one more for each thing on it |
| **Lazy loading** | The library goes to the database as soon as somebody writes a dot |
| **Eager loading** | One says beforehand what shall be brought along |
| **ORM** | It turns rows into objects, and writes the SQL itself |
| **Query builder** | A question is put together out of functions, and the compiler knows the tables |
| **Migration** | A change of the tables, in a file with a number |
| **Backfill** | To fill a new column for old rows, in small pieces |
| **Expand and contract** | First make room for the new one, and take the old one away only at the end |
| **LISTEN and NOTIFY** | The bell of PostgreSQL |

## Exercises

1. **L2.** A page shows 50 things. A flight takes 2 milliseconds, and the database works for a tenth of a millisecond for each question. How long does the page take if the program asks once for each thing? And how long with one single question, if each thing needs a hundredth of a millisecond more?
2. **L2.** You use an app every day, and you cannot see its program. How could you find out from outside whether one of its pages has the N+1 problem?
3. **L2.** On one page, there are ten guests, and next to each of them, it says how many things he has forgotten. Write this as one question.
4. **L3.** Write down the four letters for `SELECT 1`, without any values. How many signs are on board?
5. **L3.** Somebody has the badge `x'; DELETE FROM things; --`. What does our line say if we glue the question together? And what does it say with a gap?
6. **L3.** In every second, 40 guests come, and each of them holds a line for 50 milliseconds. How many lines are in use? Now somebody also sends an e-mail while he has the line in his hand, and this takes 400 milliseconds. How many guests can a box with ten lines serve now?
7. **L3.** Our box in the crate `lines` works, but nobody would use it in a real house. What is missing?
8. **L4.** There are four lines in the box. Four people come at the same moment, and each of them takes one. Then each of them needs a second one, and does not let go of the first one. What happens? How many lines must there be, so that this can never happen?
9. **L4.** Your database stands five milliseconds away, and a page asks two questions. How much time do you save if nobody asks the lines any more whether they are alive? What do you pay for it?
10. **L4.** The office repeats `on_its_way` until it works. Why may it do this? Why must it not do the same with `find`? What would `find` need?
11. **L4.** The old program is still open. Which of these changes may you make? (a) A new column that may be empty. (b) A new column that must not be empty, without a default. (c) A new table. (d) A rule that the floor is never below −5. (e) A column gets another name. (f) A column goes away that nobody reads any more.
12. **L4.** Clara wants to take `what` apart. *grey hat* shall become a colour and a kind, in two columns. Write down the six steps.
13. **L4.** Eight houses with ten lines each stand in front of a database with 100 lines. What happens during a deployment, if all eight new houses open before the old ones close? Name three ways out.
14. **L4.** A page needs three questions that have nothing to do with each other. You can ask them one after the other, or all at once with `tokio::join!`. What do you win, and what does it cost? What if a thousand guests open this page at the same moment?
15. **L4.** The bell only says for whom it rings. Why does it not simply carry the whole thing along, with its number, its day and its words? Then nobody would have to fly any more.
16. **L4.** In the first version of our test for the twelve mistakes, all programs failed for the same silly reason, and the table looked wonderful. Where else in this guide does somebody test a guard? What would a row without a mistake look like there?

### Answer sketches

1. With 51 questions: 51 · 2.1 = 107.1 milliseconds. With one: 2 + 0.1 + 0.5 = 2.6 milliseconds.
2. Look at how the time grows. If a page with 5 things takes 60 milliseconds, one with 50 takes 500, and one with 100 takes 1,000, then somebody goes once for each thing. If it is one question, the time hardly grows. In your own house, count the questions for each page in the log.
3. Collect the ten numbers, and then `SELECT guest, count(thing) FROM rides LEFT JOIN things USING (ride) WHERE guest = ANY ($1) GROUP BY guest`. With `count(*)`, somebody who has forgotten nothing would get as many things as he had rides, because the `LEFT JOIN` leaves a row for each of them. And a guest without a single ride is missing in the answer.
4. 45 signs: 17 for `P`, 13 for `B`, 10 for `E`, and 5 for `S`.
5. Glued together, it says: *cannot insert multiple commands into a prepared statement*. So this attack fails, but only by luck. A letter `P` may hold one question only, and with `' OR true --`, there is only one. With a gap, nobody has this badge, and the answer is empty.
6. 40 · 0.05 = 2 lines. With the e-mail, each guest holds his line for 0.45 seconds, and 18 lines would be needed. Ten lines can serve 10 / 0.45, so 22 guests a second. The other 18 are sent home, although the database has nothing to do.
7. It never closes a line that nobody needs any more, and never replaces an old one. It does not ask whether a line is alive. Whoever comes just now can snatch a line away from somebody who has been waiting for a long time. It counts nothing, so nobody can see how full it is. And it knows no passwords and no encryption.
8. Everybody waits for somebody else, and nobody gets both. In our program, 0 of 4. With five lines, one of them always gets a second one, finishes his work, and gives both back, and then all four are done. In general, *people · (lines for each - 1) + 1*. The [wiki of HikariCP](https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing) has this formula, too. It is better if nobody ever needs a second one.
9. For each question, one flight less, so 10 milliseconds for this page. After the database was opened anew, or after a break in the network, every dead line costs one guest an error. The way in the middle is to ask only lines that have slept for a while.
10. `on_its_way` says how it should be in the end. If it has happened already, the second time changes nothing. `find` puts something new on the shelf, and a second time, there would be two hats. The driver’s app would have to send a number of its own along with each find, and a key in the table would refuse this number the second time.
11. (a) Yes, if nobody writes `INSERT` without the names of the columns. (b) No, the old program does not fill it, and gets an error. (c) Yes. (d) Only if the old program already keeps to it, and first with `NOT VALID`. (e) No. (f) Only if nobody *writes* it any more either.
12. Two new columns that may be empty. The program writes all three, and reads `what`. Take the old rows apart, in small pieces, and look at the ones that do not fit, such as *reading glasses* without a colour. The program reads the new ones, and still writes all three. The program writes only the new ones. `what` goes away.
13. Eighty lines are in use, and eighty more are wanted. 17 of them are still free, and the later houses cannot open their boxes. Ways out: replace one house after the other. Give each of them five lines. Or put a box for all of them in front of the database, such as PgBouncer.
14. The page waits only for the longest of the three questions. For a moment, it uses three lines instead of one, but each of them only for its own question, so *L* stays the same. If a thousand guests come at once, there are 3,000 questions in front of the box instead of 1,000, and more of them go home without a line. It is better to make one question out of the three.
15. A bell can get lost, if the line is cut. A message in PostgreSQL has room for less than 8,000 bytes. Everybody who may call the database can listen to it. And above all: then there would be two places with the truth, and the one that nobody stores would win. So the bell says *look!*, and the table says what is true.
16. For example, the tests of chapter [5.5](../part-05-software-design-and-construction/05-testing-software.md) that change a program on purpose, or the guard for the promise in chapter [6.4](04-rest-and-grpc-apis-in-rust.md). One always sends somebody along who is allowed to pass: an unchanged program, or a harmless change of the paper. If the guard stops him, too, the guard is broken, and not the program.

## Interview questions

- **L2. What is a connection pool, and why does one need it?** A box with open lines to the database. To open one takes much longer than a small question, and in PostgreSQL, there is a process behind each of them. So a few lines stay open, and everybody borrows one for a moment.
- **L2. What is the N+1 problem?** One question brings a list, and then the program asks once more for each thing on it. Each question is quick, but the way there and back adds up. It is cured with a join, or by collecting all numbers and asking once.
- **L2. What is a migration?** A change of the tables that stands in a file with a number. The database remembers which files it has seen. So every copy of it goes through the same changes, in the same order.
- **L3. How do you prevent SQL injection?** I never put values into the text of a question. They travel separately, as parameters, so the database cannot take them for SQL. If the name of a column has to come from outside, I choose it from a list of my own.
- **L3. What does `query!` of sqlx check, and what does it not check?** While compiling, it asks a real database whether it understands the question, which types it needs, and what comes back. It does not see whether the question means the right thing. And it can be wrong about what may be empty, if an outer join stands below a sort or a limit.
- **L3. What is a prepared statement?** A question that the database has already read and understood. It has a name, and it lives on one line only. The next time, only the values have to travel.
- **L3. When do you take a join, and when two questions?** A join, if each row has at most one partner. If there are several children, a join repeats the parent for each of them, and two lists multiply each other. Then I ask once for the parents, and once for all children.
- **L3. Somebody brings a line back to the pool. What has to be checked?** Whether it is in the middle of a transaction, and whether it is still alive. Otherwise, the next one continues a story that is not his. Settings that somebody has changed are a danger, too.
- **L4. How large should a pool be?** Small. It depends on how many questions the database can work on at the same time, and on how long each of them holds a line. I begin with about twice the cores, and measure. If the database is far away, I need more.
- **L4. The pool is empty all the time, but the database has nothing to do. What is going on?** Somebody holds a line while he waits for something else, for example for another service in the middle of a transaction. I look for *idle in transaction*, and cut the work into two pieces.
- **L4. What should happen if there is no free line?** Whoever waits gives up after a short time, and gets a 503. If everybody may wait for long, the queue goes on growing, and the database works for people who have gone away already.
- **L4. How do you rename a column without stopping the service?** Not at all, in one step. I add a new one, write both, fill the old rows in small pieces, read the new one, stop writing the old one, and take it away. Between the steps, I make sure that no old program is open any more.
- **L4. Which changes of a table are dangerous?** All that write it anew, such as another type. All that look at every row while they hold a strong lock, such as a new rule or a reference. I split these with `NOT VALID` and `VALIDATE`, and make indexes with `CONCURRENTLY`. And even a quick change can wait behind a long reader. So I set a `lock_timeout`.
- **L4. ORM or SQL?** It depends on the questions. For many tables that are all treated alike, an ORM saves a lot of work. For a few questions that have to be good, I want to see the SQL. In both cases, I look at what is really sent, and count it.
- **L4. How do you test the code that talks to the database?** Against a real one, of the same version, which is opened for the test. Every question once, also with rows in which something is missing. One test counts the questions of a page, and one has two guests, so that nobody sees what belongs to somebody else.
- **L4. Two servers use the same database. How does one of them hear what has happened at the other one?** Everything that both have to know stands in a table. So that nobody has to ask all the time, PostgreSQL can ring with `NOTIFY`. The bell can get lost. So whoever hears it looks into the table, and he also looks after his line was cut.
- **L4. You have to find N+1 problems in a program that you do not know. Where do you begin?** In `pg_stat_statements`, sorted by `calls`. Then I look at one request in the log, and count its questions. For the repair, I write a test with a limit, so that it does not come back.

## Further reading

- **For everybody.** [To Save a City](https://apps.dtic.mil/sti/pdfs/ADA433271.pdf) by Roger Miller. The whole story of the airlift, in a little more than a hundred pages, and free. Read the chapter in which Tunner arrives, and think of your own service.
- **For everybody.** [The days they changed the gauge](https://kottke.org/25/01/the-days-they-changed-the-gauge-1). How one moves 11,000 miles of track in two days.
- **L3.** [sqlx](https://github.com/launchbadge/sqlx), [Diesel](https://github.com/diesel-rs/diesel) and [SeaORM](https://github.com/SeaQL/sea-orm). Each of them has examples in its repository. Look at the same small task in all three, before you choose.
- **L3.** [The protocol of PostgreSQL](https://www.postgresql.org/docs/19/protocol.html), from the documentation. It is much easier to read than one would think. Write a line of your own in another language, for a weekend.
- **L4.** [About Pool Sizing](https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing), from the wiki of HikariCP. Two pages that change how one thinks about pools.
- **L4.** [Zero-downtime Postgres migrations: the hard parts](https://gocardless.com/blog/zero-downtime-postgres-migrations-the-hard-parts/), by GoCardless. Fifteen seconds, and what they have learned from them.
- **L4.** [Parallel Change](https://www.martinfowler.com/bliki/ParallelChange.html) by Danilo Sato. Expand, migrate, contract, on one page, and not only for databases.
- **L4.** [ALTER TABLE](https://www.postgresql.org/docs/19/sql-altertable.html) and [Explicit Locking](https://www.postgresql.org/docs/19/explicit-locking.html), from the documentation. Before every change of a large table, look up which lock it needs.
- **L4.** [How not to structure your database-backed web applications](https://par.nsf.gov/servlets/purl/10067547) by Junwen Yang and others, 2018. Nine ways to make a page slow with an ORM, and how much each of them costs.
- **L4.** *Refactoring Databases* by Scott Ambler and Pramod Sadalage, 2006. It is older than most of our tools, and still the best collection of small steps for tables.
- **L4.** [The features of PgBouncer](https://www.pgbouncer.org/features.html). One table that says what works with a shared line, and what does not.
- **L5.** [Online, Asynchronous Schema Change in F1](https://research.google/pubs/online-asynchronous-schema-change-in-f1/) by Ian Rae and others, 2013. Why it is enough if nobody is more than one step behind.

On May 12, 1949, the roads into Berlin were opened again. Until then, and for some time after it, 277,569 flights brought 2,325,509 tons in all. This makes about eight tons for each flight. General Tunner once said that a good airlift is as exciting as drops of water that fall on a stone. Always the same, again and again, and nobody runs around.

On this evening, there are no adventures at Rides, either. Two houses are open in front of one shelf. The second Rui began on Monday, and he has the number 3. Nobody at the door has noticed anything. The page of the hotel arrives after three flights, with everything that Nuno needs: 148 things, and 78 of them without a wish.

A guest is on the phone. She lost her purse in October, in one of our cars. Nuno types *purse* into the search field. Nothing. He tries *handbag*. Nothing. Then he goes through the list by hand, and there it is. October 27, a yellow wallet.

“It has been there all the time”, he says to Clara. “I only had to know what you call it.”

Clara looks at the shelf for a while. It finds everything in four steps, if one knows its name. If one only knows roughly what one is looking for, it finds nothing. And this is not the only question that does not fit into its rows. ***How often do we go, and what do we carry?*** She can answer this now. But perhaps, for some questions, one should go somewhere else. In chapter [6.7](07-beyond-relational.md), we visit the other shelves: those that only know a key, those that keep whole documents, those that find words, and those that keep an eye on the time.

---

[Contents](../README.md) · [Part VI](README.md) · [← 6.5 Relational databases in depth](05-relational-databases-in-depth.md) · [6.7 Beyond relational →](07-beyond-relational.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
