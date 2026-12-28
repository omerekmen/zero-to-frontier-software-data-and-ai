# 5.2 Clean code

[Contents](../README.md) · [Part V](README.md) · [← 5.1 Programming paradigms](01-programming-paradigms.md) · [5.3 Design principles →](03-design-principles.md) · [Code](code/)

On a Friday in February 2014, Apple sent [a small update](https://www.imperialviolet.org/2014/02/22/applebug.html) to its phones. The note with it said hardly more than that something had been wrong with secure connections. On the next day, everybody could read the reason, because this part of the program is public. There was one line too many. The words `goto fail;` stood there twice, one below the other.

The first of these lines belonged to the question above it: *if you find a problem, jump to the end*. The second one looked as if it belonged there, too, because it began at the same distance from the margin. But it belonged to nobody. So the program jumped to the end every time, and reported that everything was fine. The last check, the most important one, never ran again. In many connections, such a phone could no longer tell a real server from a false one (chapter [4.9](../part-04-how-software-works/09-cryptography-and-https.md)).

This line is not difficult. Every beginner can read it. But the page looked right, and so the mistake travelled into millions of pockets. **The program said one thing, and did another.**

This chapter is about programs that keep their word. They say what they do, and they do what they say. Such programs are called **clean**. You will take a small program that nobody dares to touch any more, and clean it in five small steps. On the way, you will find 43 rides that it has lost without telling anybody. And then you will build two tools of your own: one that reads programs and asks uncomfortable questions, and one that decides where a line ends.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea, see for yourself | Say what makes a program clean, and recognise five kinds of untidiness |
| L2 | + Formal setup, by hand, code | Choose good names, cut a long function into pieces, write comments that help, and report errors instead of hiding them |
| L3 | + How it works inside, in practice, Rust | Explain how linters and formatters work, decide how small is small enough, and set up both tools for a team |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [2.1 Programming from zero](../part-02-programming-and-tools/01-programming-from-zero.md) | Functions, lists and `if` | L1 |
| [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Classes, type hints and exceptions | L2 |
| [5.1 Programming paradigms](01-programming-paradigms.md) | Pure functions, the core and the shell | L2 |
| [4.11 Data structures and algorithms](../part-04-how-software-works/11-data-structures-and-algorithms.md) | Trees, and what quadratic means | L3 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Structs, enums and `Result` | L3 |

The programs were run with Python 3.15.2, Rust 1.100.1, ruff 0.17.7 and gcc 13.3 on Linux 6.18, on a machine with two cores. Times are ranges over four runs.

## [L1] The big idea

### A week in the kitchen of a friend

A friend goes on holiday for a week. You live in her flat, and look after the cat. In the evening, you want to cook something. You have never been in this kitchen before.

On the shelf, there are five jars. Their labels say `x`, `x2`, `new`, `stuff` and `sugar`. In a drawer, you find spoons, candles, batteries, a hammer, and a letter from the bank. You take the sugar, and it tastes of salt. The smoke alarm on the ceiling is quiet, because somebody has taken out its battery. It was ringing too often. And on the fridge, there is a note:

```text
If it rains:
    close the window
    feed the cat
```

You look out of the window. The sun is shining. Does the cat get anything to eat today?

Your friend is not lazy, and she is not stupid. She has cooked in this kitchen for years, and she finds everything at once. But you are a stranger here. And in one point, programs are worse than kitchens: **after half a year, you are a stranger in your own kitchen, too.**

### Five kinds of untidiness

In programs, things get out of order in the same five places. This chapter goes through all of them.

| In the kitchen | In a program |
| --- | --- |
| A jar with the label `x2` | A **name** that says nothing |
| A drawer with everything in it | A **function** with too many jobs |
| The label says sugar, and there is salt inside | A **comment** that is no longer true |
| A smoke alarm without a battery | An **error** that disappears without a word |
| The note about the cat | A **layout** that looks different from what it means |

![In this kitchen, a stranger cannot cook. Five things side by side: a jar with the label x2, a drawer full of different things, a jar of salt with the label sugar, a smoke alarm without a battery, and a note about the rain, the window and the cat](images/02-1-in-this-kitchen-a-stranger-cannot.png)

*Five things side by side: a jar with the label x2, a drawer full of different things, a jar of salt with the label sugar, a smoke alarm without a battery, and a note about the rain, the window and the cat*

The line of Apple was the note on the fridge. It stood below a question, as if it belonged to it.

### What clean means

A clean program is not a beautiful one, and it is not a short one. It is a program that you can *believe*. When you read the name of a function, you know what it does, and you do not have to look inside. When you read a comment, it is true. And when something goes wrong, the program tells you.

Why is this so important? Because a program is written once, and then it is read again and again. Researchers watched [78 professionals](https://ink.library.smu.edu.sg/sis_research/3779) during more than 3,000 hours of work. They spent 58 percent of their time on understanding what was already there, and [only 5 percent](https://www.slideshare.net/slideshow/measuring-program-comprehension-a-largescale-field-study-with-professionals/111858525) on changing it. So if writing becomes a little slower and reading much faster, everybody has won. The first one who wins is usually you.

## [L1] See for yourself

### Which 300?

Lena is new at Rides, and this is her first task. The Little Museum orders cars for its guests, and once a month it gets an invoice. So far, whoever cancels a car too late has paid 3 euros. From January on, this will cost 4 euros.

The program for the invoice is two years old. Tomás wrote it in a single evening, because the first invoice had to go out on the next morning. Today he has a surf school in Brazil. Lena knows that the program counts in cents. So she looks for 300, and finds it twice:

```python
                if int(x[4]) > 300:
                    x2 = 300
```

Which of them is the fee? Decide before you read on. You have only one try.

The first 300 are *seconds*. Whoever cancels within five minutes pays nothing, and five minutes have 300 seconds. The second 300 are *cents*, the 3 euros that Lena is looking for. It is pure chance that they look the same.

![The two numbers look the same, and have nothing to do with each other. Two lines of the program, and what their numbers mean: a clock for 300 seconds, and a coin for 300 cents](images/02-2-the-two-numbers-look-the-same.png)

*Two lines of the program, and what their numbers mean: a clock for 300 seconds, and a coin for 300 cents*

What happens if you choose the wrong one? Or both, to be on the safe side? The program `which_300.py` plays through all four ways, with the 412 rides of November:

```text
which 300 becomes 400?
  none            to pay            3727.95
  the first one   to pay            3714.45
  the second one  to pay            3746.85
  both            to pay            3728.85
```

Nothing crashes. No error message appears. You get four invoices, all of them look fine, and only the third one is right.

Now look at the last line. Whoever changes both numbers gets almost the old sum, only 90 cents more. The fee has gone up, and at the same time five guests may now cancel for free who had to pay before. Nobody in the office will ever ask a question about this invoice.

### The same lines with labels

Here is the same place in the program that you will build in this chapter:

```python
    if ride.cancelled:
        return CANCELLATION_FEE if ride.seconds > FREE_SECONDS else 0
```

The two numbers now stand at the beginning of the file, and each of them has a name:

```python
CANCELLATION_FEE = 300

FREE_SECONDS = 5 * 60  # so long, cancelling costs nothing
```

You do not even have to know Python to find the right place. You change a single number, and you are sure.

For the computer, both versions are the same. It does not care about names, and it never reads a comment. **All of this is only there for people.**

### How much does a good label help?

In [one experiment](https://www.se.cs.uni-saarland.de/publications/docs/HoSeHo17.pdf), programmers looked for mistakes in short programs. If the names were whole words, they understood the code 19 percent faster than with single letters or abbreviations.

But the label must be true. In [another experiment](https://www.cse.huji.ac.il/~feit/papers/Names17ICPC.pdf), nine professionals read six functions from real programs, some with the original names, and some with single letters instead. For three of the six functions, the original names did not help at all. They were poor, or they led the readers astray. This is the jar with the salt.

## [L2] Formal setup

### Names

A name is a promise. It says what is inside, so that the reader does not have to look.

| What gets a name | Say | Rather not | Better |
| --- | --- | --- | --- |
| A value | What it is, if possible with its unit | `t`, `data` | `total_cents`, `distance_km` |
| Yes or no | A statement that is true or false | `flag`, `status` | `cancelled`, `is_night` |
| Many things | The plural | `list1` | `rides` |
| A function that does something | A verb | `handle`, `process` | `send_invoice`, `read_ride` |
| A function that only calculates | What comes out | `calc` | `price`, `total` |
| A number with a meaning | The meaning | `300` | `CANCELLATION_FEE` |

A number without a name in the middle of a program is called a **magic number**. It works, but nobody knows why.

Three rules help with everything else:

1. **The further a name travels, the more it has to say.** An `i` in a loop of two lines is fine. A name that the whole program uses needs whole words.
2. **One word for one thing.** If it is called *ride* here, it must not be called *trip* there. The reader would look for the difference.
3. **Write down the unit.** Nobody can see whether 300 are seconds or cents.

What happens without a unit? In September 1999, NASA [lost a spacecraft](https://llis.nasa.gov/llis_lib/pdf/1009464main1_0641-mr.pdf) at Mars, after a journey of nine months. One program on the ground had written its numbers in English units, and the next one took them for metric ones. Both programs worked. They had only misunderstood each other.

### Functions

A function is in good order if all of its lines work on the same task. This is called **cohesion**. [Larry Constantine](https://history.computer.org/pioneers/constantine.html) had the idea in the 1960s, and there is a simple test for it: say in one sentence what the function does. If you need the word *and*, you have probably found two functions.

Two more habits belong to it:

- **Stay at one height.** A function that says *read the rides, calculate the sum, send the invoice* should not count the letters of a line in between. Whoever reads it wants to see the forest first, and a single tree only when he asks for it.
- **Keep no secrets.** If a function named `price` also sends a mail, its name is a lie. Side effects belong to the edge of the program, and into the name (chapter [5.1](01-programming-paradigms.md)).

### Comments

The computer skips all comments. So nobody notices when one of them becomes wrong. Write one if it says something that the code cannot say.

| It says | Example | What to do |
| --- | --- | --- |
| Why | `# Since November, the new app has been writing 7 kilometres as 7.0.` | Keep it. It is worth gold |
| How to use something | The text under the name of a function, a **docstring** | Keep it, above all if others use this function |
| What the line does | `n = n + 1  # add one to n` | Delete it. Everybody can see this |
| What the program did last year | `# t = t * 80 // 100` | Delete it. Git remembers it for you (chapter [2.11](../part-02-programming-and-tools/11-software-engineering-for-ml.md)) |

### Errors

An error is an answer, too. In Python, a function that cannot do its work *raises* an **exception**. The exception climbs from caller to caller, until somebody catches it. Three rules:

1. **Say it at once.** The sooner you notice an error, the closer you are to its reason.
2. **Say what you wanted, and what you got.** *The kilometres must be a whole number, and not ‘seven’* helps more than *invalid input*.
3. **Catch it only where somebody can decide what to do.** Whoever catches an error and does nothing takes the battery out of the smoke alarm.

### Layout

The empty space at the beginning of a line shows what belongs together. In [an experiment](https://www.scitepress.org/Papers/2023/120875/120875.pdf) with twenty people, programs without this space took 179 percent more time to read, so nearly three times as long.

In Python, the computer reads this space, too. So you and the computer always see the same program. In C, Java and Rust, the computer only looks at the brackets, and the space is there for people. **Between the two there is a gap, and the line of Apple fell into it.**

Two kinds of programs help:

- A **formatter** writes the layout anew, always by the same rules. It changes how a program looks, but never what it does. A collection of such rules is called a **style guide**. For Python, the best known one is [PEP 8](https://peps.python.org/pep-0008/).
- A **linter** reads a program, and points at places that are probably wrong, or hard to understand. The word *lint* means the fluff that you pick off a sweater.

## [L2] Worked example by hand

### The program that nobody touches

This is the whole program of Tomás, `old.py`. Read it once, slowly, as if you had to change it tomorrow:

```python
def calc(l, f=0):
    # calculate everything
    t = 0
    n = 0
    s = ""
    for i in range(len(l)):
        x = l[i].split(",")
        try:
            if x[3] == "done":
                if x[1] == "airport":
                    x2 = 2000
                else:
                    x2 = 325 + int(x[2]) * 95
                h = int(x[0][11:13])
                if h >= 22 or h < 6:  # after 23:00
                    x2 = x2 * 125 // 100
                n = n + 1
                t = t + x2
                s = s + x[0] + " %8.2f\n" % (x2 / 100)
            else:
                if int(x[4]) > 300:
                    x2 = 300
                    t = t + x2
                    s = s + x[0] + " %8.2f\n" % (x2 / 100)
        except:
            pass
    # if f == 3:
    #     t = t * 80 // 100
    if n >= 20:
        t = t * 90 // 100  # 5 percent off
    s = s + "to pay %18.2f\n" % (t / 100)
    return s
```

So that you do not have to guess, this is what the contract with the museum says:

- A ride in the city costs 3.25 euros, and 95 cents for every kilometre. A ride to the airport costs 20 euros.
- From 22 to 6 o’clock, a ride costs a quarter more.
- Whoever cancels within five minutes pays nothing. After that, it costs 3 euros.
- If the museum takes 20 rides or more in a month, everything becomes 10 percent cheaper.

### First the net

Before Lena changes a single letter, she puts up a net. A test invents 500 months, some of them with broken lines. The old and the new program both write their invoices, and the test compares the two texts letter by letter. It runs after every step (more about this in chapters [5.5](05-testing-software.md) and [5.6](06-refactoring-and-legacy-code.md)).

### Step 1: names

`l` are the lines of the file, and `x` are the fields of one line. `t` is the total, `n` the number of rides, `s` the text, `h` the hour, and `x2` is the price. Lena writes these words into the program:

```python
                hour = int(fields[0][11:13])
                if hour >= 22 or hour < 6:  # after 23:00
                    price = price * 125 // 100
                rides = rides + 1
                total = total + price
```

And what is `f`? Nobody uses it. It belongs to two lines near the end that somebody has switched off with a `#`. All of this can go.

### Step 2: numbers

Every magic number gets a name, too. And now something unexpected happens:

```python
                if hour >= NIGHT_BEGINS or hour < NIGHT_ENDS:
                    price = price * (100 + NIGHT_EXTRA_PERCENT) // 100
```

Think of the comment that stood here before: *after 23:00*. But the night begins at 22. And next to `90 // 100`, there was *5 percent off*, but it is 10 percent. Two labels said sugar, and there was salt in the jar.

Which of them is right, the comment or the code? You cannot see this. You have to ask somebody. Maya looks into the contract: this time, the code was right. It could just as well have been the other way round.

### Step 3: leave early

In the old program, the most important line stands four blocks deep. Whoever reads it must remember all the questions above it. So let everything leave early that is already finished:

```python
            if fields[3] == "done":
                price = AIRPORT_PRICE
                if fields[1] != "airport":
                    price = BASE_PRICE + int(fields[2]) * PRICE_PER_KM
                hour = int(fields[0][11:13])
                if hour >= NIGHT_BEGINS or hour < NIGHT_ENDS:
                    price = price * (100 + NIGHT_EXTRA_PERCENT) // 100
                rides += 1
            elif int(fields[4]) > FREE_SECONDS:
                price = CANCELLATION_FEE
            else:
                continue
```

A ride that costs nothing leaves with `continue`. So the two lines that add up and write now stand only once, below this block. A question that lets a case leave early is called a **guard clause**.

We made a mistake in this step ourselves. The line `rides += 1` stood a few lines too high, before the price was known. The net caught it in month 16. In this month, there were 19 rides that the program could read, and two that it could not. Together, this made 21, and the museum got a discount that it had not earned. You do not see such a mistake by looking. This is why you need the net.

### Step 4: functions

What does this program do? It reads a line, *and* finds the price, *and* adds up, *and* writes the text, *and* deals with errors. This sentence has four times the word *and*, so there are five jobs in one drawer. Now the jobs get functions of their own, and the middle of the program reads like a sentence:

```python
            ordered_at, kind, km, end, seconds = line.split(",")
            if end == "done":
                price = price_of_ride(ordered_at, kind, km)
                rides += 1
            else:
                price = price_of_cancellation(seconds)
```

![Five jobs in one drawer, and then each in a place of its own. On the left, the 32 lines of the old program: the colours of five jobs are mixed. On the right, the nine functions of the finished one, and each of them has a single colour](images/02-3-five-jobs-in-one-drawer-and.png)

*On the left, the 32 lines of the old program: the colours of five jobs are mixed. On the right, the nine functions of the finished one, and each of them has a single colour*

### Step 5: say what is wrong

Only the smoke alarm is left, the two lines with `except` and `pass`. Why did Tomás write them? The first line of the file contains the names of the columns. His program stumbled over the word *seconds*, and crashed. It was late in the evening, and with these two lines, it ran.

The new version does the opposite. If it cannot read a line, it refuses to write an invoice, and says why. Lena starts it with the file of November, and is surprised:

```text
No invoice, because november.csv has lines that cannot be read:
line 197: the kilometres must be a whole number, and not '11.0'
line 198: the kilometres must be a whole number, and not '3.0'
line 201: the kilometres must be a whole number, and not '11.0'
```

It goes on like this for 54 lines. In the middle of November, some of the drivers got a new app, and this app writes 7 kilometres as `7.0`. For Python, `int("7.0")` is an error. And what did the old program do with errors? It threw 43 rides away, and did not say a word. The museum got an invoice of 3,727.95 euros. The right sum is 4,117.50 euros.

**The old program was not only hard to read. It was wrong, and nobody could see it.**

### What has changed

The program `measure.py` has looked at every version. The first column only counts lines with code, and the third one also counts comments and empty lines:

| Version | Lines | Functions | Longest function | Blocks in each other | Magic numbers | Things to remember |
| --- | --- | --- | --- | --- | --- | --- |
| The old program | 29 | 1 | 32 | 4 | 15 | 11 |
| 1 Names | 30 | 1 | 30 | 4 | 15 | 11 |
| 2 Numbers | 40 | 1 | 29 | 4 | 5 | 11 |
| 3 Leave early | 37 | 1 | 26 | 4 | 5 | 10 |
| 4 Functions | 45 | 5 | 18 | 3 | 2 | 9 |
| Finished | 94 | 9 | 13 | 3 | 0 | 4 |

The finished program has three times as many lines. **Clean does not mean short.** But nobody has to read all of them any more. The last column says how many things you must keep in mind at the same time, and level L3 explains how it is counted.

## [L2] Code

The finished program is `invoice.py`. It has three parts: what a ride is, what it costs, and how it comes out of the file.

### One name for five things

```python
@dataclass(frozen=True)
class Ride:
    ordered_at: datetime
    to_airport: bool
    km: int
    cancelled: bool
    seconds: int  # from the order until somebody has cancelled it
```

In the old program, a ride travelled as a bag of five loose things, from `x[0]` to `x[4]`. Now there is one name for all of them, and each part has its own. The comment says what the name `seconds` does not say. Could a better name do this alone? (exercise 5)

### What a ride costs

```python
def is_night(moment: datetime) -> bool:
    return moment.hour >= NIGHT_BEGINS or moment.hour < NIGHT_ENDS


def price(ride: Ride) -> int:
    if ride.cancelled:
        return CANCELLATION_FEE if ride.seconds > FREE_SECONDS else 0
    cents = AIRPORT_PRICE if ride.to_airport else BASE_PRICE + PRICE_PER_KM * ride.km
    if is_night(ride.ordered_at):
        cents = cents * (100 + NIGHT_EXTRA_PERCENT) // 100
    return cents


def total(rides: list[Ride]) -> int:
    cents = sum(price(ride) for ride in rides)
    driven = sum(not ride.cancelled for ride in rides)
    if driven >= RIDES_FOR_DISCOUNT:
        cents = cents * (100 - DISCOUNT_PERCENT) // 100
    return cents
```

Put the contract next to these lines. Every sentence of it has exactly one place in the code. Maya has never learned to program. But if you sit down with her for ten minutes, she can check whether this is right.

### How a ride comes out of the file

```python
def read_number(what: str, text: str) -> int:
    if not text.isdecimal():
        raise ValueError(f"the {what} must be a whole number, and not {text!r}")
    return int(text)
```

This function says what it wanted, and what it got. It does not know in which line it is working, and in which file. It does not have to, because somebody further up knows this:

```python
def read_rides(path: Path) -> list[Ride]:
    rides = []
    problems = []
    with path.open(newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            try:
                rides.append(read_ride(row))
            except ValueError as error:
                problems.append(f"line {reader.line_num}: {error}")
    if problems:
        raise BrokenFileError("\n".join(problems))
    return rides
```

Three things are worth a second look:

- `csv.DictReader` from the standard library knows that the first line contains the names of the columns. So the reason for the missing battery has disappeared, too.
- It says `except ValueError`, and not only `except`. The bare word catches everything: a typing mistake in your own program, and even the keys with which you want to stop it.
- All problems are collected. Whoever has to repair a file wants to see all 54 at once, and not one after the other.

![An error climbs the stairs, and everybody adds what he knows. Four functions as four steps of a staircase: read_number knows the text, read_ride the field, read_rides the line, and main the file. Only main decides](images/02-4-an-error-climbs-the-stairs-and.png)

*Four functions as four steps of a staircase: read\_number knows the text, read\_ride the field, read\_rides the line, and main the file. Only main decides*

At the top, `main` prints the problems and ends with the exit status 1 (chapter [4.2](../part-04-how-software-works/02-how-a-computer-runs-a-program.md)), so that other programs notice it as well. This is the shell of chapter [5.1](01-programming-paradigms.md). It does not know a single price, but it talks to the world.

### Two wishes

Now both wishes are small. The new app needs one more line, and a comment that says why:

```python
    # Since November, the new app of the drivers has been writing 7 kilometres as 7.0.
    km = row["km"].removesuffix(".0")
```

Without the comment, somebody would delete this line next year, because it looks superfluous.

And the new fee? Lena writes `CANCELLATION_FEE = 400`. This is the whole task with which she began. (Is it really so simple? See exercise 8.)

## [L3] How it works inside: what fits into a head

### Four things at once

Read these words once, and then look away: *window, seven, blue, Lisbon, ticket, umbrella, salt*. How many do you still know?

Most people can hold [about four things](https://www.cambridge.org/core/product/44023F1147D4A1D44BDC0AD226838496) in mind at the same time, some of them three, and some five. But everybody knows a trick. Nobody remembers the six letters of *Lisbon*. You remember a city. Put several things together, give them one name, and they need only one place. Psychologists call this a **chunk**.

A program asks for the same memory. When you read a line, you must know what is in `x2`, what `t` was, and what will happen to `n`. So we can count how many things a reader must keep in mind in each line.

### How to count

A name is *alive* from the line in which it gets its first value until the line in which it is needed for the last time. If a loop needs it again in the next round, it stays alive until the end of the loop. A place such as `x[3]` counts as well, because somebody must remember what the 3 means. The function `lives` in `measure.py` finds the first and the last line for every name. The rest is short:

```python
def in_mind(function: ast.FunctionDef) -> list[int]:
    """For every line of a function: how many names are alive?"""
    spans = lives(function).values()
    lines = range(function.lineno, (function.end_lineno or function.lineno) + 1)
    return [sum(first <= line <= last for first, last in spans) for line in lines]
```

A compiler asks the same question. It has only a few registers (chapter [4.2](../part-04-how-software-works/02-how-a-computer-runs-a-program.md)), so it must know which values are still needed, and which ones may go. There, this is called **liveness**.

![The old program asks for up to eleven things at once, the finished one for four at most. One bar for every line in a function, from heads.csv. The old program forms one mountain with a peak of eleven, and the finished one nine small hills](images/02-5-the-old-program-asks-for-up.png)

*One bar for every line in a function, from heads.csv. The old program forms one mountain with a peak of eleven, and the finished one nine small hills*

In the old program, 19 of 32 lines ask for more than four things. In the finished one, there is no such line.

### Which step has helped the most?

It was not the one with the small functions. After step 4, the longest function had 18 lines instead of 32, but it still asked for nine things at once. Five of them were the parts of a ride. Then the class `Ride` came, and five things became one.

**Good design does this again and again. It puts together what belongs together, and finds a name for it.**

### How small is small enough?

If short functions are good, are very short ones even better? The program `crumbs.py` calculates the same sum, but it is cut into pieces until none of them has more than four lines inside:

```python
    def add_cancelled_ride(self) -> None:
        if self.is_too_late():
            self.add_fee()

    def is_too_late(self) -> bool:
        return self.ride.seconds > FREE_SECONDS

    def add_fee(self) -> None:
        self.price = self.fee()
        self.add_price()

    def fee(self) -> int:
        return CANCELLATION_FEE
```

Now ask a question, and follow it through the code: what does somebody pay who cancels too late? The program `jumps.py` looks for the shortest way:

| Version | Functions | Longest function | Things to remember | Functions to open | Lines to read |
| --- | --- | --- | --- | --- | --- |
| The old program | 1 | 32 | 11 | 1 | 32 |
| Finished | 9 | 13 | 4 | 2 | 13 |
| Crumbs | 15 | 5 | 2 | 6 | 20 |

In the finished program, you open `total` and then `price`, and you have the answer. In the crumbs, you walk through six functions, and most of them are only signposts to the next one.

Two well-known people disagree about this. Robert Martin, whose book made the words *clean code* famous, recommends very short functions. John Ousterhout, a professor at Stanford, thinks that this goes too far. From 2024 to 2025, they [discussed it in writing](https://github.com/johnousterhout/aposd-vs-clean-code) for half a year. Both of them agree that one can cut too much, and they know the sign of it: two functions are *entangled* if you can only understand the one when you also read the other. They still do not agree where this begins.

Our own rule is simple: **cut where a good name saves the reader from looking inside.** If he has to look inside anyway, the pieces belong together.

### A number is not the truth

Look at the table once more. Our measure praises the crumbs, because they ask for only two things. But it has overlooked something. The functions talk to each other through `self`, and behind this word hide `cents`, `driven`, `ride` and `price`. Every function may change them. The blackboard of Paula has come back through the back door (chapter [5.1](01-programming-paradigms.md)).

We are not the only ones with this problem. Researchers compared [121 such measures](https://www.cs.wm.edu/~denys/pubs/TSE'19-Understandability.pdf) with what 63 programmers had really understood. Not a single one could tell how hard a piece of code is for people. So use these numbers like a torch that shows you where to look. Do not use them as a grade.

## [L3] How it works inside: a program that reads programs

### From a text to a tree

How can a program read another program? It does not look at letters. First, it cuts the text into words, the **tokens**: `cents`, `=`, `325`, `+`, `95`, `*` and `km`. Then a tree grows out of them, as in the small compiler of chapter [4.2](../part-04-how-software-works/02-how-a-computer-runs-a-program.md). It is called the **syntax tree**. In Python, the module `ast` makes it for you.

![The linter walks through the tree, and stops at two numbers. A tree with seven nodes. The equals sign stands at the top, below it the name cents and a plus, then 325 and a multiplication, and at the bottom 95 and km](images/02-6-the-linter-walks-through-the-tree.png)

*A tree with seven nodes. The equals sign stands at the top, below it the name cents and a plus, then 325 and a multiplication, and at the bottom 95 and km*

In the tree, everything has its kind. A linter does not have to guess whether `325` is a number or a part of a name. It walks through the tree from node to node, and stops wherever a rule has a question.

### A rule is a small function

Our linter is `lint.py`. It has seven rules, and each of them is a small function. This one looks for the smoke alarm without a battery:

```python
def silence(tree: ast.Module) -> Iterator[Finding]:
    """An error that nobody hears."""
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and isinstance(node.body[0], ast.Pass):
            yield node.lineno, "here an error disappears without a word"
```

This one would have found the line of Apple, if it had been written in Python:

```python
def never_reached(tree: ast.Module) -> Iterator[Finding]:
    """What stands behind a return in the same block never runs."""
    leaving = (ast.Return, ast.Raise, ast.Continue, ast.Break)
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list):
            for before, after in pairwise(body):
                if isinstance(before, leaving):
                    yield after.lineno, "no way leads to this line"
```

The linter has 25 remarks about the old program, and none about the finished one. Here are five of them:

```text
old.py:21: what does 300 mean?
old.py:21: what does 4 mean?
old.py:22: what does 300 mean?
old.py:25: here an error disappears without a word
old.py:28: this comment is old code
```

It has no idea what the two 300 are. But it asks the very question that would have helped Lena.

The last remark needed a trick. The tree contains no comments, because they mean nothing to the computer. So this rule has to go back to the tokens.

### What a real linter does

For Python, many teams use [ruff](https://docs.astral.sh/ruff/). It works in the same way, but it is written in Rust, and it knows more than 900 rules. About 400 of them are active if you change no settings. We let both linters read all 719 Python files that this guide had before this chapter:

| Linter | Rules | Time | Remarks |
| --- | --- | --- | --- |
| Ours | 7 | 3.4 to 4.2 s | 3,885 |
| ruff | about 400 | 0.11 to 0.13 s | 269 |

Most of our remarks are about numbers without a name. In a formula or in a test, such a number is often fine. This is the difficult part of the craft: a good linter knows when to be silent. If it complains 3,885 times, nobody listens any more, and one day somebody takes out the battery.

Of the 269 remarks of ruff, 208 are only about the order of the imports, and most of the others are small things, too. But two of them are real mistakes: a name that does not exist, `totl`, and a call that makes everybody wait. We know both of them. The first one is the program with which you learned to read error messages in chapter [2.1](../part-02-programming-and-tools/01-programming-from-zero.md). The second one is the bad example of chapter [4.5](../part-04-how-software-works/05-concurrency.md). They are wrong on purpose, and ruff has found both of them among 719 files, in about a tenth of a second.

### The line of Apple, once more

Here is a small copy of the mistake, written in C. A gate at the museum asks three questions about every ticket, and `goto end` means *jump to the end, and report what you have found*:

```c
    if ((problem = !t.right_hall) != 0)
        goto end;
        goto end;
    if ((problem = !t.real_seal) != 0)
        goto end;
end:
    return problem;
```

The third question is never asked, and so the gate opens for a false ticket:

```text
a real ticket:       come in
an old ticket:       stop
a ticket without the right seal: come in
```

The compiler `gcc` translates this without a word. But with the option `-Wall`, it also looks at the layout:

```text
gate.c:14:5: warning: this 'if' clause does not guard... [-Wmisleading-indentation]
   14 |     if ((problem = !t.right_hall) != 0)
      |     ^~
gate.c:16:9: note: ...this statement, but the latter is misleadingly indented as if it were guarded by the 'if'
```

This warning [came in 2016](https://developers.redhat.com/blog/2016/02/26/gcc-6-wmisleading-indentation-vs-goto-fail/), and the line of Apple was the reason. A formatter would have helped as well. It moves the second `goto end;` to the left, where everybody can see that it belongs to nobody.

### What no linter can see

A linter only knows the form. It cannot know that a function named `price` returns kilometres. And for every linter in the world, *after 23:00* is a perfect comment. Whether a program tells the truth is a question for tests (chapter [5.5](05-testing-software.md)), and for a colleague who reads it (chapter [5.12](12-working-as-a-software-team.md)).

## [L3] How it works inside: who decides where a line ends?

### The shortest formatter in the world

If a text can become a tree, a tree can also become a text again. In Python, this takes a single line: `ast.unparse(ast.parse(code))`. The same tree is always written in the same way, so this is already a formatter. We gave it this line:

```python
price = 2000  # a contract, do not change it
```

And this is what came back:

```text
price = 2000
```

The comment is gone, because the tree does not know any comments. So a real formatter carries the tokens along, and puts everything back into its place at the end.

### Does it fit?

The hardest question for a formatter is where a line should end. The answer is short: *does it fit into one line? Then write one line. If not, give every argument a line of its own, and ask each of them the same question.* This is our formatter for calls of functions, in `layout.py`:

```python
def layout(node: ast.expr, width: int, indent: int = 0) -> str:
    """If it fits into the line, write one line. If not, every argument gets its own."""
    one_line = ast.unparse(node)
    if indent + len(one_line) <= width or not isinstance(node, ast.Call):
        return one_line
    names = ["" for _ in node.args] + [f"{keyword.arg}=" for keyword in node.keywords]
    values = [*node.args, *(keyword.value for keyword in node.keywords)]
    inside = indent + 4
    lines = [
        " " * inside + name + layout(value, width - len(name) - 1, inside) + ",\n"
        for name, value in zip(names, values, strict=True)
    ]
    return ast.unparse(node.func) + "(\n" + "".join(lines) + " " * indent + ")"
```

Here is the same call in three widths:

```text
                                                                                        | 88
send(invoice(rides, 'Little Museum'), to=address('office', 'museum.test'), copy=True)
                                                            | 60
send(
    invoice(rides, 'Little Museum'),
    to=address('office', 'museum.test'),
    copy=True,
)
                                    | 36
send(
    invoice(rides, 'Little Museum'),
    to=address(
        'office',
        'museum.test',
    ),
    copy=True,
)
```

Derek Oppen described this idea in 1980. Philip Wadler, who gave the expression problem its name (chapter [5.1](01-programming-paradigms.md)), made [a prettier printer](https://homepages.inf.ed.ac.uk/wadler/papers/prettier/prettier.pdf) out of it, and this became [the foundation](https://williamdurand.fr/2021/07/23/on-pretty-printers/) of Prettier, a popular formatter for JavaScript.

### Two promises

A formatter must keep two promises. Our tests check both of them for a hundred different widths.

1. **It never changes what the program means.** The tree before and the tree after are the same.
2. **Twice is the same as once.** If you format a formatted file again, nothing changes. Otherwise, two colleagues would push the same file back and forth forever. In chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md), you have met a word for this: *idempotent*.

### Why nobody quarrels any more

Before there were formatters, teams could talk for hours about spaces and brackets. Now a machine decides, and nobody has to be offended. The people around the language Go have [a proverb](https://go-proverbs.github.io/) about their own formatter: “Gofmt’s style is no one’s favorite, yet gofmt is everyone’s favorite.”

There is a second advantage. If everybody has the same style, a line only changes when something in it has really changed. So a colleague who checks your work sees the new idea, and not a hundred moved spaces. This is also the reason for the comma behind the last argument (exercise 12).

## [L3] In practice

### Who has to hear it?

Researchers looked at [198 failures](https://www.usenix.org/conference/osdi14/technical-sessions/presentation/yuan) of five large systems that store and process data. 48 of them were catastrophes, and hit all users or most of them. In 92 percent of these catastrophes, the program itself had noticed the first problem. But then it dealt with it in the wrong way. In about a third of them, the mistake was a very simple one: the place for the error was empty, for example, or there was only a comment with the word `TODO`.

So think about every error before it comes:

| What has happened | Example | What to do |
| --- | --- | --- |
| Nothing special | There was no ride in this month | A normal answer: an invoice over 0.00 euros |
| The input is wrong | *seven* kilometres | Refuse it, and say what you wanted and what you got |
| The world does not play along | The network is gone | Try again for a while, then tell the caller (chapter 8.11) |
| Your program is wrong | A price is below zero | Stop at once. Nobody can repair this while it runs |

And tell two different people two different things. The guest wants to know what he can do now. The colleague at three o’clock at night needs the file, the line and the reason. Do not show the second message to the first person, because it also helps people who want to break in (chapter 6.10).

### Code that nobody needs

Code that nobody uses any more is called **dead code**. Many people think that it does no harm. On August 1, 2012, the company Knight Capital [learned the opposite](https://www.sec.gov/news/press-release/2013-222). In its program for the stock market, there was a function that was not meant to be used any more. New code was installed in the wrong way, and it woke up the old function. Within 45 minutes, 212 orders of customers became more than 4 million orders, and the company lost more than 460 million dollars.

Delete what nobody uses. Git remembers it, and what is gone cannot wake up.

### Comments that a computer checks

A comment can lie, because nobody checks it. But you can write examples into a docstring, just as they look in the console:

```python
def is_free(seconds: int) -> bool:
    """Whoever cancels after five minutes or earlier pays nothing.

    >>> is_free(299)
    True
    >>> is_free(300)
    True
    """
    return seconds < FREE_SECONDS
```

The command `python3.15 -m doctest labels.py` runs every example, and compares:

```text
File "labels.py", line 22, in labels.is_free
Failed example:
    is_free(300)
Expected:
    True
Got:
    False
```

This time, the comment is right, and the code is wrong: it should say `<=`. An example that is checked cannot become old without anybody noticing it.

### Set up both tools

For Python, one program can do both jobs. In the file `pyproject.toml`, you say which rules it should use in addition to its own ones:

```toml
[tool.ruff.lint]
extend-select = ["E741", "ARG", "ERA", "PLR2004", "SIM", "RET"]
```

Then two commands are enough. The version stands next to the name, so that everybody in the team uses the same one:

```bash
uvx ruff@0.17.7 format .
uvx ruff@0.17.7 check .
```

Without these settings, ruff has two remarks about the old program, and both are about the smoke alarm. With them, it has eleven. Now it also sees the name `l` (`E741`), the `f` that nobody uses (`ARG`), the old code in a comment (`ERA`), and some of the magic numbers (`PLR2004`). It asks about the 300 seconds, but not about the 300 cents, because it only looks at numbers in comparisons.

In an old project, go step by step:

1. Let the formatter go over everything once, in a commit that does nothing else.
2. Switch on a few rules, and repair what they find. Then switch on a few more.
3. Let a machine run both tools for every change (chapter 9.8). Nobody likes to be corrected by a colleague because of a space. A machine offends nobody.

### Does clean code cost time?

Small functions mean more calls. So is the finished program slower? We measured the invoice for the month of the museum, and for the same month 50 and 500 times:

| Rides | The old program | One function (step 3) | Small functions (step 4) | Finished |
| --- | --- | --- | --- | --- |
| 412 | 0.4 ms | 0.3 ms | 0.4 ms | 1.7 to 1.8 ms |
| 20,600 | 296 to 313 ms | 13 to 14 ms | 16 ms | 87 to 92 ms |
| 206,000 | not measured | 139 to 154 ms | 165 to 178 ms | 900 to 1,034 ms |

In Python, it does cost something. The small functions of step 4 need nearly a fifth more time than the long one of step 3. The finished program is slower still, because it checks every field, and makes an object out of every ride. But look at the first row, the real month. The whole invoice takes less than two thousandths of a second, and for this price, the program has found 43 lost rides.

The second row was a surprise for us. The *old* program is the slowest one. Its line `s = s + x[0] + …` copies the whole text again for every ride, so the program is quadratic (chapter [4.11](../part-04-how-software-works/11-data-structures-and-algorithms.md)). In the tangle, nobody had seen it.

So first write it in such a way that everybody understands it. Then measure. If something is too slow, make this one place faster, and write a comment that says why it looks so strange.

### When to leave the mess alone

- **Nobody will change it any more.** Dust in a box that nobody opens disturbs nobody.
- **There is no net.** First write the tests, and then clean (chapter [5.6](06-refactoring-and-legacy-code.md)).
- **The house is on fire.** If nothing works at three o’clock at night, make the smallest change that helps. Clean on the next day.

And never do two things at once. One commit cleans, and the next one changes what the program does. Otherwise, nobody can see what is new.

For all other days, there is a rule that comes from the scouts: leave the place a little cleaner than you found it.

### Does it pay?

A [study](https://arxiv.org/abs/2203.04374) of 39 programs from companies compared files with good code and files with bad code. The bad ones contained 15 times as many mistakes, and work on them took 124 percent more time. These are large numbers, and you should read them with care. One of the two authors works for the company that sells the measuring tool. And perhaps some files are bad because their task is a hard one. But the direction fits everything that you have seen in this chapter.

## [L3] Rust: the label is a part of the jar

### Seconds are not cents

In Python, the name says what a number means, and you can only hope that everybody reads it. In Rust, you can make the unit a type of its own. Each of these structs contains only one number. This is called a **newtype**:

```rust
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Cents(pub u64);

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Km(pub u64);

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Seconds(pub u64);
```

Now the first line of a function tells you everything. Seconds go in, and cents come out:

```rust
fn fee(waited: Seconds) -> Cents {
    if waited > FREE_TIME { CANCELLATION_FEE } else { Cents(0) }
}
```

What if somebody mixes up the two 300? The program `refused/units.rs` does it on purpose:

```text
error[E0308]: mismatched types
  --> units.rs:11:17
   |
11 |     if waited > CANCELLATION_FEE { FREE_TIME } else { Cents(0) }
   |        ------   ^^^^^^^^^^^^^^^^ expected `Seconds`, found `Cents`
```

The question with which this chapter began cannot come up any more. And the label costs nothing. An amount needs 8 bytes, as a bare number and as `Cents`, because the types only exist while the compiler is working.

### An error is a value

Rust has no exceptions that climb the stairs unseen. A function that can fail says so in its type. `Result<Ride, Problem>` means: here is a ride, or here is a problem. And the problems have names, too:

```rust
pub enum Problem {
    Missing(&'static str),
    NotANumber { what: &'static str, text: String },
    UnknownWord(String),
}
```

The question mark behind a call says: *if there is a problem, stop here, and hand it to the one who has called me*. So you can see in the code at which places an error may leave. Here, `next` takes the next field of the line, or reports that it is missing:

```rust
    let ordered_at = next("time")?;
    let kind = next("kind")?;
    let distance = next("distance")?;
    let end = next("end")?;
    let seconds = next("number of seconds")?;
```

And what if somebody does not look at the answer at all? The program `refused/ignored.rs` sends an invoice, and simply goes on. The compiler notices this by itself. Usually it warns, and in this program we have told it to refuse:

```text
error: unused `Result` that must be used
 --> ignored.rs:9:5
  |
9 |     send("november");
  |     ^^^^^^^^^^^^^^^^
```

Even in Rust, you can take the battery out of the smoke alarm. But you have to write it down, for example with `let _ =` or with `unwrap_or(0)`, and then everybody can see it (exercise 14).

### The tools belong to the language

`cargo fmt` and `cargo clippy` come from the makers of Rust, so no team has to choose. Clippy is a linter with the patience of a good teacher. This function is right:

```rust
pub fn total(prices: &Vec<u64>) -> u64 {
    let mut sum = 0;
    for i in 0..prices.len() {
        sum = sum + prices[i];
    }
    return sum;
}
```

But clippy has four ideas:

```text
warning: unneeded `return` statement
warning: writing `&Vec` instead of `&[_]` involves a new object where a slice will do
warning: the loop variable `i` is only used to index `prices`
warning: manual implementation of an assign operation
```

Behind each of them stands an example, and a link to an explanation. Whoever follows all four has nearly arrived at the line that an experienced colleague would write: `prices.iter().sum()`.

Comments that a computer checks need no extra command, either. `cargo test` finds the examples in the comments, and runs them together with the other tests.

### The line of Apple in Rust

In Rust, the brackets after an `if` are a must. So a second line cannot slip out of them unseen. And whoever leaves a function too early hears about it at once, without asking for it:

```text
warning: unreachable statement
  --> gate.rs:16:5
   |
15 |           return Ok(());
   |           ------------- any code following this expression is unreachable
```

### What it costs

For 206,000 rides, the old program needs 51 to 66 ms in Rust, and the finished one 41 to 47 ms. Units, small functions and checked errors have cost nothing that we could measure. In Python, you sometimes have to choose between clean and quick. In Rust, you usually do not.

## Summary

- A clean program says what it does, and does what it says. You can believe it.
- Programs are read far more often than they are written. Names, layout and comments are only there for people.
- A good name says what is inside, if possible with its unit. The further it travels, the more it has to say.
- A function has one job. If you need the word *and* to describe it, there are probably two.
- Comments say why. What the code says by itself does not need a comment, and old code belongs to Git.
- An error is an answer. Say what you wanted and what you got, and catch it only where somebody can decide what to do.
- About four things fit into a head at once. Good design puts together what belongs together, and gives it one name.
- Cut where a good name saves the reader from looking inside. Too many small pieces are a tangle, too.
- A linter walks through the syntax tree and asks about the form. It cannot see whether a name tells the truth.
- A formatter asks *does it fit?* It never changes the meaning, and it ends all quarrels about spaces.
- First put up a net, then clean in small steps. Never clean and change at the same time.
- In Rust, a unit can be a type, and an error is a value that nobody can overlook.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Clean code** | Code that says what it does, and does what it says |
| **Magic number** | A number in the code without a name |
| **Cohesion** | All lines of a function, or of a file, work on the same task |
| **Docstring** | A text under the name of a function that says how to use it |
| **Exception** | An error that climbs from caller to caller, until somebody catches it |
| **Guard clause** | A question that lets a case leave early |
| **Dead code** | Code that nobody uses any more |
| **Chunk** | Several things that need only one place in the mind, because they have one name |
| **Liveness** | From where to where a value is still needed |
| **Entangled** | Two functions that you can only understand together |
| **Token** | A word or a sign of a program |
| **Syntax tree** | A program as a tree, in which everything has its kind |
| **Linter** | A program that reads programs, and points at suspicious places |
| **Formatter** | A program that writes the layout anew, and never changes the meaning |
| **Style guide** | The rules for the look of the code, in a team or in a language |
| **Newtype** | A struct around a single value, so that the compiler knows its unit |

## Exercises

1. **L1.** In which of the five places is something in disorder: name, function, comment, error or layout? (a) A file with the name `final_new2_really.pdf`. (b) A button with the word *Save* that also closes the window. (c) The sign *open until 20:00* on a shop that has closed at 18:00 since Monday. (d) A car whose warning light for the oil is covered with tape. (e) A shopping list on which *for the party* stands above ten things, but only the first three are meant.
2. **L1.** Write the note on the fridge in such a way that the cat gets something to eat every day.
3. **L1.** Find better names: `d` for the days until the next invoice, `list2` for the drivers who are ill today, `check` for a function that says whether a ride was at night, and `tmp` for the price before the discount.
4. **L2.** In a program, you read `is_free(420, True)`. What does `True` mean? How can you make sure that nobody has to ask?
5. **L2.** In the class `Ride`, the comment behind `seconds` says *from the order until somebody has cancelled it*. Which name would make this comment superfluous? What does it cost?
6. **L2.** Which of these comments would you keep? (a) `# loop over all rides` (b) `# do not sort: the bank wants the original order` (c) `# price = price * 2` (d) `# every kilometre that has begun counts, see the contract, page 3` (e) `# TODO: what if there is no ride?`
7. **L2.** Whoever has paid the fee during the day gets a voucher for half of it. Untangle this function:

```python
    if ride.cancelled:
        if ride.seconds > FREE_SECONDS:
            if not is_night(ride.ordered_at):
                return CANCELLATION_FEE // 2
            else:
                return 0
        else:
            return 0
    else:
        return 0
```

8. **L2.** From January 1 on, cancelling too late costs 4 euros. On December 30, Lena writes `CANCELLATION_FEE = 400`. On January 2, the program writes the invoice for December. What goes wrong? What should the 300 become instead of another number?
9. **L3.** A function returns the kilometres of a ride. If it cannot read them, it returns `-1`. What can happen? What would be better?
10. **L3.** How many things must a reader keep in mind in the line `best = ride`?

```python
def longest(rides):
    best = rides[0]
    for ride in rides:
        if ride.km > best.km:
            best = ride
    return best
```

11. **L3.** Write a new rule for our linter. It should find comparisons with `True` or `False`, such as `if ride.cancelled == True`.
12. **L3.** A list of drivers gets a new name at its end. How many lines does Git show as changed if the list stands (a) in a single line, (b) with one name in each line, (c) as in (b), but with a comma behind the last name as well?
13. **L3.** In Python, `NewType` can make `Seconds` and `Cents` out of `int`. The program `refused/units.py` contains three mistakes: it compares seconds with cents, it returns seconds instead of cents, and it calls the function with cents instead of seconds. Which of them does mypy find?
14. **L3.** The old program also exists in Rust, in `museum/src/old.rs`. There, `x[2].parse::<u64>().unwrap_or(0)` stands in the place of `except`. What does a ride of seven kilometres cost if the app writes `7.0`? Is this better or worse than in Python?

### Answer sketches

1. (a) The name. (b) The function, because it keeps a secret. (c) The comment, which was true last week. (d) The error. (e) The layout.
2. For example: *Feed the cat every evening. And if it rains, close the window.* What always holds comes first, and stands in a sentence of its own.
3. For example `days_until_invoice`, `drivers_ill_today`, `is_night` and `price_before_discount`. Your names may be different. In [an experiment](https://arxiv.org/abs/2103.07487) with 334 people, two of them usually chose the same name in only 7 of 100 cases. But most of them understood the names of the others.
4. You cannot know it. With a star in the first line of the function, `def is_free(seconds: int, *, cancelled: bool) -> bool`, Python insists on the name. Then everybody has to write `is_free(420, cancelled=True)`.
5. `seconds_until_cancelled`. The lines become longer. But a comment stands in one place, and a name stands in every place where somebody needs it.
6. Keep (b) and (d), because they say why. (a) only repeats the code, and (c) is dead code. (e) is an honest question, but it does not belong here. Answer it with a test, or write it down where your team collects its tasks.
7. Everybody who gets nothing leaves early:

```python
    if not ride.cancelled or ride.seconds <= FREE_SECONDS:
        return 0
    if is_night(ride.ordered_at):
        return 0
    return CANCELLATION_FEE // 2
```

8. The museum pays 4 euros for rides that it cancelled in December. What counts is the day of the ride, and not the day of the invoice. So the number becomes a function that asks for the day:

```python
    return 300 if ordered_on < date(2027, 1, 1) else 400
```

9. Somebody forgets to look, and calculates with it. Then the ride costs 230 cents, and nothing crashes. It is better to raise an exception. If missing kilometres are something normal, return `None`. Then mypy reminds everybody who forgets this case.
10. Two: `best` and `ride`. Nobody needs `rides` any more after the line with `for`.
11. The rule looks at both sides of every comparison:

```python
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for side in [node.left, *node.comparators]:
                if isinstance(side, ast.Constant) and isinstance(side.value, bool):
                    yield node.lineno, f"leave out the {side.value}"
```

12. (a) One line has gone, and one is new. (b) One has gone, and two are new, because the old last name gets a comma. (c) Only one line is new. This is why formatters like this comma.
13. It finds the wrong answer and the wrong argument, but not the comparison. For mypy, both are still whole numbers, and whole numbers can be compared. And when the program runs, nobody checks anything.
14. It costs 3.25 euros instead of 9.90, because it now has zero kilometres. For the whole of November, this program says 3,857.37 euros. This is closer to the truth than the 3,727.95 of Python, and therefore harder to notice. In Python, a ride is missing, and somebody might count them. Here, every ride is on the invoice, and some of them have a wrong price.

## Interview questions

- **L1. What is clean code?** Code that a stranger can understand and change without fear. Its names say what is inside, every function has one job, and errors do not disappear. It is not necessarily short, and it does not have to be beautiful.
- **L1. Why is it worth the effort?** Because people read code far more often than they write it. In a study with 78 professionals, understanding took 58 percent of the time, and changing only 5 percent.
- **L2. What is a magic number?** A number in the middle of the code whose meaning nobody can see, such as `300`. Give it a name, and write the unit into the name or next to it. Two equal numbers with different meanings get two names.
- **L2. When do you write a comment?** When the code cannot say something by itself: why it is done in this way, which rule stands behind it, or how others should use a function. A comment that only repeats the code is one more thing that can become wrong.
- **L2. What is cohesion?** The parts of a function or a class belong together and serve the same task. A simple test: describe the function in one sentence. If the sentence needs the word *and*, there may be two functions in it.
- **L2. What is wrong with `except: pass`?** It hides every error, also those that nobody has expected. The program goes on with wrong data, and the reason is lost. Catch only the exceptions that you can deal with, and say what happened.
- **L2. What is a guard clause?** A check at the beginning that returns early for the special cases. The normal case then stands at the left margin, and the reader does not have to remember a stack of conditions.
- **L2. How long may a function be?** There is no magic number for this. It is good if the reader can keep everything in mind, and if its name saves him from looking inside. If you must read two functions together to understand one of them, they have been cut too much.
- **L3. What is the difference between a linter and a formatter?** A formatter changes only the look of the code, and does it by itself. A linter does not touch the look. It points at places that are probably wrong or hard to read, and often a person has to decide.
- **L3. How does a linter work?** It cuts the text into tokens, builds a syntax tree, and walks through it. Every rule is a function that looks at certain nodes. Rules about comments need the tokens, because the tree does not contain any comments.
- **L3. Where should you catch an exception?** Where somebody can decide what to do. The lower functions only say what went wrong, and add what they know. The outer layer decides: try again, refuse the input, or stop.
- **L3. You get a large old program without any style. How do you begin?** First with tests that hold on to what it does today. Then one commit in which a formatter goes over everything. Then a few linter rules at a time, first the ones that find real mistakes. After that, clean only the places that you have to change anyway.
- **L3. How do Python and Rust deal with errors?** Python raises exceptions, and you cannot see from outside which ones a function may raise. In Rust, the type `Result` says that something can fail, the question mark passes the problem on, and the compiler warns if you ignore the answer.
- **L3. Does clean code cost speed?** In Python a little, because calls and objects cost time. In Rust usually not, because the compiler melts small functions together. In most programs, the time is lost somewhere else, and a tidy program makes it easier to find this place.
- **L3. Can you measure how clean code is?** Only roughly. The length, the depth and the number of names that are alive show you where to look. But 121 such measures were compared with what programmers really understood, and none of them was reliable.

## Further reading

- **L1–L2.** [PEP 8](https://peps.python.org/pep-0008/), the style guide for Python. It begins with the question when you should not follow it.
- **L2.** *Clean Code* by Robert Martin, in its [second edition](https://www.pearson.com/en-us/subject-catalog/p/clean-code-a-handbook-of-agile-software-craftsmanship-2nd-edition/P200000013239/9780135398548) from 2025. This is the book that gave the topic its name.
- **L2–L3.** [A Philosophy of Software Design](https://web.stanford.edu/~ouster/cgi-bin/aposd.php) by John Ousterhout. It is short, and it argues for deeper functions and for more comments.
- **L3.** The [discussion of the two authors](https://github.com/johnousterhout/aposd-vs-clean-code) about the length of functions, comments and tests. Read it after both books, or instead of them.
- **L3.** [How Developers Choose Names](https://arxiv.org/abs/2103.07487) by Dror Feitelson and others. It also shows three steps that lead to better names.
- **L3.** [Finding More Than One Worm in the Apple](https://queue.acm.org/detail.cfm?id=2620662) by Mike Bland looks closely at the line of Apple. The same piece of code stood in the file six times, and a small test would have found the mistake.
- **L3.** [Simple Testing Can Prevent Most Critical Failures](https://www.usenix.org/conference/osdi14/technical-sessions/presentation/yuan), the study of the 198 failures.
- **L3.** [A prettier printer](https://homepages.inf.ed.ac.uk/wadler/papers/prettier/prettier.pdf) by Philip Wadler shows how much mathematics there is in the question where a line should end.
- **L3.** The [guidelines for Rust libraries](https://rust-lang.github.io/api-guidelines/type-safety.html) recommend newtypes for units, and mention the same spacecraft.

You can now write a page that a tired colleague understands at once. But a program has hundreds of such pages, and they talk to each other. Change one of them, and a crack may run through ten others. Why do some programs crack everywhere, and others only in one place? There are a few old principles for this, and five of them share a word that every job interview knows: SOLID. This is the next chapter: design principles (5.3).

---

[Contents](../README.md) · [Part V](README.md) · [← 5.1 Programming paradigms](01-programming-paradigms.md) · [5.3 Design principles →](03-design-principles.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
