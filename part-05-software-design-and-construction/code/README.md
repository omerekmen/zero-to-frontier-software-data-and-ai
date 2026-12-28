# Part V — Software design and construction: the code

The programs of the chapters of Part V, one folder for each chapter. Every program stands next to its saved output
(`.out`), and every measured number in the text comes from one of these outputs.

## 5.1 Programming paradigms: `ch5_1/`

Three colleagues at Rides write the same small program, and each of them thinks differently: Paula with a blackboard,
Oscar with boxes, and Fatma with sheets of paper. A fourth one, Selim, asks a database. Begin with
`python3.15 blackboard.py`, and guess its last line before you look. Then read `paula.py`, `oscar.py` and `fatma.py` next
to each other. No program needs a package. Only the tests need pytest, and `change/forget.py` needs mypy.

**This code is for learning.** It is short, so that you can compare the ways. A real program would keep its prices in one
place, and would say more when something goes wrong.

| File | What it is |
| --- | --- |
| `blackboard.py` | An answer that changes, although nobody has touched it |
| `paula.py`, `oscar.py`, `fatma.py`, `selim.py` | One evening in four ways: orders, objects, functions, and a question to SQLite |
| `evening.py` | The blackboard of Paula, step by step, and then all four answers |
| `million.py` | The same evening with a million rides |
| `meter.py` | One taximeter, built three times: as an object, as two functions, and without any memory |
| `calls.py` | What it costs to call a function, a method or a closure |
| `belt.py` | Two ways to send rides through two stations: all at once, or one after the other |
| `change/` | The programs of Oscar and Fatma before and after two changes; `cost.py` counts the places, and `forget.py` forgets one of them |
| `night.py` | A test that passes at 14 o'clock, and fails at 23 o'clock |
| `office.py`, `evening.csv` | A core that decides, and a thin shell that reads the file and prints the letter |
| `inherit.py` | A list that counts its rides, and counts wrong |
| `frozen.py` | Values that nobody can change, and how to get a new one |
| `exercises.py` | The programs and numbers behind the answers |
| `refused/` | Three Rust programs that must not compile; next to each of them stands what the compiler says |
| `test_styles.py` | 70 tests |

The crate `styles/` (three tests) needs no other crate, and contains no `unsafe`:

| File | What it is |
| --- | --- |
| `src/paula.rs`, `src/oscar.rs`, `src/fatma.rs` | The evening with a loop, with a trait, and with an enum and a chain of iterators |
| `src/dice.rs` | Random numbers that are the same in every run |
| `speed` | A million rides in the three ways |
| `weigh` | How many bytes a function, a closure and an object need |
| `answers` | The answers of the exercises 11 and 12 |

`sh run_all.sh python3.15 /tmp/out` repeats everything in one to two minutes. It needs a Python with pytest and mypy. The
folder `runs/` holds the four rounds of every program with times, and `runs/ranges.txt` the ranges. Your times will be
different, because they depend on the machine.

## 5.2 Clean code: `ch5_2/`

A small program writes the invoice of a museum. It is two years old, its author has moved to Brazil, and nobody dares to
touch it. The chapter cleans it in five steps, and finds 43 lost rides on the way. Begin with `old.py`, and try to say
what it does. Then run `python3.15 which_300.py`. No program needs a package. Only the tests need pytest.

**This code is for learning.** `old.py`, the first four files in `steps/` and `crumbs.py` are bad on purpose. The linter
and the formatter are small, so that you can read them in one evening. For real work, take ruff and `cargo fmt`.

| File | What it is |
| --- | --- |
| `old.py` | The program that nobody touches |
| `which_300.py` | Four ways to change a 300 into a 400, and only one of them is right |
| `steps/` | The five steps: names, numbers, leaving early, functions, and errors that speak; `step_5.out` is what the last one says about November |
| `invoice.py` | The finished program |
| `month.py`, `november.csv` | 412 invented rides; some of them have kilometres such as `7.0` |
| `measure.py`, `heads.py`, `heads.csv` | What a reader must keep in mind, for every version and for every line; the data of the chart |
| `crumbs.py`, `jumps.py` | The same program cut into pieces that are too small, and how far one must walk for an answer |
| `lint.py` | A linter with seven rules |
| `guide.py` | Our linter and ruff read all Python files of this guide |
| `layout.py` | A formatter for calls of functions |
| `labels.py` | Examples in comments that a computer checks; one of them does not fit, and this is its purpose |
| `speed.py` | What clean code costs in Python |
| `exercises.py` | The programs and numbers behind the answers |
| `settings/` | The settings for ruff, and the two commands |
| `twice/` | The line that stood there twice, in C and in Rust, and what compilers and a formatter say |
| `refused/` | Programs that the compiler, mypy or clippy do not like, and why |
| `test_clean.py` | 39 tests |

