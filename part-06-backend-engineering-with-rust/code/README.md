# Part VI — Backend engineering with Rust: the code

The programs of the chapters of Part VI, one folder for each chapter. Every program stands next to its saved output
(`.out`), and every measured number in the text comes from one of these outputs.

## 6.1 The backend engineer's job: `ch6_1/`

Who is waiting, and for what? Begin with `python3.15 automat.py`, and guess how many pies should be ready before you look.
Then start the small backend by hand:

```bash
cd ch6_1/rides
cp -r ../evening /tmp/evening
cargo run --release -- server /tmp/evening 8080 12
```

In a second window, `curl -H 'authorization: Bearer ana-17' localhost:8080/things` asks what Ana has lost. No program needs a
package of others. Only the tests in Python need pytest.

**This code is for learning.** The server only listens to your own computer (`127.0.0.1`), and this is on purpose. Its badges
are words that everybody can write, nothing on the line is encrypted, and it keeps its shelf in its own memory. Do not open
it to a network. The chapters 6.3, 6.5, 6.9 and 6.10 replace these parts, one after the other.

| File | What it is |
| --- | --- |
| `automat.py` | A wall with little doors: how many guests wait, and how many pieces are thrown away |
| `plan.py` | Ana's half second in four versions, and what it helps to make one station faster |
| `talk.py` | Letters to the real server, then `kill -9`, a new server, and the worker |
| `life.py` | Where 5,000 letters spend their time in the house |
| `walls.py` | Three mistakes that the compiler refuses, and which crates are built again after a change |
| `real/measure.py`, `real/crates_io.json` | The backend of crates.io in numbers, and one year of its changes |
| `evening/` | Everything that Rides knows this evening, in three small files |
| `house.py` | What the other programs need: build the server, start it, and write letters to it |
| `exercises.py` | The programs and numbers behind some of the answers. It changes a copy of the server, and looks which tests notice it |
| `test_backend.py` | 11 tests |

The workspace `rides/` has eight crates, 25 tests, and contains no `unsafe`:

| Crate | What it is |
| --- | --- |
| `words` | The words that all parts share: guests, rides, things, days, and money |
| `accounts`, `trips`, `things` | Who is asking, whose ride it was, how long we keep something, and what it costs to bring it home |
| `door` | A very small piece of HTTP |
| `kept` | First stored, then told: tickets, receipts, and one truck to the disk for many. The example `truck` measures it |
| `watch` | How long each station takes |
| `rides` | The office, the server and the worker. The example `half_second` plays the four versions |

`sh run_all.sh python3.15 /tmp/out` repeats everything in about three minutes. It uses the port 8080 for a moment. The times
come from our computer, and will be others on yours. The file `rust-toolchain.toml` asks for Rust 1.100.1, and `rustup` loads
it if it is missing.

The numbers in `real/crates_io.json` are not made anew. For this, you need a clone of crates.io with its history since
December 2025, and then `python3.15 -I real/measure.py CLONE`. It reads files and the history, and never starts anything.

## 6.2 Async Rust: `ch6_2/`

Who wakes him up, and what does he hold until then? Begin with the street. It is a whole runtime in about 200 lines, and
needs no package of others:

```bash
cd ch6_2/street
cargo run --release --example crowd
```

Guess first: if ten thousand people each need a quarter of a second, and there is one thread for all of them, when does the
last one have his answer? Then start the house of Rides, in which everybody has a task instead of a thread:

```bash
cd ch6_2/rides
cp -r ../../ch6_1/evening /tmp/evening
cargo run --release -- server /tmp/evening 8080 12 250
```

The last number is how many milliseconds the bank needs. Try 3000. With Ctrl+C, the server closes its door, and lets
everybody inside have his answer first.

**This code is for learning, too.** The server only listens to your own computer (`127.0.0.1`). It has limits for time and
for guests now, but its badges are still words that everybody can write, and nothing on the line is encrypted. Do not open
it to a network.

The folder `ch6_1` has to stand next to `ch6_2`. Five of its crates have moved in without a change, and the old truck runs
in the comparison.

