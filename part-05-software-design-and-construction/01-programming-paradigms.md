# 5.1 Programming paradigms

[Contents](../README.md) · [Part V](README.md) · [5.2 Clean code →](02-clean-code.md) · [Code](code/)

In 1977, John Backus received [the highest prize](https://amturing.acm.org/award_recipient/backus_0703524) of computer science. Twenty years earlier, his team had given the world Fortran, the language in which most scientists wrote their programs. He could have told proud stories. Instead, he said that programming was [going in the wrong direction](https://www.cs.tufts.edu/~nr/backus-lecture.html), and his own language with it. The languages had become [fat](https://mathshistory.st-andrews.ac.uk/Biographies/Backus.html), and not better. Programmers were busy with single numbers, which they pushed back and forth. Then he showed another way to think, in which nothing is ever changed.

Not everybody agreed. Edsger Dijkstra, whom you know from the last chapter, read the speech and [looked for the evidence in vain](https://www.cs.utexas.edu/users/EWD/transcriptions/EWD06xx/EWD692.html). And other people, first in Norway and then in the United States, had a third idea: a program should be like a small town, in which many beings live side by side and send messages to each other.

Who was right? Nearly fifty years later, one can say: all of them. The three ways are alive, and most modern languages speak all three. In this chapter, three colleagues at Rides write the same small program, and each of them thinks differently. All of them get the same answer. But then somebody wants a change, and now you see what their ways are worth. You also see how an answer can change although nobody has touched it, and why a test passes in Lisbon and fails in Tokyo.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea, see for yourself, where the three ways come from | Explain the three ways in everyday words, and say for each of them who may change what |
| L2 | + Formal setup, by hand, code | Write one small program in all three ways, and recognise state, side effects and pure functions in the code of others |
| L3 | + How it works inside, in practice, Rust | Choose a way by the change that you expect, separate what decides from what acts, and use what Python and Rust offer for it |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [2.1 Programming from zero](../part-02-programming-and-tools/01-programming-from-zero.md) | Variables, lists and functions | L1 |
| [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Classes, type hints and generators | L2 |
| [4.2 How a computer runs a program](../part-04-how-software-works/02-how-a-computer-runs-a-program.md) | The stack, the heap, and what a processor can do | L3 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Structs, enums, traits and ownership | L3 |

The programs were run with Python 3.15.2 and Rust 1.100.1 on Linux 6.18, on a machine with two cores. They need no package from outside, and only one of them needs the type checker mypy. Times are ranges over four runs.

## [L1] The big idea

### Three colleagues and one number

Every night, Rides calculates what its drivers have earned. Take the rides of the evening, leave out the cancelled ones, and add up the prices. Rides keeps 20 percent. Whoever has driven often gets a bonus. This is a small program, and three colleagues write it.

**Paula has a blackboard.** Her program is a list of orders: take the next ride, add its price to the number on the blackboard, and go on. She wipes out the old number, and writes the new one. At the end, the answer stands there. Everybody in the office can see the blackboard, and everybody can write on it.

**Oscar has boxes.** Think of the taximeter in a car. It has a window and a button, and it counts by itself. You can read the number, but you cannot change it. In many countries, [an official seal](https://www.nsai.ie/legal-metrology/enforcement-information/inspection-types/taximeter-inspection/) protects what is inside. Oscar builds his whole program from such boxes. Each of them has its own numbers, and guards them. If you want something from a box, you have to ask it.

**Fatma has paper.** She never wipes out anything. For each step, she looks at one sheet, and writes the result on a new one: from the rides to the prices, from the prices to the sum, from the sum to the money for the driver. The old sheets stay as they are. Everybody may have a copy, and nobody can spoil anything.

All three get the same number. But they have different answers to one question, and this question is the heart of the chapter: **who may change what?**

![Who may change the number? Three colleagues give three answers. On the left, a blackboard on which three people write. In the middle, a sealed box with a window and one button. On the right, two sheets of paper: the old one stays, and a new one is written](images/01-1-who-may-change-the-number-three.png)

*On the left, a blackboard on which three people write. In the middle, a sealed box with a window and one button. On the right, two sheets of paper: the old one stays, and a new one is written*

Each of these ways has a name. Paula’s programs are **procedural**, those of Oscar are **object-oriented**, and those of Fatma are **functional**.

### What is a paradigm?

Such a way of thinking is called a **paradigm**. The word came to programming one year after the speech of Backus. Now it was Robert Floyd who received the prize, and he [borrowed it](https://arxiv.org/abs/2505.01901) from the history of science. It is not enough, he said, to teach the commands of a language. We should [teach the ways to think](https://blog.acolyer.org/2018/01/29/the-paradigms-of-programming/), and give them names.

A paradigm is not a language, and it is not a religion. It is more like a map. There is one map of a city with its streets, one with its metro, and one with its trees. None of them is wrong. But with the map of the trees, you will hardly find the metro.

No paradigm can do something that the others can never do. Everything that a computer can calculate can be calculated in all three ways. They differ in what is easy, in what is difficult, and in what goes wrong when nobody pays attention.

## [L1] See for yourself

### An answer that changes by itself

The blackboard of Paula shows Ben’s rides on Friday evening, in the order in which he has driven them. Each one has a time and its kilometres:

```python
rides = [("18:05", 5), ("18:40", 12), ("19:50", 3), ("20:15", 7), ("20:50", 14)]
```

Two functions read this list. The first one says how the evening began. The second one looks for the two longest rides:

```python
def first_ride() -> tuple[str, int]:
    return rides[0]


def longest_rides() -> list[tuple[str, int]]:
    rides.sort(key=kilometres, reverse=True)
    return rides[:2]
```

The word `rides[0]` means the first ride of the list, and `rides[:2]` means the first two. The program `blackboard.py` now asks three questions: when did Ben begin? What were his longest rides? And once more: when did Ben begin? Stop for a moment. What will it print?

```text
Ben began at 18:05
his longest rides: [('20:50', 14), ('18:40', 12)]
Ben began at 20:50
```

The first line and the last line answer the same question. In between, nobody has said a word about the beginning of the evening. And yet the answer has changed, and it is wrong by nearly three hours.

![The same question looks at the same place, and finds another ride. Two rows with the same five rides. Before the sort, the ride of 18:05 stands in the first place. After it, the ride of 20:50 stands there, and the one of 18:05 is in the fourth place](images/01-2-the-same-question-looks-at-the.png)

*Two rows with the same five rides. Before the sort, the ride of 18:05 stands in the first place. After it, the ride of 20:50 stands there, and the one of 18:05 is in the fourth place*

What has happened? To find the longest rides, the second function sorts the list. But `rides.sort` does not make a sorted copy. It changes the order on the blackboard. The first function still looks at the first place, and there is now another ride.

Look at both functions alone, and you find no mistake. **The mistake is not in one of them. It is between them.**

### Why such mistakes are unpleasant

- **They are far away.** The wrong time stands in a letter to Ben. Its reason is in another function, perhaps in another file, written by somebody else.
- **They depend on the order.** If you first ask for the beginning and then for the longest rides, everything is right. So the program works for months, until somebody changes the order of two lines.
- **They grow with the program.** If three functions share a blackboard, you can keep an eye on them. If three hundred do, nobody can.

### Three answers

Each of the three colleagues has an answer to this.

- Paula says: *be careful*. She writes a rule on the wall that nobody sorts the list on the blackboard.
- Oscar says: *nobody gets the list*. He puts it into a box that has only two buttons, one for the beginning, and one for the longest rides.
- Fatma says: *take a new sheet*. Her function looks almost the same:

```python
def longest_rides_on_paper() -> list[tuple[str, int]]:
    return sorted(rides, key=kilometres, reverse=True)[:2]
```

The word `sorted` writes a new list, and leaves the old one as it is. Now all three lines are right, in whatever order you ask. The difference between `rides.sort()` and `sorted(rides)` is only a few letters. But behind it are two ways to think, and both of them live in the same language.

## [L1] Where the three ways come from

### The first way is the machine itself

A processor only understands orders: take this number, add that one, write it down there, jump back (chapter [4.2](../part-04-how-software-works/02-how-a-computer-runs-a-program.md)). So the first programs were long lists of orders, and soon nobody could read them any more. Then people gave a name to each group of orders, and called such a group a *procedure*. Now you could write *add up the prices* in one line, and use it a hundred times. Fortran and C were made for this way, and every recipe in a cookbook is written in it.

### The second way comes from Oslo

In 1948, a young Norwegian named Kristen Nygaard [had to calculate](https://arxiv.org/pdf/1303.0427) for the first nuclear reactor of his country. For some questions, there was no formula. He had to play them through: let many small things act, one after the other, and look what happens. Later, he and Ole-Johan Dahl wanted a language for such games. Think of a post office with a queue. It consists of customers and clerks. Why should the program not also consist of customers and clerks? So [Simula](https://www.uio.no/om/aktuelt/rektorbloggen/2017/50-years-anniversary-of-simula-the-first-object-or.html) was made in Oslo in the 1960s, the first language with classes and objects.

In the United States, Alan Kay learned about Simula, and he had also studied biology. He imagined objects [like the cells of a body](https://userpage.fu-berlin.de/~ram/pub/pub_jf47ht81Ht/doc_kay_oop_en): there are very many of them, no cell looks into another one, and they only send each other messages. He gave this way its name, *object-oriented*.

### The third way is older than the computer

A function in mathematics never changes anything. If f(x) = 2x + 1, then f(3) is 7, today and in a hundred years, and nobody has to wipe out the 3. In the 1930s, before there was any computer, Alonzo Church showed that you can calculate with nothing but such functions. Around 1960, John McCarthy built a language on this idea, Lisp. Backus wanted to go in this direction in 1977.

You have perhaps used this way for years, without knowing it. In a spreadsheet, a cell with a formula looks at other cells, and shows its own result. It never writes into another cell.

### And today?

For a long time, each language belonged to one way, and people chose a side. This is over. Java, the most famous object-oriented language, received functions as values in 2014. Python has always spoken all three languages, and Rust has learned from all of them. So the question is no longer: *which way is right?* It is: *which way fits this piece of my program?* To answer it, you must know all three.

## [L2] Formal setup

### State, side effects, and pure functions

**State** is everything that a program remembers now, and that may be different in the next moment: the number on the blackboard, the rows of a database, the place up to which a file has been read.

A **side effect** is everything that a function does besides returning an answer. It writes on a blackboard, prints a line, sends a letter, or stores a file.

A function is called **pure** if it keeps two promises:

1. The same input always gives the same answer.
2. It has no side effects.

`len`, `sorted` and `max` are pure. `print` is not, because it does something. `random.random` and `datetime.now` are not, because they give another answer each time. They read a blackboard that you do not see.

This sounds strict, but it gives you a lot. In place of a pure call, you can always write its answer, and nobody will notice. So a computer may remember the answer (`@cache` in chapter [4.12](../part-04-how-software-works/12-algorithmic-problem-solving.md)). It may calculate a thousand of them at the same time (chapter [4.5](../part-04-how-software-works/05-concurrency.md)). And you may test the function without preparing anything (chapter [5.5](05-testing-software.md)).

### Objects and classes

An **object** is a bundle of data, together with the functions that may work with it. These functions are called its **methods**. A **class** is the plan by which objects are built. Three ideas belong to it:

- **Encapsulation** is the seal. Only the methods of an object change its data.
- **Polymorphism** means *many forms*. You put the same question to different objects, and each one answers in its own way. Whoever asks `ride.price()` does not have to know which kind of ride it is.
- **Inheritance** lets a class take over everything from another one, so that you only write down what is different.

The first two are the heart of the idea. The third one is useful and dangerous, as you will see in level L3.

### The same questions, three answers

|  | Procedural | Object-oriented | Functional |
| --- | --- | --- | --- |
| What is the smallest piece? | A procedure | An object | A pure function |
| Where is the data? | In variables that many can see | Inside of objects | In values, on their way from function to function |
| Who may change it? | Everybody who can see it | Only its own object | Nobody |
| How does something new begin? | You overwrite the old | You send a message, and the object changes itself | You make a new value |
| How do you repeat something? | With a loop | With a loop over objects | With `map`, `filter` and `sum`, or with recursion (chapter [4.12](../part-04-how-software-works/12-algorithmic-problem-solving.md)) |

### Say how, or say what

There is one more pair of words. **Imperative** code says *how* something is done, step by step. **Declarative** code says *what* the result is, and leaves the steps to somebody else. The programs of Paula and Oscar are mostly imperative. Those of Fatma go into the other direction. And you already know a language that goes much further: in SQL (chapter [3.2](../part-03-data/02-getting-and-storing-data.md)), you describe the rows that you want, and the database looks for a way to find them. This is why a fourth colleague will join us soon.

## [L2] Worked example by hand

### Ben’s Friday evening

Ben has had six rides. A ride in the city costs 3.25 euros, and 95 cents for every kilometre. A ride to the airport always costs 20 euros. Rides keeps 20 percent. Whoever has driven five rides or more gets a bonus of 10 euros. One of the rides was cancelled.

Paula takes a piece of chalk, and works through the rides one after the other:

| Ride | Price | Total on the blackboard | Number on the blackboard |
| --- | --- | --- | --- |
| City, 5 km | 8.00 | 8.00 | 1 |
| Airport, 12 km | 20.00 | 28.00 | 2 |
| City, 9 km, cancelled |  | 28.00 | 2 |
| City, 3 km | 6.10 | 34.10 | 3 |
| City, 7 km | 9.90 | 44.00 | 4 |
| Airport, 14 km | 20.00 | 64.00 | 5 |
| 20 percent for Rides |  | 51.20 |  |
| Bonus |  | **61.20** |  |

Oscar does not calculate. He lets his boxes talk. Each ride is an object, and there is one more, the *statement*. For every ride, somebody says to the statement: *add this one*. The statement asks the ride: *did you take place? What do you cost?* It adds the price to its own secret number. At the end, somebody asks it: *what does Ben get?* And it says: 61.20.

Fatma takes five sheets:

1. The evening: city 5, airport 12, city 9 (cancelled), city 3, city 7, airport 14.
2. Only the rides that took place: city 5, airport 12, city 3, city 7, airport 14.
3. Their prices: 8.00, 20.00, 6.10, 9.90, 20.00.
4. The sum is 64.00, and 80 percent of it is 51.20.
5. There are five prices, so the bonus comes in: 61.20.

![Three ways to the same 61.20 euros. Paula: one row of eight numbers, of which seven are crossed out. Oscar: six rides with their prices, and a box named Statement. Fatma: a chain of five sheets, from six rides to 61.20 euros](images/01-3-three-ways-to-the-same-61.png)

*Paula: one row of eight numbers, of which seven are crossed out. Oscar: six rides with their prices, and a box named Statement. Fatma: a chain of five sheets, from six rides to 61.20 euros*

### Ben calls

On Monday, Ben calls and says that the amount is wrong. What do you look at?

On the blackboard of Paula, there is only the last number. She has to play through the whole evening once more, and look at each step. Oscar asks his boxes, one by one, and each one can only speak about itself. Fatma still has all five sheets. She puts them on the table, and the mistake must be between two of them.

This is not a reason to throw the blackboard away. For six rides, all three are quick to check. But remember it for programs with six hundred steps.

## [L2] Code

All amounts are in cents. So there are only whole numbers.

### Paula: orders and a blackboard

For Paula, a ride is only a row with three things: its kind, its kilometres, and how it ended. Her procedure works through the rows:

```python
    total = 0
    number = 0
    for kind, km, end in rides:
        if end == "cancelled":
            continue
        if kind == "airport":
            total += 2000
        else:
            total += 325 + 95 * km
        number += 1
    total = total * 80 // 100  # Rides keeps 20 percent
    if number >= 5:
        total += 1000  # the bonus
    return total
```

You can read this from the top to the bottom, as you read a recipe. This is its strength. Everything is in one place, and nothing is hidden.

### Oscar: boxes that answer

Oscar first writes down what every ride must be able to answer. Then each kind gives its own answer:

```python
class Ride(ABC):
    def __init__(self, km: int, end: str = "done") -> None:
        self.km = km
        self.end = end

    @abstractmethod
    def price(self) -> int:
        """In cents."""


class City(Ride):
    def price(self) -> int:
        return 325 + 95 * self.km


class Airport(Ride):
    def price(self) -> int:
        return 2000
```

The letters `ABC` stand for *abstract base class*. Nobody can build a ride that is only a ride. It must be one of the kinds that know their price. And the statement is the box with the seal:

```python
class Statement:
    """The evening of one driver. Nobody else changes the two numbers inside."""

    def __init__(self) -> None:
        self._total = 0
        self._number = 0

    def add(self, ride: Ride) -> None:
        if ride.end == "done":
            self._total += ride.price()
            self._number += 1

    def payout(self) -> int:
        bonus = 1000 if self._number >= 5 else 0
        return self._total * 80 // 100 + bonus
```

Look at `add`. In the program of Paula, there was an `if` for the kind of ride. Here it is gone. The statement only says `ride.price()`, and the ride itself knows what to do. The underscore in `_total` means: *this is inside of the box, please do not touch it*.

### Fatma: from sheet to sheet

Fatma describes her values first. The word `frozen` says that nobody can change them later:

```python
@dataclass(frozen=True)
class City:
    km: int
    end: str = "done"


@dataclass(frozen=True)
class Airport:
    km: int
    end: str = "done"


type Ride = City | Airport
```

These classes have no methods. They are only sheets of paper with fixed lines on them. The work is done by functions, and each of them is pure:

```python
def price(ride: Ride) -> int:
    match ride:
        case City(km):
            return 325 + 95 * km
        case Airport():
            return 2000


def share(prices: list[int]) -> int:
    bonus = 1000 if len(prices) >= 5 else 0
    return sum(prices) * 80 // 100 + bonus


def payout(rides: Iterable[Ride]) -> int:
    return share([price(ride) for ride in rides if ride.end == "done"])
```

Read the last line from the inside to the outside: take the rides that took place, make prices of them, and make the share of the driver from the prices. These are her five sheets. There is no loop in which a number changes. If you want to know what `share` does, you do not have to know anything about rides.

### Selim: say what you want

The fourth colleague works with the database. He writes no steps at all:

```sql
SELECT IFNULL(SUM(price), 0) * 80 / 100 + IIF(COUNT(*) >= 5, 1000, 0)
FROM (SELECT IIF(kind = 'airport', 2000, 325 + 95 * km) AS price
      FROM rides
      WHERE ending = 'done')
```

In which order are the rides read? With how many processors? Is there an index? He does not say, and this is the point. The database may do it today in one way and tomorrow in another, better one, and his question stays the same (chapter [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md)).

### Four ways, one answer

```text
Paula  61.20
Oscar  61.20
Fatma  61.20
Selim  61.20
```

The tests of this chapter let all four calculate 60 random evenings, among them some without any ride. They always agree.

### Does the way cost time?

The program `million.py` gives all of them the same evening with a million rides. A Rust version (level L3) does the same for the first three:

| A million rides | Python | Rust |
| --- | --- | --- |
| Paula, a loop | 56 to 62 ms | 3.6 to 4.4 ms |
| Oscar, objects | 100 to 107 ms | 5.8 to 7.1 ms |
| Fatma, functions | 104 to 116 ms | 4.3 to 4.8 ms |
| Selim, a database | 65 to 67 ms |  |

In Python, Oscar and Fatma need nearly twice as long as Paula, because each ride costs them a call (level L3). In Rust, Fatma is nearly as quick as Paula, because the compiler makes one loop of her whole chain. Only Oscar pays a little: each of his rides is a box somewhere in the memory, and the processor has to look for it (chapter [4.2](../part-04-how-software-works/02-how-a-computer-runs-a-program.md)).

But compare the two columns. The language makes a difference of 13 to 27 times, and the way of thinking one of about two times. So choose the way that keeps the program understandable. If it is too slow, you will rarely find the reason here.

## [L3] How it works inside: a box, and what is in it

### The taximeter as an object

What is an object, if you open it? Let us build the taximeter from the beginning. It has a button and a window:

```python
class Meter:
    """The box with the seal. It has one button and one window."""

    def __init__(self) -> None:
        self._cents = 325

    def drive(self, km: int) -> None:
        self._cents += 95 * km

    def read(self) -> int:
        return self._cents
```

Inside, there is hardly anything. An object of Python is a small dictionary with its data, and a note that says to which class it belongs. After three kilometres, `vars(meter)` shows the dictionary: `{'_cents': 610}`. The methods are not inside. They stand in the class, only once for all taximeters of the world.

### The same box without a class

Fatma does not use a class for this. She writes a function that returns two functions:

```python
def new_meter() -> tuple[Callable[[int], None], Callable[[], int]]:
    """The same box without a class: two functions that share one name."""
    cents = 325

    def drive(km: int) -> None:
        nonlocal cents
        cents += 95 * km

    def read() -> int:
        return cents

    return drive, read
```

Think about the name `cents`. It belongs to `new_meter`. When this function is finished, its frame disappears from the stack (chapter [4.2](../part-04-how-software-works/02-how-a-computer-runs-a-program.md)), and `cents` should disappear with it. But the two small functions still need it. So Python keeps it alive for them, on the heap. A function together with the names that it has brought from its place of birth is called a **closure**.

The box is as tight as before, or even tighter: outside of these two functions, the name `cents` does not exist at all. The program `meter.py` presses the button of both boxes, and then it looks inside:

```text
the object says     610   and inside is {'_cents': 610}
the functions say   610   and inside is [610]
without a memory    610
the same in one go  610
the seal is broken: 0
```

There is the same number in both. **An object is data that has brought its functions. A closure is a function that has brought its data.** In Rust, you can even put both on a scale. The program `weigh` says how many bytes they need:

```text
a function                      0 bytes
a closure with two numbers     16 bytes
an object with two numbers     16 bytes
a box with an unknown closure  16 bytes
```

Two numbers need 16 bytes, no matter whether you call the whole thing a closure or an object. The last line is a box that may hold any closure (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)). It does not know which one, so it needs two addresses: one for the data, and one for the code.

### And without any memory?

The third line of the output comes from a taximeter that remembers nothing:

```python
def drive(cents: int, km: int) -> int:
    """The meter of Fatma remembers nothing: old number in, new number out."""
    return cents + 95 * km
```

The state has not disappeared. It is now in the hand of the one who calls: he brings the old number, and takes the new one with him. For a whole evening, the function `reduce` from the module `functools` does this for you. It starts with 325, takes one ride after the other, and always passes the last answer on: `reduce(drive, [2, 1], 325)`. In other languages, this is called a **fold**. It is a loop without a blackboard.

### A seal of paper

And the last line? There, somebody has written `meter._cents = 0`, and Python has done it without a word. The underscore is only a request. The seal of Python is made of paper: everybody can break it, but afterwards everybody can see it. A type checker or a linter can look for it, too. In Rust, the seal is made of steel, as you will see soon.

### What happens when you ask an object?

Two classes come in, only for this experiment. `Night` inherits everything from `City`, and `Sunday` inherits everything from `Night`. Neither of them says anything of its own. How does `sunday.price()` find its answer?

![The question goes from class to class until one of them knows the answer. Four boxes in a row: the object with its data, the classes Sunday and Night, which are empty, and the class City, which has the method price](images/01-4-the-question-goes-from-class-to.png)

*Four boxes in a row: the object with its data, the classes Sunday and Night, which are empty, and the class City, which has the method price*

1. Python looks into the object itself. There are `km` and `end`, but no `price`.
2. It looks into the class of the object, then into the class above it, and so on, until somebody has a `price`.
3. It calls the function that it has found, and gives it the object as the first argument. This is the word `self` in every method.

So `sunday.price()` is only a shorter way to write `City.price(sunday)`. But whoever writes `ride.price()` does not know which function will run. This is decided in the last moment, by the object. Here lies the whole power of polymorphism, and also the reason why such programs can be difficult to read.

Is the long way slow? The program `calls.py` has measured it:

| Python calls | Time for one call |
| --- | --- |
| A function | 20 to 21 ns |
| A method | 22 to 24 ns |
| An inherited method, two classes above | 22 to 24 ns |
| A closure | 25 to 26 ns |
| A function with `match` and two kinds | 62 to 67 ns |
| `singledispatch` of the standard library | 183 to 197 ns |

The inherited method is as quick as the other one, because Python remembers where it has found it. The function with `match` takes longer: it really asks the ride *are you a City?*, and then takes the kilometres out of it. And `singledispatch`, which chooses a function by the type of its first argument, is comfortable, but not for the innermost loop.

## [L3] How it works inside: the conveyor belt

### Two ways to work through a pile

The chain of Fatma has stations. At the first one, somebody looks whether the ride took place. At the second one, somebody calculates its price. Now there are two ways to organise the work. Either the first station finishes the whole pile, and hands over a new one. Or each ride goes through all stations before the next one is touched.

In Python, the difference is a pair of brackets. Square ones make a list, and round ones make a **generator**:

```python
    driven = [ride for ride in everything if ride.end == "done"]
    prices = [price(ride) for ride in driven]
```

```python
    driven = (ride for ride in evening if ride.end == "done")
    prices = (price(ride) for ride in driven)
```

The program `belt.py` lets both stations say what they are doing:

```text
lists:  look 1  look 2  look 3  look 4  look 5  look 6  PRICE 1  PRICE 2  PRICE 4  PRICE 5  PRICE 6  
        sum: 6400
a belt: look 1  PRICE 1  look 2  PRICE 2  look 3  look 4  PRICE 4  look 5  PRICE 5  look 6  PRICE 6  
        sum: 6400
```

![On the belt, the first price is ready after two steps. Six rides and two stations. With lists, all six are looked at first, and then five prices follow. With a belt, the price of each ride follows directly after the look at it](images/01-5-on-the-belt-the-first-price.png)

*Six rides and two stations. With lists, all six are looked at first, and then five prices follow. With a belt, the price of each ride follows directly after the look at it*

With the round brackets, both lines do nothing at first. No ride is looked at, and no price is calculated. Only when somebody at the end of the belt asks for a number, here the function `sum`, the belt moves by one ride. This is called **lazy**, and it is meant as a compliment.

### What laziness is good for

**You can stop early.** Which is the first ride above ten euros? The belt stops after the second one, and nobody looks at the rest:

```text
only until the first one above 10 euros:
        look 1  PRICE 1  look 2  PRICE 2  -> 2000
```

**You need hardly any memory.** With lists, a million rides lie on the table at the same time, and then their prices, too. On the belt, there is only one:

| A million rides, made one by one | Memory at the peak | Time |
| --- | --- | --- |
| With lists | 136 MB | 0.54 to 0.63 s |
| With a belt | 0.001 MB | 0.28 to 0.34 s |

So the belt can also work on a file that is larger than the memory, or on data that never ends, such as the positions of all cars.

It also has a trap: a belt runs only once. Whoever wants to look at the prices a second time finds nothing (exercise 9).

### Functions that take functions

Look once more at the line `sorted(rides, key=kilometres, reverse=True)` from the beginning. The function `sorted` receives another function, and asks it for each ride: *by which number shall I sort this one?* A function that takes or returns functions is called a **higher-order function**. `map`, `filter`, `reduce` and `max` belong to them, and `new_meter` as well.

John Hughes wrote in 1984 [why functional programming matters](https://www.cse.chalmers.se/~rjmh/Papers/whyfp.html). His answer was not that nothing changes. It was glue. If you have good glue, you can build a large program from small pieces, and use the pieces again. He named two kinds of it, and you have just seen both: functions that take functions, and belts that only move when somebody asks.

## [L3] How it works inside: what the next change costs

### Two wishes on a Monday morning

So far, all ways were equally good. This changes on Monday, when two people come into the office. The program has grown a little by then. There are two kinds of rides, and three questions: what does a ride cost, how many minutes is the car busy, and what stands on the receipt?

- Maya wants to rent out cars with a driver *by the hour*. This is a new **kind** of ride.
- Ana wants to know for each ride how much **CO₂** it has produced. This is a new **question**.

Who has more work with it, Oscar or Fatma? Draw the program as a table. Every kind is a row, and every question is a column. In each cell, there is a small piece of code: the price of a ride to the airport, the minutes of a ride in the city, and so on.

Oscar keeps the *rows* together. His class `Airport` knows all answers for its kind:

```python
    def price(self) -> int:
        return 2000

    def minutes(self) -> int:
        return 2 * self.km

    def line(self) -> str:
        return f"to the airport, {self.km} km"
```

Fatma keeps the *columns* together. Her function `minutes` knows the answer for all kinds:

```python
def minutes(ride: Ride) -> int:
    """So long is the car busy."""
    match ride:
        case City(km):
            return 3 * km
        case Airport(km):
            return 2 * km
```

### Count the places

The folder `change` contains both programs before and after each change, and `cost.py` compares the files as `git diff` does:

```text
                                places   new lines   old lines gone
a new kind of ride  classes          1           9                0
a new kind of ride  functions        4          10                1
a new question      classes          3           7                0
a new question      functions        1           7                0
```

![A new kind is a new row, and a new question is a new column. Four small tables. For Oscar, the new kind is one new row in one place, and the new question touches three rows. For Fatma, the new kind touches four columns, and the new question is one new column in one place](images/01-6-a-new-kind-is-a-new.png)

*Four small tables. For Oscar, the new kind is one new row in one place, and the new question touches three rows. For Fatma, the new kind touches four columns, and the new question is one new column in one place*

First look at the new lines. They are nearly the same, because the same cells of the table must be filled, no matter who does it. The difference is in the *places*. For the new kind, Oscar writes one new class at the end of his file, and touches nothing else. Fatma must find four places: the list of kinds, and each of her three functions. With the new question, it is the other way round. Oscar has three places, his two classes and the list of promises in the class `Ride`, and Fatma writes one new function.

Places are what makes a change expensive. You must find them, you must understand what stands around them, and you may forget one. With two kinds, this is a game. With thirty kinds of payment and fifty questions, it is a week.

Philip Wadler gave this a name in 1998, in [a letter to other builders of languages](https://homepages.inf.ed.ac.uk/wadler/papers/expression/expression.txt): the **expression problem**. He also draws the table with rows and columns. And he asks for a language in which both changes are easy. People have found several answers since then, and each of them has its price (exercise 12).

### So ask about the future

Before you choose, ask which wish will come more often.

- **New kinds again and again, and always the same questions:** ways to pay, file formats, sensors, plugins of other people. Take an interface with classes.
- **New questions again and again, and always the same kinds:** the pieces of a chess game, the parts of a language in a compiler, the states of an order. Take data and functions with `match`.
- **You do not know.** Then take the simpler one, and change it when you know more (chapter [5.6](06-refactoring-and-legacy-code.md)).

### Who notices what you have forgotten?

Somebody makes the changes in a hurry, and forgets one place. The program `forget.py` does this on purpose. First, the class `Airport` does not get its answer about CO₂. Then the function `minutes` does not learn about the new kind:

```text
classes_question.py
  print(Airport(12).price())
    Python: TypeError: Can't instantiate abstract class Airport without an implementation for abstract method 'co2'
    mypy:   Cannot instantiate abstract class "Airport" with abstract attribute "co2"  [abstract]
functions_kind.py
  print(minutes(Hourly(3)))
    Python: None
    mypy:   Missing return statement  [return]
```

The abstract class pays off: Python refuses to build an airport ride that does not keep its promise. In the second case, Python says nothing. The function falls out at its end, and its answer is `None`. Somewhere else, perhaps hours later, somebody tries to add `None` to a number.

The type checker sees both mistakes before the program runs. It cannot take the work away from Fatma. But it gives her a list of all places, and this is nearly as good.

## [L3] In practice

### The test that only fails at night

After 22 o’clock, a ride costs a quarter more. Somebody writes this function:

```python
def price_now(km: int) -> int:
    """After 22 o'clock, a ride costs a quarter more. Who has told us the time?"""
    cents = 325 + 95 * km
    return cents * 5 // 4 if datetime.now().hour >= 22 else cents
```

A colleague adds a test: for five kilometres, the answer must be 800 cents. The test passes on this day, and on every day for months. Then a new colleague joins the team from Tokyo. In winter, when it is 14 o’clock in Lisbon, it is already 23 o’clock there. The program `night.py` runs the same test twice in the same moment, with the clocks of two cities:

```text
one test, one moment, two cities:
  where it is 14 o'clock: passed
  where it is 23 o'clock: FAILED
```

The function has an input that nobody can see. It is not in the brackets, and it changes by itself. The repair is small: let the hour come in through the front door.

```python
def price_at(km: int, hour: int) -> int:
    """The same, but the hour comes in through the front door."""
    cents = 325 + 95 * km
    return cents * 5 // 4 if hour >= 22 else cents
```

Now the function is pure. A test can play through all 24 hours of a day in one line, in every city of the world. And you can ask new questions: *what would this ride have cost yesterday at midnight?*

### Decide in the middle, act at the edge

A program without any side effect would be useless. It would calculate, and nobody would ever see the answer. So the question is not whether you have side effects, but *where*. Gary Bernhardt has a short answer that has helped many teams: [a functional core, and an imperative shell](https://www.destroyallsoftware.com/talks/boundaries).

![Decide in the middle, act at the edge. A large box, the shell, with a smaller one inside, the core. On the left, a file and a clock bring something in. On the right, something goes out to the screen and to the mail. Only the shell touches them](images/01-7-decide-in-the-middle-act-at.png)

*A large box, the shell, with a smaller one inside, the core. On the left, a file and a clock bring something in. On the right, something goes out to the screen and to the mail. Only the shell touches them*

The **core** makes all the decisions. It consists of pure functions: values come in, and values go out. The **shell** is thin. It reads files, looks at the clock, calls the core, and sends what comes out. It should contain hardly any `if`. This is the whole shell of `office.py`:

```python
def main() -> None:
    """The shell: only here do we touch the disk and the screen."""
    with Path(__file__).with_name("evening.csv").open(newline="") as file:
        rides = [to_ride(*row) for row in csv.reader(file)]
    print(letter("Ben", rides))
```

The function `letter` returns a text, and does not print it. So a test only has to compare two texts. It needs no printer, no file, and no trick. In chapter [5.8](08-application-architecture.md), whole applications are built in this way.

And inside of one function, you may still use a blackboard. The procedure of Paula has two variables that change all the time. But they are born inside of the function, and they die there. From the outside, `payout` is as pure as the one of Fatma. **What nobody can see does not disturb anybody.**

### Which way for which piece?

Good programs mix all of them. This table is a first suggestion for each piece:

| Your piece of program | Begin with | Because |
| --- | --- | --- |
| A script that runs once, from the top to the bottom | Procedures | It is short, and everybody understands it |
| A calculation: prices, statistics, rules | Pure functions | You can test it, repeat it, and trust it |
| Something that lives for a long time and remembers: a connection, a cache, a taximeter | An object | Its state has one owner |
| Many kinds, always the same few questions | An interface with classes | A new kind needs one place |
| A few fixed kinds, many questions | Data, and functions with `match` | A new question needs one place |
| A stream of data that goes from step to step | A belt of small functions | Hardly any memory, and each step can be tested alone |
| Many things at the same time | Values that nobody changes | Where nobody writes, nobody needs a lock (chapter [4.5](../part-04-how-software-works/05-concurrency.md)) |

### Every way has its own illness

**The blackboard for everybody.** Variables that the whole program can see are the oldest illness of all. You have seen what a single `sort` can do. Pass a value to the function that needs it, and do not leave it on the wall.

**A class for everything.** Jack Diederich has given a simple rule for this: if a class has two methods, and [one of them is `__init__`](https://pycon-archive.python.org/2012/schedule/presentation/352), then it is a function in disguise. `Calculator(rides).calculate()` can simply be `calculate(rides)`.

**The chain that nobody can read.** Five functions inside of each other, each with its own `lambda`, are a riddle. Give a name to the result in the middle. A sheet of paper costs nothing.

**Parents that know too much.** Inheritance needs a longer look.

### A list that cannot count

Somebody wants a list that counts how many rides were put in. This sounds like a case for inheritance: a counting list *is a* list, only `append` does a little more.

```python
class CountingList(list[int]):
    """A list, and it counts how often somebody has put something in. Does it?"""

    def __init__(self) -> None:
        super().__init__()
        self.added = 0

    def append(self, km: int) -> None:
        self.added += 1
        super().append(km)
```

Then the program puts in four rides, one with `append`, two with `extend`, and one with `+=`:

```text
it is a list:   [5, 12, 3, 7] has counted 1
it has a list:  [5, 12, 3, 7] has counted 4
```

It has only counted the first one. A list of Python has more than forty methods, and the new class has inherited all of them, with all their doors through which a ride can come in. Whoever inherits must know the parent from the inside. And if the parent changes next year, the child may break, although nobody has touched it.

The second line comes from a class that *has* a list instead of *being* one. It keeps the list inside, and offers a single door, `add`. This is called **composition**, and chapter [5.3](03-design-principles.md) explains why it is nearly always the better choice. Take inheritance when the parent was made for it, such as the abstract class `Ride`.

### Is one of the ways better?

People have argued about this for fifty years. In 2014, researchers wanted to know it exactly. They counted the mistakes in 729 projects on GitHub, written in 17 languages. Functional languages seemed to have a little fewer of them, and many people were happy to repeat it. A few years later, other researchers [examined the same data again](https://arxiv.org/abs/1901.10220). They found errors in the study itself. After the repair, only four languages were left for which the numbers said anything at all, and the differences were tiny.

This does not mean that all ways are equal for *your* program. It means that no language and no paradigm will save you from thinking. Choose for each piece the way in which the next change is cheap.

## [L3] Rust: who may change what?

### The question of this chapter, in every line

In Python, the answer to *who may change what?* is a matter of good manners. In Rust, it is a matter of grammar. A function that receives `&[Ride]` may look at the rides. A function that receives `&mut [Ride]` may change them, and as long as it does this, nobody else may even look (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)). Here is the mistake from the beginning of this chapter, written in Rust:

```rust
/// The two longest ones.
fn longest_rides(rides: &[Ride]) -> &[Ride] {
    rides.sort_by_key(|ride| std::cmp::Reverse(ride.km));
    &rides[..2]
}
```

```text
error[E0596]: cannot borrow `*rides` as mutable, as it is behind a `&` reference
```

This program never comes to life. There are two ways to repair it. Either the function sorts a copy, or Paula writes `&mut` into its first line. Then everybody who calls it must write `&mut rides` as well, and can no longer be surprised. The blackboard is still there. But whoever wants to write on it has to sign.

### A seal of steel

The taximeter of Rust keeps its number in a private field. Somebody tries to write `meter.cents = 0`, as we did in Python:

```text
error[E0616]: field `cents` of struct `Meter` is private
```

In Rust, nearly everything is private, unless somebody writes `pub` in front of it. Other code in the same module may still reach it, so a module is the real box.

### Fatma in Rust

For Fatma, Rust has a wonderful tool. An `enum` is a list of kinds, and each kind has its own data:

```rust
pub enum Ride {
    City { km: u32 },
    Airport { km: u32 },
    Cancelled,
}

impl Ride {
    /// In cents. A cancelled ride has no price at all.
    pub fn price(&self) -> Option<u64> {
        match self {
            Ride::City { km } => Some(325 + 95 * u64::from(*km)),
            Ride::Airport { .. } => Some(2000),
            Ride::Cancelled => None,
        }
    }
}

pub fn payout(rides: &[Ride]) -> u64 {
    let (total, number) = rides
        .iter()
        .filter_map(Ride::price)
        .fold((0, 0), |(total, number), price| (total + price, number + 1));
    let bonus = if number >= 5 { 1000 } else { 0 };
    total * 80 / 100 + bonus
}
```

She has changed her mind about one thing. In Python, each ride had a field `end`, and everybody had to remember to look at it. Here, a cancelled ride is a kind of its own. It has no kilometres and no price, and nobody can forget to ask, because `price` returns an `Option`. The word `filter_map` keeps only those rides that have one. This is a typical thought of functional programmers: **build your data in such a way that nonsense cannot be written down.**

The word `fold` is the `reduce` from the taximeter. All these little functions look expensive. But the compiler melts them into a single loop, as you have seen in the table with the million rides.

And if she forgets a kind? The file `forgotten.rs` has a new kind, `Hourly`, and a function that does not know it:

```text
error[E0004]: non-exhaustive patterns: `&Ride::Hourly { .. }` not covered
```

In Python, a type checker can tell you this, if you ask it. In Rust, the compiler always tells you. Add a kind to the list, and it walks with you from place to place until all of them are done. This is why people who write Rust are so fond of `match`.

### Oscar in Rust

Oscar finds nearly everything that he needs. A `struct` has data and methods, and private fields are the seal. The same question for many kinds is called a **trait**:

```rust
pub trait Ride {
    /// In cents.
    fn price(&self) -> u64;

    fn cancelled(&self) -> bool {
        false // whoever knows better writes his own answer
    }
}
```

Only one thing is missing, and this is on purpose: Rust has no inheritance. Whether it is an object-oriented language or not, [the Rust book](https://rust-lang.github.io/book/ch18-01-what-is-oo.html) leaves open. It depends on whom you ask. If several kinds have something in common, there are two ways. A trait can bring a ready answer, such as `cancelled` here. Or one box stands inside of another one. For Oscar, a cancelled ride is a box around any other ride:

```rust
impl<R: Ride> Ride for Cancelled<R> {
    fn price(&self) -> u64 {
        self.0.price()
    }

    fn cancelled(&self) -> bool {
        true
    }
}
```

The number `self.0` is the ride inside. The new box asks it for the price, and only has an opinion of its own about one question. This is composition again, and nobody has to know anybody from the inside.

### What the two languages offer

| You want | In Python | In Rust |
| --- | --- | --- |
| A value that nobody changes | `@dataclass(frozen=True)`, `tuple`, `frozenset`, `frozendict` | Every value, unless you write `mut` |
| A new value that differs in one thing | `replace(ride, km=7)` | `City { km: 7, ..ride }` |
| An object with a seal | A class, with an underscore as a request | A `struct` with private fields |
| One question for many kinds | An abstract class, a `Protocol`, or simply the same name | A `trait` |
| A fixed list of kinds with their own data | `City \| Airport` and `match`, checked by mypy | An `enum` and `match`, checked by the compiler |
| To take something over from a parent | Inheritance, even from several parents | Ready answers in a trait, or a box in a box |
| A function with a memory | A closure, `nonlocal` | A closure, `move` and `FnMut` |
| A belt | Generators, `itertools` | Iterators, which are always lazy |
| To know who may change what | An agreement | Ownership, `&` and `&mut` |

The type `frozendict` is [new in Python 3.15](https://docs.python.org/3/whatsnew/3.15.html). For a long time, a dictionary was the last of the everyday collections that had no frozen brother. The program `frozen.py` tries to change two frozen things, and then it makes new ones from them:

```text
ride.km = 7:             cannot assign to field 'km'
TARIFFS['Lisbon'] = 300: 'frozendict' object does not support item assignment
a new ride:   City(km=7, end='done')
the old one:  City(km=5, end='done')
a new tariff: frozendict({'Lisbon': 325, 'Madrid': 350, 'Porto': 300})
```

## Summary

- A paradigm is a way to think about a program. You recognise it by its answer to one question: who may change what?
- Procedural programs are lists of orders with a blackboard. They are short and clear, as long as few people write on the same blackboard.
- Object-oriented programs consist of boxes with a seal. Each piece of data has one owner, and you can put the same question to many kinds of things.
- Functional programs consist of values that never change, and of pure functions. A pure function always gives the same answer to the same input, and does nothing else.
- An object is data that has brought its functions. A closure is a function that has brought its data.
- A belt only works when somebody asks for something. It needs hardly any memory, it can stop early, and it runs only once.
- Classes keep the rows of the table together, and functions keep the columns. So a new kind is cheap for the one, and a new question for the other. Choose by the change that you expect.
- Let a machine look for the places that you have forgotten: a type checker in Python, the compiler in Rust.
- Decide in a pure core, and act in a thin shell. Let hidden inputs such as the clock come in through the front door.
- Have something, instead of being something. A box in a box is easier to understand than a child of a parent.
- Nobody has shown that one paradigm makes better programs. Learn all three, and use them side by side.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Paradigm** | A way to think about a program |
| **State** | What a program remembers, and what may be different in the next moment |
| **Side effect** | Everything that a function does besides returning an answer |
| **Pure function** | Same input, same answer, and no side effects |
| **Object, class, method** | Data with its functions, the plan for it, and one of these functions |
| **Encapsulation** | Only the object itself changes its data |
| **Polymorphism** | The same question, and each kind of thing answers in its own way |
| **Inheritance** | A class takes over everything from another one |
| **Composition** | An object contains another one, and asks it |
| **Closure** | A function with the names from its place of birth |
| **Higher-order function** | A function that takes or returns functions |
| **Fold** | A loop that hands its state from step to step, `reduce` in Python |
| **Generator, lazy** | A belt, and the habit to work only when somebody asks |
| **Imperative and declarative** | To say how, and to say what |
| **Expression problem** | New kinds and new questions are not both cheap at the same time |
| **Functional core, imperative shell** | Decide inside with pure functions, and act at the edge |
| **Trait** | The questions that several types can answer in Rust |

## Exercises

1. **L1.** Who would feel at home here, Paula, Oscar or Fatma? (a) A recipe for a cake. (b) A coffee machine with three buttons. (c) A shopping list on the fridge, on which the whole family writes. (d) An account book in which nobody ever erases a line. (e) A spreadsheet with formulas.
2. **L1.** Which of these functions are pure? `len(text)`, `print(text)`, `input()`, `sorted(rides)`, `rides.sort()`, `round(price)`, `random.random()`, `price_at(5, 23)`.
3. **L1.** Before the sort in `blackboard.py`, somebody writes `friday = rides`, to be safe. Does this help?
4. **L2.** A new rule comes from the boss: if an evening brings 100 euros or more, Rides keeps only 15 percent. Where do Paula, Oscar and Fatma have to change something?
5. **L2.** Calculate the total and the number of Ben’s rides with a single `reduce`. What is the state, how does it begin, and what does one step do?
6. **L2.** What do `print(add(5))` and then `print(add(12))` show? Who is guilty? Repair it in the way of Fatma.

```python
def add(km: int, evening: list[int] = []) -> list[int]:
    evening.append(km)
    return evening
```

7. **L2.** This class is frozen. And yet `shift.kilometres.append(3)` works. Why?

```python
@dataclass(frozen=True)
class Shift:
    driver: str
    kilometres: list[int]
```

8. **L3.** The line `[lambda km: start + 95 * km for start in (300, 325, 350)]` makes three tariffs. For ten kilometres, all three of them say 1,300 cents. Why? How do you get 1,250, 1,275 and 1,300?
9. **L3.** `prices` is a belt with the five prices of Ben. What are `sum(prices)`, and then `sum(prices)` once more?
10. **L3.** A program has five kinds and eight questions. How many cells does the table have? In how many places do Oscar and Fatma write for a new kind, and for a new question?
11. **L3.** Write the taximeter in Rust as a closure. Every call drives some kilometres, and returns the new number. Which of the traits `Fn`, `FnMut` and `FnOnce` does it need?
12. **L3.** In Rust, you can write a new trait `Co2` for the old kinds of rides, without changing their file. Is the expression problem solved?
13. **L3.** A function reads a file, looks at the clock, calculates what Ben gets, and sends him a mail. Divide it into a core and a shell. What can you now test without a mail server?
14. **L3.** Somebody repairs the `CountingList` by writing a new `extend`, too. Why is this not enough?

### Answer sketches

1. (a) Paula: a list of orders. (b) Oscar: buttons outside, and nobody reaches inside. (c) The blackboard of Paula, with all its dangers. (d) Fatma: a mistake is corrected with a new line, and the old one stays. (e) Fatma again: each cell only shows its own result.
2. `len`, `sorted`, `round` and `price_at` are pure. `rides.sort()` always returns `None`, but it changes the list. `print` does something. `input` and `random.random` give another answer each time.
3. No. `friday` is only a second name for the same list (chapter [2.1](../part-02-programming-and-tools/01-programming-from-zero.md)), and the sort changes what both names see. `friday = rides.copy()` would help.
4. In one place each: Paula in the line with the 80 percent, Oscar in the method `payout` of his statement, and Fatma in the function `share`. The rule is about an evening, and not about a kind of ride. So none of them has to touch the rides.
5. The state is a pair, the total and the number. It begins with `(0, 0)`, and at the end it is `(6400, 5)`. This is one step:

```python
    total, number = state
    if ride.end != "done":
        return state
    return total + price(ride), number + 1
```

6. They show `[5]` and `[5, 12]`. Python makes the empty list only once, when it reads the line with `def`. So all calls share it: it is a blackboard that nobody has noticed. Fatma takes a tuple, and returns a new one: `return (*evening, km)`.
7. It is frozen like a lake in winter, only at the surface. The field always points to the same list, but the list itself can grow. Take a `tuple`.
8. A closure brings the *name* with it, and not its value. All three functions look at the same `start`, and when they are asked, it is already 350. Let a function make the functions, such as `new_tariff(start)`. Then each of them has a `start` of its own.
9. 6,400 and 0. The belt has run once, and now it is empty. If you need the prices twice, make a list of them.
10. There are 40 cells. A new kind needs eight new ones: one class for Oscar, and nine places for Fatma, her eight functions and the list of kinds. A new question needs five new cells: six places for Oscar, his five classes and the list of promises, and one function for Fatma.
11. It needs `FnMut`, because it changes its own data. After two kilometres and one more, it says 515 and 610:

```rust
fn new_meter() -> impl FnMut(u32) -> u32 {
    let mut cents = 325;
    move |km| {
        cents += 95 * km;
        cents
    }
}
```

12. Half of it. A new question is now a single new place, and a new kind is one, too. But whoever holds a `Box<dyn Ride>` cannot ask it about CO₂, because this box only knows the questions of `Ride`. And if a new kind comes later, somebody must remember that it also needs an answer to `Co2`.

```rust
trait Co2 {
    fn co2(&self) -> u32;
}

impl Co2 for City {
    fn co2(&self) -> u32 {
        160 * self.km
    }
}
```

13. The shell reads the text of the file and the hour, passes both to the core, and sends what comes back. The core makes rides from the text, calculates, and returns the letter as a text. So you can test every rule, every hour and every word of the letter. Only three lines are left without a test: reading, looking at the clock, and sending.
14. Because `+=` is another door, and `insert`, and `rides[0:0] = [7]`. The next version of Python may bring one more. With composition, you decide yourself which doors your box has.

## Interview questions

- **L1. What is a programming paradigm?** A way to think about a program, and to divide it into pieces. The three large ones are procedural, object-oriented and functional. You can tell them apart by asking where the data is, and who may change it. Most modern languages support all of them.
- **L2. What is a pure function, and what is it good for?** It always returns the same answer for the same input, and it has no side effects. So you can test it without preparation, remember its answers, run it many times at once, and understand it without knowing the rest of the program.
- **L2. Can a program do without side effects?** No, because then nobody would see its result. But you can bring them to the edge. Pure functions decide, and a thin layer around them reads, writes and sends.
- **L2. What is the difference between `rides.sort()` and `sorted(rides)`?** The first one changes the list itself, and returns `None`. The second one leaves the list as it is, and returns a new one. If others use the same list, the first one also changes what they see.
- **L2. Explain encapsulation, polymorphism and inheritance.** Encapsulation: only the methods of an object change its data, so its rules always hold. Polymorphism: the same call works for different kinds of objects, and each one answers in its own way. Inheritance: a class takes over the data and the methods of another one, and changes some of them.
- **L2. What is the difference between imperative and declarative code?** Imperative code says how something is done, step by step. Declarative code says what the result should be, and somebody else finds the steps. A loop with a sum is imperative, and `SELECT SUM(price)` is declarative.
- **L3. What is a closure? How is it related to an object?** It is a function together with the variables that it uses from its surroundings. They live on, even when the function that has created them is finished. An object is the same thing seen from the other side: data with functions. Whatever you can build with the one, you can build with the other.
- **L3. What happens in Python when you call `ride.price()`?** Python looks for the name in the object, then in its class, and then in the classes above it. It calls the function that it has found, and passes the object as the first argument, `self`. So the object decides at run time which function is used.
- **L3. Why do people prefer composition to inheritance?** A child depends on the inside of its parent, and it inherits all of its methods, also those that break its own rules. If an object only contains another one, it uses a few public methods, and offers only what it wants. Inheritance is fine if the parent was made for it.
- **L3. What is the expression problem?** A program has kinds of things and operations on them. With classes, a new kind is easy, and a new operation touches every class. With functions and pattern matching, it is the other way round. You choose by asking which of the two will come more often.
- **L3. What does lazy evaluation mean, and what are its traps?** Values are only calculated when somebody needs them. This saves memory, and you can stop early or work with endless data. The traps: a generator can only be used once, and an error appears where the value is used, and not where the belt was built.
- **L3. How do you test a function that depends on the current time?** Do not let it look at the clock. The time comes in as an argument, and only the outermost layer asks the clock. Then the test can choose any time it wants.
- **L3. Is Rust an object-oriented language?** It depends on the definition. It has data with methods, private fields and traits, so it has encapsulation and polymorphism. It has no inheritance. Instead, it offers ready answers in traits, composition, and enums with `match`.
- **L3. Is functional code slower?** In Python a little, because every call costs time. In Rust, chains of iterators usually become the same machine code as a loop. Copying large data in every step is slow in any language. In most programs, the reason for a slow answer is somewhere else.
- **L3. Which paradigm is the best one?** This question is a small trap. A good answer names a situation: pure functions for calculations, objects for things with a long life and a state, procedures for short scripts. There is no evidence that one of them makes better programs in general.

## Further reading

- **L1–L2.** The [Functional Programming HOWTO](https://docs.python.org/3/howto/functional.html) in the documentation of Python begins with a page about the different ways to divide a problem, and then shows iterators, generators and closures.
- **L1–L3.** The e-mail in which Alan Kay [explains what he meant with objects](https://userpage.fu-berlin.de/~ram/pub/pub_jf47ht81Ht/doc_kay_oop_en). It is short, and it will surprise everybody who has learned objects from a textbook.
- **L2–L3.** The chapter about [object-oriented programming](https://rust-lang.github.io/book/ch18-01-what-is-oo.html) in the Rust book asks which parts of it Rust has, and why one part is missing.
- **L3.** [Why Functional Programming Matters](https://www.cse.chalmers.se/~rjmh/Papers/whyfp.html) by John Hughes. The first half needs little knowledge, and it is one of the best texts about building large things from small ones.
- **L3.** Gary Bernhardt’s talk about [boundaries](https://www.destroyallsoftware.com/talks/boundaries) shows the core and the shell with a small example.
- **L3.** Philip Wadler’s letter about [the expression problem](https://homepages.inf.ed.ac.uk/wadler/papers/expression/expression.txt).
- **L3.** [Some history of object-oriented programming](https://arxiv.org/pdf/1303.0427) by Andrew Black tells how Simula and Smalltalk were made, and what became of their ideas.
- **L3.** Robert Floyd’s speech about paradigms, [retold by Adrian Colyer](https://blog.acolyer.org/2018/01/29/the-paradigms-of-programming/). Its last advice is for teachers, programmers and builders of languages.

You can now think about a program in more than one way, and you know what the next change will cost. But in each of these ways, one can also write code that nobody understands: with names such as `x2`, with functions that do seven things at once, and with comments that are no longer true. How do you write a page of code that a tired colleague understands at once? This is the next chapter: clean code (5.2).

---

[Contents](../README.md) · [Part V](README.md) · [5.2 Clean code →](02-clean-code.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
