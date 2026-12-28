# 5.12 Working as a software team

[Contents](../README.md) · [Part V](README.md) · [← 5.11 Documenting and deciding](11-documenting-and-deciding.md) · [5.13 AI-assisted software development →](13-ai-assisted-software-development.md) · [Code](code/)

On the Greek island of Samos, a mountain stands between a spring and a town. In the sixth century before Christ, the people of the town wanted the water of this spring, and no enemy was to see where it came from. So the way had to lead right through the mountain. An engineer from Megara, [Eupalinos](https://en.wikipedia.org/wiki/Tunnel_of_Eupalinos), let two crews begin at the same time, one on each side. There was only room for two people side by side, and with hammer and chisel, they made 12 to 15 centimetres a day.

They dug for [eight years, and perhaps for fifteen](https://calteches.library.caltech.edu/689/2/Samos.pdf). Nearly all of this time, neither crew saw or heard anything of the other one. More than a kilometre of rock lay between them. And then, deep in the mountain, they met. The two floors were 60 centimetres apart.

![Two lines that cross each other have to meet. Two pictures from above. First, two straight tunnels pass each other in the rock. Below, the northern tunnel goes around soft rock, then both tunnels bend, and their lines cross](images/12-1-two-lines-that-cross-each-other-have.png)

*Two pictures from above. First, two straight tunnels pass each other in the rock. Below, the northern tunnel goes around soft rock, then both tunnels bend, and their lines cross*

How did they do this? Of course, Eupalinos had measured well. He had laid a line over the top of the mountain. In the tunnel, the workers could look back to the entrance, and see whether they were still on the right way. A letter on the wall every 20.59 metres told everybody how far they had come. But the best part is what he did with his doubts. Two straight lines that are only two metres wrong pass each other in the dark, and nobody ever notices it. So shortly before the middle, the tunnels bend, and run toward each other. Two lines that cross each other have to meet. And if one of them had been higher than the other, there was room for this, too. He had raised the roof on one side, and lowered the floor on the other.

Nobody [knows for sure](https://calteches.library.caltech.edu/689/2/Samos.pdf) why the tunnels bend. Perhaps it was only water, or soft rock. But in the account that follows Hermann Kienast, who has measured all of it, it was a plan. We like to believe this. Eupalinos did not trust himself, and that is why it worked.

We do not dig through mountains. But on this Monday, the seven people of Rides stand on different sides of something, too. Rui has begun to count in metres. Fatma is building the bill for the hotels. Both do good work, and neither of them knows what the other one is doing. Selim says that his part will be finished on Friday. *Probably*, he adds. And on the table lie five wishes, and three people want to begin with the same one.

None of this is bad. It only gets bad if nobody notices it. In the mountain, at least eight years went by before anybody knew whether the two sides fitted together. So one question goes through this whole chapter: ***how soon will we find out?***

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea, see for yourself | Say why teams find things out too late, why three jobs at once are never faster than one after the other, and why a green test does not replace a second head |
| L2 | + Formal setup, by hand, code: two changes | Take part in a team from the first day: a branch, a small change, a conflict, a review, and the words that you will hear there |
| L3 | + A merge from scratch, branches that grow old, reading, Friday, the board, notes with a date | Measure how quickly a branch stops fitting, read the work of others in a way that helps, name an honest day, and keep a board on which things get finished |
| L4 | + How often to look, the narrow door, in practice, Rust, guarantees and limits | Lead a team: say how often one should look, let many changes through one door, know when new people help, and what no rule can promise |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [0.9 Your Workstation](../part-00-orientation/09-your-workstation.md) | Git, with `add` and `commit` | L2 |
| [5.5 Testing software](05-testing-software.md) | What a test proves, and what it does not | L2 |
| [5.11 Documenting and deciding](11-documenting-and-deciding.md) | Write first, then talk, and put the reason next to the rule | L2 |
| [1.7 Probability](../part-01-mathematical-foundations/07-probability.md) | Independent events, and drawing with dice | L3 |
| [2.11 Software engineering for ML](../part-02-programming-and-tools/11-software-engineering-for-ml.md) | Checks that run on every push | L4 |
| [5.6 Refactoring and legacy code](06-refactoring-and-legacy-code.md) | Small steps, and the square root behind them | L4 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Crates, and a type of your own | L4 |

Perhaps you work alone. Then your team is the person that you will be in three months, and he cannot be asked. Branches, forecasts and notes with a date help you just as much.

The programs were run with Python 3.15.2, pytest 9.2.0, Git 2.43.0 and Rust 1.100.1 on Linux. We have read the histories of six real programs as they were on December 28, 2026. Nothing in this chapter depends on the clock.

## [L1] The big idea

### Seven people are not seven times one person

If you work alone, you know everything about your program. You know what you changed yesterday, and why. You never have to ask anybody.

With two people, there is one path on which something can be said, or forgotten. With three people, there are three paths. With seven, there are 21, because each of the seven has six others, and every path connects two of them:

```math
\frac{7 \cdot 6}{2} = 21
```

With ten people, it is 45 already. Nobody can keep all of these conversations in his head. So a team never knows everything that it knows. This is not a weakness of its members. It is how teams are.

Good teams do not try to tell everybody everything. They make sure that *something* speaks up as soon as two of them move apart.

### Too late

Ask a team what went wrong in a bad month. You will hear many stories, but they are all built in the same way: *we noticed it too late*.

| What has happened | We notice it by ourselves | What speaks up sooner |
| --- | --- | --- |
| Two changes do not fit together | when both of them are finished | small branches that come together every day |
| Something is wrong | when a guest calls | tests in front of the door, and a second pair of eyes |
| Somebody is stuck | when somebody else asks why it takes so long | a board that everybody can see |
| It will not be Friday | on Friday | a forecast from what has really happened |
| We are building the wrong thing | when it is finished | showing it to somebody every week |
| A shortcut is getting expensive | when nobody dares to touch it any more | a note with a date |

The words on the right sound like the rules of an office. Many teams follow them like that, and nobody can say any more what they are good for. But every one of them is an answer to the same question: ***how soon will we find out?*** If you know the question, you can leave out every rule that does not answer it.

### Make the mountain smaller

Eupalinos had only one meeting, after at least eight years. We are better off, because a program is not made of rock. We can meet every evening.

So there is one idea that comes back in every part of this chapter: **bring small things together, and do it often.** A small change fits longer. It is read sooner. It is easier to say when it will be finished. And if it was wrong, we have lost a day, and not a month. You do not have to believe this. We have measured it.

## [L1] See for yourself

### Write down a number

Before you read on: how many minutes will you need until you reach the word *Summary*? Write down your number, and the time on the clock. We will come back to it.

### Three jobs

Three jobs lie on your table. Each of them takes one week, and for each of them, somebody is waiting. You can do one after the other. Or you work on all three of them every day, a little on each, so that nobody feels forgotten. What is better for the people who are waiting?

Decide first. Then look at the answer of `three_jobs.py`:

```text
one by one   finished after 1, 2, 3 weeks, on average 2
all at once  finished after 3, 3, 3 weeks, on average 3
```

![All at once, and nobody gets anything sooner. One by one, the three jobs are finished after one, two and three weeks. All at once, each of them gets a third of every day, and all three are finished after three weeks](images/12-2-all-at-once-and-nobody-gets-anything.png)

*One by one, the three jobs are finished after one, two and three weeks. All at once, each of them gets a third of every day, and all three are finished after three weeks*

If you do everything at once, nobody wins. The third person waits for three weeks in both cases. The first two have to wait longer, and they get nothing for it. And we have not even counted what it costs to find your way back into a job every morning.

Still, nearly everybody works like this, because it feels friendly. You can say to all three of them: *I have already begun*. But nobody can use something that has been begun. **Stop beginning, and begin finishing.**

### A change that looks harmless

Selim has built something new. If a guest lets the car wait, every minute costs 30 cents, but the first three minutes are free. This is his function:

```python
START, PER_KILOMETRE = 250, 110  # cents
WAITING = 30  # cents for a minute, the first three minutes are free


def price(metres: int, waited: int = 0) -> int:
    fare = START + PER_KILOMETRE * metres // 1000
    if waited > 3:
        fare += WAITING * waited
    return fare
```

And these are his tests. They are green:

```python
assert price(2500) == 525
assert price(2500, waited=10) == 825
```

Read it for one minute. What would you ask him?

Lena asks only this: *What does the fourth minute cost?* Selim looks it up (`fourth_minute.py`):

```text
minutes   Selim   after the question
      0    5.25                 5.25
      2    5.25                 5.25
      3    5.25                 5.25
      4    6.45                 5.55
      5    6.75                 5.85
     10    8.25                 7.35
```

The fourth minute costs 1.20 euros, because as soon as somebody waits for longer than three minutes, the three free minutes have to be paid, too. No guest would have understood this bill.

Why did the test not find it? Because Selim has written it. This is how he had understood the rule, so the code and the test say the same thing, and both of them are wrong. **A test finds out whether the code does what its author thinks. It does not find out whether he thinks the right thing.** For this, you need a second head. And the second head does not need to be a better one. It only has to be another one.

How soon would we have found out? With Lena, after one minute. Without her, on the day on which a guest waits for four minutes, counts, and calls.

## [L2] Formal setup: the way of one change

### From a wish to the main line

In nearly every team, a change goes the same way:

1. There is a **main line**, usually called `main`. This is the version that counts. What stands here goes to the guests.
2. Whoever wants to change something makes a **branch**. This is a line of his own, with a name, on which he may try everything without disturbing anybody.
3. When it is ready, he shows it to the others. On GitHub, this is called a **pull request**: the branch, together with a few sentences that say why.
4. Machines run the tests, and somebody else reads it and asks. This is the **review**.
5. Then the branch is **merged**. Its changes come into the main line, together with everything that others have brought there in the meantime. If two people have changed the same place, there is a **conflict**, and Git asks a human being.

On the command line, it looks like this:

```bash
git switch -c waiting-time               # a branch of your own, and you stand on it
git add prices.py test_prices.py
git commit -m "The first three minutes of waiting are free"
git fetch && git merge origin/main       # what have the others done in the meantime?
git push -u origin waiting-time          # and now ask somebody to read it
```

The common repository lies on a server, and Git calls it `origin`. `git fetch` gets everything that is new there, and `git push` sends your branch to it. The fourth line is the one that most people forget. If you do this every morning, your conflicts stay small.

There is a second way to take over what is new. `git merge` ties both lines together with a knot, so the history shows how it really was. `git rebase origin/main` takes off your own commits, and puts them on top of the newest version, as if you had begun this morning. The history becomes a straight line, and is easier to read. But your commits are new ones afterwards. So never do this with a branch on which somebody else is already building.

### How long may a branch live?

There are three well-known ways to work with branches. They mostly differ in one thing:

| Way | How long a branch lives | Good for |
| --- | --- | --- |
| **Trunk-based development** | A few hours. Everybody brings his work to the main line at least once a day | Programs that run in one place, and have good tests |
| **GitHub flow** | As long as one change needs. A branch, a review, and back to `main` | Most teams, if their changes are small |
| **Git flow** | Often weeks. Next to `main`, there are branches such as `develop`, `release` and `hotfix` | Programs of which several versions are out in the world at the same time |

For many years, Git flow was almost a standard. Vincent Driessen had described it in 2010. Ten years later, he put [a note above his own article](https://nvie.com/posts/a-successful-git-branching-model). He had not been thinking of web apps at that time, he wrote, because these are renewed all the time. Teams that build them should take something simpler, such as GitHub flow. Not many people write such a note on their own success.

The researchers of DORA have been asking teams for years how they work. Their advice is [at most three active branches, and a merge at least once a day](https://dora.dev/capabilities/trunk-based-development/).

And if something takes three weeks? Then the unfinished part comes into the main line, too, but behind a switch that is turned off. The guests do not see it. The others do see it, and do not build past it. Such a switch is called a **feature flag**.

### The words that you will hear

In February 2001, [seventeen people met in a ski hotel in Utah](https://agilemanifesto.org/history.html). They were tired of plans that were perfect, and of programs that nobody needed when they were finished at last. What they wrote down there is called the **Agile Manifesto**. In our words, it says: every few weeks, show something that works to the people who need it, and be ready to change your mind.

Two ways to do this are so common that you will meet their words in every job interview:

| Word | What it means |
| --- | --- |
| **Scrum** | A small team, [usually of at most ten people](https://scrumguides.org/scrum-guide.html), works in rounds of the same length |
| **Sprint** | One of these rounds. It lasts for at most a month, and often for two weeks |
| **Backlog** | The list of all wishes, in their order |
| **Product owner** | The one person who decides about this order |
| **Daily** | Fifteen minutes on every day: is our plan for this round still good? |
| **Sprint review** | At the end of a round, we show what is finished |
| **Retrospective** | And then we ask: what will we do differently in the next round? |
| **Kanban** | No rounds. Cards move across a board, and only a few of them may be open at the same time |

Each of these meetings is a day on which we can find something out. If a team shows nothing in its review, and changes nothing after its retrospective, it has the words, and not the thing.

### An estimate is not a promise

Three different things are called an *estimate*. Most quarrels about Friday come from this:

|  | It says | For example |
| --- | --- | --- |
| **Estimate** | what I believe | *Probably on Wednesday. With luck, on Friday.* |
| **Target** | what somebody needs | *The hotels would like to have it before the summer.* |
| **Promise** | what others may build on | *It is there on February 1. If something gets in the way, you will hear it on January 20.* |

Nobody can make an estimate better by asking for a lower one. It is like the weather. But we can talk about a target, and about what may be left out. And if somebody asks you for an estimate, and then writes down a promise, say it at once.

## [L2] Worked example by hand

### Two wishes for one list

This is a list with five prices, in cents:

```python
START = 250
WAITING = 30
PER_KILOMETRE = 110
LUGGAGE = 100
NIGHT = 200
```

Fuel has become more expensive. So Lena changes `PER_KILOMETRE` to 120, and `NIGHT` to 250. On the same day, Selim changes `START` to 300, and `NIGHT` to 300. Each of them has a branch, and neither of them knows about the other one.

Take a pencil. What should the list look like when both of them are finished?

If you only have the two new lists, you cannot know it. You see that they are different in three places. But you do not see *who* has changed something there. For this, you need a third list, the one from which both of them have begun. It is called the **base**.

|  | Before | Lena | Selim | Together |
| --- | --- | --- | --- | --- |
| `START` | 250 | 250 | **300** | 300, because only Selim has touched it |
| `WAITING` | 30 | 30 | 30 | 30, because nobody has |
| `PER_KILOMETRE` | 110 | **120** | 110 | 120, because only Lena has touched it |
| `LUGGAGE` | 100 | 100 | 100 | 100, because nobody has |
| `NIGHT` | 200 | **250** | **300** | **?** |

Four rules are enough for this:

1. Nobody has touched it: it stays.
2. Only one of them has touched it: his version counts.
3. Both have done the same: this counts.
4. Both have done something different: somebody has to decide.

This is called a **three-way merge**, and Git does nothing else. The program `one_line.py` plays it with real branches:

```text
Auto-merging list.py
CONFLICT (content): Merge conflict in list.py
Automatic merge failed; fix conflicts and then commit the result.

START = 300
WAITING = 30
PER_KILOMETRE = 120
LUGGAGE = 100
<<<<<<< HEAD
NIGHT = 250
=======
NIGHT = 300
>>>>>>> selim
```

The word *failed* sounds bad. But look at it: Git has done four of five lines on its own. In the fifth, it has written down both answers, ours above, and Selim’s below, and now it waits.

### The answer is not in the file

Beginners choose one of the two, throw away the other one, and are glad when the strange signs are gone. But the right answer cannot be found in the file. It is in two heads.

So Lena walks over to Selim. She wanted 250, because of the fuel. He wanted 300, because the drivers earn more at night since January. Now they see that both reasons are true at the same time. They write 350.

Three habits make conflicts harmless:

- **Ask what the other one wanted**, before you delete his line.
- **Look for a line that fulfils both wishes.** Often it is neither of the two.
- **Run the tests again.** What stands there now, nobody has ever tried.

And be glad that Git has asked. A conflict is not an accident. It is the moment in which two people find out that they are working on the same thing. The accident is the case in which nobody asks.

## [L2] Code: two changes that fit, and do not work

### Rui and Fatma

So far, Rides works out its prices in kilometres:

```python
START, PER_KILOMETRE = 250, 110  # cents


def price(kilometres: float) -> int:
    return START + round(PER_KILOMETRE * kilometres)
```

But the map measures in metres. So Rui changes this. He is careful, and also repairs the bill, because it is the only place that calls `price`:

```python
def price(metres: int) -> int:
    return START + PER_KILOMETRE * metres // 1000
```

In the same week, Fatma writes a new file for the hotels. She looks at `price` as it was on the day when she began, and uses it:

```python
from prices import price


def month(rides: list[float]) -> int:
    """What a hotel pays for the rides of its guests, in cents."""
    return sum(price(kilometres) for kilometres in rides)
```

Both of them have written tests, and both are proud of them. The program `together.py` builds a repository in a temporary folder, lets each of them work on a branch, and then brings both together. It does this with real Git:

```text
main           all is well
metres         all is well
hotels         all is well
git merge      Merge made by the 'ort' strategy.
both together  AssertionError: 501.0
```

### Nobody has asked

There is no conflict, because the two have not touched the same file. Git is satisfied. But for two rides that should cost 18.75 euros, a hotel now pays 5.01. Fatma says 2.5, and means kilometres. The function of Rui hears 2.5, and takes it for metres.

Nobody has made a mistake. Each of the two branches is right if it is alone. The mistake lives only *between* them. It came into the world at the moment of the merge, and nobody was standing there.

This is no rare accident. In 2011, Yuriy Brun and his colleagues looked at [the histories of open programs](https://homes.cs.washington.edu/~mernst/pubs/vc-conflicts-fse2011.pdf). Conflicts came often, and they stayed for a long time. And they did not only appear as lines that overlap. Some of them only showed themselves later, in programs that could not be built any more, or in tests that failed.

### A door in front of the main line

What helps? The tests have to run once more. Not over the things that Fatma has written, but over **the things that will stand in the main line after the merge**. Only if they are green, the main line may move:

```python
def knock(shop: Workshop, branch: str) -> str:
    """Try the change together with everything that is inside. Then main may move."""
    shop.git("switch", "-q", "--detach", "main")
    if shop.run("git", "merge", "-q", "--no-edit", branch).returncode:
        shop.git("merge", "--abort")
        return "stays outside, it does not fit any more"
    green, words = shop.tests()
    if not green:
        return f"stays outside: {words}"
    shop.git("branch", "-f", "main", "HEAD")
    return "is in"
```

`--detach` means that we stand at the place of `main`, but without its name. So we can try everything there, and `main` does not notice it. This is what `door.py` says:

```text
metres   is in
hotels   stays outside: AssertionError: 501.0
hotels   is in
main     all is well
```

Rui comes first, and is let in. Then Fatma knocks, and stays outside, because next to the change of Rui, her part does not work any more. She hears it after a few seconds. So she takes over what has changed, counts in metres, too, and knocks again. In all this time, the main line has never been broken.

Graydon Hoare, with whom the language Rust began, wrote about this in 2014, and called it the *not rocket science rule*: a machine takes care that [the main line always passes all of its tests](https://blog.janestreet.com/making-never-break-the-build-scale/). Today, most people say **merge queue**, because the changes stand in front of the door in a line, and only one of them comes in at a time.

Look at the small difference. Many teams run the tests on the branch, see a green tick, and merge. The branch of Fatma had a green tick. So ***how soon will we find out?*** With the door, we find out before the merge. Without it, we find out at the end of the month. And perhaps not even then, because no hotel calls us when its bill is too low.

## [L3] Code: a merge in twenty lines

### Four rules become a program

In the example by hand, line 3 was always line 3. In real files, lines come and go. So first we need to know which line of the old version stands where in the new one. The standard library finds this for us:

```python
def found_again(old: Sequence[str], new: Sequence[str]) -> dict[int, int]:
    """Which line of the old version stands where in the new one?"""
    blocks = SequenceMatcher(None, old, new, autojunk=False).get_matching_blocks()
    return {b.a + i: b.b + i for b in blocks for i in range(b.size)}
```

A line that can still be found in *both* new versions is a quiet place. Something can only have happened between two quiet places, and there, our four rules decide:

```python
def merge(
    base: Sequence[str], ours: Sequence[str], theirs: Sequence[str]
) -> tuple[list[str], int]:
    """All lines, and the number of places where somebody has to decide."""
    here, there = found_again(base, ours), found_again(base, theirs)
    quiet = [n for n in range(len(base)) if n in here and n in there]
    result: list[str] = []
    questions = o = a = b = 0
    for n in [*quiet, len(base)]:
        a_end, b_end = here.get(n, len(ours)), there.get(n, len(theirs))
        before, one, two = base[o:n], ours[a:a_end], theirs[b:b_end]
        if one == before:
            result += two  # only the others have changed something here, or nobody
        elif two in (before, one):
            result += one  # only we have, or both have done the same
        else:
            questions += 1
            result += ["<<<<<<<", *one, "=======", *two, ">>>>>>>"]
        result += base[n : n + 1]
        o, a, b = n + 1, a_end + 1, b_end + 1
    return result, questions
```

### Is it really the same?

For our price list, it writes the same lines as Git. But this is only one list. So `same_as_git.py` invents 1,500 pairs of changes, in which lines are replaced, thrown away and added, and asks both:

```text
no question                 632
of these, the same text     632
questions                   868
of these, Git asks, too     868
```

In 632 cases, nobody has to decide, and both write the same text, letter by letter. In the other 868 cases, both ask. If two questions stand close together, Git makes one of them, so its text can look a little different there.

Now look at what does *not* appear in this function. There is no Python in it, no price, and no ride. A merge knows lines, and nothing else. Three things follow from this:

- **It works for everything that is made of lines**: programs, recipes, laws. For a photo or a spreadsheet, it can do nothing.
- **Neighbours are in each other’s way.** If Lena changes line 3, and Selim changes line 4, there is no quiet place between them, and Git asks. This is why a long list should have one entry on each line.
- **It cannot see what two changes do together.** Rui and Fatma were in different files, so for a merge, they have nothing to do with each other. Only the tests at the door know better.

## [L3] How quickly does a branch grow old?

### 4,000 real changes

While a branch waits, the main line moves on, and one day the two do not fit together any more. How soon does this happen? We do not have to guess. The histories of large open programs lie on GitHub, with every single change of many years.

We have taken four of them: cargo, with which people build programs in Rust, and NumPy, scikit-learn and pandas from the world of Python. From each of them, we have drawn 1,000 changes since January 2023 that were made by people, and not by machines. Then we have asked Git about each one: *would this change still fit if its author had begun on a version that is so many days older, and had never looked at what the others were doing?* The program `history/measure.py` uses `git merge-tree` for this. It tries a merge without touching any file. In all, these were 40,000 merges. And this is what `stale.py` says:

```text
of 100 changes, so many do not fit any more after … days
                       1    2    4    7   14   30   60   90  180  365
cargo                 11   15   20   26   34   48   59   64   73   81
numpy                  8   11   15   19   26   34   43   49   59   72
scikit-learn           7    9   12   17   24   34   44   51   60   71
pandas                12   17   23   30   40   52   60   65   73   82
```

![A waiting change grows old from the first day on. Four rising curves, one for each program. After one day, 7 to 12 of 100 changes do not fit any more, after a week 17 to 30, after a month 34 to 52, and after a year 71 to 82](images/12-3-a-waiting-change-grows-old-from-the.png)

*Four rising curves, one for each program. After one day, 7 to 12 of 100 changes do not fit any more, after a week 17 to 30, after a month 34 to 52, and after a year 71 to 82*

After a single day, about one change in ten does not fit any more. After a week, it is between one in six and nearly one in three. After a month, it is between a third and a half.

Look at the beginning. In all four programs, the first day alone costs about as much as the whole second week. So it does not help much to bring everything together every two weeks. The days that count are the first ones.

### Small fits longer

The same program also sorts the changes by their size:

```text
1 to 10 lines          5    6    8   11   15   21   29   35   43   55
11 to 100 lines       10   14   18   23   33   43   53   59   69   80
101 to 1,000 lines    14   18   26   34   45   60   72   79   87   94
even more             19   26   33   47   61   79   87   91   96   99
```

A large change touches more places, so it finds more people who are in its way. And there is something else. For cargo and NumPy, we can also see how long the changes have really waited:

```text
5,554 changes of cargo and numpy, from the first commit to the door
1 to 10 lines       1,673   half within  0.1 days,   2 of 100 later than a month
11 to 100 lines     2,120   half within  0.5 days,   6 of 100 later than a month
101 to 1,000 lines  1,559   half within  2.0 days,  10 of 100 later than a month
even more             194   half within  5.0 days,  18 of 100 later than a month
```

Half of the small ones were in after about three hours. For the largest ones, it took five days, and for 18 of 100 more than a month. **So a large change pays twice. It waits longer, and every day of waiting costs it more.**

### One list for all

Which files do they fight about? We looked, and had to laugh. Whoever repairs something in pandas also writes a line into the list *What is new*. This is always the same file, and often even the same place in it. Of the 30 changes that do not fit after a week, 13 meet in this list. The programs would often have gone together. Only the news about them did not.

Until October 2024, scikit-learn had such a list, too. Then its team gave it up. Since then, every change brings a small file of its own, and a program makes the list out of them when a new version comes out:

```text
after a week, of 100 changes           do not fit   meet in the list
pandas, one list for all                       30                 13
scikit-learn, with one list for all            23                  9
scikit-learn, with one file for each           10                  1
```

![Small changes fit longer, and one list for all is a trap. After a week, 11 of 100 small changes do not fit any more, and 47 of 100 very large ones. With one list of news for all, it is 30 of 100 in pandas and 23 in scikit-learn. Since every change has a file of its own, it is only 10 in scikit-learn](images/12-4-small-changes-fit-longer-and-one-list.png)

*After a week, 11 of 100 small changes do not fit any more, and 47 of 100 very large ones. With one list of news for all, it is 30 of 100 in pandas and 23 in scikit-learn. Since every change has a file of its own, it is only 10 in scikit-learn*

This is not a perfect experiment. The fall from 23 to 10 is larger than the list alone can explain, so other things must have changed as well. But the column on the right is clear.

So look for the places at which everybody passes by: a list of news, a file with all settings, a table with all addresses. **Give everybody a file of his own, and let a program put them together.** This may be the cheapest rule of the whole chapter.

### Every morning

With the same trick, Git can tell us who will get into whose way, long before anybody merges anything:

```python
def fits(shop: Workshop, one: str, two: str) -> bool:
    """Would these two go together? Git tries it, and does not touch any file."""
    return shop.run("git", "merge-tree", "--write-tree", one, two).returncode == 0
```

The program `morning.py` asks this for every pair of open branches. For a small Rides with four of them, it says this:

```text
branch      by     days  lines  fits to main   in the way of
names       Lena     20      2  no             metres
metres      Rui       7     10  no             names, tens
hotels      Fatma     4      9  yes            -
tens        Paula     1      2  yes            metres
```

One look, and you know what to talk about today. The branch of Lena has two lines, and is twenty days old. What is it still waiting for? Rui and Paula are working on the same line, and it is better if they notice it now than next week. And Fatma? As far as Git can see, all is well with her. You know that it is not. This table only sees lines. For everything else, we still need the door.

## [L3] Reading what the others have written

### What it is really good for

In 2013, Alberto Bacchelli and Christian Bird asked people at Microsoft why they read the code of their colleagues. Most of them said: to find mistakes. Then the two looked at what was really written in the remarks. [Mistakes appeared less often than everybody had thought](https://microsoft.com/en-us/research/?p=164195). The reviews were good for something else. People learned what the others were doing, and together they found better ways.

This is no disappointment. After a review, two people know this place in the program. If Selim is ill, Lena knows what the fourth minute costs.

At Google, nearly every change is read by somebody before it counts. When [five researchers](https://doi.org/10.1145/3183519.3183525) looked at this in 2018, [half of the changes had at most 24 lines](https://fileadmin.cs.lth.se/events/SWatLTH/20201008/SoderbergGoogle.pdf). Half of them had their yes in less than four hours. And in more than three of four cases, one single reader was enough. These numbers belong together. Whoever can read a change in ten minutes does it between two other things. In our own measurement, half of the changes of NumPy have at most 23 lines.

### How to ask for it

A change comes with a letter. This is the one that Selim should have written (`change.md`):

```markdown
# The first three minutes of waiting are free

So far, the drivers wait for nothing. From now on, a minute costs 30 cents.
The first three are free, because nobody finds his keys at once.

Please look at `price` first. I am not sure about the border:
is the fourth minute the first one that costs something?

Not in here: the text on the bill. This will be the next change.
```

There are four things in it. What happens, in one sentence. Why. Where one should look first, and what the author is not sure about. And what is missing on purpose. The third one is worth the most. Whoever says where he is not sure gets help in this place. Whoever says nothing gets remarks about names.

And one change does one thing. If you tidy up on your way, put it into a change of its own. Otherwise, nobody can see which of the 300 lines is the important one.

### How to read

Begin outside, and then go in:

1. **Do we want this at all?** Read the letter first, and not the code.
2. **Is it in the right place?** Think of the rooms from chapter [5.9](09-architectural-styles.md).
3. **What happens at the borders?** The fourth minute, the empty list, two guests at the same moment, the second tap on the button.
4. **What do the tests not say?** Selim had tested the tenth minute, and not the fourth one.
5. **Will I understand this in a year?**

Spaces, long lines and the order of the imports are not on this list. A machine looks at them, before a human being begins to read. If you are looking for spaces, you will not find the fourth minute.

### How to say it

In chapter [5.11](11-documenting-and-deciding.md), remarks came in three kinds: a question, a wish, and a stop. It helps to write the kind in front of them:

| Instead of this | Write this |
| --- | --- |
| *This is wrong.* | **Question:** *What does the fourth minute cost?* |
| *Ugly name.* | **Wish:** *I would call it `waiting_fee`. But you decide.* |
| *I do not like this.* | **Stop:** *If a guest taps twice here, he pays twice. I have tried it.* |
| Nothing at all | *I did not know that one can do it like this. Thank you!* |

Only a stop holds a change back. The author thinks about the wishes, and may say no. If every wish becomes a stop, everything has to wait, and you know by now what waiting costs.

Talk about the code, and not about the person. *You have forgotten the night* is an accusation. *The night is missing here* is a help. And if you have answered each other three times, stand up, and talk.

### Reading comes first

A change that waits for a reader costs twice. It grows old, as you have seen. And its author cannot go on, so he begins something new. In the evening, two things are open, and not one.

So many good teams have this rule: **whoever has finished something first reads what is waiting, and only then begins something of his own.** Nobody has to jump up for it. But no change waits for longer than a day. In the part about the board, you will see what this does for the whole team.

The fastest review does not take any time at all. Two people sit in front of one keyboard, and one of them reads while the other one writes. This is called **pair programming**. It needs two people, so keep it for the difficult places, and for somebody who is new.

So ***how soon will we find out*** that something is wrong? In Selim’s case, it took one question. But somebody had to ask it on the same day, while he still knew what he had been thinking.

## [L3] Why Friday is nearly always wrong

### Five steps

Selim has five steps in front of him, one for each day until Friday. For each of them, he has a good feeling. With such things, he is on time in eight of ten cases. So everything will be ready on Friday, will it not?

All five steps have to go well. If they have nothing to do with each other, we may multiply:

```math
0.8 \cdot 0.8 \cdot 0.8 \cdot 0.8 \cdot 0.8 = 0.8^5 \approx 0.33
```

In one of three weeks, it works, and in two of three, it does not. Selim does not lie. He thinks of the week in which everything goes well, and this week exists. It is only not the usual one. Psychologists call this the **planning fallacy**.

But could he not simply remember how it was the last time? This is just the difficulty. In 2005, [Michael Roy and his colleagues](https://doi.org/10.1037/0033-2909.131.5.738) went through the research about this (found through PubMed). People do not only look into the future with too much hope. They also remember old jobs as shorter than they really were. So do not ask your memory. Write it down.

### 8,252 real tasks

A software company has done this for more than ten years. Before each task, somebody wrote down how many hours it would take, and afterwards, how many it had taken. Then the company gave [the whole list](https://github.com/Derek-Jones/SiP_dataset) to everybody, without the names. This is what `estimates.py` finds in it:

```text
8,252 tasks: 55,494 hours were said, and 55,297 needed
  less than a quarter      5%
  a quarter to a half     10%
  a half to the whole     18%
  exactly as said         37%
  up to one and a half    13%
  up to twice              7%
  up to four times         7%
  even more                3%
```

Read the first line twice. In more than ten years, all estimates together were wrong by less than half a percent. Nobody can do this better. And now look at the single tasks. Only 37 of 100 took exactly as long as somebody had said. And even here, politeness may have helped, because whoever writes down his hours still knows what he has said. 15 of 100 took less than half of the time, and one in ten took more than twice as long.

![On the whole right, and one by one mostly not. Eight bars. Of 100 tasks, 33 took less time than somebody had said, 37 exactly as long, and 30 took longer. For 5, it was less than a quarter, and for 3, more than four times as long](images/12-5-on-the-whole-right-and-one-by.png)

*Eight bars. Of 100 tasks, 33 took less time than somebody had said, 37 exactly as long, and 30 took longer. For 5, it was less than a quarter, and for 3, more than four times as long*

**On the whole, the estimates are right. One by one, they are not.** What is too much here is too little there, and if there are thousands of them, this cancels out. So a company can plan its year with them. But you cannot plan your Friday like this, because your week has five tasks, and not eight thousand.

### A day of work is not a day

There is a second reason. An hour of work is not an hour on the clock:

```text
hours of work      tasks   on the same day   half within   80 of 100 within
   0 to    1         2,696               73%        0 days             2 days
   1 to  3.5         2,708               54%        0 days            14 days
 3.5 to    7         1,218               36%        2 days            41 days
   7 to   14           752                9%        9 days            68 days
  14 to   35           521                1%       26 days            95 days
```

Take the third line. These tasks needed half a day of work, or one day, and not more. But only 36 of 100 were finished on the day of the estimate. For 20 of 100, it took longer than 41 days.

The work had not become any longer. Something had come in between: a question, a phone call, another task, a holiday. So the smallest part of the time was work, and the largest part was **waiting**. Whoever wants to be faster should look there first. The next part is about this.

### Let the past speak

What should Selim say, then? He has a list of his last twelve jobs, with what he had said, and with what had become of it. Seven times, he was on time. One job took three times as long. Now we play his week 10,000 times. For each of his five steps, we draw one of the old jobs, and let the step go just as wrong as that one did:

```python
def play(
    steps: Sequence[float], past: Sequence[tuple[float, float]], rounds: int = 10_000
) -> list[float]:
    """For every step, draw one of the old jobs: it goes wrong just as that one did."""
    rng = random.Random(512)
    factors = [real / said for said, real in past]
    return sorted(
        sum(step * rng.choice(factors) for step in steps) for _ in range(rounds)
    )
```

Then we count how often he is finished by which day (`friday.py`):

```text
five steps, each on time in 8 of 10 cases: all of them in 33%
Selim was on time 7 times out of 12

Fri             8%  ########
Mon of week 2  36%  #############################
Tue of week 2  60%  #######################
Wed of week 2  81%  #####################
Thu of week 2  92%  ###########
Fri of week 2  97%  #####
Mon of week 3 100%  ##
```

For Friday, the dice give him 8 percent. This is one time in twelve. But they also show him a day that he can name with a good conscience. With *Wednesday*, he is right in 81 of 100 cases. This is called a **Monte Carlo forecast**, after the casino. It does not need better estimates. It needs a list of the old ones.

### Does this hold?

Twelve invented jobs do not prove anything. But we have 8,252 real ones, so we can try it. For every person in this company, we let the last 25 tasks say how long the next five will take. Then we look at what really happened. We can do this 1,573 times:

```text
five tasks, 1,573 times: was it enough?
  the sum of the estimates   48%
  50%                        50%
  80%                        74%
  90%                        84%
```

The sum of the five estimates was enough in 48 of 100 cases. You could throw a coin just as well. The time that the dice had called *80 percent* was enough in 74 of 100 cases. This is not quite what they had promised. Bad tasks come in groups, for example if a whole project is difficult, and our dice know nothing about it. But this is much nearer to the truth than a coin.

So if somebody asks you for a day, you can answer like this:

> *Wednesday, with about 80 percent. Friday is possible, but I would not bet on it. If the bank has not answered by Tuesday, it will be later, and then you will hear it from me.*

A day, a number, and a sign on which we can see early that it is going wrong. ***How soon will we find out?*** On Tuesday, and not on Friday evening.

## [L3] A board on which things get finished

### A card at the gate

In Tokyo, there is a park next to the palace of the emperor. At the entrance, every visitor [gets a small card, and at the exit, he gives it back](https://www.nimblework.com/kanban/what-is-kanban/). This is all. But there is only a certain number of cards. If all of them are in the park, the next visitor has to wait until somebody comes out. Nobody has to count heads. It was here that David Anderson [saw what such cards could do for programmers](https://www.packtpub.com/free-ebooks/kanban-in-30-days). The idea itself is older, and comes from the car factories of Toyota. It is called **Kanban**.

In a team, the cards hang on a **board**. There is one card for each task, and it moves from the left to the right: *to do*, *in work*, *waiting for a reader*, *finished*. And above it stands a number that says how many cards may be open at the same time. This is the **limit**.

### Thirty-five open cards

What is a good limit? The program `board.py` plays it. Seven people work on cards that need 2 to 20 hours, and 8 on average. When a card is written, somebody else has to read it, and this takes an hour. And it is like in real life: everybody would rather begin something new than read the work of others. They only read if the limit does not allow any new card. We let them work for 1,000 weeks:

```text
at most       open    finished in a week    days from start to end
   3 cards      3.0          13.4                   1.1
   5 cards      5.0          22.1                   1.1
   7 cards      7.0          28.9                   1.2
   8 cards      8.0          31.0                   1.3
  10 cards     10.0          31.1                   1.6
  14 cards     14.0          31.1                   2.2
  21 cards     21.0          31.1                   3.4
  35 cards     35.0          31.1                   5.6
  70 cards     69.9          31.1                  11.2
```

![More open cards, and not one more is finished. With 3 open cards, seven people finish 13 in a week, and with 8, they finish 31. After this, the number stays the same. But the days from the start to the end of a card go on rising, from 1.3 with 8 open cards to 11.2 with 70](images/12-6-more-open-cards-and-not-one-more.png)

*With 3 open cards, seven people finish 13 in a week, and with 8, they finish 31. After this, the number stays the same. But the days from the start to the end of a card go on rising, from 1.3 with 8 open cards to 11.2 with 70*

With three cards, four people stand around. With eight cards, everybody has something to do. And then comes the surprise: from here on, nothing gets better any more. With 35 open cards, the team finishes just as many as with 8. Only every single card is on its way for 5.6 days, and not for 1.3. And surely everybody feels very busy.

**More open cards do not bring more finished ones. They only make every card older.** And what happens to a change that is five days older, you have seen at the branches.

### The law of Little

This is not something special about our game. It is a law that John Little proved in 1961, and it holds for every queue:

```math
L = \lambda \cdot W
```

*L* is the number of things that are open, on average. *λ* says how many come in on a day, and how many go out again. *W* is the time that each of them stays. With 31 finished cards in a week of five days, 6.2 go out on each day. So with 35 open cards, one of them needs 35 / 6.2 = 5.6 days. It does not matter in which order they are done, how long each one takes, or whether we are talking about cards, patients, or visitors in a park.

You can check this with the company from the last part. We have counted its open tasks, day by day, for more than ten years:

```text
2.08 new tasks a day, and each is open for 37.0 days:
2.08 x 37.0 = 76.9. Counted day by day: 76.9
```

The law leaves only two ways to be faster. You can finish more on every day, which is hard. Or you can have less open at the same time. You can begin with this on Monday.

### Reading first, once more

Do we need a limit at all? Our program knows a second kind of people. If they are free, they first look whether something is waiting for a reader, and only then begin something new. For them, the limit is 70, so nobody holds them back:

```text
  70 cards      7.6          31.1                   1.2   read first, then begin
```

They finish the same number, in the shortest time of all, and have fewer than eight cards open. So the limit is not the point. It is a crutch for people who find it hard to finish things. It says to them: *you may not begin anything now. So what can you help to finish?*

### Three people want to begin with the same wish

Now back to Monday, with its five wishes. Behind each of them, we write two numbers. How many weeks does the team need for it? And how many euros does every week cost in which it is not there?

| Wish | Weeks | Euros a week | Euros for each week of work |
| --- | --- | --- | --- |
| A tip in the app | 1 | 400 | 400 |
| A second language | 2 | 700 | 350 |
| Hotels pay once a month | 3 | 900 | 300 |
| Lost umbrellas | 1 | 150 | 150 |
| Dark mode | 2 | 100 | 50 |

The rule is simple: divide the euros by the weeks, and the largest number comes first. The program `order.py` has compared this with all 120 possible orders:

```text
by the rule              9,850 euros lost
the best of 120 orders   9,850
first the hotels        10,450
the worst order         15,250
all five at once        17,250
```

The rule always finds the best order. But the last two lines are more important. Three people want to begin with the hotels, and they are wrong by 600 euros. This is not worth a quarrel. If somebody wants to make everybody happy, and begins with all five wishes on the same Monday, he loses more than with the worst order of all.

Nobody knows such euros exactly. If you do not trust them, begin with the smallest wish. Then nobody gets his wish later than he would with all five at once, and nearly everybody gets it sooner.

And the board has one more use. ***How soon will we find out*** that somebody is stuck? A card that has not moved for three days is a question. We do not look at the board to see who is working. We look at it to see what is standing still.

## [L3] Debts, and notes with a date

### What is a debt?

Sometimes, a shortcut is the right way. The hotels are waiting. So Fatma writes the list of hotels into the program, and not into the database, and this saves three days. In 1992, Ward Cunningham found a word for this. He was building a program for people who deal with money, so he took a word that they knew: [“Shipping first-time code is like going into debt.”](https://queue.acm.org/detail.cfm?id=2168798) A small debt makes you faster, as long as you pay it back soon. If you do not, you pay **interest**: every change in this place takes longer than it should.

So **technical debt** is not a swear word for bad code. It is a loan, and somebody has got something for it.

Martin Fowler gives [a small example](https://martinfowler.com/bliki//TechnicalDebt.html). In a tidy program, a new function would take four days. In the untidy one, it takes six. The two days are the interest. Tidying up would take five days. For a single function, this is not worth it, because 5 + 4 is more than 6. But if three functions are coming, it is 5 + 3 · 4 = 17 days against 3 · 6 = 18 days, and it begins to pay.

There is one difference to a real loan. A bank wants its interest every month. A program only wants it **when you come to this place**. An ugly corner into which nobody ever goes costs nothing. In chapter [5.6](06-refactoring-and-legacy-code.md), we have counted which places change all the time. Repair these, and leave the others alone.

### Four ways into debt

Fowler also asks [two questions](https://martinfowler.com/bliki/TechnicalDebtQuadrant.html) about every debt. Was it wise, and did we know it? This gives four kinds:

|  | We knew it | We only see it now |
| --- | --- | --- |
| **Wise** | *The hotels need it on February 1. We will pay it back in March.* | *Now that it works, we know how we should have built it.* |
| **Foolish** | *We have no time for tests.* | *What is a test?* |

The debt on the upper right side happens to everybody, even to the best. Whoever builds something for the first time learns while he is doing it. In the debt on the upper left side, the second sentence is the important one: *we will pay it back in March*. Does this ever happen?

### Later

In a program, this sentence usually looks like this: `# TODO: do this better`. We wanted to know what becomes of such notes. So we have looked at five programs as they were one, two, and up to six years ago. How many of the notes that stood there still stand there today, word for word? This is `notes.py`:

```text
of 100 notes that stood there … years ago, so many still do, word for word
                   1     2     3     4     5     6
cargo             90    75    62    37    49    38
django            92    76    75    65    61    54
numpy             93    78    74    70    64    52
scikit-learn      89    85    76    63    32    45
pandas            83    76    71    57    53    41
```

After a year, about nine of ten are still there. After six years, it is still nearly every second one. Researchers have looked at many more programs, and found that [about 61 percent of such notes are never removed](https://arxiv.org/pdf/2411.13777). *Later* is a polite word for *never*.

But in one of our five programs, many notes are of another kind. In scikit-learn, they name a version, such as `# TODO(1.11): remove this`. When version 1.11 comes, it has to be gone. Compare the two kinds:

```text
scikit-learn   with a version   without one
1 year ago        2 of  86 left     449 of 506 left
2 years ago       0 of 152 left     351 of 414 left
3 years ago       0 of  89 left     259 of 340 left
4 years ago       0 of 122 left     206 of 325 left
of the 449 with a version, 10 got a later one
```

![A note with a date goes away, and a note without one stays. Five falling lines for notes without a date. After one year, 83 to 93 of 100 are still there, and after six years, 38 to 54. The line for notes with a version lies at 2 after one year, and at 0 after two years](images/12-7-a-note-with-a-date-goes-away.png)

*Five falling lines for notes without a date. After one year, 83 to 93 of 100 are still there, and after six years, 38 to 54. The line for notes with a version lies at 2 after one year, and at 0 after two years*

It is the same program, with the same people. Of the notes with a version, not a single one is left after two years, and only ten of them were put off. Of the notes without one, 85 of 100 are still there.

Let us be fair. These are not the same notes. Whoever writes down a version already knows what has to be done, for example taking away an old function. *This could be nicer* has no date, because nobody can say when it would be nice enough. But we can learn something from this, too. **If you cannot say what has to be done, and when, it is not a debt. It is a sigh.** Take it away, or turn it into a card on the board.

### A note that turns red

A date only helps if somebody looks at it. This is work for a test. The program `due.py` reads all notes, and speaks up when their day has come:

```python
def check(folder: Path, today: date) -> list[str]:
    """What has to be done now: notes whose day has come, and notes without a day."""
    return [
        f"{place}  {f'since {day}' if day else 'no day'}: {words}"
        for day, place, words in notes(folder)
        if day is None or day <= today
    ]
```

This is what it says about two files of Rides, in February and in March:

```text
$ python3.15 due.py 2027-02-01
hotel.py:8  no day: what if somebody writes it differently?

$ python3.15 due.py 2027-03-01
bill.py:5  since 2027-02-15: old phones still send kilometres. Then take this away.
hotel.py:8  no day: what if somebody writes it differently?
```

It is strict. A note without a day is red from the first moment. And of course, anybody may move a day. But then he has to do it, and everybody can see it in the change.

***How soon will we find out*** that a shortcut has become too expensive? On the day that we have written next to it ourselves.

## [L4] How often should we look?

### The same square root

Everything in this chapter says: look often. But looking costs something, too. If seven people stand in front of a screen every hour to show each other what they have done, nobody does anything else any more. So how often is right?

In chapter [5.6](06-refactoring-and-legacy-code.md), we asked this for one person. How large should a step be, if the tests take time, and mistakes have to be found? For a team, it is the same calculation. One look costs the time *c*. On average, somebody takes a wrong turn after the time *m*. Whatever is done between the wrong turn and the next look is lost. If we look after every time *T*, we lose about this part of our time:

```math
\frac{c}{T} + \frac{T}{2\,m}
```

The first part pays for the looking. The second one is the work behind a wrong turn, which is noticed half a round later, on average. The first part falls with *T*, and the second one rises. Together, they are the smallest at

```math
T^{*} = \sqrt{2\,c\,m}
```

The program `look.py` works this out for three kinds of looking. The tests take one minute, and we make a slip in every hour. Bringing two parts together takes 15 minutes, and every five days, something does not fit. And showing our work to the hotel costs half a day, and we misunderstand each other every twenty days:

```text
                                 look every    lost    if we look four times less often
the tests, while we write        11 minutes     18%           31%
bringing both parts together      4.5 hours     11%           21%
showing it to the hotel            4.5 days     22%           37%
```

Nobody knows his *m* exactly, so do not believe the numbers. Believe the form. Run the tests every few minutes, come together every day, and show something every week. These are the most famous rules of agile teams, and all of them come out of one square root. It also tells you when they change:

- **If a look becomes four times cheaper, look twice as often, and lose half as much.** This is why good teams spend so much time on fast tests, and on a button that brings the newest version to the hotel.
- **If you are new in a field, look more often.** Your *m* is small there.
- **What is right for others may be wrong for you.** If your program runs in a pacemaker, a look may cost months, and not half a day.

### The man who did not want the waterfall

In 1970, Winston Royce drew a picture of how large programs were made. First come all the wishes, then the plan, then the program, then the tests, and at the end, somebody uses it. Today, this is called the **waterfall**, and for decades, people have worked like this and named him as their witness. But below his picture, [he wrote](https://learn.microsoft.com/en-us/archive/blogs/alanpa/waterfall-waterfall) that this way is “risky and invites failure”. His reason is ours. Only the tests show whether the plan was any good, and they come at the very end. Then one may have to begin from the front again. His advice was to build everything twice, and to learn from the first, small one.

***How soon will we find out?*** In a waterfall, only once, and at the end. This is how it was in the mountain.

## [L4] When the door is too narrow

### Twenty-two changes a day

Our door needs a few seconds for a change. The compiler of Rust has the same door, but there, [a run of all tests takes several hours](https://rustc-dev-guide.rust-lang.org/tests/ci.html). When it took three and a half hours, the team wrote that [at most seven changes a day](https://xampprocky.github.io/rust-forge/infra/docs/rustc-ci.html) could pass like this. But in 2026, 8,072 changes have come in. This is 22 a day. How is this possible?

They let in several at once. Somebody makes a **batch** of small changes, and the tests run only once, over all of them together. If they are green, all of them are in. If they are red, one of them is the culprit, and has to be found.

This idea is older than all our programs. In the Second World War, the American army wanted to find out which of its many recruits had syphilis, and [the idea of testing a whole group at once comes from there](https://doi.org/10.1080/00031305.2017.1366367) (found through PubMed). Robert Dorfman described it in 1943. Mix a little blood of several men, and test it only once.

### How many at once?

If the batch is small, we need many runs. If it is large, there is nearly always a bad one in it. Let *p* be the chance that a single change is bad. Then a batch of *n* changes is green with the chance (1 − *p*)ⁿ. If it is red, we test every one of them alone. So for each change, we need this many runs:

```math
\frac{1}{n} + 1 - (1 - p)^{n}
```

The first part is its share of the common run. The rest is the chance that it needs one more run of its own. This is `batches.py`:

```text
one change in …   best batch   runs for 100 changes   with halves
      10 is bad            4                     59            61
      20 is bad            5                     43            42
      50 is bad            8                     27            24
     100 is bad           11                     20            16
     200 is bad           15                     14            10
```

If one change in fifty is bad, eight at once are best, and 100 changes need 27 runs, and not 100. The last column has a better idea for the red batches. Cut them in the middle, and test both halves, again and again, until the culprits stand alone. The rarer the mistakes are, the more this helps.

Now look at the first line. If one in ten is bad, we still need about 60 runs, with or without halves. So a wide door begins in front of the door. **Whoever gets into the line should have his own tests behind him**, and the common run should only find what nobody could have known alone.

### What Rust really does

The history of the compiler shows every change that has come in since 2016, and how many runs were needed for them. This is the second part of `batches.py`:

```text
the compiler of Rust: changes, runs that let them in, changes in one run
2016   3,279   1,974    1.7   44% came in a batch, half of the batches had 8 or more
2018   3,964   2,048    1.9   53% came in a batch, half of the batches had 11 or more
2020   5,538   2,132    2.6   70% came in a batch, half of the batches had 7 or more
2022   6,346   2,391    2.7   73% came in a batch, half of the batches had 7 or more
2024   7,374   2,603    2.8   76% came in a batch, half of the batches had 7 or more
2026   8,072   1,656    4.9   90% came in a batch, half of the batches had 7 or more
```

![More than twice as many changes, and fewer runs of the tests. Two lines from 2016 to 2026. The changes that came into the compiler of Rust rise from 3,279 to 8,072 in a year. The runs of all tests that let them in go up and down, and end lower than they began, at 1,656](images/12-8-more-than-twice-as-many-changes-and.png)

*Two lines from 2016 to 2026. The changes that came into the compiler of Rust rise from 3,279 to 8,072 in a year. The runs of all tests that let them in go up and down, and end lower than they began, at 1,656*

In ten years, the changes have more than doubled, and since 2023, the runs have become fewer and fewer. Today, one run lets in nearly five changes, and nine of ten changes come in a batch. In the middle, such a batch has seven of them. By our formula, this would be right if one change in forty were bad. But we can only see the runs that went well. How many were red does not stand in the history.

All this has its price. ***How soon will we find out?*** A few hours later, because if a batch is red, seven people wait for one of them. So [changes that are dangerous](https://forge.rust-lang.org/release/rollups.html) never come into a batch. They go through the door alone.

## [L4] In practice

### One page for seven people

If the rules only live in seven heads, they are seven different sets of rules. So the team writes them on one page, next to the code. This is `agreement.md` of Rides:

```markdown
# How we work together

1. `main` is always green. Nothing comes in without passing the door.
2. A branch lives for two days at most. What takes longer comes in pieces,
   behind a switch.
3. No change waits for a reader for longer than until the next morning.
   Whoever has finished something reads first.
4. One reader is enough. For money and for passwords, it is two.
5. At most eight cards are open.
6. A day always has a number: *Wednesday, 80 percent*.
7. Every note that says *later* has a day. On this day, a test turns red.
8. On the first Monday of the month, we ask: which of these rules has not told
   us anything for a long time? We take it away.
```

The last rule is the most important one. Every rule costs a little on every day. It is only worth this if it tells us something sooner than we would have noticed it ourselves.

### What a machine should do

| Agreement | Who looks after it |
| --- | --- |
| Spaces, long lines, the order of the imports | `ruff format` and `ruff check`, before anybody reads |
| Numbers are not mixed up with texts, or metres with kilometres | The types, with `mypy --strict` or the compiler of Rust |
| The main line is green | A merge queue, or our `door.py` |
| Somebody who knows the place has read it | A file `CODEOWNERS`. It says for every folder who has to be asked |
| A change comes with a letter | A template with the four questions |
| Notes have a day | `due.py`, as one of the tests |
| Who is in whose way? | `morning.py`, every night |

If a machine says something, nobody takes it personally. It says it at once, it says it to everybody, and it never gets tired of it. So people can keep their eyes for the fourth minute.

### If you are far apart

If a team works in Lisbon, Istanbul and Tokyo, it has hardly any hours in common. Then a question that would take one minute at the next table costs a whole day. So the cards have to be smaller, the letters better, and everything that was decided has to stand on a page, as in chapter [5.11](11-documenting-and-deciding.md). It is worth it even if all of you sit in one room. After a year, two of you will not sit there any more.

### An assistant with ten changes

Today, an AI assistant can write ten changes while you drink a coffee. Think of the board. If writing becomes faster, and reading does not, nothing more gets finished. The cards only pile up in the column *waiting for a reader*, and there they grow old. So the limit also holds for the assistant. Its changes have to be small, they have to come with a letter, and they have to pass the same door as all others. The whole next chapter is about this.

### What goes wrong

| What you see | What is behind it | What helps |
| --- | --- | --- |
| *Looks good to me*, after one minute, for 800 lines | Nobody can read 800 lines | Send it back, and ask for four pieces |
| The branch `new-version` is four months old | It had been planned for two weeks | Merge `main` into it today, and bring in a first piece tomorrow |
| In the daily, everybody reports to the boss | They are talking about who works | Begin at the right end of the board: what is nearly finished, and what is it waiting for? |
| In every round, a third of the cards is left over | The plan was a wish | Count how many you finished in the last rounds, and plan with this number |
| All changes are read by the same person | Nobody else feels responsible, and nobody else learns the place | The newest person reads first, and asks |
| Twelve good ideas in every retrospective, and nothing changes | None of them has a name on it | One idea, one name, one day |
| Everything is *urgent* | Nobody decides about the order | Two numbers for each wish, and then the rule |

## [L4] Rust: agreements that the compiler knows

### Metres are not a number

In Python, we only noticed the trouble between Rui and Fatma when a test ran over both parts together. In Rust, it can be noticed sooner. For this, Rui does not count in numbers, but in a type of his own:

```rust
/// A way in metres. Nobody can take it for kilometres.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Metres(pub u32);

const START: u32 = 250; // cents
const PER_KILOMETRE: u32 = 110;
```

```rust
pub fn price(way: Metres) -> u32 {
    START + PER_KILOMETRE * way.0 / 1000
}
```

Fatma’s old function still thinks in kilometres (`refused/hotel.rs`). Git sees no conflict between the two. But the compiler does not even begin to build the program:

```text
error[E0308]: mismatched types
 --> hotel.rs:7:42
  |
7 |     rides.iter().map(|&kilometres| price(kilometres)).sum()
  |                                    ----- ^^^^^^^^^^ expected `Metres`, found `f64`
```

Now the door does not need a test for this any more. It is enough to build both parts together. **A type is an agreement between two people, and the compiler reads it out to everybody who forgets it.** Without the new type, this only works as long as the old number was an `f64` and the new one is a `u32`. If both of them had used `f64`, the compiler would have been just as satisfied as Git.

### The same rules for all crates

The two parts are two crates in one workspace. What all crates agree on stands once, in the `Cargo.toml` above them:

```toml
[workspace.lints.rust]
unsafe_code = "forbid"
unfulfilled_lint_expectations = "deny"

[workspace.lints.clippy]
todo = "deny"
dbg_macro = "deny"
```

Every crate then only says that it takes part, with `[lints]` and `workspace = true`. A second file, `rust-toolchain.toml`, says with which compiler we work:

```toml
[toolchain]
channel = "1.100.1"
components = ["clippy", "rustfmt"]
```

When we ran this for the first time, our computer did not have a compiler under this name yet. `rustup` got it, without being asked. So nobody can say any more: *but on my computer, it works*.

### A hole, and an excuse

Rust has two kinds of notes that the compiler can read itself.

The first one is `todo!()`. It is a hole that you may leave open for an hour. The program can be built, and whoever steps into the hole while it is running gets your message. But our rule says that nobody passes the door with it:

```text
cargo check: fine
error: `todo` should not be present in production code
  --> hotels/src/lib.rs:19:5
   |
19 |     todo!("ask Fatma how {name} is written")
   |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
```

The second one is an excuse. In the crate `prices`, there is a function that nobody calls at the moment. The compiler would complain about it. With `#[expect(…)]`, we tell it that we know this, and why:

```rust
/// One euro for the driver, for every ten kilometres.
#[expect(dead_code, reason = "the bonus comes back on March 1, ask Fatma")]
fn bonus(way: Metres) -> u32 {
    way.0 / 10_000 * 100
}
```

The best thing happens in March. As soon as somebody calls `bonus`, our excuse is not true any more, and the compiler says so, together with the reason that we had written down:

```text
error: this lint expectation is unfulfilled
  --> prices/src/lib.rs:22:10
   |
22 | #[expect(dead_code, reason = "the bonus comes back on March 1, ask Fatma")]
   |          ^^^^^^^^^
   |
   = note: the bonus comes back on March 1, ask Fatma
```

The older `#[allow(…)]` would have stayed there for ever. An `#[expect(…)]` does not even need a date. It notices on its own when its time is over. In Python, there are two things of this kind. A test with `xfail(strict=True)` is expected to fail, and turns red as soon as it passes. And `mypy --strict` reports every `# type: ignore` that is not needed any more.

***How soon will we find out*** that we do not need an excuse any longer? At the next build.

## [L4] Guarantees and limits

### What each rule promises

| What you have | What you know | What you do not know |
| --- | --- | --- |
| A green main line | All tests that we have run through, over everything together | What nobody has tested |
| No conflict in Git | Nobody has touched the same lines | Whether both parts go together |
| A yes in the review | One more person has read it, and found nothing | Whether it is right |
| *Wednesday, 80 percent* | In the past, such a day was kept in about three of four cases | Whether this time is like the past |
| A board with a limit | What has been begun is soon finished | Whether it was the right thing |
| A note with a day | On this day, somebody has to look at it | Whether he will pay |

No rule makes a bad idea better. It only makes sure that we notice it sooner.

### Three more people

The work is late, and the boss offers three more people. That is kind of him. But in 1975, Fred Brooks wrote: [“Adding manpower to a late software project makes it later.”](https://en.wikipedia.org/wiki/Brooks%27s_law) Is this true?

We can work it out. Whoever is new does not know his way yet. This takes the time *a*. And as long as it takes, he needs help, so he keeps a part *b* of somebody who knows the way from working. Let *T* be the time that is still left without new people. Then the new ones only help if

```math
T > a \cdot (1 + b)
```

It does not matter how many old and how many new people there are. Both cancel out. If somebody needs three weeks to find his way, and half of an old hand in this time, the border is at 4.5 weeks (`people.py`):

```text
weeks left   with 7 people   and 3 new ones
         2           2.0             2.5
         4           4.0             4.2
       4.5           4.5             4.5
         6           6.0             5.5
        12          12.0             9.8
        26          26.0            19.6
the border: 4.5 weeks
```

So Brooks is right at the end of a project, and wrong at its beginning. And our formula is still too friendly. It forgets that ten people have 45 paths, and not 21. And it believes that every piece of work can be divided, and this is not true. But it shows where you can do something: with good pages, *a* becomes smaller, and with small first cards, *b* does.

### What you count, you will get

All our numbers count changes, cards and notes. Not a single one of them counts a person, and this is no accident. If you give somebody a grade for the number of his changes, he will cut them into slices that nobody needs. If you praise fast reviews, everybody says yes a little sooner. If you punish late days, everybody will name later ones. Then the numbers are beautiful, and they do not tell you anything any more. This is called **Goodhart’s law**.

The letters on the wall of the tunnel did not stand there to find out who was digging too slowly. They told everybody where they were.

### What our measurements do not show

- **The branches.** We have only seen conflicts between lines, and not the invisible ones, so in reality, it is worse. On the other hand, two changes by the same person, one on top of the other, count as a conflict here, although nobody would quarrel about them. And many conflicts are solved in a minute.
- **The programs.** Six large open programs are not your team. If there are only seven of you, less is going on. But your repository also has a history. Add it to the lists in `history/measure.py`, and look for yourself.
- **The estimates** come from a single company, and from the years 2004 to 2014.
- **The notes with a version** are other notes than those without one. We have said this already, but it is easily forgotten.
- **Git itself.** For one of the 4,000 changes, Git 2.43.0 fell over its own feet four times, and gave no answer at all. We have counted this as *does not fit*.

## Summary

Look at the clock. How many minutes did you need, and what had you said? Write down both numbers. This is the first line of your own list. After twelve of them, you can throw dice, like Selim.

- A team never knows everything that it knows. Good teams make sure that something speaks up as soon as two people move apart.
- Behind every rule stands one question: *how soon will we find out?* A rule that does not answer it can go.
- Stop beginning, and begin finishing. Three jobs at once make everybody wait until the end.
- A test finds out whether the code does what its author thinks. Whether he thinks the right thing, only a second head finds out.
- A merge knows lines, and nothing else. Two changes can fit together, and still not work. So test what *will* stand in the main line, before it stands there.
- In four large programs, 7 to 12 of 100 changes did not fit any more after a single day, and 17 to 30 after a week. Small changes fit longer, and they also have to wait less.
- A list to which everybody writes is a trap. Give everybody a file of his own, and let a program put them together.
- A good letter says what, why, where to look first, and what is missing. A good remark is a question, a wish, or a stop.
- On the whole, estimates are right. One by one, they are not. Let your last jobs say when you will be finished, and put a number next to the day.
- More open cards do not bring more finished ones. They only make every card older.
- A note with a day goes away. A note without one stays.
- If a look becomes four times cheaper, look twice as often, and lose half as much.
- New people only help if there is more time left than they need to find their way, and a little more.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Main line**, `main` | The version that counts |
| **Branch** | A line of your own, on which you do not disturb anybody |
| **Pull request** | A branch, together with a letter and a conversation |
| **Three-way merge** | Bringing two versions together with the help of the version from which both have begun |
| **Conflict** | Two people have changed the same place, and Git asks |
| **Trunk-based development** | Everybody comes back to the main line at least once a day |
| **Feature flag** | A switch behind which something unfinished may already lie in the main line |
| **Merge queue** | A door that only lets in what works together with everything inside |
| **Batch**, rollup | Several changes that go through the door together |
| **Review** | Somebody else reads a change before it counts |
| **Pair programming** | Two people in front of one keyboard |
| **Kanban**, limit | A board on which only a certain number of cards may be open |
| **Law of Little** | Open things = new things per day · days for each of them |
| **Planning fallacy** | We plan for the week in which everything goes well |
| **Monte Carlo forecast** | Playing the future many times, with dice made of the past |
| **Technical debt** | A shortcut that saves time today, and costs interest at every visit |
| **Law of Brooks** | New people make a late project later |
| **Law of Goodhart** | A number that becomes a target stops telling the truth |

## Exercises

1. **L1.** Three jobs need 1, 2 and 3 days. After how many days is each of them finished if you begin with the smallest one, if you begin with the largest one, and if you do all three at once? Who is better off with *all at once* than with the largest one first?
2. **L2.** Before: A = 1, B = 2, C = 3, D = 4, E = 5. Lena changes A to 9, C to 7, and E to 6. Rui changes C to 7, and E to 8. What stands there after the merge, and where does somebody have to decide?
3. **L2.** A pull request is called *Some improvements*. It has 1,200 lines, and no letter. Write an answer that is friendly, and helps.
4. **L2.** Somebody writes below your change: *Why did you not simply use a dictionary? Nobody can read this.* Is this a question, a wish or a stop? Write it anew.
5. **L2.** Estimate, target or promise? (a) *The customer needs it before Easter.* (b) *I think it will take three days.* (c) *It is there on the first, and if it is not, you do not pay.* (d) *The plan says: two weeks.*
6. **L3.** Each of four steps is on time in 9 of 10 cases. How sure can you be of all four? And after how many steps is it less than one half?
7. **L3.** Selim cuts his five steps into ten steps of half a day. Does this give him a better Friday? Guess first, and then try it in `friday.py`.
8. **L3.** Let `board.py` play with a team of three, and with a team of twelve. Is *one card more than there are people* always a good limit?
9. **L3.** On your board, 62 cards are open, and you finish 31 in a week. How long does a card need? Your boss would like to have three days. What do you do?
10. **L3.** There is a new wish: one app for all cities. It needs four weeks, and every week without it costs 2,000 euros. Where does it come in the order of `order.py`?
11. **L3.** Two people add an entry to the same list. Try it with `merge3.py`, once with both entries at the end, and once in a list that is sorted. What do you see, and what would be even better?
12. **L3.** `due.py` only knows days. Teach it to read versions, such as `TODO(1.11)`.
13. **L4.** Would `mypy --strict` have found the mistake of Rui and Fatma? Try it on both branches, and then on both together.
14. **L4.** In another team, the tests take ten minutes, and not one. How often should one let them run, and how much of the time is lost? What would you repair first?
15. **L4.** 40 changes come to your door on every day. One in twenty is bad, and a run takes three hours. Is one door enough?
16. **L4.** Your boss sends seven new people to your seven, and there are twelve weeks left. What does our formula say? And why should you not believe it?

### Answer sketches

1. After 1, 3 and 6 days with the smallest one first, and after 3, 5 and 6 with the largest one first. All at once, the days are 3, 5 and 6, too, but now the smallest job is finished on day 3, and the largest one on day 6. So the person with the smallest job is better off, and the one with the largest job is worse off. Compared with *the smallest one first*, nobody is better off.
2. A = 9, B = 2, C = 7 and D = 4. Only E needs a decision, 6 or 8. C does not, because both of them have done the same.
3. For example: *Thank you! I would like to read this well, and with 1,200 lines, I cannot. Could you tell me in three sentences what changes for our guests? I also see a small repair in the bill. If you send it alone, I will read it today.*
4. It looks like a question, but it is an accusation. For example: ***Wish:** with a dictionary, I think this would be three lines. What do you think? If the order matters here, leave it as it is.*
5. (a) A target. (b) An estimate. (c) A promise. (d) Nobody can say. It looks like a promise, and is often only a target that somebody has written down. Ask who has said it.
6. 0.9⁴ is 66 percent. It is less than one half from seven steps on, because ln 0.5 / ln 0.9 = 6.6.
7. No. Friday falls from 8 percent to 1. Cutting does not make him faster. On average, his jobs still take 1.37 times as long as he says, so five days become nearly seven. But with ten steps, good luck and bad luck cancel out better, and the result lies closer to this mean. With 80 percent, he now needs 7.7 days, and not 8.0. The forecast has become more exact, and less pleasant.
8. For twelve people, yes. For three people, a limit of four brings 12.6 cards in a week, and they could finish 13.3. In a small team, it happens more often that nobody is free to read, so it needs a little more room.
9. Two weeks, because 62 / 31 = 2. For three days, at most 18 cards may be open, so 44 cards have to be finished before anybody begins something new. This hurts for about seven days, and after that, everything is faster. The other way would be to finish 103 cards in a week.
10. It comes first. 2,000 / 4 = 500 euros for each week of work, and this is more than the 400 of the tip.
11. If both add their entry at the end, there is a question, because both lines want to stand in the same place. In the sorted list, there is none, as long as the two are not neighbours. It is even better if every entry has a file of its own.
12. See `versions` in `exercises.py`. The version in which you are now stands in `pyproject.toml`.
13. On each of the two branches, it is satisfied. On both together, it says: `Argument 1 to "price" has incompatible type "float"; expected "int"`. So types help as well, but they have to be checked at the door, too. And if both numbers were a `float`, mypy would be silent.
14. Every 35 minutes, and then 53 percent of the time is lost, and not 18. Repair the tests first. While you are writing, let only those run that belong to your change, and all of them at the door.
15. No. With batches of five, you need 17 runs a day, and these are 51 hours. Cutting the batches in halves does not help here. But if everybody runs the quick tests before he gets into the line, perhaps only one in a hundred is bad. Then you need 8 runs, or 23 hours. This just fits into a day.
16. It says 8.2 weeks, and not 12. But it believes that the work can be divided into fourteen parts. It does not count the 91 paths, and it does not ask who is going to read all these changes. Take two new people, and give them small first cards.

## Interview questions

- **L1. Why do people say that changes should be small?** They fit longer, because they touch fewer places. They are read sooner. And if one of them is wrong, you have lost a day, and you know where to look.
- **L1. You have five tasks, and all of them are important. How do you begin?** With one. If I do all five at once, all of them are finished at the end. If the owners do not agree on the order, I ask what each week without it costs, and divide this by the time that it takes.
- **L2. What is a merge conflict, and what do you do?** Two people have changed the same place in different ways, and Git cannot decide. I look at what the place was like before, ask the other person what he wanted, write a line that fulfils both wishes, and run the tests again.
- **L2. What is the difference between merge and rebase?** A merge ties two lines together, and keeps the history as it was. A rebase puts my commits on top of the newest version, as new commits. The history becomes straight. I never do this with commits on which others are building.
- **L2. Git flow or trunk-based development?** It depends on how many versions are out in the world. For a web app, there is only one, so short branches and one main line are enough. If customers use versions 3, 4 and 5 at the same time, branches for releases are useful.
- **L2. What belongs in the text of a pull request?** What changes, why, where to look first, what I am not sure about, and what is missing on purpose.
- **L2. What is the difference between Scrum and Kanban?** Scrum works in rounds of the same length, with a goal for each of them. Kanban has no rounds. Cards flow, and the number of open cards is limited. Both of them want to find out early that something is going wrong.
- **L3. Two branches are green, and after the merge, the tests are red. How is this possible?** Git compares lines, and not meanings. One of them has changed a function, and the other one has called it in its old form, in a new file. The tests have to run over the merged version before the main line moves, for example in a merge queue.
- **L3. How does a three-way merge work?** It compares both versions with their common base. Between lines that are the same in all three, it takes the version of the one who has changed something. If both have changed the same place in different ways, it asks.
- **L3. In your team, a review takes three days. What do you do?** I make the changes smaller, and let machines say everything that they can say. And we agree that whoever has finished something first reads what is waiting. Until then, nobody begins anything new.
- **L3. Your boss asks when it will be finished. What do you say?** A day, a number, and a sign. I take our last tasks, draw from them many times, and name the day that is enough in 80 of 100 cases. Then I say what would make it later, and when we will know.
- **L3. What is the law of Little good for?** Open tasks = tasks per day · days per task. If 60 are open, and 6 are finished on a day, a new one takes ten days. If I want five days, I halve the number of open tasks, because the 6 can hardly be changed.
- **L3. What is technical debt, and when do you pay it back?** A shortcut that costs time at every later visit. I pay it back where we often come by, as soon as the interest of the next changes is more than the repair. And I give it a day, because otherwise it stays.
- **L4. How often should a team show its work?** Until the price of showing and the price of a wrong turn are in balance, about √(2 · price of a look · time until the next wrong turn). If showing becomes cheaper, we show more often. For many teams, this gives about a week.
- **L4. Your merge queue is full, and the tests take an hour. What do you do?** First I look at how many changes are red, and move quick tests in front of the queue. Then I test several changes together, about 1/√p of them if the share *p* is bad, and cut red batches in halves. Dangerous changes go alone.
- **L4. The project is late. Do you take five more people?** Only if there is clearly more time left than they need to find their way, including the time that they take from others. Close to the end, I would rather take something out of the plan.
- **L4. Which numbers would you show, and which ones never?** The time from the first commit to the guest, how often we bring something out, how often this goes wrong, and how long the repair takes. Never a number for a single person, because then people work for the number.
- **L4. Your team does not want any code reviews. What do you say?** I ask what they had in mind. Often, they mean long waiting and quarrels about taste. So machines take care of the taste, changes become small, and for difficult places, two people sit together. What I do not give up is that a second head has seen it.

## Further reading

- **For everybody.** [The Tunnel of Samos](https://calteches.library.caltech.edu/689/2/Samos.pdf) by Tom Apostol. A mathematician asks how they could have done it, with pictures and maps.
- **L2.** [A successful Git branching model](https://nvie.com/posts/a-successful-git-branching-model) by Vincent Driessen, 2010. Read the note from 2020 first.
- **L2.** [History: The Agile Manifesto](https://agilemanifesto.org/history.html) by Jim Highsmith, 2001. What happened in the ski hotel, told by somebody who was there.
- **L2.** [The Scrum Guide](https://scrumguides.org/scrum-guide.html) by Ken Schwaber and Jeff Sutherland, 2020. The whole of Scrum on a few pages. Many people who talk about it have not read it.
- **L3.** [Proactive Detection of Collaboration Conflicts](https://homes.cs.washington.edu/~mernst/pubs/vc-conflicts-fse2011.pdf) by Yuriy Brun, Reid Holmes, Michael Ernst and David Notkin, 2011. Their program Crystal is the older and larger sister of our `morning.py`.
- **L3.** [Expectations, Outcomes, and Challenges of Modern Code Review](https://microsoft.com/en-us/research/?p=164195) by Alberto Bacchelli and Christian Bird, 2013, and [Modern Code Review: A Case Study at Google](https://doi.org/10.1145/3183519.3183525) by Caitlin Sadowski and others, 2018. What people hope for, and what they get.
- **L3.** [A conversation around the analysis of the SiP effort estimation dataset](https://arxiv.org/pdf/1901.01621) by Derek Jones and Stephen Cullum, 2019. Somebody who loves numbers talks with somebody who was there. The data is *SiP Task Effort Estimation*, 2019, Dr Stephen Cullum / Software in Partnership Limited, licensed under [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). It is not in our repository. Our program loads it from its authors.
- **L3.** [Technical Debt](https://martinfowler.com/bliki//TechnicalDebt.html) by Martin Fowler. Two pages, and the example with the four and the six days.
- **L3.** [Trunk-based development](https://dora.dev/capabilities/trunk-based-development/) by DORA. With the usual objections, and the answers to them.
- **L4.** [Making “never break the build” scale](https://blog.janestreet.com/making-never-break-the-build-scale/) from Jane Street. What becomes of the door if many people stand in front of it.
- **L4.** [Managing the Development of Large Software Systems](https://faculty.washington.edu/hazeline/misc/reserve/royce_waterfall.pdf) by Winston Royce, 1970. Read further than the famous picture.
- **L4.** [The Mythical Brooks Law](https://cacm.acm.org/blogcacm/the-mythical-brooks-law) by Bertrand Meyer. He does not believe a word of it. Read it after our formula, and decide for yourself.

The tunnel of Eupalinos brought water into the town for about 1,100 years. Then it filled with mud, and was forgotten for a long time. The bends are still there. Whoever looks at them for the first time thinks that somebody has made a mistake. But they are the most careful place in the whole mountain. Here, somebody knew that he could be wrong, and he had built it in such a way that they would find each other all the same.

On Friday evening, Selim is not finished. Nobody is surprised, because on Monday, he had said: *Wednesday, with 80 percent*. Rui and Fatma count in metres, both of them. Of the five wishes, one is with the guests, one is waiting for the door, and three have not been begun. Oscar stands in front of the board, and says that it has never been so empty. He means it as a complaint. Then he thinks for a moment, and smiles.

But since this week, an eighth one is sitting at the table. It never gets tired. It writes a whole change while Lena fetches a coffee. And tomorrow morning, it will have forgotten everything that we have told it today. In the next chapter, [5.13](13-ai-assisted-software-development.md), we look at how one builds software together with an assistant: what it has to know, what it may do alone, and who reads what it has written.

---

[Contents](../README.md) · [Part V](README.md) · [← 5.11 Documenting and deciding](11-documenting-and-deciding.md) · [5.13 AI-assisted software development →](13-ai-assisted-software-development.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