| Folder or file | What it is |
| --- | --- |
| `street/` | Sleepers, a slate and one who knocks, without any package. The examples: `crowd`, `knocks`, `trace`, `sizes`, `moved`, `gap`. 7 tests |
| `refused/` | Four small programs that the compiler does not accept, or warns about, and what it says |
| `rides/` | The house of Rides with Tokio. 18 tests, and no `unsafe` |
| `house.py`, `talk.py` | Build and start both servers, and an evening with the new one: two taps, a tunnel, a slow bank, and going home |
| `strangers.py` | 5,000 strangers who write one sign every four seconds, in the old house and in the new one |
| `others.py` | The same wish in Python, where a sleeper is woken up once more before he has to go |
| `exercises.py` | Changes a copy of the server, and looks who notices it |
| `test_async.py` | 11 tests |

| Crate in `rides/` | What it is |
| --- | --- |
| `archive` | The truck, now with a driver by profession. The example `crowd` compares it with the old one, and `amateur` shows what happens without him |
| `city` | Stand-ins for the bank and the couriers, who need their time. In a test, one of their letters can be late |
| `rides` | The office and the server. The examples: `stops`, `half_letter`, `clerk`, `locked_out`, `heart`, `greedy`, `beds`, `burst` |

`sh run_all.sh python3.15 /tmp/out` repeats everything in about eight minutes. Most of the times are waiting, and some of
them measure this computer with its two cores, so they will be others on yours.

