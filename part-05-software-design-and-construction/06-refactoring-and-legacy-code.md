# 5.6 Refactoring and legacy code

[Contents](../README.md) · [Part V](README.md) · [← 5.5 Testing software](05-testing-software.md) · [5.7 Domain-driven design →](07-domain-driven-design.md) · [Code](code/)

In 1930, the telephone company of Indianapolis needed a larger building. The old one stood exactly where the new one had to go. So the plan was [to pull it down](https://en.wikipedia.org/wiki/AT%26T_Building_%28Indianapolis%29). But in this house, all the telephone lines came together. Without it, there would have been no calls for a while.

An architect had another idea. **They moved the house.** It had [eight storeys](https://historyfacts.com/?p=8417), and it weighed 10,000 tonnes. First, it went 16 metres to the south, then it made a quarter turn, and then it went 30 metres to the west. Inside, [600 people](https://www.archdaily.com/973183/the-building-that-moved-how-did-they-move-an-11000-ton-telephone-exchange-without-suspending-its-operations) went on working. The pipes and cables had been made [longer and flexible](https://www.amusingplanet.com/2019/10/an-incredible-move-indiana-bell.html?m=1), and a wooden sidewalk moved along with the door.

![The house moved for a month, and nobody inside had to stop working. Four views from above. The house stands in its old place, moves to the south, makes a quarter turn, and moves to the west. A dashed line shows where it was one step before](images/06-1-the-house-moved-for-a-month.png)

*Four views from above. The house stands in its old place, moves to the south, makes a quarter turn, and moves to the west. A dashed line shows where it was one step before*

How do you move a house in which people are working? One centimetre at a time. This is how far it went [with every stroke of the jacks](https://also.kottke.org/19/11/the-indiana-bell-moved-a-functioning-building-in-1930). And after every centimetre, it was a house in which you could make a call.

This chapter does the same with programs. You will change a program while it goes on with its work, in small steps, and after every single one, everything still works. This is called **refactoring**. Then you will go down into a cellar, to a program that nobody has touched for nine years. One question will come back in every section: ***if you had to stop right now, would everything still work?***

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself, formal setup, by hand, code | Recognise code that smells, write down what an old program does, and change it in small and safe steps |
| L3 | + How it works inside, code that you did not write, in practice, Rust | Find out why a strange line is there, get a locked program into a test, and leave the boring steps to a tool |
| L4 | + Guarantees and limits, a whole system | Say what *the same* means, choose the size of your steps, know what to leave alone, and replace a large program while it is running |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Functions, classes and files | L2 |
| [5.2 Clean code](02-clean-code.md) | Names, small functions, and labels that lie | L2 |
| [5.3 Design principles](03-design-principles.md) | One truth in one place | L2 |
| [5.5 Testing software](05-testing-software.md) | Invented nights as a net, and mistakes that we build in | L2 |
| [0.9 Your workstation](../part-00-orientation/09-your-workstation.md) | Git, and what a commit is | L2 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Functions, enums and the messages of the compiler | L3 |
| [1.7 Probability](../part-01-mathematical-foundations/07-probability.md) | One mistake in a hundred lines | L4 |

The programs were run with Python 3.15.2, pytest 9.2.0, Rust 1.100.1 and Git 2.43.0 on Linux, on a virtual machine with two cores. Only the times depend on the machine. With the same versions, you get all other numbers exactly as they stand here.

## [L2] The big idea

### Three hold, one moves

On Thursdays, Lena goes climbing. Tiago stands below, and holds her rope. In the first lesson, she learned a single rule: *three hold, one moves*. One hand looks for a new hold. Meanwhile, the other hand and both feet stay where they are. If the new hold is wet, nothing has happened. The hand goes back.

![Three hold, one moves. Whoever jumps holds nothing for a moment. Three climbers. The first one moves a hand and holds on with three limbs, the second one moves a foot, and the third one jumps and holds nothing. A rope runs through a hook to the first two](images/06-2-three-hold-one-moves-whoever-jumps.png)

*Three climbers. The first one moves a hand and holds on with three limbs, the second one moves a foot, and the third one jumps and holds nothing. A rope runs through a hook to the first two*

**Refactoring** works in the same way. You change how a program is built, and not what it does. You take one small step at a time. After every step, you look whether everything still holds. If it does not, you go back by one step.

| On the wall | In a program |
| --- | --- |
| One hand moves, and three limbs hold | One small change, and everything else stays as it is |
| Tiago, who holds the rope | The tests (chapter [5.5](05-testing-software.md)) |
| A hook in the wall that carries the rope | A commit in Git. If you fall, you only fall back to the last one |
| Climbing without a rope | Changing an old program without tests |
| A jump, and both hands let go | Throwing the program away, and writing it anew |

A jump looks great. Sometimes it is even the only way. But for a moment, nothing holds you. With a program, this moment can last for years, as you will see in level L4.

### Two hats

Whoever works on a program does one of two things. Think of **two hats**:

- With the first hat, you tidy up. Not a single answer of the program may change.
- With the second hat, you teach the program something new. Now an answer must change, and a new test says which one.

Kent Beck, who has made this picture popular, says that you should [never wear both hats at once](https://medium.com/@kentbeck_7670/bs-changes-e574bc396aaa). This sounds like a small thing, but it is the secret of the whole chapter. As long as you wear the first hat, every answer that changes is a mistake. You do not have to think about it. A machine can watch over it.

And what if the new thing does not fit in? For this, he has [a second piece of advice](https://tidyfirst.substack.com/p/tidy-first-example): first make the change easy, and then make the easy change. He adds a warning. The first part may be hard.

## [L2] See for yourself

### In the cellar

Under the office of Rides, there is a cellar. In a corner stands a grey computer with a yellow note: *Do not switch off!* Every night at three o’clock, it wakes up. It reads the rides of the day, works out what every driver gets, and writes a list for the bank. Without this computer, no driver gets any money.

Tomás wrote the program nine years ago. Today he has a surf school in Brazil, and since then, nobody has touched it. This is all of it (`cellar/night.py`). Take your time, and read it once:

```python
# night.py - runs every night at 3:00. DO NOT TOUCH! (T.)
import datetime
import os


def go(p):
    d = {}
    f = open(os.path.join(p, "rides.txt"))
    for l in f:
        x = l.strip().split(";")
        if len(x) == 3:
            if x[0] not in d:
                d[x[0]] = [0, 0, 0]
            if x[1] == "card":
                if x[0] == "17":
                    b = 0
                else:
                    b = int(int(x[2]) * 0.2)
                d[x[0]][0] = d[x[0]][0] + int(x[2]) - b
                d[x[0]][2] = d[x[0]][2] + 1
            elif x[1] == "cash":
                if x[0] == "17":
                    b = 0
                else:
                    b = int(int(x[2]) * 0.2)
                d[x[0]][1] = d[x[0]][1] + b
                d[x[0]][2] = d[x[0]][2] + 1
    f.close()
    t = 0
    s = ""
    for k in sorted(d):
        m = d[k][0] - d[k][1]
        if d[k][2] > 9:
            m = m + 500
        if datetime.date.today().weekday() == 6:  # more on Sundays
            m = m + int(m * 0.1)
        if m > 0:
            s = s + k + ";" + str(m) + "\n"
            t = t + m
        if m < 0:
            g = open(os.path.join(p, "debts.txt"), "a")
            g.write(k + ";" + str(-m) + "\n")
            g.close()
    s = s + "SUM;" + str(t) + "\n"
    f = open(os.path.join(p, "bank.txt"), "w")
    f.write(s)
    f.close()
```

Do not worry if you are lost. Everybody is. A very small night helps more than a third look at the code (`look.py`):

```text
rides.txt:  4;card;1240  4;cash;800  17;card;1560  8;cash;1000
bank.txt:  17;1560  4;832  SUM;2392
debts.txt:  8;200
```

Every ride has the number of the driver, the way in which the guest has paid, and the price in cents. Take driver 4. For the first ride, Rides has got 12.40 euros by card, and keeps 20 percent, so he gets 9.92 euros. For the second one, he has the 8 euros in his pocket already, and owes 1.60 euros. This makes 8.32 euros. Driver 8 has only driven for cash, so he owes 2 euros.

### Next week, it must change

Maya has promised something: from January 1 on, whoever drives an electric car pays 15 percent, and not 20. Three drivers have such a car. Where would you change the program?

If you look for `0.2`, you find it twice. Whoever changes only the first place gets no error and no warning. But in a month like November, these three drivers would lose 33.93 euros (`cost.py`).

And there is a strange line, which also stands there twice: `if x[0] == "17"`. The driver with this number pays no fee at all. Is this an old mistake? A test that somebody has forgotten? **Would you delete it?** Remember your answer until level L3.

### An hour is enough

“Fifty lines!”, says Oscar. “Why do you want to repair this? I will write it anew in an hour.”

In the office, there is a sheet of paper for the drivers:

*You keep 80 percent of every ride. If the guest has paid in cash, you owe us our 20 percent. Whoever has ten rides on a day gets 5 euros extra. On Sundays, there is 10 percent more.*

After an hour, Oscar is ready. His program (`paper.py`) is short, the names are good, and it does exactly what the sheet says. Then Lena lets both programs work out the thirty nights of November:

```text
November: 12,480.91 euros for the drivers
sheet of paper: 145 of 211 amounts are wrong
  too much:    1,639.95 euros
  too little:    178.94 euros
```

Not a single night is the same. And Oscar has not made one mistake! He has done what stands on the sheet. But the old program knows seven things that stand on no paper, and nobody remembers them. In this chapter, you will find them one after the other.

**Old code is often ugly. But it is also the only one that knows everything.**

## [L2] Formal setup

### The words

| Word | Meaning |
| --- | --- |
| **Refactoring** | Changing how a program is built, without changing what it does |
| **Behaviour** | Everything that somebody outside can notice: answers, files, error messages |
| **Legacy code** | Old code that you need, and that you do not dare to touch |
| **Characterization test** | A test that writes down what a program does today, right or wrong |
| **Seam** | A place where you can make a program do something else, without changing the code there |
| **Code smell** | A sign on the surface. Something deeper may be wrong |

Michael Feathers has written the best-known book about old code, and he needs no years to define it. For him, legacy code is simply [code without tests](https://www.oreilly.com/library/view/agile-technical-practices/9781838980849/B15215_09_Final_SZ.xhtml). So a program can be legacy code on the day on which it is written.

### How does code smell?

The word comes from a grandmother. [*If it stinks, change it*](https://www.informit.com/articles/article.aspx?p=2952392), she said, and she was talking about babies. Her grandson was Kent Beck. When he and Martin Fowler collected the signs of bad code, they put her sentence at the top of the list.

A smell is not a mistake. The program in the cellar works every night. A smell only says: *look here*. These are the ones that you can find in the cellar:

| Smell | In the cellar | What helps |
| --- | --- | --- |
| Names that say nothing | `d`, `x`, `b`, `m` | Names (chapter [5.2](02-clean-code.md)) |
| One function for everything | `go` reads, calculates and writes | Cut out pieces, and name them |
| The same thing twice | The fee, once for cards and once for cash | One function for both |
| Numbers without a name | `0.2`, `500`, `6` | Constants that say what they are |
| A list that is really a thing | `d[k][2]`. What was the third one again? | A small class with three names |
| Stairs | Three `if` inside of each other | Leave early |
| A hidden input | It asks the calendar itself | Hand over the day |
| A comment that lies | *more on Sundays*, as you will see | Tell the truth, or delete it |

And these four are common elsewhere:

| Smell | What helps |
| --- | --- |
| One wish, and you have to open ten files (chapter [5.3](03-design-principles.md)) | Put together what changes together |
| A function that only works with the data of another class | Move it there |
| Seven arguments, and three of them always travel together | Make one thing out of the three |
| Code that nobody calls | Delete it. Git remembers it |

## [L2] Worked example by hand

### The same, or not the same?

With the first hat, no answer may change. So you must be able to say when two lines are the same. This is harder than it sounds. Here are seven changes that somebody would like to make in the cellar. Take a pencil. For each of them, look for a number for which the old and the new line do not agree.

|  | Before | After |
| --- | --- | --- |
| 1 | `if rides > 9` | `if rides >= 10` |
| 2 | `if m > 0: …`, and then `if m < 0: …` | `if m > 0: …`, and then `else: …` |
| 3 | `fee(a) + fee(b)` | `fee(a + b)` |
| 4 | First 5 euros more, then 10 percent | First 10 percent more, then 5 euros |
| 5 | Sort the drivers as texts | Sort them as numbers |
| 6 | `int(cents * 0.2)` | `cents // 5` |
| 7 | `int(m * 0.1)` | `m // 10` |

(`fee` takes 20 percent, and cuts off everything that is less than a cent.)

### The answers

1. **The same.** There is no whole number between 9 and 10.
2. **Not the same.** Take 0. The old program writes nothing at all. The new one writes a debt of 0 cents.
3. **Not the same.** Take 1 cent and 4 cents. Each fee is 0. But 5 cents together have a fee of 1 cent.
4. **Not the same.** Take somebody who has 0 euros. In the first case, he gets 5.50 euros, and in the second one, 5 euros.
5. **Not the same.** As texts, 10 comes before 2, just as *Anna* comes before *Ben*. The first letter that is different decides.
6. **The same.** We have tried it with every price up to 10,000 euros.
7. **It depends.** If m is a debt, it is below zero. `int` cuts off, so `int(-0.1)` is 0. But `//` always goes down, so `-1 // 10` is -1. Whoever owes one cent now owes two.

The program `equal.py` has found the same numbers. It tries all small ones first, and then 100,000 large ones.

### What you can learn from it

- **Zero, below zero, and the border.** This is where harmless changes go wrong.
- **Rounding does not like to move.** Whoever rounds a little earlier or later gets other cents.
- **Order is an answer, too.** Somebody may count on it.

The last change looked the most harmless of all. Remember it. You will see it again, and then thirty nights will not notice it.

## [L2] Code: first the net

### Do not ask what it should do

Before Lena moves a hand, somebody must hold the rope. But this program has no tests. So what should a test expect? The only paper that says it is wrong, as Oscar has found out.

So she does not ask what the program *should* do. She asks what it *does today*, and writes down the answer, right or wrong. This is a **characterization test**. It does not say *this is right*. It says *this has changed*. (Other names for the same thing are golden master, approval test and snapshot.)

### Keep your hands off

A test must be able to run the program. But it reads a file, writes two others, and asks the calendar. Does Lena have to change it first? No. Nearly every program has places where you can reach in from outside. Michael Feathers calls such a place [a seam](https://martinfowler.com/bliki/LegacySeam.html), as in a coat: there, you can open it without cutting the cloth.

Here, there are two seams. The folder is an argument, so every night can have a folder of its own. And for the time of a test, Python can put another calendar into the place of the real one (`nights.py`):

```python
def play(program: ModuleType, night: Night) -> Answer:
    """Gives a program a folder and a calendar of its own, and reads what it writes."""
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        (home / "rides.txt").write_text(night.rides)
        with patch.object(program.datetime, "date", clock(night.today)):
            program.go(folder)
        bank, debts = home / "bank.txt", home / "debts.txt"
        return Answer(bank.read_text(), debts.read_text() if debts.exists() else "")
```

The old program has not changed by a single letter. As long as there is no net, you do not touch anything.

### Real nights, and strange ones

Which nights should she play? In the cellar, there is a treasure. The computer has kept all files of November: thirty real nights with 1,738 lines. The old program says once more what comes out of them, and Lena saves it (`record.py`).

Is this enough? In chapter [5.5](05-testing-software.md), you have seen how to test a net. You break the program on purpose, and look who notices it. The program `net.py` builds in 79 small mistakes, one after the other:

```text
lines that November never runs through: 0
30 nights of November: 72 of 79 mistakes noticed
300 invented: 76 of 79 mistakes noticed
```

November is already a good net. But nobody has ended a night with exactly 0 cents or 1 cent, so the border is open. This is why Lena has invented 300 more nights, and they are strange: drivers with one ride or with exactly ten, prices of 0 and 1 cent, lines that are broken. They notice four mistakes more. The last three can never be noticed. They leave out a `close()`, and Python closes the files anyway.

How many nights do you need? One invented night notices 43 mistakes on average, ten nights more than 73, and fifty nights nearly all 76. After that, nothing more comes. **When new nights find nothing new, you can begin.**

All 330 nights together take about a tenth of a second. So from now on, Lena can play them after every single step.

## [L2] Code: nine steps, and a wish

### Step 1: names

Lena begins with the most harmless step. `d` becomes `accounts`, `x` becomes `ride`, `b` becomes `fee`, and so on. She does not do it by hand, but with a small tool that you will build in level L3. It changes 38 lines, and it can even prove that nothing else is different. Now you can read what the program does:

```python
            if ride[1] == "card":
                if ride[0] == "17":
                    fee = 0
                else:
                    fee = int(int(ride[2]) * 0.2)
                accounts[ride[0]][0] = accounts[ride[0]][0] + int(ride[2]) - fee
                accounts[ride[0]][2] = accounts[ride[0]][2] + 1
```

She plays 330 nights. All of them are green. Commit.

### Step 2: one fee, and not two

The four lines about the fee stand there twice. Lena cuts them out, and gives them a name:

```python
def fee_for(driver, cents):
    if driver == "17":
        return 0
    return int(cents * 0.2)
```

This step is called **extract function**, and you will need it all the time. All nights are green. Commit.

Now stop for a moment, and think of Maya’s wish. It has become easy. There is only one place left for the fee. Lena could change a single line, and go home. **You do not have to clean up everything. Clean up until the next change is easy.**

She goes on, because she will have to read this program again. But she could stop here, and after every other step, too.

### Step 3: the one that went wrong

`ride[0]`, `ride[1]` and `ride[2]` should also have names. So the next line comes in, right after a line has been read:

```python
            driver, paid, cents = ride[0], ride[1], int(ride[2])
```

330 nights, all green. And the program was wrong.

This has really happened to us while we were writing this chapter, and we only saw it when we read the change once more. The old program looks first whether it is card or cash. Only then does it read the price. The new one reads the price at once. But what if a line is about a voucher, and there is no price on it yet? The old program skips the line. The new one crashes, and in this night, no driver gets any money.

The nights could not notice it, because our dice did not know such vouchers. So we did three things, and the order is important:

1. We repaired the net. Since then, some of the invented vouchers have no price.
2. We looked whether it catches the mistake. It does: 96 of the 300 nights crash.
3. We took the step back, and took it again, in a better way.

```python
        ride = line.strip().split(";")
        if len(ride) != 3 or ride[1] not in ("card", "cash"):
            continue
        driver, paid, cents = ride[0], ride[1], int(ride[2])
```

**A net only catches what it knows. So read every step yourself, too.**

By the way, why does the program skip the vouchers? Lena asks Marta in the office. “The vouchers? I pay them by hand, on the first day of the month. The program has never been able to do it.” This is the first of the seven things. Oscar’s program pays the vouchers, too. With it, every driver would get this money twice.

### The line that looked harmless

Then Lena sees `int(money * 0.1)`. Why this detour over a decimal number? `money // 10` is shorter. You know this change. It is number 7 from the worked example. This is what the nights say (`red/again.py`):

```text
tidy    november  {'green': 30}
tidy    invented  {'green': 281, 'red': 19}
```

All thirty real nights are green! In November, nobody had debts on a Sunday. Only the strange nights tell her.

Lena does not look for the reason now. She takes the change back. This is the hook in the wall: `git restore .`, and everything is as it was a minute ago. **When a step turns red, do not repair it. Go back, and take a smaller one.**

### All nine steps

| Step | What Lena does | Changed lines | What holds the rope |
| --- | --- | --- | --- |
| 1 | Gives the variables names | 38 | A proof |
| 2 | Cuts out the fee | 14 | 330 nights |
| 3 | Leaves early, and names the fields | 20 | 330 nights |
| 4 | Hands over the day | 6 | 330 nights |
| 5 | Cuts out `read` | 17 | 330 nights |
| 6 | Cuts out `write` | 26 | 330 nights |
| 7 | Calls the rest `settle` | 8 | 330 nights |
| 8 | Names the numbers, and corrects the comments | 16 | 330 nights |
| 9 | Adds types | 9 | A proof |

There are nine commits, and after each of them, the program could have gone back into the cellar.

![Before, the five jobs were mixed. Afterwards, each of them has its place. Two small maps of the code. On the left, bars of five colours are mixed in one long function. On the right, each colour stands together, in the functions read, write, fee_for and settle](images/06-3-before-the-five-jobs-were-mixed.png)

*Two small maps of the code. On the left, bars of five colours are mixed in one long function. On the right, each colour stands together, in the functions read, write, fee\_for and settle*

The program has not become shorter. There were 51 lines, and now there are 80. But everything that belongs together stands together, and the whole program fits into one sentence, *read, settle, write*:

```python
def go(folder: str, today: datetime.date | None = None) -> None:
    write(folder, settle(read(folder), today or datetime.date.today()))
```

### The comment that lied

In step 8, Lena wants to write down what `weekday() == 6` means. *More on Sundays*, says the comment. But the program runs at three o’clock at night, and works out the day before. When the calendar says Sunday, these are the rides of **Saturday**. There has never been a bonus for Sundays.

Lena does not repair this. She wears the first hat. She writes it down, and asks Maya. Maya laughs: “So this is why everybody wants to drive on Saturdays!” The bonus stays as it is, and the comment tells the truth now. This is the second of the seven things.

### The second hat

Now the wish. First, there is a new test, and it is red:

```python
def test_an_electric_car_pays_15_percent() -> None:
    assert finished.fee_for("4", 1240) == 186
    assert finished.fee_for("5", 1240) == 248
    assert finished.fee_for("17", 1240) == 0
```

Then Lena adds one line, and changes another one (`finished.py`):

```python
ELECTRIC, ELECTRIC_FEE = {"4", "11", "20"}, 0.15  # from January 1, 2027 on
```

```python
    return int(cents * (ELECTRIC_FEE if driver in ELECTRIC else FEE))
```

Green. And the 330 nights? This time, some of them must change, but only for these three drivers, and only upwards. A second test looks at exactly this. In November, the three would have got 116.55 euros more, and everybody else the same as before.

The hard part had nine steps. The easy part had two lines.

## [L3] How it works inside: a tool that changes names

### Why not simply search and replace?

In step 1, `d` became `accounts`. Every editor can search and replace. But if you replace every d, `import datetime` becomes `import accountsatetime`. So you only take whole words. And what about a `d` inside of a text? Or behind a dot? Or in another function of the same file?

We have tried it with code that others have written, the standard library of Python (`careful.py`). Its 152 files at the top contain 11,994 variables. We have drawn 1,000 of them by lot, and given each of them a new name, in four ways:

![Search and replace often makes another program, and says nothing. Four bars for 1,000 variables. Replacing all letters keeps 338 programs the same, whole words 522, whole words in the function 810, and our tool 881. The first three make 571, 470 and 190 other programs, and our tool makes none, because it refuses 119 times](images/06-4-search-and-replace-often-makes-another.png)

*Four bars for 1,000 variables. Replacing all letters keeps 338 programs the same, whole words 522, whole words in the function 810, and our tool 881. The first three make 571, 470 and 190 other programs, and our tool makes none, because it refuses 119 times*

Look at the third bar. Even if you only replace whole words, and only inside of one function, you make another program in 190 of 1,000 cases. And one colour is missing there. Not a single one of these 190 programs is broken. Python takes all of them, and says nothing. Sometimes only a description is different. Sometimes a function is called with an argument that it does not have.

### Names have a home

A good tool must know what a name *means*. In Python, every function is a home for its own names. When Python reads a program, it makes a table of them, and we may look into it (`symtable`). With this table, our tool `rename.py` asks a few questions before it touches a single letter:

```python
    if old not in table.get_identifiers() or not table.lookup(old).is_local():
        raise Refused("this function has no such variable")
    if table.lookup(old).is_parameter():
        raise Refused("a parameter belongs to the callers, too")
    if new in table.get_identifiers():
        raise Refused("the new name already means something here")
    if any({old, new} & set(child.get_identifiers()) for child in inside(table)):
        raise Refused("a function inside of this one uses the same name")
```

Such questions are called **preconditions**. If a single answer is wrong, the tool does nothing. This is why `p` is still called `p` after step 1. Somebody in another file could write `go(p="/tmp")`.

Then it changes the text, but only where the tree of the program (chapter [5.2](02-clean-code.md)) says that this variable stands:

```python
    lines = source.encode().splitlines(keepends=True)
    found = [n for n in ast.walk(function) if isinstance(n, ast.Name) and n.id == old]
    for name in sorted(found, key=lambda n: (n.lineno, n.col_offset), reverse=True):
        line = lines[name.lineno - 1]
        after = name.col_offset + len(old.encode())
        lines[name.lineno - 1] = line[: name.col_offset] + new.encode() + line[after:]
```

It begins at the end, and goes to the front. Otherwise, the later places would move while it is still working.

### And then it proves it

Python does not run your text. It turns every function into simple instructions, and there, a variable is only a number. So the tool translates the program before and after the change, and compares the instructions:

```python
    return (
        a.co_code == b.co_code
        and a.co_names == b.co_names
        and len(a.co_varnames) == len(b.co_varnames)
        and a.co_exceptiontable == b.co_exceptiontable
        and all(same(x, y) for x, y in zip_longest(a.co_consts, b.co_consts))
    )
```

If they are the same, the two programs do the same, for all nights that will ever come. This is not a test any more. It is a **proof**, and it only takes a moment. It has held the rope in the steps 1 and 9.

Our tool never makes another program. But it says no 119 times, and this is why:

```text
  64 the program would not be the same any more
      29 import
      17 a function or a class inside
      16 except ... as
       2 only the name matters
  28 a function inside of this one uses the same name
  27 this function can look up its own names
```

The first line is the interesting one. All questions had a good answer, and only the proof has stopped the tool. In most of these cases, the name does not come from a `=`, but from an `import`, from a function inside, or from `except … as`. We had not thought of them. The proof had.

### Three surprises

We have learned more from this proof than we had wanted to know:

- **At first, it was flaky.** Sometimes it said no, although nothing had changed. The reason was a set. A set has no order, and when Python translates the same file twice, it may write the same set down in two ways.
- **Sometimes, a name matters.** For two of the thousand variables, the program got other instructions, only because of the name. If a variable is called `types`, and the file also contains `import types`, Python makes a little detour (`clash.py`). The answer is the same. But we would never have believed it.
- **A class knows its line.** In step 9, a new line at the top has moved the class `Account` down, and the instructions were different. In Python, every class carries the number of its first line. Now our proof gives all lines the same number.

```text
types: RESUME BUILD_MAP STORE_FAST LOAD_FAST_BORROW LOAD_ATTR PUSH_NULL CALL RETURN_VALUE
kinds: RESUME BUILD_MAP STORE_FAST LOAD_FAST_BORROW LOAD_ATTR CALL RETURN_VALUE
```

Your editor has such a tool, too, and it can do much more than ours. It also renames functions and classes, in all files at once. In VS Code, it is the key F2. Take it, and leave search and replace for letters.

## [L3] Code that you did not write

### Ask the history

Now back to the strange line. The driver with the number 17 pays no fee. Is this a mistake? The code does not say it, and neither does the sheet of paper. Lena writes to Tomás in Brazil. On the next day, he answers: “17? No idea. Is this thing still running?”

But Git has not forgotten. With `git log -S`, you only see the commits in which [a text has come or gone](https://git-scm.com/book/en/v2/Git-Tools-Searching) (`attic.py`):

```text
$ git log --reverse -S '"17"' '--format=%as  %an%n%n%B'
2017-03-10  Tomás

17 is Rui

He has lent us his car for the whole first week.
Maya has promised that he never pays a fee.

2017-04-02  Tomás

Cash
```

In its first week, Rides had no car. Rui lent them his own, and Maya gave him a promise for life. Whoever deletes this line breaks it, and Rui finds out on the next morning. This is the third of the seven things.

The second commit shows something else. Do you see where the double comes from? On April 2, Tomás needed the fee for cash, too. So he copied four lines.

### The fence

In 1929, the writer G. K. Chesterton told [a little story](https://www.chesterton.org/taking-a-fence-down/). A fence stands across a road. One man says that he sees no use in it, and wants to clear it away. A wiser man answers: then you may not. Go away, and think. When you can tell me what it is good for, perhaps you may destroy it.

So the rule is not *never take a fence away*. It is *first find out why somebody has built it*. This is where you can look:

| Question | Where you find the answer |
| --- | --- |
| Since when is this line there, and why? | `git log -S 'text'`, or `git log -L :function:file` |
| Who has touched it last? | `git blame -w file` |
| What has changed together with it? | `git show commit` |
| Does anybody still need it? | The log of the running program, for a whole month |
| What did they want? | Old mails, old tickets, and above all people |

And when you know it, write it next to the line, so that nobody has to search again:

```python
RUI = "17"  # He lent us his car in the first week. Maya: he never pays a fee.
```

### Which change was it?

It is May. Somebody notices that drivers with exactly ten rides do not get their 5 euros any more. In January, this still worked. Since then, there have been 100 changes. Do you have to read all of them?

No. Write a test that shows the mistake, and let [`git bisect`](https://git-scm.com/docs/git-bisect) do the rest. It takes the change in the middle, and runs your test. Green? Then the mistake came later. Red? Then it was already there (`hunt.py`):

```text
change 50: good
change 75: bad
change 62: good
change 68: bad
change 65: bad
change 64: bad
change 63: bad
the first bad change: 63 Tidy up a little
```

Seven questions are enough, as with the sorted shelf in chapter [4.11](../part-04-how-software-works/11-data-structures-and-algorithms.md). And look at the name: *Tidy up a little*. Somebody has made `>` out of `>=`.

This only works if every commit is a program that runs. It is one more reason for small steps. If you commit after each of them, the search leads you to a few lines, and not to a whole week of work.

### A way in

Not every old program is as friendly as this one. Many do not want to run in a test at all. This is what stands in the way, and how you get in:

| In the way | The way in |
| --- | --- |
| It asks the calendar, or it throws dice | Put something else into this place from outside, as we did. Later, hand it over |
| It always reads the same folder | Let the test begin in a folder of its own (`monkeypatch.chdir`) |
| It writes e-mails, or talks to a bank | A small server that only writes down what it hears (chapter [5.5](05-testing-software.md)) |
| It needs a database | A new and empty one for every test |
| Everything happens while the file is imported | Start the whole program from outside, as a user does |
| It prints something, and gives nothing back | Catch what it prints (`capsys`) |
| One function has 2,000 lines | Go through the front door of the whole program. Later, cut out one piece after the other |

Take the way that changes the least. If you must cut into the old code before there is a net, make the cut so small that you can see with your own eyes that nothing can go wrong.

### When there is no time

It is four o’clock, the wish must be fulfilled tonight, and there is no net. What do you do?

Do not write the new lines into the old function. Write a new function next to it, with a test of its own, and call it from the old one with a single line. This is called a **sprout**, like a young branch on an old tree. The tree has not become better. But it has not become worse either, and the new part is clean from the first day. For Maya’s wish, this would be a function `fee_for` that knows the electric cars, and the old code would call it in both places.

## [L3] In practice

### A small box of safe steps

You do not need many different steps. With these eight, you get very far:

| Step | How it stays small |
| --- | --- |
| **Rename** | Let the tool of your editor do it |
| **Extract function** | Cut out a few lines, hand over what they need, and give back what they have changed |
| **Inline function** | The way back. If a name says no more than its only line, put the line back into its place |
| **Leave early** | Turn the `if` around, and `return` or `continue` |
| **Name a number** | First only a constant, and nothing else |
| **Hand it over** | A new argument gets a default value, as in `today=None`. Then all old callers still work |
| **Move** | Bring a function into another file, and leave an `import` in the old place for a while |
| **Split a loop** | One loop for every job, even if you walk through the list twice |

### When others call your function

In step 2, `fee_for` was new, and nobody else knew it. But what if ten files already call a function, and two of them belong to another team? If you change all of them on the same day, both hands let go of the wall.

Take three steps, with as much time between them as you like:

1. **Put the new one next to the old one.** The old one only calls the new one, so there is a single truth.
2. **Let the callers move**, one after the other.
3. **Delete the old one**, when nobody calls it any more.

This is called a **parallel change**. After every step, everything works. And how do you know who is still calling? Python can tell you (`leaving.py`):

```python
@warnings.deprecated("take fee_for(driver, cents)")
def fee(cents: int) -> int:
    """The old one. It only calls the new one, so there is one truth."""
    return fee_for("nobody", cents)
```

```text
line 23: return fee(1240)   <- take fee_for(driver, cents)
line 27: return fee(800)   <- take fee_for(driver, cents)
```

The same three steps will come back with tables in a database (chapter [6.6](../part-06-backend-engineering-with-rust/06-data-access-in-rust.md)), and with interfaces between services (chapter [5.10](10-api-design.md)).

### One commit, one hat

A colleague gets your change, and 400 lines are different. In 398 of them, only a name is new. In the other two, the fee has changed. Will she find them?

So make two commits. The first one says *Rename d to accounts, no change in behaviour*. She looks at it for ten seconds. The second one has two lines, and she looks at them for ten minutes.

### When should you tidy up?

- **Before a change**, if the change does not fit in.
- **While you are trying to understand something.** Whenever you think *ah, this is the driver*, write it into the program.
- **When you see the same thing for the third time** (chapter [5.3](03-design-principles.md)).

And when not?

- When nobody needs to read or change this code.
- When there is no net, and you have not looked for a way in.
- When it is the evening before the great day.
- As a project of three months in which nothing else happens. Nobody will give you this time, and you do not need it. Ten minutes with every task are enough.

Do you have to ask for it? A cook does not ask the guest whether he may wash the pan. It is a part of cooking.

### Machines that tidy up

Many steps are so dull that a program can take them. `ruff format` does the layout, and `ruff check --fix` repairs a part of what it finds. In Rust, these are `cargo fmt` and `cargo clippy --fix`. Look at what they have changed, and play your nights.

Coding assistants refactor, too. Researchers have looked at [more than 51,000 refactorings](https://arxiv.org/pdf/2511.04824) that assistants had made in 1,613 Java projects. Most of them were small, such as a new name or another type. When people refactor, about 14 percent of the reasons are that something stands there twice. With assistants, it was 1 percent. And in the middle, the number of smells had not changed at all.

So do not say *clean this up*. Say which step you want. One step, all nights, a look at the change, a commit. And the recorded nights belong to you. No assistant may touch them (more about this in chapter [5.13](13-ai-assisted-software-development.md)).

## [L3] Rust: the compiler writes the list

### One argument more

For Maya’s wish, the function `fee` must know who drives an electric car. In Rust, you only change this function. You do not look for its callers. You ask the compiler (`refused/electric.rs`):

```text
error[E0061]: this function takes 3 arguments but 2 arguments were supplied
  --> electric.rs:19:10
```

It says this twice, for line 19 and for line 21. One is the fee for cash, and the other one the fee for cards. In the cellar, whoever forgot one of the two places would have cost three drivers 33.93 euros in a month, and nobody would have known why. Here, you cannot forget it. **The compiler writes your list. When it is empty, you are done.**

mypy can do this for Python, but only if the functions have types. This is the real reason for step 9:

```text
electric.py:12: error: Missing positional argument "electric" in call to "fee_for"  [call-arg]
electric.py:13: error: Missing positional argument "electric" in call to "fee_for"  [call-arg]
```

And when an old function has to leave, `#[deprecated]` stands above it. Then the compiler warns at every place that still calls it. It does not have to wait until this line runs.

### From one language into the other

Perhaps the program will leave the cellar one day, and become a program in Rust. Can you do this without a jump? Yes, with the same nights. The crate `night` contains the old program in Rust, and this test:

```rust
    #[test]
    fn all_nights_are_the_same() {
        for night in nights() {
            let (bank, debts) = answer(night.rides, night.sunday);
            assert_eq!((bank.as_str(), debts.as_str()), (night.bank, night.debts));
        }
    }
```

`nights()` reads the same two files as the tests in Python. The nights do not care about the language. They only see what goes in and what comes out. All 330 are the same, and in Rust, this takes less than a millisecond.

You need them, because two languages can use the same sign for two things. Do you remember number 7? In Python, `-1 // 10` is -1. In Rust, `-1 / 10` is 0, because Rust cuts off. So the short way, which was wrong in Python, is right here:

```rust
        if sunday {
            money += money * 10 / 100;
        }
```

Whoever translates line by line, and has no net, does not see such a thing. Neither does an assistant.

## [L4] Guarantees and limits

### What does *the same* mean?

We have said again and again that the program does the same as before. Is this true? We have compared what stands in two files. But a program does more than that (`alike.py`):

```text
night of 2026-11-18, one debt
old       looks at the calendar 5 times, opens 3 files, 2 debts after two nights
finished  looks at the calendar 1 times, opens 3 files, 2 debts after two nights
paper     looks at the calendar 1 times, opens 3 files, 1 debts after two nights
```

Look at the calendar first. The old program asks it once for every driver, and the new one once for the whole night. If the program ran at midnight, the old one could pay the bonus to one half of the drivers, and not to the other half. So step 4 has changed something. But the program runs at three o’clock, and nobody will ever notice it. Lena has decided that this is fine. **The important thing is that it was a decision, and not an accident.**

Now look at the last line. This is Oscar’s program, and it has run for two nights in the same folder. There should be two debts. Where is the first one? The old program opens `debts.txt` with an `"a"`, and always adds a line at the end. The file is a diary. Oscar’s program writes it anew every night, and throws away all old debts.

This is one more of the seven things. And our 330 nights have not noticed it, because each of them begins with an empty folder.

So *the same* can mean many things: the answers, their order, the time, the memory, the error messages, and what is left when the power fails in the middle. In chapter [5.3](03-design-principles.md), you have read that somebody will count on every one of them, if there are only enough users. Say which of them you promise. The rest may change, but you should know about it.

### Three kinds of rope

| What you have | What it holds |
| --- | --- |
| The instructions are the same | Every input, for ever. But this only works for names, layout, comments and types |
| You have tried all inputs | Exactly these. It only works if the world is small, such as all prices up to 10,000 euros |
| All recorded nights are green | These nights, and others that are like them |

Would it not be nice to have a tool that compares any two programs, and says whether they do the same? You know from chapters [4.2](../part-04-how-software-works/02-how-a-computer-runs-a-program.md) and [5.5](05-testing-software.md) that nobody can write such a tool. Our proof has the same limit. It can say *yes*, or it can say *I do not know*. Take `int(cents * 0.2)` and `cents // 5`. They agree for every price up to 10,000 euros. But their instructions are different, so our tool says that it does not know. It is wiser than we were, as you will see in exercise 15.

And tools have mistakes of their own. Researchers have studied [518 of them](https://arxiv.org/abs/2409.14610) in the refactoring tools of Eclipse, IntelliJ IDEA and NetBeans. Some of these mistakes change what a program does, and nobody gets a message. So play your nights after a tool has helped you, too.

### How large should a step be?

Small steps are safe. But every step costs a run of the tests. Would one large step not be cheaper? Let us work it out.

There are 200 lines to change, and you change n of them in one step. A run of the tests takes t minutes. One line in a hundred goes wrong, and when the tests are red, you look at the lines of this step one after the other. Every line takes a minute.

- **The tests** run 200 / n times. This costs 200 · t / n minutes. Here, small steps are expensive.
- **The search** comes twice, because two of the 200 lines are wrong. Each time, you find the mistake after half of the step, so this costs 2 · n / 2 minutes. Here, large steps are expensive.

The first part falls, and the second one rises. Together, they are the smallest where both are equal. If p is the chance that a line goes wrong, and s the time for looking at one line, this is the best size of a step:

```math
n = \sqrt{\frac{2 \cdot t}{p \cdot s}}
```

The program `stepsize.py` works it out exactly, also for two mistakes in one step, and checks itself with dice:

![Fast tests make small steps cheap, and the whole work short. Three curves over the size of a step. With tests of 2 seconds, the best step has 3 lines and everything takes 6 minutes. With 1 minute, it is 15 lines and 29 minutes, and with 10 minutes, 53 lines and 83 minutes. On the right side, all curves meet at about two hours](images/06-5-fast-tests-make-small-steps-cheap.png)

*Three curves over the size of a step. With tests of 2 seconds, the best step has 3 lines and everything takes 6 minutes. With 1 minute, it is 15 lines and 29 minutes, and with 10 minutes, 53 lines and 83 minutes. On the right side, all curves meet at about two hours*

With tests of 2 seconds, you change three lines at a time, and everything takes 6 minutes. With tests of 10 minutes, the best step has 53 lines, and the same work takes 83 minutes.

Look at the square root. If your tests become 100 times faster, the best step becomes about 10 times smaller, and the whole work about 10 times shorter. **Fast tests do not only save the time of the tests. They make small steps cheap.**

This is a calculation, and not a measurement. Your own numbers will be different. But the form of the curves stays.

### Where does it pay?

Tidying up costs time today, and saves time with every later change. So it only pays where changes will come. Can you know this beforehand? Not for sure, but Git can tell you where they have come so far. We have looked at the modules of pytest (`hotspots.py`):

![Ten modules get nearly half of all changes. 79 bars, sorted by height. The first two are 81 high, the first ten are above a dashed line at 24, and the bars on the right are close to zero](images/06-6-ten-modules-get-nearly-half-of.png)

*79 bars, sorted by height. The first two are 81 high, the first ten are above a dashed line at 24, and the bars on the right are close to zero*

Let us say that tidying up a module takes a day, and makes every later change 20 minutes shorter. Then it pays off after 24 changes. In these two years, this would have been true for 10 of the 79 modules. For the other 69, it would have been lost time, however much they smell.

Places that change again and again are called **hotspots**. Tidy up where you walk every day, and leave the rest alone.

### What do we really know?

- **People tidy up because they need it.** Researchers have asked programmers [why they had just refactored](https://arxiv.org/abs/1607.02459). Most of the time, something new had to be built. A smell was a much rarer reason.
- **A smell alone costs little.** In one study, six professionals worked on four systems. [None of twelve smells](https://www.sintef.no/en/publications/publication/1000293/) made their work longer, as soon as the size of a file and the number of its changes were taken into account.
- **It can go wrong.** In three Java projects, about [15 percent of 15,008 refactorings](https://people.lu.usi.ch/bavotg/papers/scam2012.pdf) had probably brought in a mistake. The most dangerous ones moved something within a family of classes (chapter [5.3](03-design-principles.md)).
- **It can also pay off.** A team at Microsoft worked on the inside of Windows for years. In Windows 7, the parts that it had refactored had [fewer dependencies and fewer mistakes](https://www.microsoft.com/en-us/research/?p=163533).

So do not chase smells. But if it smells where you have to work anyway, open the window.

## [L4] A whole system

### Oscar goes on

What if a program does not have 50 lines, but 500,000, and nobody wants to read it any more? Then sooner or later, somebody says what Oscar has said: let us write it anew.

Let us see what this means. After the first disaster, Oscar did not give up. He took the first night that was wrong, looked for the reason, and repaired it. Then he took the next one. This was his way (`stairs.py`):

![Oscar understands one thing after the other, and for a long time nothing is right. Seven pairs of bars. With each thing that Oscar learns, more invented nights are right, from 81 to 300. But of the 30 nights of November, there are 0, 1, 1, 1, then 20, 25, and at last 30](images/06-7-oscar-understands-one-thing-after-the.png)

*Seven pairs of bars. With each thing that Oscar learns, more invented nights are right, from 81 to 300. But of the 30 nights of November, there are 0, 1, 1, 1, then 20, 25, and at last 30*

Here are the last three of the seven things. The old program cuts every single fee down to whole cents, and later the bonus, too. And it sorts the drivers as texts. Is this wrong? Perhaps. But the drivers know their amounts, and the bank knows the order.

Now look at the blue bars. After three things, Oscar has understood a lot, and still only one night of November is right. This is why a new beginning is so dangerous. Everybody works hard, everybody learns something every day, and for a very long time, there is nothing that you could use. If they had to stop right now, *nothing* would work.

And when Oscar has reached the top, he has written the old program once more. All 330 nights are green, and one thing is still missing: the diary of the debts. No night has told him.

These are all seven, and this is who has told us:

|  | What the old program knows | Who has told us |
| --- | --- | --- |
| 1 | Vouchers are left out | Marta, who pays them by hand |
| 2 | The bonus for Sundays is one for Saturdays | The clock, because the program runs after midnight |
| 3 | Driver 17 never pays a fee | A commit from 2017 |
| 4 | The debts are a diary, and no line is ever thrown away | Two nights in the same folder |
| 5 | Every single fee is cut down to whole cents | The recorded nights |
| 6 | The bonus is cut down to whole cents, too | The recorded nights |
| 7 | 10 comes before 2 | The recorded nights |

None of them stands on the sheet of paper. Whoever begins anew has to find every one of them again.

### Jumps in real life

**Netscape.** In the middle of the 1990s, most people on the web used the browser of this company. Then it threw its code away, and began anew. The next version took [almost three years](https://www.joelonsoftware.com/2000/04/06/things-you-should-never-do-part-i/), and the others did not wait. For Joel Spolsky, it was the worst mistake that a software company can make. Whoever throws away old code also throws away everything that it knows.

**TSB.** In April 2018, this British bank moved to a new system in one go. People call this a **big bang**. Many of its 5.2 million customers could not get at their accounts. It took [until December](https://www.fca.org.uk/news/press-releases/tsb-fined-ps4865m-operational-resilience-failings) before everything was normal again, and the bank had to pay a fine of 48.65 million pounds.

### The fig tree

In the rain forests of Australia, Martin Fowler saw [strangler figs](https://www.martinfowler.com/bliki/StranglerFigApplication.html). Such a fig begins as a small plant, high up in an old tree. Year after year, its roots grow down around the trunk. One day, the old tree is gone, and the fig stands on its own feet. You can replace a program in the same way, and the way is called **strangler fig**, too:

![The door stays. Behind it, one piece after the other becomes new. Three stages. A door hands every question on to four pieces. At first, all of them belong to the old program. Then two are new, and at the end, all four](images/06-8-the-door-stays-behind-it-one.png)

*Three stages. A door hands every question on to four pieces. At first, all of them belong to the old program. Then two are new, and at the end, all four*

1. **Put a door in front of the old program.** Every question goes through it. At first, the door only hands it on.
2. **Build one piece anew.** For this piece, the door asks the new program, and for everything else still the old one.
3. **Go on, one piece after the other.** When nobody asks the old program any more, switch it off.

It takes longer than a jump that ends well. But at every moment, everything works. And if the money runs out after the third piece, you have three new pieces, and the rest is still running.

### Ask both

How do you know that a new piece is right? Ask both. The old one answers, as before. The new one gets the same question, but nobody hears what it says. You only compare it. This is called a **parallel run** (`both.py`):

```python
    def ask(*args: P.args, **kwargs: P.kwargs) -> R:
        answer = old(*args, **kwargs)
        try:
            other = new(*args, **kwargs)
        except Exception as problem:  # noqa: BLE001 - nobody else must notice it
            other = problem
        if other != answer:
            notes.append((answer, other))
        return answer
```

This is what happens if Oscar’s first program runs along like this in November, already without the vouchers:

```text
30 nights, and 15 notes. The first one:
driver 11:   86.63 and   78.76
driver 17:  116.54 and   81.26
driver 21:   15.12 and   13.75
driver  4:   70.22 and   63.84
driver  8:   70.19 and   63.81
```

No driver has noticed anything, and Oscar has a list. You can see Rui in it, and also the bonus on the first Sunday. Only the order of the drivers is not in it. For Python, two dictionaries are equal if the same things are in them, however they are sorted. So even here, somebody has to say what *the same* means.

But be careful. You may only do this with functions that change nothing. If you ask two functions to pay, you pay twice. This is what Lena’s steps were good for: `settle` only calculates, so two of them can do it at the same time.

In 2015, GitHub replaced the inside of its merge button [in this way](https://blog.github.com/engineering/engineering-principles/move-fast/). The new program got tens of millions of real questions, and only the old one answered. After four days of repairs, it ran for a whole day without a single difference. And two serious mistakes were not in the new program, but in Git itself. If a merge had exactly 768 conflicts, Git said that everything was fine. It reported the number of conflicts as its exit code, but there is only room for the numbers from 0 to 255. After that, it begins again at 0, and 768 is three times 256.

### Translate, and do not invent

Two stories from 2026 show that even large steps can be safe, if you translate a program and do not invent it anew:

- **TypeScript.** Its compiler was written in TypeScript, and in July 2026, it came out in Go. The team kept [the structure and the logic](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/) of the old one as faithfully as possible, so that both could be compared. The new one is often about ten times faster.
- **Ladybird.** This browser has moved a part of its JavaScript engine from C++ to Rust, the one that reads and translates programs: [25,000 lines in two weeks](https://ladybird.org/posts/adopting-rust/), with the help of coding assistants. There was one condition. Both versions had to give the same output, byte for byte, and more than 65,000 tests looked at it. A person decided what came next.

An assistant can write 25,000 lines in two weeks. But this is not what made it work. It worked because somebody could say, for every piece, whether it was still the same. **The better your net, the larger the steps that you may take.**

### When may you jump?

- When you can land on the same evening, because the program is small.
- When you have a net from the old program, and not only a sheet of paper.
- When the old program goes on running until the new one has shown for weeks that it is right.

## Summary

- Refactoring changes how a program is built, and not what it does. Three hold, one moves.
- Wear one hat at a time. Either no answer may change, or a new test says which one.
- A smell is not a mistake. It says *look here*. Be most careful with the same thing twice, because one day, somebody will change only one of the two.
- Before you touch old code, write down what it does today, right or wrong. Look for a seam, so that you do not have to change anything first.
- Build in small mistakes, and see what your net holds. When new nights find nothing new, you can begin.
- One step, all tests, a look at the change, a commit. If a step turns red, do not repair it. Go back, and take a smaller one.
- Clean up until the next change is easy. Then you may stop.
- A strange line is like a fence. First find out why somebody has built it. Ask Git, the log, and the people.
- Search and replace does not know what a name means. A good tool does, and it says no when it is not sure.
- *The same* can mean many things: the answers, their order, the time, and what is left in a file. Say what you promise.
- Fast tests make small steps cheap. And tidying up only pays where changes will come.
- Old code is the only one that knows everything. So replace a large program piece by piece, and ask both for a while.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Refactoring** | Changing how a program is built, without changing what it does |
| **Legacy code** | Old code that you need, and that you do not dare to touch. Often, it has no tests |
| **Code smell** | A sign on the surface. Something deeper may be wrong |
| **Characterization test** | Writes down what a program does today. Also called golden master, approval test or snapshot |
| **Seam** | A place where you can make a program do something else, without changing the code there |
| **Extract function** | Cut out a few lines, and give them a name |
| **Inline function** | The way back: the only line takes the place of the name again |
| **Precondition** | A question that needs the right answer before a tool may change anything |
| **Sprout** | A new function next to the old code, with a test of its own |
| **Parallel change** | The new one comes next to the old one, the callers move, and the old one leaves |
| **Bisect** | Look for the first bad change, and always test the one in the middle |
| **Hotspot** | A place that changes again and again |
| **Big bang** | Everything is replaced in one go |
| **Strangler fig** | A large program is replaced piece by piece, behind a door |
| **Parallel run** | The old and the new program get the same questions, and only the old one answers |

## Exercises

1. **L2.** Is this refactoring? (a) A variable gets a better name. (b) You correct a spelling mistake in an error message. (c) The program becomes ten times faster, and all answers stay the same. (d) You delete an `if`, because you believe that nobody needs it. (e) All functions get types.
2. **L2.** What smells here? `def calc(a, b, c, t): return (a + b + c) * 0.9 if t == 2 else a + b + c`. Find four things.
3. **L2.** The same, or not the same? For m, take all whole numbers from 0 on. (a) `round(m * 1.1)` and `m + round(m * 0.1)`. (b) `m * 2 // 2` and `m // 2 * 2`. (c) `not (m > 5 and m < 9)` and `m <= 5 or m >= 9`.
4. **L2.** It is Friday afternoon. From tomorrow on, every ride to the airport costs 3 euros more. The function for the price has 400 lines, and no tests. What do you do?
5. **L2.** You want to write down what an old program does. You have the real nights of one month. Which nights do you invent? Find six kinds.
6. **L2.** In the file for the bank, driver 10 comes before driver 2. This looks silly. May Lena change it? Whom does she ask?
7. **L2.** The new fee is valid from January 1 on. When does the new program have to go into the cellar?
8. **L3.** Our tool does not rename `p` in `go(p)`. Who could notice the new name? And how do you rename it in small steps?
9. **L3.** `read` walks through the file with `for line in file`. Somebody writes `for line in file.read().splitlines()`. Is this the same?
10. **L3.** In an old program, there is a branch for a way of paying that nobody remembers: `if paid == "cheque"`. How do you find out whether it may go?
11. **L3.** Since the program was right for the last time, there have been 1,500 changes. How many questions does `git bisect` need? And what do you tell it if a change cannot even be started?
12. **L4.** A colleague wants to try out a new way of paying, and writes `pay = both(old_pay, new_pay, notes)`. What happens?
13. **L4.** Your tests need 5 minutes. One line in 50 goes wrong, and you need 2 minutes to look at one line. How large should your steps be?
14. **L4.** Tidying up a module takes two days of eight hours, and makes every later change half an hour shorter. So far, it has changed three times a month. When does it pay off?
15. **L4.** Our proof says no to `int(cents * 0.2)` and `cents // 5`, although they agree for every price up to 10,000 euros. Is there a price at which it is right? And why does our tool rename nothing in a function that calls `locals()`?
16. **L4.** A program with 300,000 lines does four things: prices, payments, invoices and letters. You want to replace it like the fig tree. With which piece do you begin, and which one comes last?

### Answer sketches

1. (a) Yes. (b) No. Somebody can read the message, so an answer changes. Do it, but with the second hat. (c) Not quite. The answers are the same, but the goal is another one. This is called optimizing, and it often makes a program harder to read. (d) Only if you have asked first. It is a fence. (e) Yes.
2. The names say nothing. The sum stands there twice. `0.9` and `2` have no names. And `a`, `b` and `c` always travel together, so perhaps they are one thing.
3. (a) Not the same. Take 5. The first one says 6, and the second one 5, because Python rounds 5.5 and 0.5 to the even neighbour, and this is 6 and 0. (b) Not the same. Take 1. They say 1 and 0. (c) The same. If you turn an *and* around, both sides turn around, and it becomes an *or*.
4. Let a young branch grow. `airport_extra(ride)` is a new function with tests of its own, and the old one calls it in a single line. On Monday, begin with the net.
5. A file with nothing in it. A single ride. Every number that stands in the code, and also one less and one more, such as 9, 10 and 11 rides. Prices of 0 and of 1 cent. Broken lines. Special days: a Sunday, December 31 and February 29. A good rule: every `if` needs a night for *yes*, and one for *no*.
6. Not with the first hat, because order is an answer, too. She asks everybody who reads this file: the bank, and also Marta, who may compare it with a list of her own. If nobody minds, it becomes a change of its own, with a new test.
7. Not on New Year’s Eve! In the night to January 1, the program works out the rides of December 31, and for them, the old fee is still valid. So it has to come during the day of January 1. It is better if nobody has to think of it: hand over the day, and let the program choose the fee itself.
8. Everybody who writes `go(p="/tmp")`. For a while, the function takes both names, and gives a warning for the old one. The callers move, and then the old name leaves. If you write `def go(folder, /)` from the beginning, nobody can use the name from outside, and it belongs to you alone.
9. Nearly. A file only begins a new line at the usual signs. `splitlines` also does it at eight others, such as U+2028, which nobody can see. With our numbers, this never happens. With the names of guests, it could cut a line into two (`exercises.py`).
10. The code cannot tell you. Look into the old files, and let the program write a line into its log whenever it comes by here. Wait for a month, or better for a year, because some things only happen at Christmas. If nobody has come by, delete it. Git still has it.
11. Eleven, because 2¹⁰ is only 1,024, and 2¹¹ is 2,048. For a change that cannot be tested, there is `git bisect skip`. Then Git takes one nearby.
12. Both functions really run, so everybody gets the money twice. First cut the part that calculates from the part that pays. Compare only the first one, and let a single program pay.
13. √(2 · 5 / (0.02 · 2)) = 15.8, so about 16 lines.
14. After 16 / 0.5 = 32 changes, and so after nearly eleven months. If the module will be replaced next summer, leave it alone.
15. Its *no* only means *I do not know*. The instructions are different, and the tool does not understand what they calculate. But here, it was even right. A computer cannot store 0.2 exactly, and takes a number that is a very little larger (chapter [1.12](../part-01-mathematical-foundations/12-numerical-computing.md)). At 67,553,994,410,557.44 euros, this is enough for the first time, and the two lines differ by one cent (`exercises.py`). Whoever only tries small prices never sees it. And `locals()` gives you all variables together with their names. So here, somebody can see a name, and a new one would change an answer.
16. First comes the door, and nothing else. Then the prices. They only calculate, so you can ask both, and they change often, so the work pays off soon. Payments come last, because there, you cannot ask both, and a mistake costs real money. And if the letters have not changed for five years, they can stay in the old program for a long time.

## Interview questions

- **L2. What is refactoring?** Changing how a program is built without changing what it does, in small steps, with tests after each of them. The goal is that the next change becomes easier. If an answer changes, it is not refactoring any more, but a new feature or a repair.
- **L2. What is a code smell? Give me some examples.** It is a sign on the surface that something deeper may be wrong. Examples are names that say nothing, the same code in two places, very long functions, numbers without a name, and a wish for which I have to change ten files. A smell is not a mistake. It only tells me where to look.
- **L2. You have to change a program that has no tests. How do you begin?** At first, I do not change anything. I look for a way to run it from outside, give it real inputs, and write down what comes out, right or wrong. Then I build in small mistakes to see whether my net holds. Only then do I take small steps.
- **L2. In the middle of a refactoring, a test turns red. What do you do?** I go back to the last commit, which is only a few minutes old, and take a smaller step. I do not look for the mistake in a large heap of changes.
- **L2. Why should refactoring and new behaviour not be in the same commit?** In a commit that only tidies up, every changed answer is a mistake, and a machine can find it. And whoever reads my change sees the two important lines, and not 400 others.
- **L2. When do you refactor, and when do you leave code alone?** I do it just before a change that does not fit in, and while I am trying to understand something. I leave code alone if nobody has to change it, if there is no net, or if it will be replaced soon anyway.
- **L3. What is a seam?** A place where I can make a program do something else in a test, without changing the code there. For example, the folder is an argument, or I put another calendar into the place of the real one. Through a seam, I can get an old program into a test before I touch it.
- **L3. You find a line that nobody understands. May you delete it?** First I find out why it is there. I ask Git in which commit it came, I read the message, I look into the log to see whether it is still needed, and I ask people. If the reason is gone, I delete the line. If not, I write the reason next to it.
- **L3. How does `git bisect` work, and what does it need?** It is a binary search through the history. I name a good and a bad commit, and it tests the one in the middle, again and again. For 1,000 changes, it needs ten questions. This only works if every commit can be run, and if a script can say *good* or *bad*.
- **L3. How do you rename a function that other teams call?** As a parallel change. The new function comes next to the old one, and the old one only calls it and warns. The callers move when it suits them. When nobody calls the old one any more, I delete it. After every step, everything works.
- **L3. Why does a tool for renaming need more than search and replace?** The same letters can mean different things: a variable in another function, a field, or a piece of text. The tool needs the syntax tree and the table of names, and it must refuse if the new name already means something. When we replaced whole words inside of a single function, 19 percent of the programs were not the same any more, and there was never an error.
- **L3. How do you let a coding assistant refactor?** I name a single step, such as *extract this function*, and do not say *clean this up*. Then I run all tests, read the whole change, and commit. The assistant may not touch the tests and the recorded answers.
- **L4. How do you know that a refactoring has changed nothing?** It depends on the step. For names, layout and comments, I can compare the instructions, and this is a proof. If there are few inputs, I try all of them. Otherwise, I only know it for the inputs that I have played, so I look for strange ones. And I say what *the same* means here. Do the order, the time and the files also count?
- **L4. How large should a step be?** Small enough that I find a mistake at once, and large enough that the tests do not eat up my day. The best size grows with the square root of the time that the tests take. So first of all, I make the tests fast.
- **L4. Refactor, or write it anew?** In most cases, I replace it piece by piece. The old code knows rules that stand nowhere else, and a new beginning delivers nothing for a long time. I only write it anew in one go if it is small, if I can play recorded cases against it, and if the old program can go on running for a while.
- **L4. What is the strangler fig pattern?** A door comes in front of the old system, and hands on every question. Behind it, I replace one piece after the other, until nobody asks the old system any more. At every moment, everything works, and I can stop after every piece.
- **L4. What is a parallel run, and where is the danger?** The old and the new program get the same real questions. Only the old one answers, and I compare. So I see cases that no test has thought of. But it only works for parts that change nothing outside. Otherwise, everything happens twice.

## Further reading

- **L2.** [The chapter about smells](https://www.informit.com/articles/article.aspx?p=2952392) by Kent Beck and Martin Fowler, from the second edition of the book *Refactoring*, 2018.
- **L2.** [Tidy First? Example](https://tidyfirst.substack.com/p/tidy-first-example) by Kent Beck. First make the change easy, and then make the easy change.
- **L3.** [Legacy Seam](https://martinfowler.com/bliki/LegacySeam.html) by Martin Fowler. One page about the most useful idea of Michael Feathers.
- **L3.** [Empirical Characterization Testing](https://blog.ploeh.dk/2025/11/03/empirical-characterization-testing/) by Mark Seemann, 2025. How do you know that a test for old code is worth something?
- **L3.** [Searching](https://git-scm.com/book/en/v2/Git-Tools-Searching) in the book *Pro Git* by Scott Chacon and Ben Straub. How to ask the history of your code.
- **L4.** [Things You Should Never Do, Part I](https://www.joelonsoftware.com/2000/04/06/things-you-should-never-do-part-i/) by Joel Spolsky, 2000. The most famous warning against a new beginning.
- **L4.** [Strangler Fig](https://www.martinfowler.com/bliki/StranglerFigApplication.html) by Martin Fowler, 2004. The trees in Queensland, and what they have to do with old systems.
- **L4.** [Move Fast and Fix Things](https://blog.github.com/engineering/engineering-principles/move-fast/) by Vicent Martí, 2015. The whole story of the merge button and the 768 conflicts.
- **L4.** [Why We Refactor?](https://arxiv.org/abs/1607.02459) by Danilo Silva, Nikolaos Tsantalis and Marco Tulio Valente, 2016. What programmers say if you ask them right after the change.
- **L4.** [Quantifying the Effect of Code Smells on Maintenance Effort](https://www.sintef.no/en/publications/publication/1000293/) by Dag Sjøberg and others, 2013. Six programmers, four systems, and a surprise.
- **For everybody.** [The house on its way](https://also.kottke.org/19/11/the-indiana-bell-moved-a-functioning-building-in-1930). Look at the pictures, and think of the people who sat inside and made calls.

The program in the cellar is not a stranger any more. It has names, a net, and comments that tell the truth. On January 1, it will learn the new fee.

Only one word still bothers Lena: `Ride`. What is a ride? For Maya, it begins when a guest taps the button. For the driver, it begins when the guest sits in his car. For Marta, it is a line in an invoice, and a ride that somebody has cancelled too late is one, too, because it costs money. All three are right, and in the program, there is only one word. How do you build a program that speaks the language of the people who use it? This is the next chapter: domain-driven design (5.7).

---

[Contents](../README.md) · [Part V](README.md) · [← 5.5 Testing software](05-testing-software.md) · [5.7 Domain-driven design →](07-domain-driven-design.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