The crate `museum/` (four tests, and one example in a comment) needs no other crate, and contains no `unsafe`:

| File | What it is |
| --- | --- |
| `src/units.rs` | Cents, kilometres and seconds as types of their own |
| `src/reading.rs` | From a line to a ride, or to a problem that says what is wrong |
| `src/invoice.rs` | What a ride costs, and what the museum has to pay |
| `src/old.rs` | The old program, word for word in Rust |
| `invoice` | Writes the invoice for a file, or names all lines that it cannot read |
| `speed` | Both programs with 206,000 rides |
| `answers` | The answer of exercise 14 |

`sh run_all.sh python3.15 ruff /tmp/out ../../..` repeats everything in about one minute; the last word is the folder of
the whole guide. It needs a Python with pytest and mypy, ruff 0.17.7, gcc, clang-format and Rust. The folder `runs/`
holds the four rounds of every program with times, and `runs/ranges.txt` the ranges.

## 5.3 Design principles: `ch5_3/`

Four small programs work in the office of Rides, and all of them know how high the tax is. The chapter cuts the same work
into other pieces, and then measures what five wishes cost in both versions. Begin with the folder `pages/`, and compare
it with `parts/`. Then run `python3.15 lab.py`. No program needs a package. Only the tests need pytest, and `arrows.py`
and `together.py` read the source of pytest 9.2.0.

**This code is for learning.** Letters and messages land in files, so nothing is ever really sent.

| File | What it is |
| --- | --- |
| `pages/` | The office as four clean programs. Each of them knows the tax, the file and the post |
| `parts/` | The same office, but every decision has a home of its own. The agreements are in `needs.py`, and `main.py` plugs everything together |
| `wishes/` | Five wishes, each as a patch for both versions, and the orders with which the result is tried out |
| `lab.py`, `lab.csv` | Fulfils every wish in both versions, and counts files, places and lines; the data of the picture |
| `forgotten.py`, `search.out` | The tax falls, and one page is forgotten; the four names of the tax |
| `exam/` | The promises of a shelf as questions, three shelves before and after the exam, and three ways to send a long SMS |
| `small.py` | Small agreements, and stand-ins for a test |
| `wallet.py` | The cashier and the wallet |
| `family.py` | Extras by inheritance and by composition |
| `one_for_all.py` | A function with three switches |
| `arrows.py` | Who imports whom in a package, its largest circle, and its average reach |
| `cut.py`, `asyncio.csv` | Two arrows of asyncio, and what hangs on them; the data of the picture |
| `together.py`, `history/` | What changes together in pytest. The history is a small table with dates and names of modules, and `fetch.sh` shows how to get it |
| `wait.py` | Build it now, or wait? |
| `exercises.py` | The numbers behind the answers |
| `refused/` | Plugs that mypy does not accept, Rust programs that do not compile, and two crates that need each other |
| `test_principles.py` | 123 tests |

The crate `flat/` (four tests) needs no other crate, and contains no `unsafe`:

| File | What it is |
| --- | --- |
| `src/needs.rs` | The agreements, with a type for what can go wrong |
| `src/office.rs` | What the office does, without knowing any file |
| `src/shelves.rs` | Three shelves, and one of them breaks a promise |
| `src/exam.rs` | The same questions for every shelf |
| `src/roughly.rs` | An order that lies |
| `exam` | Two shelves take the exam |
| `liar` | A map and a sort that rely on the lying order. It ends with a panic, and this is its purpose |

`sh run_all.sh python3.15 /tmp/out` repeats everything in less than half a minute. It needs a Python with pytest 9.2.0 and
mypy, Git, and Rust. Nothing here depends on the clock, so you should get the same outputs as in this folder.

## 5.4 Design patterns: `ch5_4/`

A monkey presses the buttons of a ride, and one ride in seven ends in a condition that cannot exist. Then five wishes come
in one week, and each of them leads to a pattern. Begin with `switches.py`, and guess what `python3.15 monkey.py` will find.
After that, look at one of the 23 scenes from the Café Padrão in `classic/` and in `today/`. No program needs a package.
Only the tests and `hooks.py` need pytest 9.2.0.

**This code is for learning.** The scenes are as small as possible, and `classic/` has more classes than anybody should
write today. This is its purpose.