One package comes from others, [Tokio](https://tokio.rs) 1.53.4, with twelve small ones behind it. The `~1.53` in
`Cargo.toml` stays on a line that is repaired until September 2027, and `.cargo/config.toml` tells cargo to pass over
everything that is younger than two weeks.

## 6.3 An HTTP service from scratch: `ch6_3/`

Where does the letter end, and where does our own work begin? Begin with two small programs that need nothing but Python:

```bash
cd ch6_3
python3.15 pieces.py
python3.15 two_readers.py
```

The first one shows that a line brings signs, and no letters. In the second one, a porter and a house read the same row of
signs, and one of them finds a letter more. Then open one of the four doors of Rides:

```bash
cd ch6_3/rides
cp -r ../../ch6_1/evening /tmp/evening
cargo run --release -p with_axum -- server /tmp/evening 8080 12
```

Instead of `with_axum`, you can take `by_hand`, `with_hyper` or `with_actix`. All of them lead to the same desk, and the
office behind it comes from chapter 6.2 without a change. So `ch6_1` and `ch6_2` have to stand next to `ch6_3`.

**This code is for learning, too.** All servers only listen to your own computer (`127.0.0.1`). The badges are words that
everybody can write, and nothing on the line is encrypted. Do not open them to a network.

| Folder or file | What it is |
| --- | --- |
| `rides/` | The house with four doors. 11 tests, and no `unsafe` |
| `others/` | The same very small house, built with nine frameworks, and twice with more and more envelopes around it. It is only there for the comparison |
| `stacks/python`, `stacks/dotnet`, `stacks/java` | The house of Rides with FastAPI, ASP.NET Core and Spring Boot, each with tests of its own |
| `test_doors.py` | Twenty questions for every door. With `DOORS="fastapi aspnet spring"`, the other languages have to answer them, too |
| `doors.py`, `ways.py` | What the other programs need: build a door, open it, and write letters to it |
| `pieces.py`, `two_readers.py`, `talk.py` | A line without letters, two readers of one row, and two letters on one line |
| `doubtful.py`, `strangers.py` | Letters that can be read in two ways, and people who do not finish theirs. Both only talk to servers that they have started themselves |
| `measure.py` | axum against actix-web. Every word on its command line is one question, for example `python3.15 measure.py envelopes` |
| `exercises.py` | The programs behind some of the answers |

| Crate in `rides/` | What it is |
| --- | --- |
| `letters` | Reads HTTP/1.1 by hand. The tests cut every letter at every place |
| `desk` | What all doors share: five functions, all limits, the loop at the door, and a line that says goodbye |
| `by_hand`, `with_hyper`, `with_axum`, `with_actix` | The four doors. In `with_actix`, the example `forgotten` shows what becomes of a task when its worker goes home |
| `crowd` | Many guests with phones on one thread, and a clock |

`sh run_all.sh python3.15 /tmp/out` repeats everything in about 50 minutes. Most of this time goes into measuring, so leave
the computer alone meanwhile. It needs `taskset`, `valgrind` and `strace`, and for the other languages `uv`, the .NET SDK 10,
Java 25 and Maven. The four doors and their tests need only Rust and Python.

These are more packages of others than in any chapter before, because this is what the chapter is about. All of them follow
the [rules](../../SECURITY.md), with one exception that is explained there: `actix-http` 3.23.3 was younger than 14 days,
but it repairs known problems. If you make `Cargo.lock` anew, cargo chooses 3.23.0. Then run
`CARGO_RESOLVER_INCOMPATIBLE_PUBLISH_AGE=allow cargo update -p actix-http --precise 3.23.3`. And in `stacks/java/pom.xml`,
one line asks for a Tomcat that is newer than the one of Spring Boot 4.2.0, for the same reason.

## 6.4 REST and gRPC APIs in Rust: `ch6_4/`

What have we promised, and does everybody read the same? Open the house. It speaks two languages at one port:

```bash
cd ch6_4/rides
cp -r ../evening /tmp/evening
cargo run --release -p house -- server /tmp/evening 8080 12
```

In a second window, `curl localhost:8080/v1/openapi.json` shows what the house has promised, and
`curl -H 'authorization: Bearer hotel-harbour' 'localhost:8080/v1/things?limit=2'` asks for the first two things. If you
type `21 green hat` into the first window, somebody has found something on ride 21, and everybody who listens to
`/v1/news` hears about it. The programs in Python open a house of their own, and `uv` gets the packages that they need:

```bash
cd ch6_4
uv run --project stacks/python talk.py
```

**This code is for learning, too.** All servers only listen to your own computer (`127.0.0.1`). The badges are words that
everybody can write, and nothing on the line is encrypted. Do not open them to a network. The folders `ch6_1`, `ch6_2` and
`ch6_3` have to stand next to `ch6_4`.

| Folder or file | What it is |
| --- | --- |
| `promise/` | What we have handed out: `openapi.json`, which our house writes, and `lost.proto`, from which code is written. The files with `pb2` in their names are made from it |
| `rides/` | The house with one port and two languages. 27 tests, and no `unsafe` |
| `others/` | The first door once more, with `utoipa` |
| `stacks/python`, `stacks/dotnet`, `stacks/java` | The house with FastAPI, ASP.NET Core and Spring Boot, in both languages, each with tests of its own |
| `contract.py`, `paper.py` | Reads the paper of a house, invents questions around its borders, and asks them |
| `readers.py` | The same fourteen letters for five houses |
| `guard.py`, `changes.py` | The old promise against the new one, and what happens if somebody changes a line. The guard needs the one of chapter 5.10 |
| `test_houses.py`, `test_promise.py` | 23 questions for every house, and 21 tests for the tools. With `HOUSES="fastapi aspnet spring"`, the other languages have to answer, too |
| `talk.py`, `pieces.py`, `frames.py` | An evening of the hotel in both languages, one thing sign by sign, and HTTP/2 by hand |
| `strangers.py` | People who do not behave well. It only talks to houses that it has opened itself |
| `measure.py` | What the two languages cost. Every word on its command line is one question, for example `measure.py signs` |
| `houses.py`, `phone.py` | What the other programs need: build a house, open it, and ask it something in both languages |
| `exercises.py` | The programs behind some of the answers |

| Crate in `rides/` | What it is |
| --- | --- |
| `rules`, `counter` | What may stand in a field, and everything that one can ask. No language stands in them |
| `paper`, `rest` | The first door. Its description comes out of the types and out of the signatures |
| `wire`, `by_hand` | Protocol Buffers and one function of gRPC, without a library for them |
| `proto`, `scribe`, `rpc` | The second door with `tonic`: what the scribe has written, the scribe himself, and the door |
| `house`, `office` | One port for both doors, and the office of chapter 6.2, which can now take in a find while it is open |
| `hotel` | A client that counts every sign on its line |

`sh run_all.sh /tmp/out` repeats everything in about 20 minutes. It needs `taskset`, `uv`, the .NET SDK 10, Java 25 and Maven.
The house and its tests need only Rust.

If you change `promise/lost.proto`, call the scribe with `cargo run -p scribe`, and for Python
`uv run --project stacks/python python -m grpc_tools.protoc -I. --python_out=. --pyi_out=. --grpc_python_out=. promise/lost.proto`.
But first ask `guard.py` whether you may.

The small file `Directory.Build.props` next to these folders is for C#. This repository names its commits with SHA-256, and
.NET 10 cannot read this yet. So it is told not to ask.

## 6.5 Relational databases in depth: `ch6_5/`

Where does it stand, and who has to know? If PostgreSQL 19 is on your computer, one command opens a database with a whole
year of Rides, and `psql` in front of it:

```bash
cd ch6_5
uv run --frozen own.py
```

It moves into a new folder, opens no port, and never touches a database that is already there. When you leave it, everything
is gone. If its programs are not found, `PG_BIN` can say where they are. `uv` brings along the only package that the
programs need, the driver `psycopg`. If you use the container of chapter 0.9, fill the same year into its empty database:

```bash
uv run --frozen year.py postgresql://postgres:rides@127.0.0.1/postgres
```

The small database by hand needs no PostgreSQL and no package:

```bash
cd ch6_5/small
cargo run --release --example stops
```

**This code is for learning, too.** The small database keeps everything in memory, and only one program can touch it at a
time. And `crash.py` kills a database again and again, but only the one that it has opened itself.

| Folder or file | What it is |
| --- | --- |
| `shelf.sql`, `lists.sql`, `year.py` | The five tables of Rides, their two lists, and a year with a million rides. It is invented, but it is always the same one |
| `own.py`, `asks.py` | What the other programs need: a PostgreSQL of their own, and a question together with its plan |
| `walk.py`, `first.sql`, `hotel.sql` | What has the hotel forgotten? Asked in two ways, and then the row of the hotel moves |
| `clara.py`, `algebra.py` | One long list is taken apart by its rules, and a question is written as a formula |
| `plans.py`, `fractions.py`, `guesses.py`, `lists.py` | Better and better lists for one question, how many pages one needs, three wrong guesses, and what a list costs |
| `crash.py`, `written.py`, `versions.py` | Kills the database in the middle of the work, reads its log, and shows every version of a row |
| `orders.txt`, `all_orders.py` | Seven small scenes in every possible order, on every level. `orders.exercises.txt` has five more |
| `promise.py`, `waiting.py`, `gap.py` | One umbrella and eight servers, a change that closes the door, and a bookmark that misses something |
| `busy.sql`, `tree.sql`, `more.sql`, `exercises.py` | Three settings for the first day, the pages of a list, and the numbers behind the answers |
| `test_shelf.py` | 20 tests. One of them compares the small database with PostgreSQL, line by line |

| File in `small/` | What it is |
| --- | --- |
| `src/tree.rs` | A list that knows the way: a B+ tree, and every node of it is one page |
| `src/log.rs` | First the log, then the guest: transactions, checksums, and a disk that loses its power |
| `src/versions.rs` | Versions, pictures, three levels, locks, and a circle of waiting that is noticed |
| `examples/` | How high is the tree? What is lost if everything stops at any byte? And all scenes in every order |

`sh run_all.sh /tmp/out` repeats everything in about five minutes. The tests alone start with `uv run --frozen pytest`,
and in the folder `small` with `cargo test`. There are 16 more, and no `unsafe`.

## 6.6 Data access in Rust: `ch6_6/`

How often do we go, and what do we carry? With PostgreSQL 19 on your computer, one command opens the shelf of chapter 6.5
with its whole year, and a program in front of it. Here, the hotel asks for its 148 things in five ways:

```bash
cd ch6_6
uv run --frozen shelf.py sh -c 'cd rides && cargo run -q --release --example hotel'
```

In the same way, one opens the house of chapter 6.4 in front of the new shelf. Then
`curl -H 'authorization: Bearer hotel-harbour' 'localhost:8080/v1/things?limit=2'` asks it for two things:

```bash
uv run --frozen shelf.py sh -c 'cd rides && cargo run -q --release -p house -- server "postgres://rides@localhost/postgres?host=$SHELF" 8080 2026-12-31'
```

As in chapter 6.5, every database is a new one, opens no port, and is gone afterwards. The folders `ch6_1` to `ch6_5` have
to stand next to `ch6_6`, because the house, its rules and its shelf come from there.

**This code is for learning, too.** The line by hand knows no passwords and no encryption, and only talks to your own
computer. The house still has the badges of chapter 6.4, which are words that everybody can write.

| Folder or file | What it is |
| --- | --- |
| `shelf.py`, `homes.py` | What the other programs need: the shelf with its year, and the house with the evening of chapter 6.4 |
| `rides/` | The house in front of PostgreSQL, the line and the box by hand, and all programs that count. 15 tests, and no `unsafe` |
| `orms/` | The same questions with tokio-postgres, sqlx, Diesel and SeaORM |
| `stacks/python`, `stacks/dotnet`, `stacks/java`, `stacks.py` | The same questions with psycopg and SQLAlchemy, Dapper and Entity Framework Core, JdbcClient and Spring Data JPA |
| `mistakes.py` | Twelve mistakes in four ways, and one line without a mistake. Who notices them, and when? |
| `rails.py` | What thirteen changes of a table with a million rides cost, and how long the guests have to wait |
| `wish.py` | The old house against the new one: milliseconds and flights |
| `test_old_promises.py`, `test_two_houses.py`, `test_flights.py` | The 23 tests of chapter 6.4 for the new house, seven for two houses with one shelf, and one that counts flights |
| `exercises.py` | The programs behind some of the answers |

| Crate in `rides/` | What it is |
| --- | --- |
| `tower` | Stands between a program and its database, counts every flight, and makes the way longer. `tower` is also a program, for other languages |
| `line`, `lines` | One line to PostgreSQL, and a box of open lines, both by hand |
| `shelf` | Everything that the house says to its database, with sqlx, and the files that change the tables |
| `office`, `counter`, `rest`, `rpc`, `house` | The house of chapter 6.4. A few lines in each of them are new, and `office` asks the shelf now |
| `stairs` | A second Rui: four programs, four states of the tables, and all twenty orders |
| `flights` | The programs that measure: `signs`, `hotel`, `open`, `middle`, `trust`, `size`, `rush`, `hold`, `bells`, `exercises` |

If you change a question in the crate `shelf`, the compiler wants to see it first. Then call `sh rides/prepare.sh`. It asks a
real database about all questions, and writes the answers into `rides/.sqlx`.

`sh run_all.sh /tmp/out` repeats everything in about ten minutes. The other languages need the .NET SDK 10, Java 25 and
Maven. The Python tests alone start with `uv run --frozen pytest`, and the Rust tests with
`uv run --frozen shelf.py sh -c 'cd rides && cargo test -- --include-ignored'`.

## 6.7 Beyond relational: `ch6_7/`

What do you know when you come, and what do you want to take home? With PostgreSQL 19 on your computer, one command opens
the shelf of chapter 6.5, makes a card for every word that the drivers have written about the things of the hotel, and finds
a purse that nobody has called a purse:

```bash
cd ch6_7
uv run --frozen cards.py
```

Six shelves by hand are in `shelves/`, in Rust, without any package from outside. Here, 300 guests are on the phone, and
each of them has lost something:

```bash
uv run --frozen notes.py /tmp/notes
cd shelves
cargo run --release --example guests /tmp/notes
```

As in the last two chapters, every PostgreSQL is a new one, opens no port, and is gone afterwards. The folder `ch6_5` has to
stand next to `ch6_7`, because the shelf and its year come from there.

**Four programs of others.** `cloakroom.py`, `folders.py mongo`, `trails.py cassandra` and `rings.py` need Docker on Linux.
They open Redis, MongoDB, Cassandra and Neo4j as official images from Docker Hub, about 3.3 gigabytes in all. Each image is
named by its fingerprint, so that nobody can give us something else. These databases ask for no password here. So no port of
them is open to the outside, and everything is thrown away at the end. All other programs work without Docker.

**The shelves are for learning.** Only one person can stand in front of each of them, and the sorted one cannot be opened
again after a fall. Do not keep anything on them that you still need.

| File | What it is |
| --- | --- |
| `notes.py` | What the drivers have written about 40,152 things, and what 300 guests say on the phone. All of it is invented, and always the same |
| `cards.py` | One card for every word, as Horace Taylor did it with birds |
| `cloakroom.py` | Redis over a line by hand, and PostgreSQL for the same work |
| `folders.py`, `folders.js` | The marks of a thing as columns, as rows and as folders, in PostgreSQL and in MongoDB |
| `trails.py`, `trails.cql` | What five million small rows cost, and what Cassandra says to a few questions |
| `search.py` | Six ways to search for the things of the 300 guests |
| `clock.py` | Six million points of time, two ways to forget a day, and why the mean of percentiles is wrong |
| `rings.py` | Fourteen names, the phone of a hotel, PostgreSQL and Neo4j |
| `two_truths.py` | Two people, two shelves, and all six orders |
| `six.py` | All six questions for one PostgreSQL, without and with the right list |
| `shelf.py`, `others.py` | What the other programs need: the shelf of chapter 6.5, and the four databases of others |
| `exercises.py` | The programs behind some of the answers |
| `test_shelves.py` | Eight tests. One of them compares our search with the one of SQLite, and one our graph with PostgreSQL |

| Crate in `shelves/` | What it is |
| --- | --- |
| `keys` | A book that only grows, and a map that knows the places in it |
| `sorted` | Sorted runs, with their filters, merges and gravestones |
| `times` | A strip of time on which only stands what is different |
| `words` | Cards for words, points for rare ones (BM25), ends of words, and slips |
| `ways` | Neighbours, and who can be reached in so many steps |
| `visits` | The programs that measure: `coats`, `trails`, `queue`, `useless`, `curves`, `guests`, `ring` and `points` |

`sh run_all.sh /tmp/out` repeats everything that needs no Docker in about five minutes, and
`sh run_all.sh /tmp/out others` all of it in about eight. The Python tests alone start with `uv run --frozen pytest`.

## 6.8 Caching: `ch6_8/`

How old may this answer be, and who tells it when it is wrong? The first program needs nothing but Python. It plays one day
of the hotel, once with a clock, and once with a bell:

```bash
cd ch6_8
python3.15 hotel.py
```

The next one plays every order in which somebody reads while somebody else writes, and counts after how many of them the
note is wrong:

```bash
uv run --frozen scenes.py
```

And here, the whole town comes at the same moment. This needs PostgreSQL 19 on your computer, and Docker on Linux for Redis:

```bash
uv run --frozen ../ch6_6/shelf.py python board.py sh -c 'cd rides && cargo run --release --example rush'
```

`shelf.py` opens a PostgreSQL with the year of Rides, and `board.py` a Redis. Both are new ones, open no port, and are gone
afterwards. The folders `ch6_1` to `ch6_7` have to stand next to `ch6_8`, because the house and its shelf come from there.

**One crate is a mistake.** `talk/src/careless.rs` gives strange pages to people when others hang up. It is there so that one
can see how this happens. Do not build it into a house.

**Real questions.** `trace.py` fetches one million questions to a cache of Twitter, 38 megabytes, and compares the file with
a saved SHA-256. The table of 54 caches in `twitter/` comes from the same source. See [DATA.md](../../DATA.md).

| File | What it is |
| --- | --- |
| `hotel.py` | How often do we walk, and how often is the answer wrong? One day, for six ways to remember a page |
| `old.py` | The same by a formula, and by dice |
| `scenes.py`, `real.py` | All 3,646 orders in which somebody reads and somebody writes, on paper, and with a real PostgreSQL and a real Redis |
| `forget.py` | How Redis forgets notes that are too old, and who has to go when the room is full |
| `cars.py` | A thousand cars that say every four seconds where they are, and one that has gone home |
| `town.py` | Why the most expensive question of our house is so expensive |
| `full.py` | The hits of a cache by a formula, and the best time for a note |
| `clusters.py`, `twitter/` | 52 real caches: how long they keep an answer, and how often they find nothing |
| `trace.py` | Fetches the real questions |
| `missing.py` | Leaves out a few lines of our house, and looks which test notices it |
| `board.py`, `homes.py`, `conftest.py` | What the other programs and the tests need |
| `exercises.py` | The programs behind some of the answers |
| `test_notes.py`, `test_old_promises.py` | Ten new tests, and 30 from the chapters 6.4 and 6.6. The old ones must not notice that the house remembers something |

| Crate in `rides/` | What it is |
| --- | --- |
| `notes` | A small room for notes by hand: who has to go (SIEVE), until when a note is good, and one who goes for all |
| `talk` | One line to Redis for everybody, by hand, and the mistake |
| `board` | Redis through the crate `redis`: slips, times that are fresh and usable, and a patience of its own |
| `shelf` | The shelf of chapter 6.6 with notes in front of it, and the bells that hang on the tables |
| `town` | The page of the whole town |
| `office` | The office of chapter 6.6. Only its ears are new |
| `counter`, `rest`, `rpc` | The files of chapter 6.6, compiled with the new shelf |
| `house` | The program. It also has a line to Redis now |
| `rush` | The programs that measure: `room`, `gone`, `price`, `patience`, `rush`, `cold` and `bell` |

`sh run_all.sh /tmp/out` repeats everything in about half an hour. The Python tests alone start with
`uv run --frozen board.py python -m pytest`.

## 6.9 Authentication and authorization: `ch6_9/`

Who is standing at the door, how do we know it, and what may he do? The first programs need nothing but Python. This one is
the app that shows six digits every thirty seconds, and the house that believes them:

```bash
cd ch6_9
python3.15 digits.py
```

The next one lets ten kinds of thieves walk through eight kinds of doors, by rules in plain words. With a number and a
letter behind it, it tells how one of them comes in:

```bash
python3.15 thief.py
python3.15 thief.py 4 c
```

And here you come in yourself, with your own finger, your face or your number. This opens the whole house on your computer,
and prints the address for your browser. It needs PostgreSQL 19, Rust, and Docker on Linux for Redis:

```bash
uv run --frozen ../ch6_8/board.py env PYTHONPATH=../ch6_6:../ch6_4 python come_in.py
```

The folders `ch6_1` to `ch6_8` have to stand next to `ch6_9`, and so has `part-04-how-software-works`: the curve of our
passkeys comes from chapter 4.9, and the browser from 4.8. All houses, databases and stores are new ones, and are gone
afterwards.

**What is made by hand is there to understand it.** `passkey.py`, `sealed.py`, `vouch.py`, `argon.py` and `finger/` follow
the standards, and their results are the same as those of the libraries. But nobody has looked for holes in them. In a real
house, take the libraries that `rides/` uses.

**The thieves only work here.** `mistakes.py`, `sealed.py`, `scenes.py` and `visit.py` write wrong letters to houses that
they open themselves on this computer. They know no other address.

| File | What it is |
| --- | --- |
| `digits.py` | Six digits out of a secret and a clock (TOTP). With `new`, it works with the app on your phone |
| `thief.py` | Eight doors and ten thieves, by rules that you can change |
| `passkey.py`, `pocket.py` | WebAuthn by hand: what the house does, and what the phone and the browser do |
| `mistakes.py` | Ten wrong letters. For each look that a house forgets, one of them comes in |
| `visit.py` | A real Chrome at our house, and at a false one that looks the same |
| `sealed.py` | JSON Web Tokens by hand, and ten letters that a careless reader believes |
| `vouch.py` | One house vouches for another: OAuth 2.0 with PKCE, and OpenID Connect |
| `scenes.py` | The same dance in all orders, with a thief who tries everything |
| `argon.py` | Argon2id by hand, and a thief who has too little paper |
| `rows.py` | PostgreSQL looks at every row itself, and two holes in this net |
| `w3c.json` | Examples from the standard for passkeys. See [DATA.md](../../DATA.md) |
| `come_in.py`, `apps.py` | The whole house for you, or for a Chrome without a screen. An app with our own phone in it |
| `evening.py`, `homes.py`, `conftest.py` | What the other programs and the tests need |
| `missing.py` | Leaves out one lock of our house after the other, and looks which test notices it |
| `boxes.py`, `test_boxes.py` | The small door in three other stacks: as it comes out of the box, and with our settings |
| `exercises.py` | The programs behind some of the answers |
| `test_by_hand.py`, `test_passkey.py`, `test_porter.py`, `test_old_promises.py` | 125 tests. 30 of them are those of the chapters 6.4 and 6.6, and they must not notice that there is a porter now |

| Folder | What it is |
| --- | --- |
| `finger/` | A sensor for invented fingers, without any package: 10,000 owners, and a million strangers |
| `rides/crates/secret` | The kitchen for passwords: Argon2id with salt and pepper, two stoves and a short queue. Its example `guess` measures five ways to stir |
| `rides/crates/rights` | Who may do what, without a database. `cargo run -p rights` prints the whole table |
| `rides/crates/porter` | The five doors, the badges, the keys and the way back. Its example `price` measures one look at a badge and at a letter |
| `rides/crates/gate` | The pages of the door, and the cookie for browsers |
| `rides/crates/shelf`, `office`, `counter`, `rest`, `rpc`, `house` | The house of chapter 6.8, with a porter in front of it |
| `stacks/` | The small door with FastAPI, with ASP.NET Core Identity and with Spring Security |

`sh run_all.sh /tmp/out` repeats everything in about forty minutes. The Python tests alone start with
`uv run --frozen ../ch6_8/board.py python -m pytest --ignore test_boxes.py`.

## Versions

Rust 1.100.1, Tokio 1.53.4 and Python 3.15.2 on Linux (Ubuntu 24.04), on a virtual machine with two cores (Intel Xeon,
2.30 GHz). The Python files pass `ruff format`, `ruff check` and `mypy --strict`, and the Rust files pass `cargo fmt` and
`cargo clippy`. The Python tests come from pytest 9.2.0.

Chapter 6.3 adds hyper 1.13.1, axum 0.8.9 and actix-web 4.23.1, and for the other languages FastAPI 0.168.1, .NET 10.0.16,
and Spring Boot 4.2.0 with Tomcat 11.0.30 on Java 25. In `ch6_3/others`, Tokio is 1.54.2, because Rocket needs it. Its times come from
another processor, with 2.10 GHz.

Chapter 6.4 adds tonic 0.14.10 with prost 0.14.6, utoipa 6.0.0, grpcio 1.86.1 with protobuf 7.37.0, Grpc.AspNetCore 2.85.0,
and for Spring Boot the gRPC that comes with it (1.84.1) and springdoc 3.3.0. In `ch6_4/stacks/java/pom.xml`, a few
lines ask for a Guava that is newer than the one of gRPC, because this one has a known problem.

Chapter 6.5 adds PostgreSQL 19.0, from the packages of the PostgreSQL project, and psycopg 3.3.10. This driver has another
licence than our code, the LGPL. We only call it, and nothing of it stands in this repository. The times of this chapter
come from the processor with 2.10 GHz, too.

Chapter 6.6 adds sqlx 0.9.1, tokio-postgres 0.7.19, Diesel 2.4.1 with diesel-async 0.10.1 and deadpool 0.13.1, and SeaORM
2.0.4. For the other languages, there are psycopg-pool 3.3.4 and SQLAlchemy 2.1.10, Npgsql 10.0.4 with Dapper 2.1.100 and
Entity Framework Core 10.0.16, and Spring Boot 4.2.0 with Hibernate 7.4.15, HikariCP 7.1.0 and the PostgreSQL driver
42.7.14. The licence of psycopg-pool is the one of psycopg, the LGPL.

Chapter 6.7 adds no package at all, neither in Rust nor in Python. It opens Redis 8.12.2, MongoDB 9.0.9, Cassandra 5.0.9 and
Neo4j 5.26.35 (community edition), with Docker 29.10.2. Each of them has a licence of its own: the AGPL among others for
Redis, the SSPL for MongoDB, the Apache licence for Cassandra, and the GPL for Neo4j. We only start them, and nothing of
them stands in this repository. The times of this chapter come from the processor with 2.10 GHz, too.

Chapter 6.8 adds one package in Rust, redis 1.8.5, with a BSD licence, and none in Python. It opens Redis 8.12.2 with
Docker, as chapter 6.7 does. The times of this chapter come from the processor with 2.30 GHz.

Chapter 6.9 adds argon2 0.6.0, webauthn-rs 0.6.3 and jsonwebtoken 12.0.0 in Rust, and only for one measurement bcrypt 0.19.3,
scrypt 0.12.0 and pbkdf2 0.13.0. webauthn-rs has another licence than our code, the MPL 2.0. We only call it. The programs in
Python that are made by hand need no package. For the other languages, there are argon2-cffi 25.1.0 and webauthn 3.0.1 with
FastAPI, ASP.NET Core Identity 10.0.16 with Entity Framework Core and SQLite, and Spring Security 7.2.1 with webauthn4j
0.31.11. `visit.py` and `come_in.py chrome` open Chrome 159. The times come from the processor with 2.10 GHz.
