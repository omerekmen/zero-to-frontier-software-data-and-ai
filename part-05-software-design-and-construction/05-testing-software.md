# 5.5 Testing software

[Contents](../README.md) · [Part V](README.md) · [← 5.4 Design patterns](04-design-patterns.md) · [5.6 Refactoring and legacy code →](06-refactoring-and-legacy-code.md) · [Code](code/)

In April 1990, a space shuttle carried the Hubble Space Telescope into space. Two months later, NASA had [to tell the world](https://www.nasa.gov/content/hubbles-mirror-flaw) that its pictures were blurred. The great mirror had the wrong shape. It was a little too flat near the edge.

But this mirror had been tested, again and again, and in the end it had passed. How is this possible? [The instrument was wrong](https://ntrs.nasa.gov/citations/19910003124). Its lens stood 1.3 millimetres out of place. So people polished the mirror with the greatest care, until it had exactly the wrong shape.

Two other instruments had noticed it. Both of them had clearly shown a mistake. But people thought that the mistake was in these instruments, and went on.

![Two of the three instruments warned, and the third one was believed. The mirror from the side, once as it should be and once too flat near the edge. Beside it, three boxes: the best instrument was wrong and was believed, and two others were right and were not](images/05-1-two-of-the-three-instruments-warned.png)

*The mirror from the side, once as it should be and once too flat near the edge. Beside it, three boxes: the best instrument was wrong and was believed, and two others were right and were not*

And one test was never made. Nobody had looked through the whole telescope [while it was still on the ground](https://techradar.com/news/the-james-webb-space-telescope-owes-its-success-to-hubbles-bumpy-start). In December 1993, astronauts flew up and gave it a kind of glasses.

Programs are tested, too, and it goes wrong in the same three ways: a test is wrong itself, a warning is not believed, or a test is missing. In this chapter, you will write tests that find mistakes of which you would never have thought. You will break programs on purpose, to see whether your tests are awake. We have also done this with the tests of our own last chapters, and you will see what came out. One question will come back in every section: ***if this were wrong, who would tell you?***

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself, formal setup, by hand, code | Write small, medium and large tests, find the examples that matter, and let a test lead you to the code |
| L3 | + Stand-ins, how it works inside, in practice, Rust | Replace the outside world in a test, let the computer look for counterexamples, and find out whether your tests are any good |
| L4 | + Guarantees and limits | Say what a green test proves and what it does not, and choose 23 tests out of 51,840 |
| L5 | + At scale and in production | Keep thousands of tests fast and honest, and agree with other teams without meeting them |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Functions as values, `with`, generators | L2 |
| [5.2 Clean code](02-clean-code.md) | A rule in a small function, and the net of 500 invented months | L2 |
| [4.8 HTTP](../part-04-how-software-works/08-http-and-the-web.md) | Requests, answers and status codes | L2 |
| [5.3 Design principles](03-design-principles.md) | Agreements, and one exam for everybody | L3 |
| [5.4 Design patterns](04-design-patterns.md) | The monkey, and boxes that look alike from outside | L3 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Traits, modules and `cargo test` | L3 |
| [1.7 Probability](../part-01-mathematical-foundations/07-probability.md) | Events that do not influence each other | L4 |

The programs were run with Python 3.15.2, pytest 9.2.0, Hypothesis 6.170.28 and Rust 1.100.1 on Linux, on a virtual machine with two cores. Only the times depend on the machine. With the same versions, you get all other numbers exactly as they stand here.

## [L2] The big idea

### The prompter

Lena has joined a theatre group in her street. In spring, they will play *Hamlet*. Lena is Ophelia, and the baker is Hamlet.

At the front of the stage, there is a small box, and in it sits the [prompter](https://en.wikipedia.org/wiki/Prompter_%28theatre%29) with the book. He follows every line. While everything is right, you do not hear him. But as soon as somebody gets it wrong, he speaks up.

A **test** is a prompter for a program. It is a small program that knows what should come. It says nothing while everything is right, and it tells you at once when something is not. Then the test is **red**. Otherwise, it is **green**.

### Alone, in a scene, on the stage

The group rehearses in three ways:

- **Alone.** Lena learns her lines in the kitchen, and a neighbour holds the book. She can do this ten times in one evening. And when something is wrong, there is no doubt who has made the mistake.
- **In a scene.** Then she meets the baker. Do the two parts fit together?
- **On the stage.** At the end comes the dress rehearsal, with costumes, light and music. It takes a whole evening. When something goes wrong, twenty people stand around and look for the reason. But only here does somebody notice that the door on the stage sticks.

With programs, it is the same. A **small test** looks at one function. A **medium test** looks at a few parts together, such as your program and a real database. And a **large test** starts the whole program, and uses it as a guest would.

![The more people take part, the longer you look for the reason. Three rooms: one person alone, two people in a scene, and five people on a stage. In each of them, a prompter sits at the front](images/05-2-the-more-people-take-part-the.png)

*Three rooms: one person alone, two people in a scene, and five people on a stage. In each of them, a prompter sits at the front*

### Two books

The first evening with the baker went wrong. Both of them knew their lines by heart. At the words *the fair Ophelia*, Lena had to step out of the dark. She waited, and the words never came.

They had learned from two different books. *Hamlet* was printed in 1603, and then again a year later, and [the two texts are not the same](https://internetshakespeare.uvic.ca/doc/Ham_TextIntro/index.html). You know the famous line *To be, or not to be, that is the question*. In the first book, it ends with *ay, there’s the point*. And where Lena was waiting for *the fair Ophelia*, the first book [only says *Lady*](https://medium.com/@areneehawkins/i-never-gave-you-ought-the-nunnery-scene-across-texts-954f6d4c0c2).

Nobody had made a mistake. Each of them was perfect, and together it was wrong. More practice in the kitchen would not have helped. What the two need is one book, and both of them must compare with it. In programming, this is called a **contract test**.

### Is the prompter awake?

For three weeks, nobody has heard a word from the prompter. Is everybody so good? Or has he fallen asleep? You cannot hear the difference.

So the director has an idea. She asks the baker to say one wrong word on purpose. If the prompter speaks up, all is well. If it stays quiet, they have a problem, and it is not the baker.

This works for programs, too. You break one small thing on purpose, and look whether any test turns red. (Then you repair it again, of course.) This is **mutation testing**, and in level L3, you will build a tool for it.

So here is our question for every line that you write: ***if this were wrong, who would tell me?***

## [L2] See for yourself

### A function that you have read

In chapter [5.4](04-design-patterns.md), Ana and Ben split a bill in the Café Padrão. This function has worked out what each of them pays:

```python
def equal_parts(eaten: Eaten) -> list[int]:
    return [sum(eaten.values()) // len(eaten)] * len(eaten)
```

Read it once more, slowly. In `eaten`, it says who has eaten for how many cents. The function adds everything up, divides it by the number of people, and gives everybody the same share. **Is it right?** Take a moment before you read on.

mypy has checked it. All 83 tests of that chapter were green. We have even written the same function in Rust, and it gave the same answer.

### Ten thousand bills

Now a small program invents bills for two to eight people, and adds up what they pay (`cents.py`):

```text
the scene of chapter 5.4: 11.00 + 11.00 = 22.00
10,000 random bills, and 7,540 of them are wrong
  the first one: 111.80 euros for 6 people
  everybody pays 18.63, and this makes 111.78
  missing in all of them: 198.32 euros
```

Three out of four bills are wrong. The sign `//` divides, and throws away what is left. When six people share 11,180 cents, each of them pays 1,863, and two cents are left. Nobody pays them.

We did not put this mistake there for you. We found it while we were writing this chapter, and we have left it in chapter [5.4](04-design-patterns.md), so that you can look it up.

### Why did nobody tell us?

- **Our example was too nice.** In the café, two people paid 22.00 euros. This works out evenly. It was the first example that came to our mind, and we never tried a second one.
- **Reading is not enough.** We had read this line many times, and you have read it, too.
- **Two programs can agree, and both be wrong.** The one in Rust came from the same head, so it had the same mistake.

And what did the small program have that our tests did not have? It had ten thousand bills. But above all, it had a **rule**: *together, the parts are the whole*. For a rule, you do not have to know the right answer. You will meet this idea again and again in this chapter.

## [L2] Formal setup

### The words

| Word | Meaning |
| --- | --- |
| **Test** | A function that calls your program, and checks the answer |
| **Assertion** | The check itself. In Python, it is the word `assert` |
| **Test suite** | All tests of a program |
| **Unit test** | A small test for one function or one class, and nothing around it |
| **Integration test** | A test for several parts together |
| **End-to-end test** | A test for the whole program, used from outside |
| **Regression test** | A test for a mistake that has already happened once, so that it never comes back |

People like to argue about where a unit ends. Google has found a simpler way, and sorts its tests [by their size](https://testing.googleblog.com/2010/12/test-sizes.html). A small test stays inside of one program, without files and without a network. A medium test stays on one computer. A large test may do everything. We do the same in this chapter.

### Three steps

Nearly every test has three steps. People call them **arrange**, **act** and **assert**. Here is a medium test for the shelf on which Rides keeps its rides. Behind it is a real database:

```python
def test_a_finished_ride_has_a_price(shelf: Shelf) -> None:
    anas = shelf.order("ana", "card of ana")
    bens = shelf.order("ben", "card of ben")
    shelf.finish(anas, 990)
    assert shelf.ride(anas) == Ride("ana", "card of ana", 990)
    assert shelf.ride(bens) == Ride("ben", "card of ben", None)
```

1. **Prepare what you need.** Two guests order a ride.
2. **Do the one thing that you want to test.** The ride of Ana ends.
3. **Look at the result.** The ride of Ana has a price now, and the ride of Ben has none.

What is Ben doing here? Without him, the test would also be green if *every* ride got this price.

pytest finds all functions whose name begins with `test_`, and calls them. This one wants a `shelf`. So pytest looks for a function with this name, and calls it first:

```python
@pytest.fixture
def shelf(tmp_path: Path) -> Shelf:
    return Shelf(tmp_path / "rides.db")
```

Such a helper is called a **fixture**. `tmp_path` is a fixture, too, and pytest brings it along: a new empty folder for every test.

### What makes a good test?

- **It is fast.** You want to run it after every small change. Nobody waits for ten minutes twenty times a day.
- **It is alone.** It does not need another test before it. In chapter [5.4](04-design-patterns.md), two tests shared one till, and the result depended on their order.
- **It always says the same.** If a test is green today and red tomorrow, although nobody has changed anything, people stop believing it. Then it is like the two instruments that were right.
- **It speaks clearly.** `test_a_finished_ride_has_a_price` tells you what is broken before you have opened a single file. `test_7` does not.

Only one question is left, and it is the hardest one: which examples should you try? A function with two numbers has more possible inputs than you could ever write down. So where do you begin?

## [L2] Worked example by hand

### A rule with two borders

Maya has decided what it costs to cancel a ride:

*Whoever cancels within five minutes pays nothing. After that, it costs 4 euros. But if the driver is more than ten minutes late, it costs nothing.*

In Python, this is a short function (`fee.py`):

```python
FREE_SECONDS = 300
LATE_MINUTES = 10
FEE = 400


def fee(seconds: int, late: int) -> int:
    """Seconds since the order, and how many minutes the driver is late."""
    if seconds <= FREE_SECONDS or late > LATE_MINUTES:
        return 0
    return FEE
```

### Two tests in the middle

These are the first two examples that come to mind:

| Test | Cancelled after | The driver is late by | Right answer |
| --- | --- | --- | --- |
| A | 60 seconds | 0 minutes | nothing |
| B | 600 seconds | 0 minutes | 4 euros |

Both are green, and together they have run through every line of the function. Is this enough?

Take a pencil, and be the director. Break the function on purpose, in one small place at a time. There are seven places: the three numbers at the top, the `<=`, the `or`, the `>`, and the `0`. For each of them, work out by hand which test turns red.

Take the first one, and make 301 out of 300. Test A: 60 is less than 301, so it costs nothing. This is still right. Test B: 600 is more than 301, so it costs 4 euros. Still right. Both tests stay green, and nobody tells you.

If you do this seven times, you find that A and B notice only three of the seven mistakes.

### Into the corner

Now look at the four that have slipped through: 300 becomes 301, 10 becomes 11, `<=` becomes `<`, and `>` becomes `>=`. All of them move a border by a single step. But A and B stand far away from every border. So let us go where the two borders meet:

| Test | Cancelled after | The driver is late by | Right answer |
| --- | --- | --- | --- |
| C | 300 seconds | 10 minutes | nothing |
| D | 301 seconds | 10 minutes | 4 euros |
| E | 301 seconds | 11 minutes | nothing |

![Mistakes move a border by one step, so the tests must stand there. A grid of boxes around 300 seconds and 10 minutes. The tests C, D and E stand directly at the corner where the free area meets the one that costs 4 euros](images/05-3-mistakes-move-a-border-by-one.png)

*A grid of boxes around 300 seconds and 10 minutes. The tests C, D and E stand directly at the corner where the free area meets the one that costs 4 euros*

The program `corner.py` has checked your pencil. An x means that this test turns red:

```text
            A B C D E
300 -> 301  . . . x .
10 -> 11    . . . . x
400 -> 401  . x . x .
or -> and   x . x . x
<= -> <     . . x . .
> -> >=     . . . x .
0 -> 1      x . x . x
A and B notice 3 of 7
C and D and E notice 7 of 7
```

Three tests in the corner see all seven mistakes. A hundred tests in the middle would still see only three.

### The recipe

- **An example in the middle says that there is a rule. An example at the border says where it ends.**
- **Every border needs two tests**: the last value on this side, and the first one on the other side.
- **At the border, you also find what nobody has decided.** Exactly five minutes: is this still *within five minutes*? The function says yes. But did Maya mean it like this? (We have asked her. She did.)

## [L2] Code: a game for two

### First a list

Now somebody has to write a program that really splits a bill. Lena does not begin with the program. She begins with a list of what it must be able to do:

- 10 cents for two people
- 9 cents for three people
- 10 cents for three people, so that one cent is left
- any bill for any number of people
- nobody is there who could pay

(The bills are so small because you can check small numbers in your head.)

Then she asks Fatma to play a game. Lena writes one test after the other, and Fatma writes the program. But Fatma plays the laziest programmer in the world: **she writes only what makes the test green, and nothing more.**

### Round 1: one example

Lena writes: `split(10, 2)` must be `[5, 5]`. She runs this test, and it is red, because there is no program yet. Fatma does not have to think for long:

```python
def split(cents: int, people: int) -> list[int]:
    return [5, 5]
```

The test is green. This is nonsense, of course. But it shows how little the test has asked for.

### Round 2: two examples

Lena writes: `split(9, 3)` must be `[3, 3, 3]`. The old program still says `[5, 5]`, so the new test is red. Now a trick is no longer enough, and Fatma has to calculate:

```python
def split(cents: int, people: int) -> list[int]:
    return [cents // people] * people
```

Both tests are green. It looks like a finished program. And you know it: this is the function of chapter [5.4](04-design-patterns.md). Here is the place where we had stopped.

### Round 3: three examples

Lena takes the next line from her list: `split(10, 3)` must be `[4, 3, 3]`. The program says `[3, 3, 3]`. Red. Fatma gives what is left to the first guest:

```python
def split(cents: int, people: int) -> list[int]:
    share, rest = divmod(cents, people)
    return [share + rest] + [share] * (people - 1)
```

(`divmod` divides, and gives back both numbers: the result, and what is left.) All three tests are green again.

### Round 4: a rule

Lena could go on like this all night. For every example that she finds, there is a lazy program that can do this and not much more. So she stops writing examples. She writes down what must be true for **every** bill:

```python
@given(cents=st.integers(0), people=st.integers(1, 500))
def test_a_bill_is_split_fairly(cents: int, people: int) -> None:
    parts = split(cents, people)
    assert len(parts) == people
    assert sum(parts) == cents
    assert max(parts) - min(parts) <= 1
```

Everybody gets a part. Together, the parts are the whole. And nobody pays more than one cent more than somebody else. The bills come from `@given`, a part of the tool **Hypothesis**. It invents a hundred of them, and tries hard to break the rule. Such a test is called a **property-based test**, and in level L3, you will look inside.

A moment later, the test is red:

```text
E       Failing test case: test_a_bill_is_split_fairly(
E           cents=2,
E           people=3,
E       )
```

Two cents for three people. The program says `[2, 0, 0]`, so the first guest pays for everybody.

Now Fatma has a problem. Which lazy program is left? None. If all three lines are true, there is only one answer for every bill, apart from the order. So she has to write the right one:

```python
def split(cents: int, people: int) -> list[int]:
    share, rest = divmod(cents, people)
    return [share + 1] * rest + [share] * (people - rest)
```

If two cents are left, two guests pay one cent more.

![Three examples are three points, and the rule is the whole area. Four maps of the same 200 bills. After one, two and three examples, large parts are still wrong. With the rule, every box is blue](images/05-4-three-examples-are-three-points-and.png)

*Four maps of the same 200 bills. After one, two and three examples, large parts are still wrong. With the rule, every box is blue*

### Red, green, clean

This way of working is called **test-driven development**, or **TDD**. Kent Beck has made it popular. He says that he did not invent it, because he had read about it as a boy, [in a book of his father](https://tdd.mooc.fi/1-tdd/): first write down the result that you expect, and then program until you get it. [His steps](https://newsletter.kentbeck.com/p/canon-tdd) are simple:

1. Write a list of what the program must be able to do.
2. Take one line, and make a test of it. Run it, and see it red.
3. Change the program until all tests are green.
4. Clean up, if you like. The tests tell you whether everything still works.
5. Go back to step 2, until the list is empty.

Why should you see it red first? Because a test that has never been red may be asleep. In the next section, you will meet one of ours that was.

One line is still on the list: nobody is there who could pay. What should `split(10, 0)` do? This is a question for you, in exercise 7.

## [L2] Code: ten mistakes and four nets

### A very small Rides

The folder `service` contains a Rides that fits into 150 lines. Orders come in through HTTP, rides end, and the bank takes the money:

| File | Its job |
| --- | --- |
| `price.py` | Works out what a ride costs |
| `shelf.py` | Keeps the rides in a database |
| `bank.py` | Asks the bank to take the money from a card |
| `desk.py` | Ends a ride: price, bank, shelf |
| `web.py` | The door: requests come in, and answers go out |
| `main.py` | Puts everything together, and starts it |

### One test of each size

A **small test** calls a single function. This one stands in the corner, as you have learned:

```python
def test_the_night_is_from_ten_to_six() -> None:
    assert price(7, hour=21) == price(7, hour=6) == 990
    assert price(7, hour=22) == price(7, hour=5) == 1237
```

You have already seen a **medium test**: Ana and Ben on the shelf, with a real database.

A **large test** starts the whole program, just as it runs on a server:

```python
def test_from_the_order_to_the_price(tmp_path: Path) -> None:
    with rides(tmp_path) as address:
        number = ask(f"{address}/rides", guest="ana", card="card of ana")["ride"]
        answer = ask(f"{address}/rides/{number}/finish", km=7, hour=14)
    assert answer == {"cents": 990}
```

The helper `rides` starts the program, and stops it at the end. `ask` sends a request. This test knows no functions and no tables. It only knows what the phone of a guest knows.

The fourth kind is the contract test. You will meet it in the next section.

| One test | Time | In one second |
| --- | --- | --- |
| Small | 0.2 ms | About 5,000 |
| Medium | 4 to 5 ms | More than 200 |
| Large | 106 to 137 ms | 7 to 9 |

### Who notices what?

Which of them do you need? We have tried it out. The program `ten_mistakes.py` builds in ten mistakes, one after the other. Each of them is a tiny change, as it happens in real life. After each one, all eleven tests have to run:

![Every kind of test sees something that no other one sees. A table with ten mistakes and four kinds of tests. Small tests see three of the mistakes, medium tests one, large tests five and contract tests three. The last mistake is seen by nobody](images/05-5-every-kind-of-test-sees-something.png)

*A table with ten mistakes and four kinds of tests. Small tests see three of the mistakes, medium tests one, large tests five and contract tests three. The last mistake is seen by nobody*

We have chosen the mistakes ourselves, so do not count the boxes. Look at the pattern:

- **Small tests** see mistakes in a calculation, and they point at the place. There is only one function that can be wrong.
- **The medium test** sees what is wrong with the database. *Every ride gets this price*: do you remember what Ben was doing on the shelf?
- **Large tests** see a lot, but they do not say much. They tell you that `{"cents": 738}` is not `{"cents": 990}`. In which of the six files is the mistake? On the other hand, only they have noticed that two arguments are swapped at the start. And only they have noticed that nothing is saved for good. The medium test had asked the same open connection again, and there the ride was still visible.
- **Contract tests** see when two sides understand each other wrongly.
- **The last mistake is seen by nobody.** If the bank does not answer, Rides now waits for ever. All eleven tests are green. Never forget this row of the table.

### How many of each?

Every kind sees something that no other one sees, so you need all of them. But you do not need the same number of each. Take many small tests, some medium ones, and only a few large ones. If you draw this, you get the [test pyramid](https://www.martinfowler.com/bliki/TestPyramid.html).

Do not take the numbers too seriously. A program that calculates a lot needs many small tests. A program that only carries data from one place to another has little to calculate, and needs more medium ones.

### The test that was asleep

When we built in the fifth mistake, *nothing is saved for good*, our large test did not turn red. It did nothing at all. After five minutes, we stopped it.

The reason was in the test itself. At the end, it has to stop the program that it has started. But this line was only reached if nothing went wrong before. So a red test waited for ever. This is the repaired version:

```python
            try:
                yield program.stdout.readline().strip()
            finally:
                program.terminate()
```

We had written this test, we had seen it green, and we had believed it. Nobody had ever seen it red. **So look at every new test once while it is red.** Change the program for a moment, or change the number that you expect.

## [L3] Code: stand-ins, and the book in the middle

### Nobody wants to pay for a test

When a ride ends, the bank takes the money. But your tests end a ride a thousand times a day. So in a test, somebody else must take the place of the bank. In a film, this would be the stunt double. In programming, it is a **test double**, or simply a stand-in.

This only works if the place is free. The class `Desk` does not make its own bank. It gets one from outside, and it says in an agreement what it needs (chapter [5.3](03-design-principles.md)):

```python
class NeedsBank(Protocol):
    def charge(self, card: str, cents: int) -> None: ...
```

Our stand-in keeps to this agreement. It takes no money, but it writes down who had to pay:

```python
class ToyBank:
    """A stand-in for the bank: it takes no money, but it writes down who had to pay."""

    def __init__(self) -> None:
        self.charged: list[tuple[str, int]] = []

    def charge(self, card: str, cents: int) -> None:
        self.charged.append((card, cents))
```

The test ends a ride, and then it reads the notes of the bank:

```python
def test_whoever_has_ordered_pays() -> None:
    shelf, bank = PaperShelf(), ToyBank()
    assert Desk(shelf, bank).finish(7, km=7, hour=14) == 990
    assert bank.charged == [("card of ana", 990)]
    assert shelf.ride_7.cents == 990
```

### Five kinds of stand-ins

Gerard Meszaros has given them [names](https://martinfowler.com/bliki/TestDouble.html) that many people use today:

| Name | On the stage | In a test for Rides |
| --- | --- | --- |
| **Dummy** | Sits in the last row of a crowd, and nobody looks at him | A guest who must have a name, but the name does not matter |
| **Stub** | Reads the lines of somebody else, and does not act | A map that says 5 kilometres, whatever you ask |
| **Spy** | Does the same, and remembers what the others have said to him | `ToyBank` |
| **Mock** | Knows beforehand what must be said to him, and protests at once | A bank that waits for exactly one charge of 990 |
| **Fake** | A kitchen on the stage in which you can really cook an egg | `PaperShelf`, which really keeps a ride |

In everyday language, many people call all of them mocks.

### The one who says yes to everything

You do not have to write every stand-in yourself. Python brings along `Mock()`. It has every method that you could ever call. This is comfortable, and this is the price (`yes.py`):

```text
                                 Mock()                 create_autospec(Bank)
bank.charge('card of ana', 990)  yes                    yes
bank.chrage('card of ana', 990)  yes                    AttributeError
bank.charge('card of ana')       yes                    TypeError
bank.charge(990, 'card of ana')  yes                    yes
```

In the second row, there is a typing mistake. No bank has a method `chrage`. But `Mock()` says yes, and the test is green. The first real guest finds the mistake.

`create_autospec` looks at the real `Bank` first. So it knows which methods there are, and how many arguments they take. If you use this tool, use it like this. But look at the last row, where card and money have changed places. Even now, it says yes. It knows the shape, and not the meaning.

### The stand-in that lies

Do you remember the eighth mistake? The bank hears 990, and not 9.90. Our `ToyBank` wants to hear cents, so all our small tests are green. But the real bank wants to hear euros, as a text. It takes 990 euros from the card of Ana.

In every stand-in, there is a belief: *this is how the other side behaves*. If this belief is wrong, who would tell you?

Do what Lena and the baker had to do. Take one book, and let both sides compare with it. The book of the bank is a small file with an example (`contract/bank.json`):

```json
{
    "example": "9 euros and 90 cents from the card of ana",
    "path": "/charges",
    "body": {"card": "card of ana", "amount": "9.90"},
    "status": 201
}
```

In our contract test, the real class `Bank` talks to a small server that only writes down what it hears. Then we compare its notes with the book:

```python
def test_the_bank_hears_what_its_book_says() -> None:
    book = read("bank.json")
    heard: list[tuple[str, Any]] = []
    with toy_bank(heard) as address:
        Bank(address).charge("card of ana", 990)
    assert heard == [(book["path"], book["body"])]
```

The bank does the same on its side. It sends the example from the book to its own program, and looks whether the answer is 201.

![The two never meet in a test, but both compare with the same book. On the left Rides, on the right the bank, and between them the file bank.json. From both sides, an arrow points to the file. A dashed line above says that the two only meet in real life](images/05-6-the-two-never-meet-in-a.png)

*On the left Rides, on the right the bank, and between them the file bank.json. From both sides, an arrow points to the file. A dashed line above says that the two only meet in real life*

So the two programs never meet in a test, and still you know that they understand each other. This takes about ten milliseconds, and no money.

You know this idea from chapter [5.3](03-design-principles.md). There, everybody who wanted to be a shelf had to pass the same exam. This is also a good exam for a fake: if `PaperShelf` answers the same questions in the same way as the real shelf, you can trust the tests in which it plays.

## [L3] How it works inside: a small pytest

### How does it know?

Take the third example of our game, and try it with the program of the second round. When this test fails, Python only says `AssertionError`. Something is wrong, but what? pytest says more:

```text
E       assert [3, 3, 3] == [4, 3, 3]
```

This is strange. When Python finds out that the two lists are different, both of them are already gone. So how does pytest know them?

### Your test is changed before it runs

In chapter [5.2](02-clean-code.md), a program has read other programs as a tree. A tree can also be changed. Our own small pytest (`runner.py`) does this with every `assert`:

```python
class ShowBothSides(ast.NodeTransformer):
    """`assert a == b` remembers both values, and says them if they are different."""

    def visit_Assert(self, node: ast.Assert) -> ast.Assert:
        if isinstance(node.test, ast.Compare):
            node.test.left = remember("left", node.test.left)
            node.test.comparators = [remember("right", node.test.comparators[0])]
            node.msg = ast.parse("f'{left} and {right}'", mode="eval").body
        return node
```

The helper `remember` puts a value into a variable on its way through. In Python, this is written with `:=`. So you write this line:

```python
    assert split(10, 3) == [4, 3, 3]
```

And Python gets to see this one:

```python
    assert (left := split(10, 3)) == (right := [4, 3, 3]), f'{left} and {right}'
```

Both sides have a name now, and if they are different, they are still there. The real pytest [does the same](https://docs.pytest.org/en/stable/how-to/assert.html), only much more thoroughly. It changes your test files while they are being loaded. But it only does this with test files. An `assert` in a helper file stays as it is, and only says `AssertionError`.

### The rest is a loop

```python
    for name, test in module.items():
        if name.startswith("test_"):
            try:
                test()
            except Exception as problem:  # noqa: BLE001 - the next test must run, too
                problems.append(f"{name}: {type(problem).__name__}: {problem}")
```

It takes every function whose name begins with `test_`, calls it, and collects what goes wrong. You know this from the sturdy bell in chapter [5.4](04-design-patterns.md): when one test crashes, all the others still run. And this is what it says:

```text
test_one_cent_is_left: AssertionError: [3, 3, 3] and [4, 3, 3]
```

All this fits into fewer than fifty lines. The real pytest brings fixtures, plugins and a hundred other things. But there is no magic in it.

## [L3] How it works inside: a machine that looks for counterexamples

### First find one

In the fourth round of our game, Hypothesis found a bill of 2 cents for 3 people. How does it do this? Our own small machine (`search.py`) needs two steps. The first one is simple. It throws dice until a bill breaks the rule:

```python
    dice = random.Random(seed)
    for _ in range(1000):
        case = tuple(map(dice.randint, lowest, highest))
        if not rule(*case):
            return shrink(rule, case, lowest)
    return []
```

With the program of the third round, it finds 8,370 cents for 48 people. This is a counterexample, but not a nice one. Would you see in it what is wrong?

### Then make it smaller

So the second step walks downhill. It takes one of the numbers, and makes it smaller: first as small as possible, then by half of the way, then by a quarter, and so on. If the rule is still broken there, it stays, and begins again. When no smaller bill breaks the rule any more, it has arrived:

```python
def shrink(rule: Callable[..., bool], case: Case, lowest: Case) -> list[Case]:
    """Walks down as long as the rule is still broken, and gives back the whole way."""
    way = [case]
    while found := next((c for c in smaller(way[-1], lowest) if not rule(*c)), None):
        way.append(found)
    return way
```

This is the way that it has walked:

```text
split(8370, 48): the first pays 192, the others 174
split(4185, 48): the first pays 96, the others 87
split(2093, 48): the first pays 72, the others 43
…
split(3, 48): the first pays 3, the others 0
split(2, 48): the first pays 2, the others 0
split(2, 25): the first pays 2, the others 0
…
split(2, 4): the first pays 2, the others 0
split(2, 3): the first pays 2, the others 0
```

This is called **shrinking**. After 18 steps, there is an example that you can check in your head. Two cents, three people, and the first one pays everything. Now you see at once what is wrong.

Does it always arrive? We let our machine search a thousand times. 993 searches ended at this bill. Seven got stuck on the way, for example at 1,343 cents for three people. All smaller bills that it tried there were split fairly. Professional tools know more ways down, and in exercise 9, you can teach ours another one.

### It has read your program

Here is a mistake that is hard to find. The file `late.py` contains the rule for cancelling, but with `<` in place of `<=`. So it is only wrong if somebody cancels after exactly 300 seconds. How long does it take until a random test meets this second?

```text
tries until somebody cancels after exactly 300 seconds (21 searches)
  pure chance: half of them needed 16,799 or more
    the best 2,636, the worst 74,873, 0 within 100
  Hypothesis: half of them needed 193 or more
    the best 11, the worst 755, 7 within 100
```

With pure chance, it takes about 17,000 tries. This is no surprise: it must hit one second out of 3,601, and in the same try, the driver must not be late. But Hypothesis needs about 200. How does it know that 300 is special?

It has read it. Since April 2025, Hypothesis [looks for numbers in your program](https://github.com/HypothesisWorks/hypothesis/blob/v6.170.28/hypothesis/docs/changelog.rst), and uses them from time to time. This is clever. But look at the last number. If you say nothing else, Hypothesis tries a hundred examples, and only 7 of our 21 searches found the mistake within a hundred. So a machine that throws dice does not replace your tests in the corner. **Use dice for what you have not thought of, and write down what you know.**

### The monkey comes back

At the end of chapter [5.4](04-design-patterns.md), a monkey pressed random buttons, and some rides were cancelled and still driving. Hypothesis can play this monkey. You give it the buttons, and one sentence that must always be true (`red/monkey.py`):

```python
class Monkey(RuleBasedStateMachine):
    def __init__(self) -> None:
        super().__init__()
        self.ride = switches.Ride()

    @rule()
    def accept(self) -> None:
        self.ride.accept()
```

The other four buttons look the same. And this is the sentence:

```python
    @invariant()
    def a_cancelled_ride_does_not_drive(self) -> None:
        cancelled, driving = self.ride.cancelled, self.ride.driving
        assert not (cancelled and driving)
```

It is checked after every button. When it breaks, Hypothesis shrinks the whole story, until only the buttons are left that matter:

```text
E       state.accept()
…
E       state.cancel()
…
E       state.start()
```

Accept, cancel, start. The ride is cancelled, and sets off all the same. A sentence that must always be true is called an **invariant**.

This is not a toy. For the car maker Volvo, a team has turned 3,000 pages of rules into such tests. They found [more than 200 problems](https://research.chalmers.se/publication/?id=219899) in programs of several suppliers. And about a hundred problems [were in the rules themselves](https://www.cse.chalmers.se/edu/course.2018/TDA567/Lec2018/GuestLectureJH.pdf).

## [L3] How it works inside: is the prompter awake?

### A program that breaks programs

In the corner, you broke a rule with a pencil, in seven places. This is boring work, so let us leave it to a program. `mutants.py` also reads a program as a tree, and changes one small piece of it at a time:

```python
def change(node: ast.AST) -> bool:
    """Breaks this piece, if it knows how."""
    match node:
        case ast.Constant(value=bool(old)):
            node.value = not old
        case ast.Constant(value=int(old)):
            node.value = old + 1
        case ast.BinOp(op=op) | ast.BoolOp(op=op) if type(op) in SWAPS:
            node.op = SWAPS[type(op)]()  # type: ignore[assignment]
        case ast.Compare(ops=[op]) if type(op) in SWAPS:
            node.ops = [SWAPS[type(op)]()]  # type: ignore[list-item]
        case ast.Expr(value=ast.Call()):  # a line that only calls something is left out
            node.value = ast.Constant(None)
        case _:
            return False
    return True
```

`True` becomes `False`. A number grows by one. In the table `SWAPS`, it says that `+` becomes `-`, `<` becomes `<=`, and `and` becomes `or`. And a line that only calls something is left out.

Each of these broken programs is called a **mutant**. For every mutant, all tests run. If one of them turns red, the mutant has been noticed. (Many people say that it was *killed*.) If all of them stay green, the mutant *survives*, and you have found a mistake of which nobody would tell you.

### Our own tests

Now it gets serious. We have let this program loose on our own last three chapters (`nets.py`). They have 245 tests, and all of them are green:

```text
ch5_2: 45 of 52 mistakes noticed
ch5_3: 41 of 41 mistakes noticed
ch5_4: 19 of 30 mistakes noticed
```

In chapter [5.3](03-design-principles.md), the prompter is wide awake. In chapter [5.4](04-design-patterns.md), he has slept through more than a third. These are three of the mistakes that we would never have heard of:

```text
  invoice.py     NIGHT_ENDS = 6                             6 -> 7       new tests
  week/trips.py  return 325 + 95 * self.km                  95 -> 96     new tests
  week/undo.py   self.undone.clear()                        left out     new tests
```

- **Six in the morning.** In chapter [5.2](02-clean-code.md), 500 invented months were our net, and we were proud of it. But the program that invents these months never takes six o’clock. In all of them, there is not a single ride at this hour. **A random test only sees what its dice can show.**
- **The price of a ride.** In chapter [5.4](04-design-patterns.md), the museum booked a whole day. Our tests checked that a trip costs as much as its parts. But nobody had asked what a part costs.
- **Do it again.** Take a step back, and then do something new. Now the old step must not come back any more. In our program, a single line takes care of this. No test had ever tried it.

We have written five small tests for such holes (in the folder `more`). With them, 49 of 52 and 26 of 30 mistakes are noticed.

### Every page turned, and nobody listening

Is there no simpler way? Many teams look at the **coverage**. This number says how many lines of a program have run during the tests. Python tells you if you ask, and our small tool `lines.py` only has to write it down:

```python
    def note(code: CodeType, line: int) -> object:
        if code.co_filename in seen:
            seen[code.co_filename].add(line)
        return watch.DISABLE  # we want to hear of every line only once
```

Here are both numbers for our three chapters:

![Every line of chapter 5.4 has run, yet 11 of 30 mistakes slipped through. Two bars for each of three chapters: how many lines have run, and how many mistakes were noticed. In 5.2, both are 87 percent, in 5.3 they are 97 and 100, and in 5.4 they are 100 and 63](images/05-7-every-line-of-chapter-5-4.png)

*Two bars for each of three chapters: how many lines have run, and how many mistakes were noticed. In 5.2, both are 87 percent, in 5.3 they are 97 and 100, and in 5.4 they are 100 and 63*

Look at the last one. **Every line has run, and still 11 of 30 mistakes went unnoticed.** The prompter has turned every page of the book, but he has not listened to every word.

So what is coverage good for? It shows you the lines that have *not* run. In such a line, nobody can notice a mistake. This is worth knowing. But if a line has run, this does not mean that anybody has looked at the result.

Researchers have compared [31,000 test suites](https://cs.ubc.ca/~rtholmes/papers/icse_2014_inozemtseva.pdf) for five large programs. If two suites have the same number of tests, coverage says little about which one finds more mistakes. So do not make a high coverage your goal. Your boss would get the number, and not what it was meant for.

### What about the last seven?

Even with the new tests, seven mistakes are left that nobody notices. Should we go on? Look at some of them:

- Four times, a class is no longer `frozen`. This word forbids that somebody changes a ride. Nobody tries to, so nobody notices.
- In the invoice, only rides that cost more than 0 cents get a line. The mutant asks for more than 1 cent. But no ride costs exactly one cent. Both programs always do the same, and no test in the world can tell them apart.

So 100 percent is not the goal here, either. Use the list like the director. Look at every mistake that nobody has noticed, and ask: *do I want to hear of this?*

Google [works like this](https://ar5iv.labs.arxiv.org/html/2103.07189). When somebody changes a program, a tool builds a few mistakes into exactly these lines. It shows those that no test has noticed, but never more than seven for one file. Later, people looked back at 1,502 important bugs. For 70 percent of them, the tool would have shown a mutant in the very change that had brought the bug.

You do not have to build such a tool yourself. For Python, there are mutmut and Cosmic Ray, and for Rust, there is cargo-mutants. And who tests our own breaker? We have let it loose on itself and on `split`: 17 of 19 mistakes were noticed.

## [L3] In practice

### Where do rules come from?

Many people like the idea of a rule for all inputs, and then they cannot think of one. But most rules belong to one of five families. You have met all of them in this guide:

| Family | Ask yourself | An example |
| --- | --- | --- |
| **There and back** | Do I get the old thing again? | Do a step, and take it back (5.4). Lock a letter, and open it again (4.9) |
| **The whole** | What must not get lost? | Together, the parts are the bill |
| **A twin** | Is there another program that should say the same? | The old invoice and the new one (5.2). A slow search that is easy to understand (4.12) |
| **A small change** | If I change the input a little, what must happen to the answer? | A longer ride never costs less (2.11) |
| **Always** | What must never happen? | A cancelled ride does not drive |

And one rule is always there for you: *the program must not crash*. It costs a single line, and it finds a surprising number of mistakes.

### What pytest gives you

| You need | pytest has |
| --- | --- |
| Something prepared for a test | A fixture, such as our `shelf` |
| An empty folder | `tmp_path` |
| A check that an error comes | `with pytest.raises(LookupError, match="there is no ride 8")` |
| Numbers with a decimal point | `pytest.approx(0.05)` |
| What a program has printed | `capsys` |
| Only the tests that were red last time | `pytest --last-failed` |
| One test for many examples | `@pytest.mark.parametrize` |

The last one saves a lot of writing. This test asks all four programs of our game for the examples that they must be able to do:

```python
@pytest.mark.parametrize("number", [1, 2, 3, 4])
def test_every_round_passes_the_examples_so_far(number: int) -> None:
    for bill, parts in EXAMPLES[:number]:
        assert ROUNDS[number - 1](*bill) == parts
```

pytest makes four tests out of it. If one of them is red, you see which one.

### Hand it over

Some functions are hard to test, because they secretly fetch something: the time, a random number, a file, or an answer from the network. In chapter [5.1](01-programming-paradigms.md), such a hidden input let a test pass in Lisbon and fail in Tokyo.

The cure is always the same: **do not let the function fetch it. Hand it over.** Our `price(7, hour=22)` does not look at a clock, so you can test the night at noon. If you need chance, hand over the dice, and `random.Random(5)` always throws the same numbers. In chapter [4.5](../part-04-how-software-works/05-concurrency.md), the program that looks for a driver got its function `ask` from outside. This was the same trick.

### If you must replace something from outside

Sometimes you cannot change the program. Then you can replace one of its functions for the time of a test, with `patch` from Python or with `monkeypatch` from pytest. There is a trap (`patched.py`):

```text
nothing is replaced:                990 cents
service.price.price is replaced:    990 cents
service.desk.price is replaced:       1 cents
```

Why has the second line changed nothing? At the top of `desk.py`, it says `from .price import price`. With this line, the desk gets a label of its own for the function (chapter [2.2](../part-02-programming-and-tools/02-python-for-ml.md)). If you replace the function in `price.py`, the desk does not notice it. **Replace a function where it is used, and not where it comes from.**

If you need this trick often, the program wants to tell you something: the place is not free.

### When somebody finds a mistake

A guest writes that two cents are missing on her bill. What do you do first? Not the repair. First, write a test that shows the mistake, and see it red. Then repair the program, and see it green. From now on, this mistake cannot come back without a warning. This is a regression test.

### What you should not test

- **What others have tested.** You do not have to check whether Python can sort a list.
- **How something is done.** Test what comes out. A test that says *the helper is called exactly once* turns red when somebody tidies up, although nothing is broken. After ten such tests, nobody wants to tidy up any more.
- **The program with the program.** If the test says `325 + 95 * 7`, it has the same idea as the function, and so it has the same mistake. Work it out by hand, and write 990.

### Late in the evening

It is late, and one test is red. It would be so easy to change the number in the test until it is green. Perhaps it is even right, and the mistake is really in the test. But find this out first. The people with the mirror also had two red instruments, and they were sure that the instruments were wrong.

Coding assistants know this temptation, too. If you only say *make the tests green*, they may change the test. More about this in chapter [5.13](13-ai-assisted-software-development.md).

## [L3] Rust: tests next to the code

### Three places for a test

In Rust, you do not have to install anything. `cargo test` is always there, and it looks for tests in three places. Our crate `fair` splits bills, and it uses all three.

**Next to the code.** Small tests stand in the same file as the function, so they can also see what is private:

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn one_cent_is_left() {
        assert_eq!(split(10, 3), [4, 3, 3]);
    }

    #[test]
    #[should_panic(expected = "somebody has to pay")]
    fn nobody_cannot_pay() {
        let _ = split(10, 0);
    }
```

Because of `#[cfg(test)]`, this module only exists while you are testing. It is not a part of the finished program.

**In the folder `tests`.** These tests look at the crate from outside. They only see what is `pub`, like everybody else who uses it. This is the place for medium and large tests.

**In the description.** An example in a comment is a test, too. Above our function, there is this line:

```rust
/// assert_eq!(fair::split(1000, 3), [334, 333, 333]);
```

`cargo test` takes the example out of the comment, compiles it, and runs it. In chapter [5.2](02-clean-code.md), you have seen how comments become old. This one cannot, because then a test turns red.

### A stand-in without typing mistakes

Do you remember `Mock()`, which said yes to a method `chrage`? In Rust, the bank is a trait:

```rust
pub trait Bank {
    fn charge(&mut self, card: &str, cents: u32);
}
```

A stand-in must keep exactly to it. If we make the same typing mistake there, no test turns red. The test does not even come into the world:

```text
error[E0407]: method `chrage` is not a member of trait `Bank`
```

A few lines further down, the compiler asks whether we mean `charge`. And if the trait changes one day, all stand-ins have to change, too. **What the compiler checks, you do not have to test.** But even the compiler does not know whether the bank wants to hear cents or euros. For this, you still need the book.

### The same rule, without a package

The file `search.rs` contains our small machine once more, this time in Rust. With it, the rule for bills fits into two lines:

```rust
    #[test]
    fn every_bill_is_split_fairly() {
        let rule = |cents, people| is_fair(&split(cents, people), cents);
        assert_eq!(search::search(rule, 5), None);
    }
```

For real work, many people take the crate proptest. It is for Rust what Hypothesis is for Python.

### Not some bills, but all of them

Rust is so fast that you can ask another question: why should we throw dice at all? From 0 to 100 euros, there are 10,001 bills. With 1 to 100 people, this makes about a million. So let us simply try them all:

```rust
    for people in 1..=100 {
        for cents in 0..=10_000 {
            assert!(is_fair(&split(cents, people), cents));
            bills += 1;
        }
    }
```

```text
1000100 bills, and all of them are split fairly
```

This took 90 to 133 milliseconds. For these bills, you do not have to hope any more. You know it. **If a world is small enough, visit all of it.**

One more thing is different from Python. `cargo test` runs several tests at the same time. If two of them share a file or a till, they disturb each other from the first day on. This is annoying, and it is healthy.

## [L4] Guarantees and limits

### What green does not say

In 1969, Edsger Dijkstra said a sentence that people still repeat: “[Testing shows the presence, not the absence of bugs](https://en.wikiquote.org/wiki/Edsger_W._Dijkstra).” One red test proves that there is a mistake. A hundred green tests only prove that these hundred examples work.

Is this the end of the story? No. There are three ways to know more.

### Try everything

If there are only a few inputs, you can try all of them. With `split`, a million bills took a tenth of a second. But this world grows quickly:

| What you want to try | How many | Time |
| --- | --- | --- |
| Bills up to 100 euros, for up to 100 people | 1 million | A tenth of a second |
| All bills that fit into 32 bits, for up to 100 people | 430 billion | About 12 hours |
| Any two numbers of 64 bits | 3.4 · 10³⁸ | 10²⁴ years |

The universe has existed for about 10¹⁰ years.

### Think

Sometimes a few lines on paper are worth more than all tests. What does `divmod` promise? It takes the cents apart, so that cents = share · people + rest, and the rest is smaller than the number of people. The program of the last round lets some people pay one cent more: exactly as many people as there are cents in the rest. Together, they pay this:

```math
(\text{share} + 1) \cdot \text{rest} + \text{share} \cdot (\text{people} - \text{rest}) = \text{share} \cdot \text{people} + \text{rest} = \text{cents}
```

Nothing gets lost. This is a **proof**, and it is true for every bill, however large it is.

But a proof has a weakness of its own. It speaks about what you have thought, and not about what stands in the file. If you make a typing mistake, it does not notice. Donald Knuth once warned the readers of a program that he [had only proved it correct, and not tried it](https://courses.cs.washington.edu/courses/cse331/14wi/lec8-testing.pdf). So do both.

### Be content with *rarely*

Most programs are too large for these two ways. Then ask another question: after so many green random tests, how often can the program still be wrong?

Imagine that it is wrong for a small part p of all inputs. A single random test misses this part with the probability 1 − p. That n tests all miss it has the probability (1 − p)ⁿ. If this is less than 5 percent, you would need a lot of luck to see only green. From this follows a rule that is easy to remember: **after n green random tests, the program is wrong for at most 3/n of all inputs.** You can be 95 percent sure of it. After 1,000 green tests, these are 3 of 1,000 inputs. The program `green.py` compares this rule with the exact number:

```text
green tests   still possible   rule: 3 / tests
         10         25.8866%          30.0000%
        100          2.9513%           3.0000%
      1,000          0.2991%           0.3000%
     10,000          0.0300%           0.0300%
    100,000          0.0030%           0.0030%
```

But read the small print:

- **It speaks about the inputs that your dice throw.** In chapter [5.2](02-clean-code.md), our dice never threw six o’clock. After 500 green months, we knew a lot about the day, and nothing about six in the morning.
- **Rarely is not never.** If a program is wrong for 3 of 10,000 inputs, and Rides has a million rides, this makes 300 angry guests.

### Few tests for many switches

A guest can order a ride by day or by night, to the city, the airport or the harbour, with a card, in cash, with a voucher or by invoice, and so on. In `pairs.py`, there are ten such questions. Together, this makes 51,840 different orders. Which of them do you test?

The American institute NIST has looked at real failures, and has asked how many things had to come together. Most of the time, it was [only one or two](https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software/combinatorial-methods-in-testing/interactions-involved-in-software-failures). In medical devices, one was enough for 66 percent of the failures, and two for 97 percent. In a web browser, it was [29 and 76 percent](https://csrc.nist.rip/groups/SNS/acts/ftfi.html).

So it is a good beginning if every **pair** of choices comes up at least once: a voucher at night, a child seat to the airport, and so on. There are 428 such pairs. But a single order contains 45 of them at once, because it answers all ten questions. So a few orders are enough:

```text
all orders:          51,840
pairs of choices:    428
tests for all pairs: 23
```

This is called **pairwise testing**. The program puts together one order after the other, and always takes the choices that bring the most new pairs. To be honest, 23 random orders already meet 88 percent of the pairs. The careful choice brings the rest.

### A mistake that nobody can notice

Could a program tell us exactly where our tests have holes? `mutants.py` makes a list of all mutants that nobody has noticed. But some of them cannot be noticed at all, such as *more than 1 cent* in place of *more than 0 cents*. They are written in another way, and they always do the same. Such a mutant is called **equivalent**.

It would be nice if the tool could leave them out by itself. But this is impossible in general. In chapter [4.2](../part-04-how-software-works/02-how-a-computer-runs-a-program.md), you have read that no program can decide for all others whether they will ever stop. It is the same with the question whether two programs always do the same. So in the end, a human being has to look at the list.

### What do we really know?

There are studies about testing, and they are worth a look:

- **Rules are strong.** In 40 Python projects, one property-based test found [about 50 times as many mutants](https://2025.splashcon.org/details/OOPSLA/102) as an average unit test.
- **Test first: fewer mistakes, and more time.** Four teams at Microsoft and IBM had [40 to 90 percent fewer mistakes](https://doi.org/10.1007/s10664-008-9062-z) before the release. At first, they needed 15 to 35 percent more time.
- **But perhaps the order is not the reason.** Another study has taken this way of working apart. [Small and steady steps](https://arxiv.org/abs/1611.05994) had helped. Whether the test or the program came first made no important difference.

So the game of Lena and Fatma is not a religion. Work in small steps, look at every test while it is red, and you already have most of what it can give you.

## [L5] At scale and in production

### When a test lies

Some tests are green today and red tomorrow, and nobody has changed anything. They are called **flaky**. One flaky test is annoying. A thousand of them are a disaster.

Imagine that each of your tests lies only once in a thousand runs. This sounds harmless. But how often is the whole run red?

![With a thousand tests, a small lie becomes a daily false alarm. Three curves over the number of tests. If a test lies once in 1,000 runs, 63 percent of all runs with 1,000 tests are red, and with 10,000 tests, all of them](images/05-8-with-a-thousand-tests-a-small.png)

*Three curves over the number of tests. If a test lies once in 1,000 runs, 63 percent of all runs with 1,000 tests are red, and with 10,000 tests, all of them*

With 100 tests, nearly every tenth run is a false alarm. With 1,000 tests, it is 63 percent of all runs. With 10,000 tests, every run is red, and red does not mean anything any more. Now you have built the two instruments of the telescope: they warn you, and nobody believes them.

This happens to the best. In 2016, Google wrote that [1.5 percent of all test results](https://testing.googleblog.com/search/label/John%20Micco) were flaky, and that nearly 16 percent of the tests were a little flaky.

### Why not try again?

Many teams let a red test try again, up to three times. The false alarms disappear. But look at the other side. Imagine a real mistake that only shows in one of ten runs, because two threads must meet at the wrong moment (chapter [4.5](../part-04-how-software-works/05-concurrency.md)). Without a second try, every tenth run tells you about it. With three tries, only one run in a thousand does.

**Trying again silences the false alarm, and the true one as well.** If you must do it, write down every second try, and repair the worst tests first.

### Do not sleep, but wait

Researchers have looked at flaky tests [in 51 projects](https://huang.isis.vanderbilt.edu/cs8395/paper/flakytest.pdf). The most common reason was a test that did not wait properly until something had happened ([45 percent](https://arxiv.org/pdf/1906.00673)). After this came threads (20 percent), and tests that depend on their order (12 percent).

Here is the most common one in a kitchen. A pizza is not always ready after the same time. One test sleeps, and the other one waits (`patient.py`):

```python
def sleeps(ready: Callable[[], bool]) -> bool:
    time.sleep(0.15)  # this has always been enough so far
    return ready()


def waits(ready: Callable[[], bool], seconds: float = 5) -> bool:
    end = time.monotonic() + seconds
    while not ready() and time.monotonic() < end:
        time.sleep(0.005)
    return ready()
```

```text
sleeps  red in  7 of 40 runs, 6.2 seconds
waits   red in  0 of 40 runs, 3.3 seconds
```

The patient test was never wrong, and it was nearly twice as fast, because it goes on as soon as the pizza is there. It only needs the full five seconds when something is really broken.

### Which tests does a change need?

You have 10,000 tests, and you have changed one file. Must all of them run? Python can tell you which test walks through which file. For this, our tool `chosen.py` writes down the visitors of every file:

```python
    def note(self, code: CodeType, _: int) -> object:
        file = Path(code.co_filename)
        if file.is_relative_to(self.folder) and not file.name.startswith("test_"):
            self.visitors[str(file.relative_to(self.folder))].add(self.test)
        return watch.DISABLE  # once for every test is enough
```

These are the footprints in our last three chapters:

```text
chapter 5.2
15 files, and on average 4.5 of 39 tests for one of them
chapter 5.3
30 files, and on average 48.2 of 123 tests for one of them
chapter 5.4
66 files, and on average 2.2 of 83 tests for one of them
```

In chapter [5.4](04-design-patterns.md), a change in one file concerns about 2 of 83 tests. In chapter [5.3](03-design-principles.md), it is more than a third, because a hundred of the tests walk through the whole office. This is one more advantage of small tests: they leave few footprints.

Many large companies work like this. After every change, they run the tests that it needs, and during the night all of them. The night is necessary, because footprints do not show everything. A new file has no visitors yet, and a changed setting leaves no trace.

### Two teams, one book

The app for the guests is made by another team. It also has a book, `contract/app.json`. This time, the others have written it, and not we. It says what the app sends, and what it needs in the answer. Our test plays every example to our own server:

```python
@pytest.mark.parametrize("book", read("app.json"), ids=lambda book: book["example"])
def test_the_app_gets_what_its_book_says(book: Any, tmp_path: Path) -> None:
    shelf = Shelf(tmp_path / "rides.db")
    shelf.order("ana", "card of ana")
    status, words = answer(shelf, Desk(shelf, ToyBank()), book["path"], book["body"])
    assert status == book["status"]
    assert shape(words) == shape(book["answer"])
```

The helper `shape` only compares names and kinds. There must be something called `cents`, and it must be a whole number. Its value may change. Otherwise, the book would be wrong whenever Maya changes a price.

In 2006, Ian Robinson gave this idea the name [consumer-driven contracts](https://www.martinfowler.com/articles/consumerDrivenContracts.html). Whoever uses a service says what he needs from it. This changes the conversation between teams. You do not ask *may I change this field?*, and wait two weeks for an answer. You try it, and the books of all the others tell you in a second. A well-known tool for this is [Pact](https://docs.pact.io/). You will read more about it in chapters [5.10](10-api-design.md) and 6.15.

### The first night is a test, too

On the first night, something always happens that no rehearsal has shown. Ten thousand guests come at the same time. Somebody has a telephone from 2016. The bank does not answer, and nobody had noticed our tenth mistake. So large services go on testing while real guests are using them:

- **A few guests first.** The new version gets one percent of the requests. If there are more errors than usual, it goes back at once (chapter 9.8).
- **Both at the same time.** The old and the new program get the same request. The guest sees the old answer, and the new one is only compared with it. You know this idea: it is a twin, with real data.
- **A pretend guest.** Every minute, a robot orders a ride, and cancels it. If this fails, somebody’s telephone rings (chapter 9.9).

This does not replace the rehearsals. It is for everything that a rehearsal cannot show.

### Tests are not free

Every test is a program, too. Somebody has to read it, change it and keep it fast. So clean up from time to time. Delete tests that say the same as ten others. Repair or delete the ones that nobody believes. And look at those that only turn red when somebody tidies up.

How do you know whether a test has earned its place? Ask our question once more: if this were wrong, who would tell me? If the answer is *only this test*, keep it.

## Summary

- A test is a prompter. It is silent while everything is right, and it tells you at once when something is not.
- Ask of every line: if this were wrong, who would tell me?
- An example is a point. Put it at a border, and always put one on each side.
- A rule covers the whole area. You do not need the right answer for it. *Together, the parts are the whole* is enough.
- Work in small steps: a red test, a small change, green, clean up. And look at every new test once while it is red.
- Small tests are fast, and they point at the place. Medium tests see what does not fit together. Large tests see the whole, and say little about the reason. Take many, some, and a few.
- A stand-in takes the place of the outside world. But in every stand-in, there is a belief. Let both sides compare it with the same book.
- Dice find what you have not thought of. But they only show what they can throw, so write down what you know.
- Break your program on purpose. Coverage tells you which lines have never run. Mutants tell you whether anybody was listening.
- Green does not prove that there is no mistake. If the world is small, visit all of it. If you can, prove it. Otherwise, remember 3 / n.
- A test that lies is worse than no test. Do not sleep, but wait. And do not silence a red test before you know who is right.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Unit, integration and end-to-end test** | A test for one piece, for several pieces together, and for the whole program from outside |
| **Fixture** | Prepares something that a test needs |
| **Regression test** | Makes sure that an old mistake does not come back |
| **Test-driven development (TDD)** | First a red test, then the program that makes it green, then clean up |
| **Property-based test** | A rule for all inputs, and a machine that looks for one that breaks it |
| **Shrinking** | Makes a counterexample smaller until you can see what is wrong |
| **Invariant** | A sentence that must always be true |
| **Test double** | A stand-in for a real part, only for tests: dummy, stub, spy, mock or fake |
| **Contract test** | Both sides compare with the same book |
| **Mutant** | A program with one small mistake, built in on purpose |
| **Mutation testing** | Looks whether the tests notice the mutants |
| **Equivalent mutant** | Written differently, but it always does the same |
| **Coverage** | How many lines have run during the tests |
| **Pairwise testing** | Every pair of choices comes up at least once |
| **Flaky test** | Green today and red tomorrow, although nobody has changed anything |

## Exercises

1. **L2.** Small, medium, large, or a contract test? (a) You call `price(7, 14)`, and look at the number. (b) A robot opens the app, orders a ride and pays for it. (c) The shelf writes a ride into a database, and reads it again. (d) Your class writes to a map company, and you compare the letter with the example in their book.
2. **L2.** Children under six travel for free if a parent is with them: `return age < 6 and with_parent`. There are three small ways to break this line. Find one test that notices all three. Why is this one test still not enough?
3. **L2.** A function `night(hour)` has two tests: at 23 o’clock, it is night, and at 12 o’clock, it is not. Be as lazy as Fatma. Which program passes both tests? Which tests do you write next?
4. **L2.** The `History` of chapter [5.4](04-design-patterns.md) can do steps, take them back, and do them again. Write down three rules that must always be true.
5. **L2.** What is wrong with this test? `def test_1(): assert price(7, 14) == 325 + 95 * 7`. There are two things.
6. **L2.** Look at the picture with the ten mistakes. Which of them would nobody notice if there were only small tests? And what would be missing if there were only large ones?
7. **L2.** What does our Python program do for `split(10, 0)`? What should it do, and whom do you ask? Write the test.
8. **L3.** The large car comes for more than four guests or for more than five bags: `return guests > 4 or bags > 5`. There are five mutants. Which three tests notice all of them?
9. **L3.** Our machine in `search.py` gets stuck in 7 of 1,000 searches. Teach it another way down.
10. **L3.** Dummy, stub, spy or fake? (a) A clock that always says ten past two. (b) A post office that sends nothing, but shows you all letters. (c) `None` in the place of a printer that nobody uses in this test. (d) A small database that only lives in memory.
11. **L3.** A function sends an invoice on the last day of the month. Inside, it asks `datetime.now()`. How do you test it?
12. **L4.** 300 random tests are green. What can you say now, and what can you not say?
13. **L4.** There is a rule with 4, 100 and 400 for leap years. How would you test your own `is_leap(year)`?
14. **L4.** In the rule for bills, somebody writes `max(parts) - min(parts) < 2` in place of `<= 1`. Which test notices this?
15. **L5.** You have 2,000 tests, and each of them lies once in 10,000 runs. How many runs are red without a reason? There are 50 runs a day. And how rarely may a test lie if you want only 1 percent of false alarms?
16. **L5.** You have 4,000 small tests with 0.2 milliseconds each, 300 medium ones with 4 milliseconds, and 60 large ones with 2 seconds. How long do they take one after the other? Which of them do you run when?

### Answer sketches

1. (a) Small. (b) Large. (c) Medium. (d) A contract test.
2. A child of six with a parent has to pay. If 6 becomes 7, `<` becomes `<=`, or `and` becomes `or`, this child travels for free, and the test is red. But the program `return False` would also pass. Mutants are only small mistakes. You also need a child of five with a parent, and one without.
3. `return hour == 23`, or `return hour > 12`. Next come the borders: 21 and 22, and then 5 and 6.
4. After a step and a step back, the plan is as before. After a step back and the same step again, it is also as before. After a new step, there is nothing to do again.
5. The name says nothing. And the test has the same idea as the program, so it also has the same mistakes. Work it out by hand, and write 990.
6. With only small tests, six would be missing: every ride gets this price, nothing is saved, another name, the unknown ride, 990 euros, and the swapped arguments. With only large ones, it would be four: the night, the wrong card, every ride gets this price, and 990 euros. And they would need about 500 times as long.
7. Python says `ZeroDivisionError`, because of `divmod`. Ask Maya what a bill without people means. Probably, somebody has made a mistake before. So a clear message is good: `with pytest.raises(ValueError, match="somebody has to pay")`. Our Rust version already does this in its own way.
8. Go into the corner: 4 guests with 5 bags (no), 5 guests with 4 bags (yes), and 3 guests with 6 bags (yes).
9. When no smaller bill is wrong any more, try 30 random smaller ones. Then 999 of 1,000 searches arrive (`exercises.py`).
10. (a) A stub. (b) A spy. (c) A dummy. (d) A fake.
11. Do not let it ask. Hand over the day. Then test the borders: January 30 and 31, February 28 in a normal year and in a leap year, and December 31.
12. You can be 95 percent sure that the program is wrong for less than 1 percent of the inputs, as your dice throw them. You cannot say that there is no mistake.
13. The world is small, so visit all of it. Compare your function with `calendar.isleap` for all years from 1 to 9999. This is a twin, and it only takes a moment.
14. None. The parts are whole numbers, so *less than 2* is the same as *at most 1*. This is an equivalent mutant.
15. 18.1 percent of the runs, and so about nine false alarms a day. For 1 percent, a test may lie only once in about 200,000 runs.
16. 0.8 seconds, 1.2 seconds, and two minutes. Run the small and the medium ones after every change, on your own computer. Run the large ones before your change reaches the others, spread over several computers.

## Interview questions

- **L2. What is the difference between a unit test, an integration test and an end-to-end test?** A unit test looks at one function or class, without anything around it. It is fast, and it points at the place. An integration test checks whether several parts work together, for example our code and a real database. An end-to-end test uses the whole program from outside. It sees the most, but it is slow, and it does not tell you where the mistake is.
- **L2. What makes a good test?** It is fast, it does not depend on other tests, it always gives the same answer, and its name says what should be true. And somebody has seen it red.
- **L2. Which inputs do you test first?** One ordinary case, then the borders with the last value on one side and the first one on the other side, then inputs that make no sense. Mistakes such as `<` in place of `<=` can only be seen at a border.
- **L2. What is test-driven development?** I write a small test for one thing that the program cannot do yet, and I see it red. Then I write just enough to make it green, and then I clean up. Studies suggest that the small and steady steps are what helps most.
- **L2. A guest finds a mistake. What do you do first?** I write a test that shows the mistake. When it is red, I have understood the problem. Then I repair the program, and the test stays, so that the mistake cannot come back.
- **L3. What is the difference between a stub, a spy and a mock?** A stub gives answers that were prepared. A spy also remembers how it was called, and the test looks at this afterwards. A mock knows beforehand which calls must come, and fails if they do not.
- **L3. What is the danger of test doubles?** They contain what I believe about the other side. If I am wrong, all tests are green, and the real thing fails. So the stand-in and the real part should pass the same tests, or both sides should compare with a contract. A plain `Mock()` even accepts methods that do not exist.
- **L3. What is property-based testing?** I do not write examples, but a rule that must hold for all inputs, and a tool looks for an input that breaks it. Good rules are: there and back gives the old value, nothing gets lost, two programs give the same answer. When the tool finds a counterexample, it makes it as small as possible.
- **L3. Your team has 100 percent coverage. What does this tell you?** Every line has run during the tests. It does not tell me whether anybody has checked the results. In our own code, all lines had run, and still 11 of 30 built-in mistakes were not noticed.
- **L3. What is mutation testing?** A tool builds small mistakes into the program, one at a time, and runs the tests. If no test turns red, I have found a hole. I do not try to reach 100 percent, but I look at the list and decide what matters.
- **L3. How do you test code that depends on the time or on chance?** I do not let the function ask for them. It gets the time or the random generator as an argument. Then the test can choose any moment, and it always throws the same dice.
- **L4. Can tests prove that a program is right?** Only if I can try all inputs. Otherwise, they only show that my examples work. After n random tests without a failure, I can say with 95 percent confidence that it fails for at most 3/n of all inputs, as my generator makes them. For more, I need a proof.
- **L4. A form has ten options, and there are 50,000 combinations. What do you test?** I begin with pairwise testing: every pair of values must come up at least once. Studies show that most failures need only one or two conditions, and for all pairs, a few dozen tests are usually enough.
- **L4. Why can no tool tell you exactly which mutants are worth a test?** Some mutants always do the same as the original. Whether two programs always do the same cannot be decided in general. So a person has to look at the ones that are left.
- **L5. What do you do about flaky tests?** First I look for the reason. Usually, the test does not wait properly, or it shares something with another test. I do not simply run it again, because this also hides real mistakes that show only sometimes. If I cannot repair it soon, I take it out of the way, and write down who will do it.
- **L5. What is a consumer-driven contract?** The team that uses a service writes down what it sends, and what it needs in the answer. The team that offers the service runs these examples before every release. So both can change their programs without a large common test environment.
- **L5. Your tests take an hour. What do you do?** I measure first which ones need the time. Then I replace large tests by small ones where they say the same, run tests at the same time, and run only the ones that a change concerns. During the night, all of them run.

## Further reading

- **L2.** [Canon TDD](https://newsletter.kentbeck.com/p/canon-tdd) by Kent Beck, 2023. One page. Whoever wants to argue about TDD should first read what it is.
- **L2–L3.** [Just Say No to More End-to-End Tests](https://testing.googleblog.com/2015/04/just-say-no-to-more-end-to-end-tests.html) by Mike Wacker, 2015. Read the comments, too, because many of them disagree.
- **L3.** [Hypothesis](https://hypothesis.readthedocs.io/) for Python. The first pages are enough to begin.
- **L3.** [Experiences with QuickCheck: Testing the Hard Stuff and Staying Sane](https://research.chalmers.se/en/publication/232550) by John Hughes, 2016, one of the two inventors of property-based testing. It is as funny as its title.
- **L3.** [Fast tests for slow services: why you should use verified fakes](https://pythonspeed.com/articles/verified-fakes/) by Itamar Turner-Trauring. How to make sure that a stand-in does not lie.
- **L4.** [“Testing can show the presence of bugs but not the absence”](https://buttondown.com/hillelwayne/archive/testing-can-show-the-presence-of-bugs-but-not-the) by Hillel Wayne. What Dijkstra has really said, and what follows from it.
- **L4.** [Coverage Is Not Strongly Correlated with Test Suite Effectiveness](https://cs.ubc.ca/~rtholmes/papers/icse_2014_inozemtseva.pdf) by Laura Inozemtseva and Reid Holmes, 2014.
- **L5.** [Does mutation testing improve testing practices?](https://arxiv.org/abs/2103.07189) by Goran Petrović and others, 2021. How Google shows mutants to its programmers.
- **L5.** [Consumer-Driven Contracts](https://www.martinfowler.com/articles/consumerDrivenContracts.html) by Ian Robinson, 2006.
- **For everybody.** [The report about the mirror](https://ntrs.nasa.gov/citations/19910003124), 1990. The summary at the beginning is short, and you will recognise a lot.

Now you have a net, and you even know where its holes are. But nobody makes a net in order to look at it. It is there so that somebody can jump.

In the cellar of Rides runs a program that nobody has touched for nine years. It has no tests. The colleague who wrote it has left, and it earns money every day. Next week, it has to change. How do you change a program that you do not understand, and that nobody dares to touch? This is the next chapter: refactoring and legacy code (5.6).

---

[Contents](../README.md) · [Part V](README.md) · [← 5.4 Design patterns](04-design-patterns.md) · [5.6 Refactoring and legacy code →](06-refactoring-and-legacy-code.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