| File | What it is |
| --- | --- |
| `switches.py`, `states.py` | The life of a ride with five switches, and with one state and a table |
| `monkey.py`, `monkey.csv` | Random buttons, and then all ways; the data of the picture |
| `door.py` | The next wish: a car that waits at the door |
| `week/` | The five patterns of the week: `maps.py` (adapter and decorators), `bell.py` (observer), `undo.py` (command) and `trips.py` (composite) |
| `monday.py`, `boxes.py`, `wednesday.py`, `thursday.py`, `friday.py` | What happens on each of the five days; Tuesday is in `boxes.py` |
| `classic/`, `today/` | All 23 patterns, once in the way of 1994, and once as short as possible |
| `cafe.py` | Plays all 23 scenes, and stops if the two versions do not agree |
| `count.py`, `count.csv` | How many classes and lines are left; the data of the picture |
| `traps.py` | Four ways in which a bell goes wrong |
| `shared.py` | One till for everybody, and two tests that depend on their order |
| `names.py`, `names/` | Pattern words in the names of three standard libraries; `collect.py` shows how to get them |
| `powers.py` | Three rules from school, checked by counting |
| `layers.py` | What one more box costs |
| `share.py` | A million rides in memory, with and without shared texts |
| `back.py` | Photos and steps: how to get back to an earlier moment |
| `hooks.py` | How often pytest rings its bells |
| `server.py` | The onion of a web server, in two orders |
| `exercises.py` | The numbers behind the answers |
| `refused/` | Three Rust programs that must not compile, and a table with a typing mistake for mypy |
| `test_patterns.py` | 83 tests |

The crate `patterns/` (seven tests) needs no other crate, and contains no `unsafe`:

| File | What it is |
| --- | --- |
| `src/cafe/` | The 23 scenes in Rust. They print the same lines as the Python versions, and a test checks it |
| `src/ride.rs` | A ride as an enum that carries its data, and with a type for every state |
| `src/order.rs` | A builder |
| `src/maps.rs` | An adapter in one `impl`, and two boxes around it |
| `src/boxes.rs` | Boxes that the compiler knows, and boxes that it does not know |
| `cafe` | Plays all scenes |
| `layers` | What one more box costs, with `Plus<P>` and with `Box<dyn Price>` |

`sh run_all.sh python3.15 /tmp/out` repeats everything in about one minute. It needs a Python with pytest 9.2.0 and mypy,
and Rust. The folder `runs/` holds the four rounds of the programs with times, and `runs/ranges.txt` the ranges.

## 5.5 Testing software: `ch5_5/`

A function from chapter 5.4 loses money, and 83 green tests have not noticed it. Begin with `python3.15 cents.py`. Then
read the four files in `split/` one after the other: this is the game in which Lena writes a test, and Fatma writes as
little as she can. After that, `ten_mistakes.py` breaks a small service in ten ways, and shows which tests notice it.

**This code is for learning.** `runner.py`, `search.py`, `mutants.py` and `lines.py` are small versions of pytest,
Hypothesis, mutmut and coverage.py, so that you can see how they work. For real work, take the real ones.

Install pytest 9.2.0 and Hypothesis 6.170.28 with checked hashes: `pip install --require-hashes -r requirements.txt`. Most
programs need no package. The tests run with `python3.15 -m pytest test_testing.py tests`. The folder `red/` is red on purpose.

| File | What it is |
| --- | --- |
| `cents.py` | Ten thousand random bills for a function from chapter 5.4 |
| `split/`, `game.py`, `game.csv` | The four rounds of the game, and where each program is right; the data of the picture |
| `fee.py`, `corner.py` | The rule for cancelling, and which of five tests notices which of seven mistakes |
| `service/` | A very small Rides: prices, a database, a bank, HTTP |
| `tests/` | Its small, medium, large and contract tests, and `helpers.py` with a bank for tests |
| `contract/` | The books of the bank and of the app |
| `ten_mistakes.py`, `ten_mistakes.csv` | Who notices what; the data of the picture |
| `times.py` | How long the four kinds of tests take |
| `yes.py`, `patched.py` | A stand-in that says yes to everything, and a function that is replaced in the wrong place |
| `runner.py` | A small pytest; `--show` prints how it has changed a test |
| `search.py` | Finds a counterexample, and makes it smaller |
| `late.py`, `borders.py` | A mistake at a single second: pure chance against Hypothesis |
| `red/` | Tests that are red on purpose, and what they say: the second and the third round of the game, and the monkey of chapter 5.4 |
| `mutants.py` | Breaks a program in one place at a time |
| `nets.py`, `nets.csv` | Lets it loose on the programs of the chapters 5.2 to 5.5, and runs their tests (nearly two minutes) |
| `more/` | Five tests that were missing in 5.2 and 5.4 |
| `lines.py` | Which lines have run? A small coverage tool |
| `chosen.py` | Which tests walk through which file? |
| `green.py`, `flaky.py`, `flaky.csv`, `pairs.py` | What many green tests say, what a few false alarms do, and how few orders contain all pairs |
| `patient.py` | A test that sleeps, and one that waits |
| `exercises.py` | The numbers behind the answers |
| `refused/typo.rs` | A stand-in with a typing mistake, which must not compile |
| `test_testing.py` | 31 tests for all these tools |

The crate `fair/` (six tests and one in a comment) needs no other crate, and contains no `unsafe`:

| File | What it is |
| --- | --- |
| `src/lib.rs` | Splits a bill, with small tests next to the code |
| `src/search.rs` | The search for counterexamples in Rust |
| `src/desk.rs` | A bank as a trait, and a stand-in for it |
| `tests/door.rs` | A test from outside |
| `all` | All 1,000,100 bills up to 100 euros and 100 people |

`sh run_all.sh python3.15 /tmp/out` repeats everything in about four minutes. The folders of the chapters 5.2, 5.3 and 5.4
must stand next to this one. The folder `runs/` holds the four rounds of the programs with times, and `runs/ranges.txt`
the ranges.

## 5.6 Refactoring and legacy code: `ch5_6/`

Every night, a small program pays the drivers. Nobody has touched it for nine years, and next week, it must change. Read
`cellar/night.py` first, and then run `python3.15 look.py`. After that, compare the files in `steps/` one after the other
(`diff steps/step_1.py steps/step_2.py`). After each of them, `walk.py` plays 330 nights.

**This code is for learning.** `rename.py` is a small version of what your editor can do with one key. It is careful, but
it only knows variables inside of a function.

No program needs a package. Only `test_refactoring.py` needs pytest, and `refused/electric.py` needs mypy. `attic.py` and
`hunt.py` need Git. They build a small history in a temporary folder, and do not touch your own.

| File | What it is |
| --- | --- |
| `cellar/night.py` | The old program. It is bad on purpose, and it stays as it is |
| `nights.py`, `record.py` | Plays a night with a folder and a calendar of its own, and writes down what comes out |
| `november.txt`, `invented.txt` | Thirty nights of November and 300 strange ones, with the answers of the old program. All of them are invented, and no real person is in them |
| `look.py`, `cost.py` | One small night, and what three hasty ideas would have cost |
| `paper.py` | The same program, written from the sheet of paper in the office |
| `equal.py` | Seven pairs of lines: do they always say the same? |
| `net.py`, `net.csv` | 79 small mistakes, and which nights notice them |
| `steps/`, `walk.py` | The nine steps, and the nights after each of them |
| `red/` | Two attempts that are wrong, although November is green |
| `finished.py` | After the wish: electric cars pay 15 percent |
| `rename.py`, `careful.py`, `careful.csv` | A tool that gives a variable a new name and proves it, and four ways to rename 1,000 variables of Python's library; the data of the picture |
| `clash.py` | Two functions that only differ in a name, and still get other instructions |
| `attic.py`, `hunt.py` | Asks Git about a strange line, and looks for the first bad one of 100 changes |
| `leaving.py` | An old function leaves in three steps |
| `alike.py` | What else is the same, and what our nights do not see |
| `stepsize.py`, `stepsize.csv` | How large should a step be? The data of the picture |
| `hotspots.py`, `hotspots.csv` | Which modules of pytest change most? Reads the history from chapter 5.3; the data of the picture |
| `stairs.py`, `stairs.csv` | What the new program learns, one thing after the other; the data of the picture |
| `both.py` | Asks the old and the new program, and only the old one answers |
| `times.py`, `exercises.py` | How long the net takes, and the numbers behind the answers |
| `refused/` | One argument more: the compiler and mypy show every place that must change |
| `test_refactoring.py` | 41 tests |

The crate `night/` (three tests) is the program in Rust. It plays the same 330 nights, needs no other crate, and contains
no `unsafe`.

`sh run_all.sh python3.15 /tmp/out` repeats everything in about 80 seconds. The folders of the chapters 5.3 and 5.5 must
stand next to this one. The folder `runs/` holds the four rounds of the programs with times, and `runs/ranges.txt` the
ranges.

## 5.7 Domain-driven design: `ch5_7/`

How many rides were there on Friday? Three people look into the same file, and give three answers. Begin with
`python3.15 friday.py`. Then read `one.py`, one class for everybody, and after it the folder `three/`: `booking.py`,
`driving.py` and `billing.py`, each with a language of its own, and `office.py`, which carries the news between them.

**This code is for learning.** The office keeps everything in the memory of one program. A real one would need a safe way for
its news, so that nothing gets lost when a computer stops.

No program needs a package. Only the tests need pytest. `interpreter.py` calls the finished program of chapter 5.6, so the
folder `ch5_6/` must stand next to this one.

| File | What it is |
| --- | --- |
| `dice.py`, `friday.csv` | Throws the Friday with dice. No real person is in it |
| `friday.py` | Three people count its rides |
| `one.py`, `empty.py` | One class with 19 fields, and how many of its 8,192 patterns make sense |
| `shop/`, `shop.csv`, `shop.py` | Who reads which field of an order in [Saleor](https://github.com/saleor/saleor) 3.23.50, a real shop program? The folder counts, and the table holds only the numbers. Nothing of Saleor is copied here, and nothing of it is started |
| `names.py` | Names of classes that have several homes in Python's own library |
| `three/` | Three contexts, a common `money.py`, and an office between them |
| `before/`, `wish.py` | The contexts before two strangers could share a car, and what this wish has cost |
| `share.py`, `replay.py` | Ana and Carl share a car, and the whole Friday once more, with the new words |
| `islands.py` | Which things belong together? Strict rules make islands |
| `seat.py` | Two or three guests want the last seat, in every order |
| `shelf.py` | Two shelves for whole trips, one in memory and one in SQLite, both with a number on the box |
| `crowd.py`, `crowd.csv` | How often do guests disturb each other? The data of the picture |
| `moment.py` | Ana cancels at the moment when she gets into the car, and the news comes late and twice |
| `guard.py` | Which rules need a guard, and which ones do not |
| `dictionary.toml`, `words.py` | A dictionary for every context, and a program that listens to the names in the code |
| `interpreter.py` | Translates trips and bills for the old program in the cellar |
| `exercises.py` | The programs behind some of the answers |
| `refused/` | Three programs in Rust that the compiler does not accept, and what it says |
| `test_rides.py`, `aloud.py` | 17 rules as sentences, and a program that reads their names aloud |
| `test_tools.py` | 27 tests for everything else |

The crate `rides/` (seven tests) is the same model in Rust. It plays the same Friday, needs no other crate, and contains no
`unsafe`.

`sh run_all.sh python3.15 /tmp/out` repeats everything in about ten seconds. Nothing here depends on the clock, so every
output has to stay the same.

## 5.8 Application architecture: `ch5_8/`

A guest cancels a car, once on the page and once through a hotel. Does she pay the same? Begin with `python3.15 two_doors.py`.
Then read `page/page.py`, one function that knows everything, and after it the folder `rides/`: `needs.py`, `office.py`, and
then a door and a tool of your choice.

**This code is for learning.** The web server is the small one of Python, nobody has to log in, and the bank does not exist.
Do not put it on the internet.

No program needs a package. Only the tests need pytest, and `run_all.sh` also calls mypy. The model of `rides/` and the Friday
in `board.py` come from chapter 5.7, so the folder `ch5_7/` must stand next to this one.

| File | What it is |
| --- | --- |
| `page/` | The first weekend: a page that knows everything, and Oscar's copy for hotels |
| `two_doors.py` | The same guest at both doors, before and after |
| `rides/model/` | The rules, letter by letter as in chapter 5.7 |
| `rides/needs.py`, `rides/office.py` | What the office needs from the world, and what one can ask it to do |
| `rides/doors/` | A page for people, JSON for programs, and the keyboard |
| `rides/tools/` | Two shelves, one in memory and one in SQLite, and two banks, one of paper and one behind a network |
| `rides/main.py` | Plugs everything together: `python3.15 -m rides.main rides.db http://address.of.the.bank` |
| `evening.txt`, `evening.py` | One evening, played at the keyboard, with a database, and through the network |
| `rings.toml`, `rings.py` | Who may know whom, and a guard who reads every `import` |
| `promise/`, `promise.csv`, `promise.py` | Do the layers of [Django](https://github.com/django/django) 6.1.4 keep their promise? The folder counts, and the table holds only the names of files and parts. Nothing of Django is copied here, and nothing of it is started |
| `plug.py` | A small container that reads type hints |
| `captive.py` | Two guests with one connection to the database |
| `crash.py` | The power fails after every step. What happens to the money? |
| `board.py`, `runs/` | Three ways to fill the same screen, and their times in four rounds |
| `exercises.py` | The programs behind some of the answers |
| `refused/` | Three programs in Rust and one in Python that the tools do not accept, and what they say |
| `test_rides.py` | 51 tests. Every test with a shelf runs twice, once for each shelf |

The workspace `rings/` (four tests) is the same program in Rust, with a crate for every ring. It plays the same evening, needs
no other crate, and contains no `unsafe`.

`sh run_all.sh python3.15 /tmp/out` repeats everything in about twelve seconds. Only the files in `runs/` depend on the clock.

## 5.9 Architectural styles: `ch5_9/`

Somebody falls over. Who can still do his work? Begin with `python3.15 half_open.py`. It starts real programs, and kills one of
them in the middle of its work. Then read `rides/one.py`, `rides/village.py` and `rides/slips.py`, three houses for the same
four parts.

**This code is for learning.** The programs talk to each other over the small web server of Python, only on your own computer,
and nobody has to show a key. Do not put them on the internet.

No program needs a package. Only the tests need pytest. The Friday in `cold.py` comes from chapter 5.7, so the folder `ch5_7/`
must stand next to this one.

| File | What it is |
| --- | --- |
| `rides/maps/`, `rides/billing/`, `rides/post/`, `rides/booking/` | The four parts. The `__init__.py` is the front door of each room |
| `rides/one.py` | All four in one house |
| `rides/village.py`, `rides/road.py` | Four houses, and the road between them |
| `rides/slips.py`, `rides/rail.py` | The same houses with slips on a rail |
| `half_open.py` | Three houses, four scenes: nobody is missing, or the map, the billing, or the post |
| `chain.py` | How often does a wish come true if many have to be awake? |
| `border.py`, `cook.py`, `cold.py`, `runs/` | What a border costs, how often a cook has to be woken up, and the times in four rounds |
| `fridge.py` | Two programs with one common table |
| `fence.toml`, `fence.py` | A guard for the front doors and for the tables |
| `machine/`, `attach.py` | A core with attachments, and one of them is broken |
| `train.py` | Many teams want to deliver something. A game with dice |
| `houses.csv`, `houses.py` | What you have to start for twelve open programs. The folder `houses/` shows how it was counted. The table holds only names, nothing of these programs is copied here, and nothing of them is started |
| `exercises.py` | The programs behind some of the answers |
| `refused/` | A program in Rust that the compiler does not accept any more, because somebody has moved out |
| `test_village.py` | 24 tests. Some of them start real programs |

The package `village/` (four tests) asks the same question near and far in Rust. It needs no other crate, and contains no
`unsafe`.

`sh run_all.sh python3.15 /tmp/out` repeats everything in about 40 seconds. Only the files in `runs/` depend on the clock. To
count the twelve programs anew, you need [PyYAML](https://pyyaml.org) 6.0.3 and the network.

## 5.10 API design: `ch5_10/`

Who will notice if we change this? Begin with `python3.15 old_phones.py`: ten small changes of one answer, and four programs
that read it. Then read `door/rides.py`, a door for strangers, and `python3.15 talk.py`, which opens it and asks a few
questions.

**This code is for learning.** The door does not ask who you are, it has no limits, and it never forgets a key. Use it only on
your own computer, and do not put it on the internet.

No program needs a package. Only the tests need pytest.

| File | What it is |
| --- | --- |
| `old_phones.py` | Ten changes, four readers, and who notices what |
| `scroll.py`, `runs/` | A list that moves while somebody reads it: skipping against a bookmark, and the times in four rounds |
| `door/` | The door: a small web server (`web.py`), errors as problem details (`problem.py`), bookmarks (`pages.py`), one key for each wish (`keys.py`), the shelf in SQLite (`shelf.py`), and the four endpoints (`rides.py`) |
| `talk.py` | Opens the door, and asks it a few questions |
| `lost.py` | A road that loses one letter in ten, and three telephones |
| `openapi.json` | The promise in writing, in the form of OpenAPI 3.2.0 |
| `contract.py` | Does the door do what the description says? |
| `compat.py`, `oscar.py` | A guard that compares an old description with a new one, and eight ideas of Oscar |
| `wire.py` | The bytes of Protocol Buffers, written and read by hand |
| `graph.py` | The idea of GraphQL in a hundred lines: the N+1 problem, and a limit |
| `one_screen.py` | One screen, and four ways to ask for it |
| `versions.py` | One door, and old forms for old guests |
| `real/`, `real.csv`, `real.py` | The guard in front of two real doors, GitHub and Stripe, in four years. The folder holds our counts and our notes, and nothing of the descriptions is copied here |
| `regrets.csv`, `regrets.py` | Why GitHub has changed 26 things in March 2026, in our own words, and which of them the guard has found |
| `exercises.py` | The programs behind some of the answers |
| `refused/` | Two programs in Rust that the compiler does not accept, because more may come |
| `test_door.py` | 42 tests |

The workspace `promise/` (two crates, four tests) holds a promise with `#[non_exhaustive]`, and a telephone that was built two
years ago. It needs no other crate, and contains no `unsafe`.

The guard also reads descriptions of other doors: `python3.15 compat.py old.json new.json`. It is short, and it knows only the
most common parts of OpenAPI.

`sh run_all.sh python3.15 /tmp/out` repeats everything in about 15 seconds. Only the files in `runs/` depend on the clock. To
count the two real doors anew, you need Git, the network and about 150 MB: `sh real/fetch.sh python3.15 FOLDER`, with an empty
folder.

## 5.11 Documenting and deciding: `ch5_11/`

Why is it like this? Begin with `python3.15 why.py`: ten decisions of Rides, one page for each. Read one of the pages in
`decisions/`, and then ask the folder: `python3.15 why.py map house`. After this, `python3.15 zoom.py` shows the same program
from three distances, and `python3.15 drift.py` says whether the picture is still true.

No program needs a package. Only the tests need pytest.

| File | What it is |
| --- | --- |
| `decisions/`, `why.py` | Ten pages, and a program that lists, searches and checks them |
| `later/`, `clara.py` | Page 11, and how the check leads somebody through the change |
| `rides/` | A very small Rides, only as large as the pages and the pictures need it |
| `rides.map`, `zoom.py`, `rides.mmd` | One description, three pictures, and one of them for Mermaid |
| `drift.py` | Are the arrows on the picture the imports of the program? |
| `aging/`, `aging.py` | How quickly a picture grows old: nine programs from PyPI, 2014 to 2026 |
| `words/`, `words.py` | What 5,174 people mean by *probably* |
| `wishes.txt`, `wishes.py`, `fast.py` | Wishes that one can check, and a Friday with 10,000 guests |
| `when.py` | How long one should think about a decision |
| `table.py` | All 66 ways to give ten points to three wishes |
| `first.py` | Who speaks first, and how many people seven people are |
| `log/`, `logs.py` | What Python and Rust have decided since 2000, and who names whom |
| `honest.py` | Does a page show the code that is really there? |
| `sessions.py` | The two short conversations with Python from the text |
| `exercises.py` | The programs behind some of the answers |
| `refused/` | What Rust says when somebody has forgotten the page, and two mistakes that it does not notice |
| `test_deciding.py` | 38 tests |

The crate `cents/` puts decision 2 into a type. It has two tests, and four examples that run as tests as well, one of them in
its README. It needs no other crate, and contains no `unsafe`.

`honest.py` also reads your own pages: `python3.15 honest.py README.md .` compares every block of code in the page with the
files in the folder.

`sh run_all.sh python3.15 /tmp/out` repeats everything in a few seconds, and nothing here depends on the clock. The tables in
`aging/`, `log/` and `words/` are not made anew. For this, you need the network: `python3.15 aging/fetch.py FOLDER` loads
about 900 MB of packed sources from PyPI and only reads them. `python3.15 log/count.py PEPS RFCS` reads copies of the two
repositories. Ours are from December 28, 2026, at the commits `e003f7d7` and `8d546453`.

## 5.12 Working as a software team: `ch5_12/`

How soon will we find out? Begin with `python3.15 together.py`. It builds a repository in a temporary folder, lets two people
work on their branches, and brings both together with real Git: there is no conflict, and nothing works. Then `python3.15
door.py` shows how to keep such changes outside.

No program needs a package. Only the tests need pytest. Many programs call Git (2.38 or newer), and they never touch a
repository of yours.

| File | What it is |
| --- | --- |
| `three_jobs.py`, `fourth_minute.py` | One by one or all at once, and a change that looks harmless |
| `workshop.py` | A repository in a temporary folder, for all the others |
| `one_line.py`, `merge3.py`, `same_as_git.py` | A conflict, a merge of three versions in twenty lines, and 1,500 comparisons with Git |
| `together.py`, `door.py`, `morning.py` | Two changes that do not work together, a door in front of the main line, and who is in whose way |
| `history/`, `stale.py` | 4,000 real changes: how quickly do they stop fitting, and how long did they wait? |
| `estimates.py` | 8,252 real tasks: what was said, and how long it took |
| `friday.py` | A forecast with dice that are made of the past |
| `board.py`, `order.py` | Seven people and a limit for open cards, and which wish comes first |
| `notes.py`, `due.py`, `shortcuts/` | How long a TODO stays, and a test that turns red on its day |
| `look.py`, `batches.py`, `people.py` | How often one should look, how many changes go through the door at once, and when new people help |
| `change.md`, `agreement.md` | The letter that comes with a change, and the rules of the team on one page |
| `agreements/` | Two Rust crates in one workspace, with rules that hold for both |
| `refused/` | What the compiler says when somebody breaks an agreement |
| `exercises.py` | The programs behind some of the answers |
| `test_team.py` | 23 tests |

The two crates have two examples that run as tests. They need no other crate, and contain no `unsafe`. The file
`rust-toolchain.toml` asks for Rust 1.100.1, and `rustup` loads it if it is missing.

`sh run_all.sh python3.15 /tmp/out` repeats everything in about twenty seconds, and nothing here depends on the clock. On its
first run, `estimates.py` loads two tables (2 MB) from their authors, and compares them with a saved SHA-256. Their licence
(CC BY-NC-ND 4.0) does not allow changed copies, so they are not in this repository.

The tables in `history/` are not made anew. For this, you need complete clones of cargo, Django, NumPy, pandas, Rust and
scikit-learn in one folder, and then `python3.15 history/measure.py FOLDER stale` (or `merged`, `notes`, `door`). It takes up
to 15 minutes for each table. It only reads the histories, and never starts anything in them. The commits of December 28,
2026 stand in the program. For Rust, the list of commits is enough: `git clone --filter=tree:0 --no-checkout`.

## 5.13 AI-assisted software development: `ch5_13/`

Who told it that? Begin with `python3.15 exam.py`. A small helper writes programs until our tests are green, and you see what
it does where nobody has asked. Then read `loop.py`. It is a whole coding agent, only smaller than the others, and the helper
plays the model in it.

You need no assistant, no key and no money for any of these programs, and no package. Only the tests need pytest, and the
sieves need mypy and Rust.

| File | What it is |
| --- | --- |
| `helper.py`, `exam.py` | 33,952 programs made of a few pieces, and which of them pass our tests |
| `loop.py` | The loop around the model, with two tools |
| `card.md`, `house/` | A card with which an assistant can work, and the page, the skill, the rules and the hooks of Rides |
| `desk.py`, `history/sizes.py` | How much it has read until it has finished, and how large real programs are |
| `long_tasks.py` | 24,008 real tries: how long may a task be? |
| `gate.py`, `stranger.py`, `names.py` | What it may do alone, a note from a stranger, and packages that nobody knows |
| `sieves/` | 109 mistakes in Python and 102 in Rust, and which check holds back which of them |
| `steps.py`, `worth.py` | What a green light is worth, and when it is worth it to give something away |
| `who.py`, `history/` | Ten histories: how many changes say that an assistant has helped? |
| `sixteen.py` | Sixteen people, 246 tasks, and what the clock has said |
| `drafts.py`, `hidden.py` | What a late green light is worth, and tests that nobody has seen |
| `keys/` | A Rust crate in which nothing happens without a key |
| `refused/` | What the compiler says to a thief, to somebody who uses a key twice, and to a wish without a rule |
| `exercises.py` | The programs behind some of the answers |
| `test_assistant.py` | 28 tests |

The folder `house/claude` has no dot in front of its name, and this is on purpose. So nothing in it runs by itself when you
open this repository with an assistant. Read it first, and then copy it as `.claude` into a program of your own.

The crate `keys` has four tests, and two examples that must not compile. It needs no other crate, and contains no `unsafe`.
The file `rust-toolchain.toml` asks for Rust 1.100.1, and `rustup` loads it if it is missing.

`sh run_all.sh python3.15 /tmp/out` repeats everything in about a minute and a half, and nothing here depends on the clock. On
its first run, `long_tasks.py` and `sixteen.py` load two tables (15 MB) from their authors, and compare them with a saved
SHA-256. They come without a licence, so they are not in this repository.

The tables in `history/` are not made anew. For this, you need the histories of the ten programs in one folder, and the list
of commits is enough: `git clone --bare --single-branch --filter=tree:0 --shallow-since=2025-01-01 ADDRESS NAME`. Then run
`python3.15 history/measure.py FOLDER`. It only reads the messages, and never starts anything. The commits of December 2026
stand in `programs.csv`. For `sizes.py`, five of them need their files, too.

## Versions

Python 3.15.2 and Rust 1.100.1 on Linux (Ubuntu 24.04), on a virtual machine with two cores (Intel Xeon, 2.10 GHz). The
Python files pass `ruff format`, `ruff check` and `mypy --strict`, and the Rust files pass `cargo fmt` and `cargo clippy`.
The outputs of 5.2 to 5.4, of 5.6 and of 5.8 also come from mypy (2.3.1 and 2.5.0 say the same), those of 5.13 from mypy
2.4.1, those of 5.2 from ruff 0.17.7, gcc 13.3.0 and clang-format 18.1.3, those of 5.3 to 5.13 from pytest 9.2.0, those of
5.5 from Hypothesis 6.170.28, and those of 5.6 and 5.12 from Git 2.43.0. The names in 5.4 come from OpenJDK 25.0.5.1 and from
the libraries of Python and Rust. The programs that are bad on purpose are the exception: those in the folders `refused/`, `red/`, `twice/` and `cellar/`, the old program
of 5.2, its first four steps, the first eight steps of 5.6, and the tests that call them.
