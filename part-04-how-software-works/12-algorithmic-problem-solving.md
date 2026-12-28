# 4.12 Algorithmic problem solving

[Contents](../README.md) · [Part IV](README.md) · [← 4.11 Data structures and algorithms](11-data-structures-and-algorithms.md) · [Code](code/)

On a morning in 1956, a programmer and his fiancée went shopping in Amsterdam. They became tired, and sat down on the terrace of a café. His institute had built a new computer, and he was looking for a question that every visitor understands: what is the shortest way from Rotterdam to Groningen? He had [no pencil and no paper](https://courses.cs.cornell.edu/cs2110/2017sp/online/shortestPath/01shortestPathHistory.pdf) with him. But after about twenty minutes, Edsger Dijkstra [had found the answer](https://www.cwi.nl/about/history/e-w-dijkstra-brilliant-colourful-and-opinionated). Three years later, he published it on three pages. Most programs that show you a way still use this idea, or one of its children.

This sounds as if you had to be a genius. But most questions that a programmer meets do not need a new idea. They need one of five old ideas, and somebody who recognises which one. This can be learned, as you learn to cook.

At the end of chapter [4.11](11-data-structures-and-algorithms.md), two questions were still open. Which way is the quickest, if some streets are slow? And which rides should a driver accept, to earn the most in one evening? In this chapter, you answer both of them yourself. You let functions call themselves, cut large questions in two, and write small answers on a wall, so that nobody has to ask twice. You see how a single pattern has stopped thousands of websites, and why nobody on Earth knows a quick method that always finds the shortest tour. And you practise the conversation in which all of this is asked: the interview for a job.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | From the big idea to the code | Answer a large question by asking a smaller one, give a program a memory, and turn it into a table |
| L3 | + How it works inside, in practice, the interview, the first part of the Rust layer | Recognise which of five ideas a question needs, find the quickest way through a city, and explain your thinking in an interview |
| L4 | + The rest of the Rust layer, guarantees and limits, at scale and in production | Know when a method breaks its promise, protect a program from letters and patterns of strangers, and find a good answer where the best one is out of reach |
| L5 | + Proofs, and what is still open | Prove that a method is right, calculate how its work grows, and recognise a question for which nobody knows a quick method |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| 2.1 and 2.2, Python | Functions, lists and dictionaries | L2 |
| [4.11 Data structures and algorithms](11-data-structures-and-algorithms.md) | The letter O, binary search, hash tables, heaps, and the wave through a city | L2 |
| [4.2 How a computer runs a program](02-how-a-computer-runs-a-program.md) | The stack and the heap | L3 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Our own search, and a memory that the compiler accepts | L3 |

The programs were run with Python 3.15.2 and Rust 1.100.1 on Linux 6.18, on a machine with two cores. They need no package from outside. Times are ranges over four runs.

## [L2] The big idea

### The queue in front of the museum

You stand in a long queue in front of a museum. How many people stand before you? You cannot see the beginning. But you can ask the woman in front of you: *how many stand before you?* She does not know it either, so she asks the man in front of her, and so on. The first person of the queue knows the answer without asking: nobody. Now the answers come back. Everybody adds one to what he has heard, and says it to the person behind him.

All of them have asked the same question, and nobody had much to do. This is the most important idea of this chapter: **inside of a large question, there is often the same question, only smaller.** A function that asks itself in this way is called *recursive*, and the idea is called **recursion**. It needs two things. The question must become smaller each time. And somebody must know the answer without asking.

### What do you do with the smaller questions?

There are five answers, and each of them is an old idea with a name:

![Five old ideas answer most questions. The five ideas of this chapter as small pictures: a bar that is cut again and again, answers on a wall, coins, a way with a dead end, and a map with a way](images/12-1-five-old-ideas-answer-most-questions.png)

*The five ideas of this chapter as small pictures: a bar that is cut again and again, answers on a wall, coins, a way with a dead end, and a map with a way*

- **Cut it in two.** The parts have nothing to do with each other, so each one is solved alone. You know this from sorting: two sorted halves quickly become one sorted whole. This is called **divide and conquer**.
- **Never ask twice.** The same small questions come again and again. So write every answer on the wall. This is called **dynamic programming**, and it is the most powerful of the five.
- **Take the best now.** Do what looks best at this moment, and never look back. This is called **greedy**. It is quick, and often wrong.
- **Turn back early.** Go in one direction until it is hopeless. Then return to the last corner, and try the next one, as in a maze. This is called **backtracking**.
- **See a map.** Many questions have nothing to do with streets, and yet they are maps: points, and lines between them. For maps, good methods are known.

The art is not in the five ideas. It is in seeing which one belongs to your question. This is why you now begin with a question that has several wrong answers.

## [L2] See for yourself

### An evening with seven requests

On Friday evening, Ben drives for Rides again. Seven people want a car between 18:00 and midnight. He can only drive one of them at a time, and he may say no. When one ride ends, the next one may begin in the same minute. Which rides should he accept to earn the most?

![Seven people want a car on Friday evening. The seven rides A to G as bars between 18:00 and 24:00, with their prices: 15, 11, 23, 21, 19, 14 and 33 euros](images/12-2-seven-people-want-a-car-on.png)

*The seven rides A to G as bars between 18:00 and 24:00, with their prices: 15, 11, 23, 21, 19, 14 and 33 euros*

Take a pencil, and choose before you read on.

### Three rules, and all of them are wrong

Most people follow a rule. The most common ones are: the most expensive ride first, the shortest one first, or always the one that ends first. All three sound reasonable. The program `evening.py` tries them, and it also knows the best evening:

```text
128 selections, and 28 of them are possible
the best one                    A D G    69 euros
the most expensive one first    C G      56 euros
the shortest one first          A D F    50 euros
the one that ends first         A D E    55 euros
```

The first rule takes G, and this is right. But then it takes C, because 23 euros are more than 21 and more than 15. And C stands in the way of both A and D, which bring 36 euros together. The rule cannot know this. It only ever looks at one ride.

How does the program know the best evening? In the simplest way that there is. Ben can take or leave each of the seven rides, so there are 2 × 2 × 2 × 2 × 2 × 2 × 2 = 128 selections. The program looks at all of them, throws away those in which two rides overlap, and keeps the best one. This is called **brute force**. It does not sound clever. But it is easy to write, and it is certainly right. Remember it as your judge: every cleverer program of this chapter must give the same answers.

## [L2] Formal setup

### First the question, then the method

Dijkstra had a precise question before he had an answer. This order is important. In this chapter, a **problem** is a question with three parts:

1. **What comes in?** A list of rides. Each one has a start, an end and a price.
2. **What comes out?** Some of these rides.
3. **What makes an answer right?** No two of them overlap, and no other selection of this kind brings more.

Ben’s Friday is only one example of this problem, an **instance**. An algorithm must give a right answer for *every* instance. This includes the evening with no request at all, and the evening with two equal rides. If you cannot write down the three parts, do not begin to program. Most wrong programs give a right answer to another question.

### How far does a second reach?

128 selections are nothing for a computer. But each further ride doubles their number. If a program looks at a million selections per second, an evening with 30 requests takes 18 minutes. With 60 requests, it takes 36,500 years.

Let us ask the other way round. A computer does a billion steps per second. How large may n be, if we want to wait for one second at most?

| The work grows like | One second is enough for n = | On a computer that is 1,000 times quicker |
| --- | --- | --- |
| n | 1,000,000,000 | 1,000,000,000,000 |
| n log n | 39,620,077 | 28,781,593,877 |
| n² | 31,622 | 1,000,000 |
| n³ | 1,000 | 10,000 |
| 2ⁿ, all selections | 29 | 39 |
| n!, all orders | 12 | 14 |

Look at the last two rows. A computer that is a thousand times quicker helps Ben with ten more requests. This is why we look for a better idea, and not for a better computer.

The table is also useful before you write the first line. If somebody tells you how large n will be, you know which programs are out of the question. With a million rides, two loops inside of each other are already too slow, and you need something like n log n. With 20 rides, you may simply try everything, and go home early.

### A question that contains itself

Mathematicians have a short way to write that a question asks itself. Here is the one of Ben, and you will find it with your pencil in the next section:

```math
\text{best}(n) = \max\bigl(\,\text{best}(n-1),\;\; \text{euros}_n + \text{best}(\text{before}_n)\,\bigr), \qquad \text{best}(0) = 0
```

This is called a **recurrence**. On the right side stands the same word as on the left side, but with a smaller number behind it.

## [L2] Worked example by hand

### Only look at the last ride

Sort the rides by their end, from A to G. Now look only at the last one. We do not know anything about the best evening yet. But one thing is certain: either Ben takes G, or he does not.

- **He leaves G.** Then he must make the best of the rides A to F.
- **He takes G**, and gets 33 euros. G begins at 21:30, and only the rides A to D are over by then. So he must make the best of the rides A to D.

This is the same question twice, both times with fewer rides. If somebody told us both answers, we would only have to take the larger one. So let us begin with the smallest evening, and write down each answer. Every row then only needs answers that stand above it:

| Ride | From | To | Euros | Over before | Leave it | Take it | Best |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 18:00 | 19:00 | 15 | nothing | 0 | 15 | **15** |
| B | 18:30 | 19:30 | 11 | nothing | 15 | 11 | **15** |
| C | 18:30 | 20:00 | 23 | nothing | 15 | 23 | **23** |
| D | 19:30 | 21:00 | 21 | A and B | 23 | 21 + 15 = 36 | **36** |
| E | 21:00 | 22:30 | 19 | A to D | 36 | 19 + 36 = 55 | **55** |
| F | 22:00 | 23:00 | 14 | A to D | 55 | 14 + 36 = 50 | **55** |
| G | 21:30 | 24:00 | 33 | A to D | 55 | 33 + 36 = 69 | **69** |

In the column *leave it* stands the best income of the row above. For *take it*, look how many rides are over before this one begins, and add the best income of these to the price. Seven rows, and you have the answer: 69 euros.

### Which rides are these?

The table also remembers this. Begin at the bottom, and ask in each row: was it better to take the ride, or to leave it?

![The finished table shows the way back. The best incomes 0, 15, 15, 23, 36, 55, 55 and 69 in a row, and the way back from G over D to A](images/12-3-the-finished-table-shows-the-way.png)

*The best incomes 0, 15, 15, 23, 36, 55, 55 and 69 in a row, and the way back from G over D to A*

In the row of G, taking was better. So Ben takes G, and we go on with the rides that were over before, in the row of D. There, taking was better, too: go on in the row of B. B was left, so go up by one row. A was taken, and we are at the beginning. The best evening is A, D and G.

Look at the row of C. For a moment, C alone was the best evening, with 23 euros. And yet it does not belong to the best one at the end. A rule would have decided at this point, and lost. **The table never decides too early.** It keeps the best answer to every smaller question, and lets the end decide.

## [L2] Code

### A question that asks itself

The sentence *either Ben takes the last ride, or he does not* is already the program:

```python
def best(rides: Rides, n: int) -> int:
    """The most that Ben can earn with the first n rides."""
    if n == 0:
        return 0
    last = rides[n - 1]
    leave = best(rides, n - 1)
    take = last.euros + best(rides, before(rides, last))
    return max(leave, take)
```

The first two lines are the first person in the queue, who knows the answer without asking. The function `before` says how many rides are over when this one begins. The rides are sorted by their end, so this is a binary search (chapter [4.11](11-data-structures-and-algorithms.md)).

The program is short, and it is right. But it is slow. It asks 55 questions about seven rides, although there are only eight different ones:

![With a memory, 8 questions instead of 55. On the left, the tree of all questions for seven rides, in which the question with four rides comes four times. On the right, the same questions with a memory: 7, 6, 5 and so on down to 0](images/12-4-with-a-memory-8-questions-instead.png)

*On the left, the tree of all questions for seven rides, in which the question with four rides comes four times. On the right, the same questions with a memory: 7, 6, 5 and so on down to 0*

### A memory

Why should anybody calculate the same answer twice? Python can remember the answers for us:

```python
    @cache
    def best(n: int) -> int:
        if n == 0:
            return 0
        last = rides[n - 1]
        return max(best(n - 1), last.euros + best(before(rides, last)))
```

The word `@cache` from the module `functools` puts a dictionary in front of the function. If the question is new, the function works, and its answer goes into the dictionary. If somebody has asked it before, the answer comes from there. This small line changes everything:

```text
rides        selections   questions without memory   with memory
    7               128                         55             8
   20         1,048,576                      9,649            21
   40 1,099,511,627,776                  8,001,395            41
   60             10^18            146,808,089,999            61
1,000            10^301                     10^170         1,001
```

In the last row, the number of selections has more than 300 digits. No computer will ever look at all of them. With a memory, 1,001 questions are enough. This trick is called **memoization**, from the word *memo*, a short note.

### A table

With your pencil, you have done it even more simply. You did not ask down from the large evening to the small ones. You went up from the small ones to the large one:

```python
def table(rides: Rides) -> list[int]:
    """The same again without a call: the best income with 0, 1, 2, ... rides."""
    best = [0]
    for ride in rides:
        best.append(max(best[-1], ride.euros + best[before(rides, ride)]))
    return best
```

Both ways are dynamic programming. Take the memory if you find the question more easily than the order of the answers. Take the table if you know the order: it is quicker, and it needs no calls.

And is it always right? The test of this chapter lets both programs play against brute force, on 40 random evenings. They must earn the same, to the euro.

## [L3] How it works inside: a function that calls itself

### Folders in folders

How much do all files in a folder weigh? A folder contains files, and also other folders, and these contain folders again. Nobody knows how deep it goes. With recursion, this does not matter:

```python
def size(folder: Path) -> int:
    """All files in it, and for each folder in it the same question again."""
    total = 0
    for item in folder.iterdir():
        total += size(item) if item.is_dir() else item.stat().st_size
    return total
```

The program `folders.py` also has a version that says what it is doing. Each call stands under the one that has asked it:

```text
size(rides)?
    size(app)?
        size(tests)?
        6,400
    19,700
    size(data)?
        size(cities)?
        138,000
    138,000
159,000
```

How can one function be at work three times at once? You know it from chapter [4.2](02-how-a-computer-runs-a-program.md). Every call puts a frame on the stack, with its own `folder` and its own `total`. When it returns, its frame disappears, and the one below goes on.

Recursion is at its best when the data contains itself: folders in folders, comments on comments, brackets in brackets, JSON, or the tree of a web page.

### Do not follow the calls

Whoever tries to follow each call in his head is soon lost. There is a better way to read such a function. Ask two questions:

1. Is it right for the smallest case? A folder without folders is only a sum of files.
2. **Suppose that it is right for all smaller folders.** Is it then right for this one?

If the answer is yes both times, it is right for every folder in the world. This is not a trick, but a proof, and it has the name *induction*. You also write such functions in this way: trust that the smaller question will be answered, and only think about your own part.

### A pile of your own

Every recursion can be written without a call. The program then keeps its own pile of things that still have to be done:

```python
def size_with_a_pile(folder: Path) -> int:
    """The same without a call: a pile of folders into which we still have to look."""
    total, pile = 0, [folder]
    while pile:
        for item in pile.pop().iterdir():
            if item.is_dir():
                pile.append(item)
            else:
                total += item.stat().st_size
    return total
```

This is longer, and less beautiful. But it has no limit except for the memory. A call has one: Python gives up after 1,000 calls in each other. The program `folders.py` makes 1,200 folders, one inside of the other, and puts a small file into the last one:

```text
with a pile: 21 bytes
with calls:  RecursionError, maximum recursion depth exceeded
```

While we were writing this program, we fell into the trap ourselves. The function `mkdir(parents=True)` of the standard library also calls itself for every folder above, and it refused to make our 1,200 folders.

You can raise the limit with `sys.setrecursionlimit`. In our test, a million calls in each other worked, and each of them needed about 150 bytes. But if the depth depends on data from outside, take a pile. In level L4, a stranger will show you why.

## [L3] How it works inside: cut it in two

### A student contradicts

In the autumn of 1960, Andrey Kolmogorov led a seminar in Moscow. He was one of the most famous mathematicians of his time, and he was certain of one thing: to multiply two numbers with n digits, nobody could ever do much better than n² steps. After all, people had multiplied like this for thousands of years. Among the listeners sat Anatoly Karatsuba, a student of 23. [In less than a week](https://institucional.us.es/blogimus/?p=12491), he had found a better way.

### Three instead of four

Multiply 23 by 41. At school, you learn to multiply each digit with each other one: 2 × 4, 2 × 1, 3 × 4 and 3 × 1. These are four small multiplications. Karatsuba needs three:

1. 2 × 4 = **8**
2. 3 × 1 = **3**
3. (2 + 3) × (4 + 1) = 25, and 25 − 8 − 3 = **14**

The result is 8 hundreds, 14 tens and 3, so 943. The third step gives the sum of both middle products, without calculating them.

With such small numbers, this is only a game. But the four digits can also be four numbers with 500 digits. Then the additions are cheap, and each multiplication is large, so the same trick can be used in it again, and again:

```python
def karatsuba(a: int, b: int, digits: int) -> int:
    """The same with three multiplications instead of four."""
    global small
    if digits == 1:
        small += 1
        return a * b
    half = digits // 2
    cut: int = 10**half
    (a1, a0), (b1, b0) = divmod(a, cut), divmod(b, cut)
    high, low = karatsuba(a1, b1, half), karatsuba(a0, b0, half)
    middle = karatsuba(a1 + a0, b1 + b0, half) - high - low
    return high * cut * cut + middle * cut + low
```

The program `multiply.py` counts the small multiplications at the bottom:

```text
  digits      at school     four parts    three parts
       2              4              4              3
       4             16             16              9
      16            256            256             81
      64          4,096          4,096            729
     256         65,536         65,536          6,561
   1,024      1,048,576      1,048,576         59,049
```

Look at the third column. Cutting alone wins nothing. Four halves are as much work as before. Only the single multiplication that Karatsuba saves makes the difference, because it is saved on every level again.

Python itself [works like this](https://github.com/python/cpython/blob/v3.15.2/Objects/longobject.c), as soon as both numbers have more than about 630 digits. You can see it on the clock. If the numbers become twice as long, a multiplication takes three times as long, and not four times.

### One half, two halves, three halves

Why does merge sort need n log n steps, and Karatsuba much more? Draw the work of each level as a bar:

![Bars for five levels of work: with one half they become shorter, with two halves all are equally long, and with three halves they become longer](images/12-5-bars-for-five-levels-of-work.png)

*Bars for five levels of work: with one half they become shorter, with two halves all are equally long, and with three halves they become longer*

With one half, the work becomes smaller and smaller, and the first level is as large as all others together. With two halves, every level is the same, and we only have to count the levels. With three halves, the work grows from level to level, and nearly everything happens at the bottom. In level L5, you calculate this. For everyday life, this table is enough:

| The question becomes | And on each level | The work grows like | Example |
| --- | --- | --- | --- |
| One half | A single look | log n | Binary search |
| One half | A walk through everything that is left | n | Finding the middle one of many numbers |
| Two halves | A walk through everything | n log n | Merge sort |
| Three halves | A walk through everything | n to the 1.58 | Multiplying with three parts |
| Four halves | A walk through everything | n² | Multiplying with four parts |

So if you cut a question into parts, count them. And look for a way to need one part less.

## [L3] How it works inside: never ask twice

### Did you mean “Rua Augusta”?

Ana types *Rua Agosta* on her phone. There is no such street in Lisbon. But Rides asks at once whether she means *Rua Augusta*. How does a program know that two words are similar?

Let us count changes. One change puts in a letter, takes one out, or turns one letter into another one. The **edit distance** of two words is the smallest number of changes that turn one into the other. How do we find it? Again, only look at the end. There are three ways to get the last letters of both words into order:

- The last letter goes away, and the rest of the first word must become the whole second word. This costs one change.
- The last letter of the second word is put in, and the first word must become everything before it. This costs one change, too.
- Both last letters belong together. This costs nothing if they are equal, and one change if they are not.

Each time, the same question is left, with shorter words. How many different questions are there? One for each pair of beginnings. So this time, the table has rows and columns:

![The table of the words agosta and augusta with 7 rows and 8 columns. The way through it begins with 0 at the top left and ends with 2 at the bottom right](images/12-6-the-table-of-the-words-agosta.png)

*The table of the words agosta and augusta with 7 rows and 8 columns. The way through it begins with 0 at the top left and ends with 2 at the bottom right*

Each number only needs its three neighbours: the one above, the one to the left, and the one in the corner between them.

```python
    rows = [list(range(len(b) + 1))]
    for i, letter in enumerate(a, start=1):
        above, row = rows[-1], [i]
        for j, other in enumerate(b, start=1):
            row.append(
                min(
                    above[j] + 1,  # one letter less
                    row[j - 1] + 1,  # one letter more
                    above[j - 1] + (letter != other),  # the same letter, or another one
                )
            )
        rows.append(row)
    return rows
```

The program `typo.py` compares a word with all streets that it knows, and shows the nearest ones. The number in brackets is the distance:

```text
Rua Agosta          Rua Augusta (2), Rua da Rosa (4), Rua Garrett (5)
Rua Garet           Rua Garrett (2), Rua Áurea (3), Rua da Prata (5)
Avenida de Librade  Avenida da Liberdade (3), Avenida Almirante Reis (12), Rua da Bica (12)
```

Python helps you in the same way. If you type `pritn`, it answers: *name ‘pritn’ is not defined. Did you mean: ‘print’?* Behind this question stands [such a table](https://github.com/python/cpython/blob/v3.15.2/Python/suggestions.c). When `git` shows you the difference between two versions of a file, it looks for the smallest number of changes, too, only with lines instead of letters (exercise 8). And biologists compare genes in this way.

### How do you recognise it?

Ben’s evening and Ana’s mistake have nothing in common. And yet, they are the same kind of question. These are the signs:

- You look for the best one, for the number of ways, or whether something is possible at all.
- There is a choice at each step, and you do not know yet which one is right.
- After the choice, the same question is left, only smaller.
- Different choices lead to the same smaller questions.

Then ask yourself one thing: **what do I have to know to go on?** It does not matter how you came here. Only what matters for the rest counts. This is called the **state**. For Ben, the state is one number: how many rides are left. For Ana, there are two numbers: how many letters are left of each word. The rest is simple. Count the different states, multiply them by the work for each of them, and you know how long the program needs.

If you have found the state, you have solved the question. Everything else is typing.

### Why the strange name?

Dynamic programming has little to do with programs. In 1950, Richard Bellman worked for a research company of the American Air Force. He was thinking about decisions that follow each other, step by step. But [as he tells it himself](https://alliance.seas.upenn.edu/~cis520/dynamic/2020/wiki/index.php?n=Notes.DP), the minister in Washington hated the word *research*, and mathematics even more. So Bellman looked for a name to which nobody could object. *Programming* meant planning at that time, as in the programme of a theatre. And nobody can say *dynamic* in a bad sense.

## [L3] How it works inside: take the best now

### The largest coin first

How do you pay 38 cents with as few coins as possible? Everybody knows how: the largest coin that fits, then the next one. 20, 10, 5, 2 and 1. Nobody looks at all possibilities, and nobody needs a table. This is a **greedy** algorithm.

With euro coins, it is always right. The program `rules.py` has examined all amounts up to ten euros. But the coins must fit to the rule. In the old British money, there were coins of 1, 3, 6, 12, 24 and 30 pence:

```text
48 pence, the largest coin first: 30 12 6
48 pence with the fewest coins:   24 24
```

The rule is wrong for 192 of the first 1,000 amounts. The same program, the same idea, only other coins.

### Ten thousand evenings

How good are the three rules for Ben? The program makes 10,000 random evenings, and compares each rule with the best income from our table:

```text
10,000 evenings with 12 rides       perfect   average     worst
  the most expensive one first      58.9%     96.6%     62.5%
  the shortest one first             0.8%     67.4%     20.7%
  the one that ends first            3.6%     76.0%     20.7%
the same evenings, but every ride costs 10 euros
  the shortest one first            91.1%     98.4%     60.0%
  the one that ends first          100.0%    100.0%    100.0%
  the one that starts first         74.7%     95.4%     50.0%
```

Two things are surprising. The rule *the most expensive one first* is better than we thought. On average, it brings nearly 97 percent of the best income. In real life, this may be enough. The requests come one after the other, Ben must decide in ten seconds, and nobody knows what the evening will still bring.

And look at the lower part. If all rides cost the same, Ben only wants as many rides as possible. Now a rule that was bad before is perfect: always take the ride that ends first. It leaves the most time for all others. You prove this in level L5.

### Guilty until proven

A greedy program is short, quick, and easy to explain. This makes it dangerous. It gives an answer that looks good, and it never says when this answer is wrong. A small change in the question, such as another coin or a price for each ride, is enough. So there are only two reasons to trust one: a proof, or a comparison with a program that is certainly right. A few nice examples are not a reason.

## [L3] How it works inside: the quickest way

### The wave gets a clock

In chapter [4.11](11-data-structures-and-algorithms.md), a wave ran through a city, and found the way with the fewest streets. But streets are not equal. One takes a minute, and the next one nine, because of a building site. Now you are sitting on the terrace of the café, with Dijkstra’s question.

Take a small city with five places. At each place, there is a box for a note: *we can be here after so many minutes*. At the beginning, there is only one note. Ben is where he is, after 0 minutes. Now always do the same:

1. **Go to the place with the smallest note** that is not finished yet. This place is now finished.
2. **Look at its streets.** Add the minutes of each street to the note. If this is less than the note at the other end, or if there is no note yet, write the new number there.

![Five places and six streets. The note of C has become 5 instead of 7, and the note of E has become 6 instead of 10](images/12-7-five-places-and-six-streets-the.png)

*Five places and six streets. The note of C has become 5 instead of 7, and the note of E has become 6 instead of 10*

| Finished | After | New notes |
| --- | --- | --- |
| Ben | 0 minutes | C 7, D 2 |
| D | 2 minutes | C **5** instead of 7, E 10 |
| C | 5 minutes | E **6** instead of 10 |
| E | 6 minutes | Ana 10 |
| Ana | 10 minutes |  |

Why may we call a place finished, although other notes still change? Because its note is the smallest one. Every other way to this place would have to come over a place with a larger note. It could only be longer. This one sentence is the whole invention.

### Who is next?

The question for the smallest note comes again and again. You know who answers it: a heap (chapter [4.11](11-data-structures-and-algorithms.md)). The program is the wave of the last chapter, with a heap instead of the queue:

```python
    minutes, came_from = {start: 0}, {start: start}
    waiting: list[tuple[int, C]] = [(0, start)]
    while waiting:
        now, here = heappop(waiting)  # who is next?
        if now > minutes[here]:
            continue  # an old note: we have been here already, and earlier
        for there, takes in city[here].items():
            if now + takes < minutes.get(there, math.inf):
                minutes[there] = now + takes
                came_from[there] = here
                heappush(waiting, (now + takes, there))
    return minutes, came_from
```

A heap cannot change a note that is already inside. So we simply put in the better one, too. When the old one comes to the top, it is thrown away. In the dictionary `came_from`, each place remembers from where the best way has come. At the end, you go back from Ana, step by step, until you are at Ben.

In a city with n crossings, every one is finished once, and every street is looked at twice. Each time, the heap needs log n steps. So the work grows like n log n, as in sorting. For the city of chapter [4.11](11-data-structures-and-algorithms.md), this is nothing:

![The map of 336 crossings with two ways from Ben (B) to Ana (A) · orange: the fewest streets, blue: the quickest way](images/12-8-the-map-of-336-crossings-with.png)

*The map of 336 crossings with two ways from Ben (B) to Ana (A) · orange: the fewest streets, blue: the quickest way*

### What must come first?

Many questions are maps, although nobody drives on them. A new version of Rides goes to its users. Before the server starts, the program must be built, and the database must be changed. Before this, somebody must save the database. What is a good order?

Here, the points are tasks, and a line says *needs*. The answer is recursion in its purest form: for each task, first do everything that it needs, and then the task itself.

```python
    def visit(task: str) -> None:
        if task in done:
            return
        if task in path:
            circle = [*path[path.index(task) :], task]
            raise ValueError("a circle: " + " needs ".join(circle))
        path.append(task)
        for other in needs[task]:
            visit(other)
        done.append(path.pop())
```

This is the **depth-first search** from the last chapter. It goes as deep as it can, and then comes back. The list `path` holds the tasks that we have begun, and not yet finished. If we meet one of them again, there is a circle, and then no order in the world is right:

```text
a circle: tell the users needs start the server needs build needs write the code needs tell the users
```

Such an order is called **topological**. You use it every day. Cargo and `uv` bring packages into an order, a spreadsheet does it with its cells, and in Part X, you do it with the steps of a data pipeline. In Python, take the module `graphlib`. It also tells you what can be done at the same time:

```text
  save the database + write the code
  build + test
  change the database
  start the server
  tell the users
```

### Which map question is it?

| You want to know | Take | Where |
| --- | --- | --- |
| The way with the fewest steps | The wave, breadth-first search | Chapter [4.11](11-data-structures-and-algorithms.md) |
| The quickest way, if the steps cost different amounts | Dijkstra, a wave with a heap | Here |
| The quickest way to one goal in a very large map | A\*, and preparation | Level L4 |
| The cheapest way, if a step can give something back | Bellman and Ford | Level L4 |
| What must be done before what, and whether there is a circle | Depth-first search, topological order | Here |
| What is connected, and what is not | A wave from every point that nobody has seen yet | Exercise 10 |

## [L3] In practice

### Eight steps

What do you do when a question lies in front of you, and nobody has told you to which chapter it belongs? These steps have helped many people:

1. **Say the question again in your own words.** What comes in, what comes out, and what is right?
2. **Take a small example, and solve it by hand.** Watch yourself while you do it. Often your pencil already knows the method.
3. **Ask how large n can be.** Then you know what you need, and you do not look for something better than necessary.
4. **Write the slow program** that tries everything. It is your judge.
5. **Look for waste.** What do you calculate twice? What can never belong to the answer?
6. **Choose one of the five ideas**, and write the quick program.
7. **Let both programs play against each other**, on thousands of small random examples. Small ones are better than large ones: they contain more strange cases, and you can check them by hand.
8. **Measure with n and with 2n**, as in chapter [4.11](11-data-structures-and-algorithms.md).

Nobody goes through these steps in a straight line. If you are stuck, go back by one step. Most of the time, the answer lies in the second one.

### What the question sounds like

Questions have a sound. After some time, you hear it:

| You hear | Try this first | Where |
| --- | --- | --- |
| *the best selection*, *how many ways*, *is it possible at all* | Dynamic programming. What do I have to know to go on? | Ben’s evening |
| *is it already there*, *two that fit together* | A hash table | Chapter [4.11](11-data-structures-and-algorithms.md) |
| *the ten largest*, *always the next one* | A heap | Chapter [4.11](11-data-structures-and-algorithms.md) |
| *the longest row without*, *within 60 minutes* | A window that slides | Below, exercise 9 |
| *from one day to another*, asked again and again | Sums in advance | Below |
| *the smallest size that is still enough* | A binary search for the answer | Below |
| *at the same time*, *overlap* | Sort all beginnings and ends | The interview |
| *reach*, *connected*, *steps*, or a picture with squares | A wave | Chapter [4.11](11-data-structures-and-algorithms.md), exercise 10 |
| *cheapest way*, *quickest way* | Dijkstra | Above |
| *before*, *depends on* | Depth-first search, a topological order | Above |
| *all arrangements*, a puzzle | Try everything, but turn back early | Level L4 |

### How large is n?

| If n is at most | You may | Work |
| --- | --- | --- |
| 10 | Try all orders | n! |
| 20 to 25 | Try all selections | 2ⁿ |
| A few hundred | Write three loops inside of each other | n³ |
| A few thousand | Write two loops inside of each other | n² |
| A few million | Sort, or use a heap | n log n |
| Even more | Walk through everything once | n |

This table is a rule of thumb for a program that may take about a second. In Python, a step costs 30 to 40 times as much as in Rust, as you will see with the street names. So go down by one row if you are in doubt.

### Three small patterns

Many questions fall into one of these three. Each of them turns a quadratic program into a walk. They all stand in `patterns.py`, beside their tests against a slow twin.

**A window that slides.** What is the longest row of rides in which nobody drives twice? The window grows to the right with every ride. If its driver is already inside, the left side jumps behind his last ride. Both sides only ever move forward, so this is one walk:

```python
    longest, begin = 0, 0
    last_ride: dict[str, int] = {}
    for now, driver in enumerate(drivers):
        if last_ride.get(driver, -1) >= begin:
            begin = last_ride[driver] + 1  # the window begins behind his last ride
        last_ride[driver] = now
        longest = max(longest, now - begin + 1)
    return longest
```

**Sums in advance.** How much did we earn from Friday to Sunday? If this question comes a thousand times for a thousand different weeks, do not add the days each time. Add once from the beginning, and then subtract two numbers:

```python
    def __init__(self, euros: list[int]) -> None:
        self.until = [0, *accumulate(euros)]  # all days before this one

    def between(self, first: int, last: int) -> int:
        return self.until[last + 1] - self.until[first]
```

**A binary search for the answer.** Ben brings back lost things, and he wants to drive three times at most. How large must his van be, if he loads the things in their order? To calculate this directly is difficult. But for any van, it is easy to say how often he must drive. If a van is large enough, every larger one is, too. So the sizes stand in a row like *no, no, no, yes, yes*, and we search for the first yes:

```python
def smallest_van(weights: list[int], most: int) -> int:
    """A binary search for the answer itself: too small, too small, enough, enough ..."""
    sizes = range(max(weights), sum(weights) + 1)
    return sizes[bisect_left(sizes, True, key=lambda van: tours(weights, van) <= most)]
```

### What you see, and what it may mean

| What you see | What it often means | What you do |
| --- | --- | --- |
| `RecursionError`, or a stack overflow | The question does not become smaller, the smallest case is missing, or the data is very deep | First check the smallest case. Then take a pile of your own |
| One more element, and the program needs twice as long | It asks the same questions again and again | Give it a memory |
| The memory of the computer becomes full | A `@cache` keeps millions of answers | Look for a smaller state, or keep only the last row of the table |
| It is right for all your examples, and wrong for a customer | A greedy rule without a proof | Let it play against brute force |
| It is wrong by one | `<` or `<=`, or two things that touch each other | Test the empty case, one thing, and two equal ones |
| It never ends on a map | It walks in a circle | Remember where you have been |

## [L3] In practice: the coding interview

### What happens in 45 minutes

Whoever applies for a job as a programmer often meets such questions. You get one, an editor without help, and a person who watches you. This is not a school exam. The other person knows the answer. She wants to know how it is to work with you: do you ask before you begin, do you say what you think, and what do you do when something is wrong?

| Minutes | What you do | What you say, for example |
| --- | --- | --- |
| 0 to 5 | Understand the question, and take a small example | “May two rides touch each other?” |
| 5 to 10 | Find a slow way, and say what it costs | “This is certainly right, and quadratic.” |
| 10 to 15 | Look for waste, and find a better way | “I count the same things again and again.” |
| 15 to 35 | Write the program | “Here I sort, because then …” |
| 35 to 40 | Go through your example line by line | “At 20, one ends and one begins.” |
| 40 to 45 | Say what it costs, and what you would test | “n log n, because of the sorting.” |

### A conversation

**She:** *You get the rides of a day, each one with a start and an end. How many cars were on the road at the same time, at most?*

**You ask back.** *Are they sorted? No. How many are there? Up to a million. If one ride ends at 10:00 and another one begins at 10:00, are these two cars or one?* One, she says, and she likes this question. It decides about a `<` in your program.

**You take an example.** Four rides: from 0 to 30, 10 to 20, 20 to 40 and 35 to 50. You draw four lines, and see: two at most.

**You begin with the slow way.** *The number can only grow when a ride begins. So at every start, I could count how many rides are on the road.* It is one line, and it is quadratic. *With a million rides, these are a million times a million steps. This is too much.*

**You look for waste.** *From one start to the next, hardly anything changes. But I count everything again. It would be enough to know when somebody comes, and when somebody goes.* Now you have it. You sort all starts and ends together, and walk once through the day. For each start, add one, and for each end, subtract one:

```python
def one_walk(rides: list[Ride]) -> int:
    """Sorts all starts and ends together, and walks once through the day."""
    events = [(start, +1) for start, _ in rides] + [(end, -1) for _, end in rides]
    on_the_road = accumulate(change for _, change in sorted(events))
    return max(on_the_road, default=0)
```

**You test it by hand.** 0 begins: one. 10 begins: two. 20 ends: one. 20 begins: two. 30 ends: one. 35 begins: two. *At 20, the end comes before the beginning, because −1 is smaller than +1. This is what we have agreed on for 10:00.* And no ride at all gives 0, because of `default`.

**You say what it costs.** Sorting needs n log n steps, and the walk n. The program `cars.py` measures both ways:

| Rides | Count at every start | One walk |
| --- | --- | --- |
| 1,000 | 42 to 47 ms | 0.6 to 0.7 ms |
| 2,000 | 168 to 271 ms | 1 to 2 ms |
| 4,000 | 0.7 to 1.1 s | 3 to 4 ms |

### If you are stuck

This happens to everybody, and it belongs to the interview. What helps:

- **Speak.** *I am looking for something that I do not have to calculate again.* Nobody can help you if you are silent.
- **Make the question easier.** What if all rides cost the same? What if there are only two of them?
- **Go through the five ideas**, one after the other, and say why each one fits or does not fit.
- **Write the slow program.** Half of a solution is worth much more than an empty screen.
- **Take a hint as a gift.** Whoever listens and goes on from there has shown exactly what the other person wanted to see.

### And what about artificial intelligence?

An assistant writes `one_walk` in a few seconds. Do such interviews still make sense? The companies seem to think so. In 2025, [a survey](https://interviewing.io/blog/how-is-ai-changing-interview-processes-not-much-and-a-whole-lot) asked 52 interviewers from the largest technology companies whether their company had given up questions about algorithms. Not one of them said yes. But the form is changing in two directions. Google [has brought back interviews in the office](https://analyticsindiamag.com/global-tech/big-tech-brings-back-in-person-interviews-for-technical-rounds/), where nobody else can help you. And in 2026, it announced a round in which [an assistant is allowed](https://finance.yahoo.com/sectors/technology/articles/asking-kid-math-test-without-151500986.html), as [Meta](https://www.entrepreneur.com/business-news/google-is-testing-a-new-rule-transform-job-interviews) had done before. In this round, you read and repair a program that you have not written.

For both forms, you need the same thing. The assistant does not know whether two rides at 10:00 are one car or two. It does not notice that nobody has asked. This remains your work, also after the interview (chapter [5.13](../part-05-software-design-and-construction/13-ai-assisted-software-development.md)).

### How to practise

- **One question, 45 minutes, and aloud.** If you have no idea after 20 minutes, read the solution. Write it yourself on the next day, without looking.
- **First sorted, then mixed.** At the beginning, take ten questions of the same kind, until you hear the sound. Then mix them, because in the interview, nobody tells you the chapter.
- **Understand few instead of reading many.** Fifty questions that you can explain to a friend are better than 500 that you have seen.
- **Take a free collection.** The [CSES Problem Set](https://cses.fi/problemset/) begins with easy questions, is sorted by ideas, and checks your programs.

## [L3–L4] Rust: what the compiler sees

### The quickest way in Rust

The crate `ways` contains the same search for a much larger city. Each crossing is a number, and the notes stand in one long list, so nobody needs a dictionary:

```rust
    while let Some(Reverse((_, now, here))) = waiting.pop() {
        if now > known[here as usize] {
            continue; // an old note
        }
        looked_at.push(here);
        if here == goal {
            return Some(Found { seconds: now, looked_at });
        }
        for street in city.streets(here) {
            let (there, then) = (street.goal, now + street.seconds);
            if then < known[there as usize] {
                known[there as usize] = then;
                waiting.push(Reverse((then.saturating_add(rest(there)), then, there)));
            }
        }
    }
```

The function `rest` always says 0 for now. In level L4, it gets a meaning, and makes this search ten times as quick.

Two things are different from Python. The `BinaryHeap` of Rust gives us the *largest* thing first, so `Reverse` turns the order around. And the time is counted in whole seconds. If you try it with decimal numbers, the compiler refuses: the type `f64` has a value that is *not a number*, and nobody can say whether it comes before or after the others. This is good advice for every language. Count seconds, metres and cents. Then two ways of the same length are really equal.

### A memory and its owner

In how many ways can Ben go up a staircase, if he takes one step or two at a time? This is the shortest recursion with a memory that you can write. But Rust does not accept it:

```rust
fn ways(steps: u32, memory: &mut HashMap<u32, u64>) -> u64 {
    if steps < 2 {
        return 1;
    }
    *memory.entry(steps).or_insert_with(|| ways(steps - 1, memory) + ways(steps - 2, memory))
}
```

```text
error[E0500]: closure requires unique access to `*memory` but it is already borrowed
```

The word `entry` reserves a place in the table. Before anything stands in it, we calculate, and the calculation puts other answers into the same table. What if the table becomes too small, and moves to a larger wall (chapter [4.11](11-data-structures-and-algorithms.md))? Then the reserved place no longer exists. So the compiler is right. First look, then calculate, and then write:

```rust
    if let Some(&euros) = memory.get(&n) {
        return euros;
    }
    let last = rides[n - 1];
    let leave = best(rides, n - 1, memory);
    let take = last.euros + best(rides, before(rides, last), memory);
    memory.insert(n, leave.max(take));
    leave.max(take)
```

### [L4] A call that nobody has written

This type describes a box that may contain another box:

```rust
enum List {
    End,
    Box(Box<List>), // a box that contains the next box
}
```

The program `deep` puts a million of them into each other, and then it tries five things. Whoever runs out of stack is stopped by the system, so each attempt is a process of its own:

```text
count 10,000 boxes with calls           exit status: 0
count 1,000,000 boxes with calls        signal: 6 (SIGABRT)
the same with a stack of 1 GiB          exit status: 0
make 1,000,000 boxes, and forget them   signal: 6 (SIGABRT)
open 1,000,000 boxes in a loop          exit status: 0
```

The second line is no surprise. A million calls do not fit into a stack of 8 MiB. But look at the fourth one. It only makes the boxes and forgets them, and nothing in it calls itself. What has happened? When Rust throws away a box, it must first throw away what is inside. This is another box, with another box inside. The compiler has written this recursion for us, and nobody can see it in the program.

So long chains need a loop at their end, which opens one box after the other:

```rust
    while let List::Box(rest) = list {
        list = *rest;
        number += 1;
    }
```

And before you build such a chain, ask whether a `Vec` would do. Most of the time, it does.

### [L4] One row is enough

The table of two words needs a number for every pair of letters. But each row only looks at the row above it. If you only want to know the distance, and not the way, you can forget all others:

```rust
    for (i, letter) in a.iter().enumerate() {
        let mut corner = i as u32; // the number above and to the left
        let mut left = corner + 1;
        row[0] = left;
        for (above, other) in row[1..].iter_mut().zip(b) {
            left = (left.min(*above) + 1).min(corner + u32::from(letter != other));
            corner = std::mem::replace(above, left);
        }
    }
    row[b.len()]
```

The new row is written over the old one, from the left to the right. The variable `corner` saves the one number that would be lost too early. This trick works for nearly every table of this chapter.

| Compare a word with | Python | Rust |
| --- | --- | --- |
| 10,000 streets | 149 to 204 ms | 4.5 to 6 ms |
| 1,000,000 streets | not measured | 429 to 583 ms |

This is the same idea with the same number of steps. Python needs 30 to 40 times as long, because each of its steps goes through the interpreter (chapter [4.2](02-how-a-computer-runs-a-program.md)). A better idea wins thousands of times, and a quicker language wins a few dozen times. If you need both, begin with the idea.

## [L4] Guarantees and limits

### What you can rely on

| You can rely on this | Do not rely on this |
| --- | --- |
| Brute force is right when it ends | That it ends before the sun burns out |
| A table finds the best answer, if its state holds everything that matters | That it does so if you have forgotten something, such as a break between two rides |
| Dijkstra is right if no street gives anything back | That this is true for every kind of cost |
| `@cache` gives you the same answer again | That the answer is still true, if the function looks at a clock or at a database |
| A greedy rule is quick | That it is right |
| Python stops after 1,000 calls in each other | That a stranger will never need more |

### A street that gives something back

An electric car gains energy when it goes downhill. Ben wants to use as little of his battery as possible. There are two ways to Ana. The one along the river costs 82 and then 137 watt-hours. The other one goes up to the castle for 234, and then down to Ana for minus 69. The program `hills.py` asks for the cheapest way:

```text
from Ben to Ana, in watt-hours:
  the quick search:          219
  every street, many times:  165
  the quick search, heights: 165
```

The first answer is wrong. The search has written 234 at the castle and 219 at Ana. The note of Ana is smaller, so it calls Ana finished, and stops. *Every other way comes over a larger note, so it can only be longer.* This was the reason why Dijkstra is right. When a street can give something back, the reason is gone.

The second answer comes from a method of Richard Bellman and Lester Ford. It looks at every street, again and again, until no note becomes better. This is slower, but it needs no promise. And if the notes still become better after n rounds, there is a circle that gives energy for nothing. In a city, this is a mistake on the map. If the points are currencies and the streets are exchange rates, it is a machine that makes money.

The third answer is quick and right, because it counts honestly. Whoever stands on a hill owns energy. If we count this energy as part of each street, no street costs less than nothing any more, and Dijkstra may be trusted again. Remember this trick. Often you do not need another method, only another way to count.

### A letter from a stranger

A server reads JSON from the internet. In JSON, boxes can lie in boxes. This letter consists of 20,000 brackets that open, and 20,000 that close:

```text
a letter with 40,000 bytes, and 20,000 boxes in each other:
json can read it, and with a pile we count 20,000
with calls: RecursionError, maximum recursion depth exceeded
```

The module `json` has no trouble with it. But our own function, which walks through the result with calls, gives up after 1,000. In Python, this is only an exception. In Rust, it is the end of the whole process, with all other visitors in it. **Never let a stranger decide how deep your recursion goes.** Take a pile, or count the brackets first and refuse. The library `serde_json` of Rust [allows 128 levels](https://github.com/serde-rs/json/blob/master/src/de.rs), and hardly any honest letter needs more than ten.

The same is true for everything that grows faster than the letter. Python refuses to turn a text with more than 4,300 digits into a number, because [this work is not linear](https://docs.python.org/3/builtins/stdtypes.html#integer-string-conversion-length-limitation), and somebody could send a very long one.

### A pattern that stopped thousands of websites

On July 2, 2019, the company Cloudflare sent a new pattern to all its servers. It was meant to recognise attacks. A moment later, every processor that answered visitors was busy, all over the world, and thousands of websites only showed an error. It took [27 minutes](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019) until the world was in order again. This was not an attack. The pattern itself needed too much time.

How can a pattern do this? In chapter [4.4](04-linux-and-the-shell.md), a star stood for any number of any letters, as in `*.py`. The program `match.py` compares a name with such a pattern, and it does this by turning back:

```python
    if not pattern:
        return not text
    if pattern[0] == "*":  # the star takes nothing, or one letter and stays
        return fits(pattern[1:], text) or (text != "" and fits(pattern, text[1:]))
    return text != "" and pattern[0] in ("?", text[0]) and fits(pattern[1:], text[1:])
```

The star first takes nothing. If the rest does not fit, the program turns back, and the star takes one letter. With one star, this is harmless. But if a pattern has five stars, and nothing fits in the end, the program tries every way to share the letters among them:

```text
The pattern *a*a*a*a*b, and a name that is only made of a:
letters        calls   with memory
     10        2,046            90
     20       55,790           190
     40    1,724,378           390
```

The last column shows the way out, and you know it. The same rests of pattern and name come again and again. If each pair of them is examined only once, the work is never more than the length of the pattern times the length of the name.

The regular expressions of many languages turn back as well, also those of Python. With some patterns, every further letter doubles the time:

```text
The module re, with (a+)+b and with (?>a+)+b:
     20 letters        38 ms       5 µs
     22 letters       150 ms       5 µs
     24 letters       620 ms       5 µs
     26 letters      2693 ms       4 µs
```

With 40 letters, it would take half a day. What protects you?

- **No plus inside of a plus.** If two parts of a pattern can take the same letters, there are too many ways to share them. The form `(?>a+)` says: what you have taken, you keep, and nobody turns back.
- **A tool with a promise.** The crate `regex` of Rust never turns back. [Its time](https://github.com/rust-lang/regex) grows like the length of the pattern times the length of the text, as in our last column.
- **A limit for the length** of everything that comes from strangers.
- **A test with a long text that nearly fits.** Most patterns are only tested with texts that fit.

### A question without a quick answer

On Monday, Ben brings lost things back to nine people. In which order should he visit them, so that his tour is as short as possible? *Always go to the nearest one next* sounds good:

![Two tours over the same ten places. On the left, the lines cross each other. On the right, they make a ring without a crossing](images/12-9-two-tours-over-the-same-ten.png)

*Two tours over the same ten places. On the left, the lines cross each other. On the right, they make a ring without a crossing*

It is quick, and it is bad: at the end, Ben has to drive through the whole city twice. To find the shortest tour, the program can try all 362,880 orders. This takes less than a second. But with every person more, there are ten, eleven or twelve times as many. Can we do better? The crate `ways` has tried three ways:

| People | Every order | Turn back early | With a memory |
| --- | --- | --- | --- |
| 10 | 66 to 79 ms | 16 to 19 ms | 0.2 to 0.3 ms |
| 12 | 10 to 11 s | 42 to 72 ms | 1 to 2 ms |
| 14 | not tried | 3.5 to 5.6 s | 6 to 10 ms |
| 16 | not tried | not tried | 33 to 48 ms |
| 18 | not tried | not tried | 149 to 240 ms |
| 20 | not tried | not tried | 0.7 to 1.1 s |

**Turn back early** is the fourth idea of this chapter. The program goes from person to person. As soon as its way is longer than the best tour that it knows, it does not go on, but returns to the last corner. Whole forests of orders are never entered.

**The memory** asks what Ben has to know to go on. He does not have to know in which order he has visited the others. Only two things matter: where he is, and who is still waiting. This is the state, and the function becomes very short:

```python
    @cache
    def rest(here: int, waiting: frozenset[int]) -> float:
        """The shortest way from here to all who are waiting, and back to the office."""
        if not waiting:
            return math.dist(places[here], places[0])
        return min(over(here, there, waiting) for there in waiting)
```

This is a huge step forward. But look at the last column again: two people more, and it needs four to five times as long. With 30 people, the table would need more than 100 gigabytes. And nobody knows anything that is much better, although many people have searched for more than sixty years.

This question is called the **travelling salesman problem**. It is one of thousands of questions of this kind, and they are called **NP-hard**. You will learn in level L5 what this means. For a Monday morning, this is enough:

1. **Recognise the family.** Tours, packing, timetables, sharing fairly, putting people into teams: if every arrangement is allowed, and the best one is wanted, be careful.
2. **Is n small?** Then turn back early, or use a memory, and you are done.
3. **Is your case a special one?** On a map, the shortest tour is hard. In a single long street, it is trivial.
4. **Is a good answer enough?** Most of the time, it is. The next section shows how good it can be.
5. **Has somebody else worked on it?** For tours, timetables and packing, there are free solvers with decades of work inside.

## [L4] At scale and in production

### A million crossings

The search of Dijkstra spreads like a wave in water. It also runs in the wrong direction, away from Ana. In a small city, this does not matter. In a large one, it does:

![Four times the same city, and the places at which each search has looked: a large star around the start, two small stars, a narrow cloud, and a thin line](images/12-10-four-times-the-same-city-and.png)

*Four times the same city, and the places at which each search has looked: a large star around the start, two small stars, a narrow cloud, and a thin line*

The program `roads` lets a hundred people travel through a city with a million crossings, and asks each of the four searches:

| Search | It looks at, on average | Time for one way |
| --- | --- | --- |
| Dijkstra | 521,177 crossings | 89 to 96 ms |
| From both sides | 374,985 crossings | 57 to 61 ms |
| With the distance on the map | 174,137 crossings | 37 to 44 ms |
| With landmarks | 21,121 crossings | 7 to 9 ms |

**From both sides.** One wave begins at Ben, and another one at Ana. Two small circles have together only half the area of a large one. In our large city, many waves reach the border, so the gain is smaller than in the picture.

**With the distance on the map.** Ana lives in the east. Why should anybody look in the west? The search should prefer the crossings where the *whole* way promises to be short: the seconds until here, and at least so many more until Ana. For the second part, we need an estimate that is never too large. Even on the widest street, 100 metres take six seconds, so this is easy. This is the function `rest` that we have left open in the Rust layer. Such a search is called **A\***, spoken *A star*. It [comes from 1968](https://cacm.acm.org/opinion/a-search), and it was made for Shakey, a robot that had to plan its way through a room full of obstacles.

**With landmarks.** The distance on the map knows nothing about rivers and slow streets. A better estimate needs some preparation. Choose sixteen places at the edge of the city, and calculate once how far every crossing is away from each of them. Now a small thought is enough. If a tower is 20 minutes away from us, and 50 minutes from Ana, then Ana is at least 30 minutes away from us. Sixteen towers give sixteen such numbers, and we take the largest one:

```rust
    pub fn at_least(&self, from: u32, goal: u32) -> u32 {
        let (here, there) = (&self.far[from as usize], &self.far[goal as usize]);
        here.iter().zip(there).map(|(a, b)| a.abs_diff(*b)).fold(0, u32::max)
    }
```

The preparation needs 2.2 to 2.4 seconds, only once, and 64 MB of memory. After that, every way comes ten times as quickly.

### Prepare once, answer often

This is one of the most important ideas for large systems. How far does it reach? [A survey](https://arxiv.org/pdf/1504.05140) has compared many methods on the streets of Western Europe, with 18 million crossings:

| Method | Preparation | Memory | Time for one way |
| --- | --- | --- | --- |
| Dijkstra | none | 0.4 GiB | 2.2 s |
| From both sides | none | 0.4 GiB | 1.2 s |
| Contraction hierarchies | 5 minutes | 0.4 GiB | 0.11 ms |
| Hub labels | 37 minutes | 18.8 GiB | 0.00056 ms |

Contraction hierarchies put shortcuts into the map, such as *from this motorway exit to that one, 40 minutes*. Hub labels write a short list into every crossing: the most important places, and how far away they are. For each question, two lists are compared, and nobody walks through the map at all.

The last row is four million times as quick as the first one, and it pays with memory and with preparation. Whoever asks once takes Dijkstra. Whoever answers millions of people prepares. But preparation becomes old. When a street is closed, somebody must do it again, at least in part.

### A little too hasty

The estimate of A\* must never be too large. What happens if it is, only a little? The program `hasty` multiplies the estimates of the landmarks by 1.1. Now the search runs more directly to its goal, and it looks at only 2,921 crossings instead of 21,121. Its ways are 2.2 percent too long on average, and 4.3 percent in the worst case. You can even prove that they are never more than ten percent too long (exercise 13).

Such a promise is often worth more than a perfect answer. The travel times are only estimates themselves, and nobody notices two percent. But everybody notices an answer that comes late.

### Good tours

Ben does not need the best tour. He needs a good one before breakfast. Look at the bad tour of the last section once more. Where two of its lines cross, it is certainly too long. So cut both lines, and connect the four ends the other way round. The part between them is then visited backwards:

```rust
                let (a, b, c, d) = (tour[i], tour[i + 1], tour[j], tour[(j + 1) % n]);
                if map.far[a][c] + map.far[b][d] < map.far[a][b] + map.far[c][d] {
                    tour[i + 1..=j].reverse();
                    better = true;
                }
```

Repeat this for all pairs of lines, until nothing becomes shorter. This is called **local search**: begin with something, and improve it by small steps. How good is it? For 1,000 cities with twelve people, the program `tours` knows the best tour:

| Tour | Longer than the best one, on average | It is the best one in |
| --- | --- | --- |
| Always the nearest | 13.1 % | 6 % of the cities |
| And then improved | 1.1 % | 63 % of the cities |

It also works with 1,000 people. The tour of 290 km becomes one of 253 km, in less than 30 ms. The best one is out of reach for our programs. But we know something about it. The shortest network of streets that connects all these places has 208 km, and no tour can be shorter than this (level L5). So our tour is at most 22 percent too long. In truth, it is much better than this.

Programs with decades of work inside go much further. The current record is a tour through [102,175 restaurants in Japan](https://math.uwaterloo.ca/tsp/japan/index.html). It takes 466 days on foot, and there is a proof that no shorter one exists. So *NP-hard* does not mean hopeless. It only means that nobody knows a method that is *always* quick and *always* right.

### Everybody at once

Ana and Maya ask for a car in the same moment. Two cars are free. Ana was a little quicker, so she gets the nearest one. This sounds fair:

```text
one by one  [2, 13]
together    [4, 4]
```

Ana waits for two minutes, and Maya for 13. If Ana takes the other car, both wait for four. The program `together.py` collects all requests of a moment, and looks for the smallest sum of all waiting times. In 1,000 moments with ten people and ten cars, the average falls from 6.1 to 5.1 minutes. The person who waits longest waits for 10.7 minutes instead of 14.5.

Uber [describes the same step](https://www.uber.com/gb/en/marketplace/matching/). In the early days, everybody got the nearest car. Today, the requests of a few seconds are answered together. This is typical for large systems. If you wait for a moment, you see more of the question, and you find a better answer. And there is good news. This question sounds as difficult as the tour of Ben, but it is not. The *Hungarian method* solves it in about n³ steps.

### Before you build something clever

- **Measure first.** A simple program that is quick enough is the best one.
- **Ask whether the numbers deserve it.** If a travel time is wrong by 20 percent, nobody needs the best way to the second.
- **Give it a clock.** A good program for a hard question can stop at any time, and return the best answer so far.
- **Keep the slow twin.** It belongs to the tests, for as long as the quick program lives.
- **Write down the question.** In a year, somebody will ask why Ben drives like this. The answer is not in the loops, but in the three parts from the beginning: what comes in, what comes out, and what is right.

## [L5] Proofs, and what is still open

### Why the smallest note is final

When Dijkstra calls a place finished, its note is the length of the quickest way. Suppose that this is wrong, and that X is the first place that is called finished with a wrong note.

1. Look at the really quickest way from Ben to X. It begins at Ben, who is finished, and it ends at X, which is just becoming finished. So there is a first place Y on this way that is not finished yet. The place before it, Z, is finished.
2. The note of Z is right, because X is the first wrong one. When Z was finished, we looked at the street from Z to Y. So the note of Y is right, too.
3. The rest of the way, from Y to X, cannot be less than zero. So the note of Y is not larger than the quickest way to X, and this is smaller than the wrong note of X.
4. But then Y has a smaller note than X, and the heap would have given us Y. This is a contradiction, so there is no such X.

The third step is the only one that needs a promise: no street gives anything back. In the city with the castle, exactly this step breaks.

### Why the ride that ends first is right

All rides cost the same, and Ben wants as many as possible. Let F be the ride that ends first of all. We show that there is a best evening that begins with F.

Take any best evening. If it contains F, we are done. If not, look at its first ride, R. It does not end before F, because nobody does. So take R out and put F in. Nothing overlaps, and the number of rides is the same. So this is also a best evening. After F, the same question is left, only smaller, and there we do the same again.

This is called an **exchange argument**. You turn a best answer into your own answer, step by step, and show that nothing is lost on the way. If each ride has its own price, the proof breaks: R could be more expensive than F.

### Where the work is

A question about n things becomes a smaller questions, each with n/b things. Each question also has work of its own: a walk, or in general n to the power of d. How much is this in total? On level k, there are aᵏ questions with n/bᵏ things each. So:

```math
T(n) = \sum_{k=0}^{\log_b n} a^k \left(\frac{n}{b^k}\right)^d = n^d \sum_{k=0}^{\log_b n} \left(\frac{a}{b^d}\right)^k
```

Everything depends on the fraction a/bᵈ. You have seen its three cases as three pictures:

- **Smaller than 1:** the levels become smaller. The first one decides, and the work grows like nᵈ.
- **Equal to 1:** all levels are the same. There are log n of them, so the work grows like nᵈ log n.
- **Larger than 1:** the levels become larger, and the last one decides. It consists of as many small questions as there are:

```math
a^{\log_b n} = n^{\log_b a}
```

This is called the **master theorem**. For merge sort, a = 2, b = 2 and d = 1, so the fraction is 1. For Karatsuba, a = 3, and the fraction is 1.5. So the work grows like n to the power of log₂ 3, and this is 1.585. With 1,024 digits, there are 3¹⁰ = 59,049 small multiplications. We have counted them.

### No tour is shorter than the network

Take the shortest tour of Ben, and remove one of its lines. All places are still connected. So what is left is a network, and it cannot be shorter than the shortest network. This little proof is worth a lot. Without knowing the best tour, we know how bad our own one can be at most.

### Easy to check, difficult to find

A jigsaw puzzle with 2,000 pieces takes weeks. But whether it is right, you see in one second. Many questions are like this. *Is there a tour that is shorter than 31.5 kilometres?* To find one is difficult. But if Ben shows you his tour, you only add ten numbers.

Questions that can be answered in n, n², n³ or any other fixed power of n steps are called **P**. Questions for which an answer can be *checked* so quickly are called **NP**. Everything in P is also in NP. But is it the same? Can everything that is easy to check also be found easily? Nearly everybody believes that the answer is no. But nobody has been able to prove it, since [Stephen Cook and Leonid Levin](https://claymath.org/millennium/p-vs-np) asked in 1971. There is a prize of a million dollars for the answer.

Cook also found something that is useful on a Monday morning. Some questions in NP are the most difficult ones of all. If anybody ever finds a quick method for one of them, there is a quick method for every question in NP. They are called **NP-complete**, and thousands of them are known. NP-hard is the word for all questions that are at least as difficult, also if they ask for the best answer instead of a yes or no.

How do you show that your own question belongs to this family? It is not enough that you have found nothing. You show that a difficult question can put on the clothes of yours. This is called a **reduction**. Here is a small one:

- It is known to be NP-complete whether some things can be shared between two vans, so that both carry exactly the same weight.
- Now Rides asks: two drivers have to do a number of jobs, and each job takes a certain time. Can both be finished after three hours?
- Turn every kilogram into a minute, and three hours into half of the total weight. If you could always answer the question of Rides quickly, you could also answer the one with the vans. So yours is at least as difficult.

And yet, for small numbers, a table answers it at once (exercise 15). *NP-complete* says something about all cases together, and not about your case.

### What is still open

For decades, nobody found a method for maps that was really quicker than the idea from the café. There seemed to be a wall. The method finishes all places in the order of their distance, and to bring n things into an order, n log n comparisons are necessary (chapter [4.11](11-data-structures-and-algorithms.md)). But we only ask for the distances. Nobody has asked for the order. In April 2025, Ran Duan and his colleagues [found a way around the wall](https://arxiv.org/abs/2504.17033), and in 2026, [a better one](https://arxiv.org/abs/2602.07868). In your own programs, a heap is still the right choice. But the wall was only in our heads.

The other questions of this chapter are alive as well. Since Karatsuba, the multiplication of large numbers has become quicker several times. In 2019, a method was found that needs [about n log n steps](https://www.quantamagazine.org/mathematicians-discover-the-perfect-way-to-multiply-20190411/). Most experts believe that this is the end, and nobody has proved it. The table for the tour of Ben comes from 1962. More than sixty years later, somebody made it [a very little bit quicker](https://arxiv.org/abs/2405.03018), for the first time.

So the five old ideas are not finished. The next one may come again from somebody who drinks a cup of coffee, and has nothing to write with.

## Summary

- First the question, then the method. Write down what comes in, what comes out, and what makes an answer right.
- Inside of a large question, there is often the same question, only smaller. A function that asks itself needs a smallest case, and it must come closer to it with every call.
- Brute force is slow, and certainly right. It is the judge for everything that is quicker.
- Cut a question in two if the parts have nothing to do with each other. Then count the parts. One part less can change everything.
- Never ask twice. Find out what you have to know to go on. The number of these states, times the work for each of them, is the time that you need.
- Take the best now only if you have a proof, or if the rule has played against brute force and never lost.
- Dijkstra is a wave with a heap. The smallest note is final, as long as no street gives anything back.
- Depth-first search brings tasks into an order, and finds the circles in which nobody can begin.
- Turn back early if a way is hopeless. But never let a stranger decide how deep your calls go, or how often a pattern turns back.
- For some questions, nobody knows a method that is always quick and always right. Recognise them, and then take a small case, a good answer, or a solver.
- If the same question comes again and again, prepare once and answer often.
- In an interview, understand the question first, say the slow way, look for waste, and speak while you think.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Problem and instance** | The question in general, and one example of it |
| **Brute force** | Trying everything |
| **Recursion** | A function asks itself a smaller question |
| **Recurrence** | The same as a formula: a value is calculated from smaller ones |
| **Divide and conquer** | Cut the question into separate parts, and put their answers together |
| **Dynamic programming** | Answer every small question once, and build the large answer from them |
| **Memoization** | A function remembers its answers |
| **State** | Everything that you have to know to go on |
| **Greedy algorithm** | Takes what looks best now, and never looks back |
| **Backtracking** | Goes on until it is hopeless, and then returns to the last corner |
| **Edit distance** | The smallest number of changes that turn one word into another one |
| **Dijkstra’s algorithm** | The quickest ways from one place to all others |
| **A\*** | The same with an estimate for the rest of the way |
| **Topological order** | An order in which everything comes after what it needs |
| **Local search** | Improves an answer by small steps |
| **Exchange argument** | A proof that turns a best answer into your own one without losing anything |
| **Master theorem** | Says how the work grows if a question is cut into parts |
| **P and NP** | Quickly answered, and quickly checked |
| **NP-hard, NP-complete** | At least as difficult as everything in NP, and the most difficult questions in NP |
| **Reduction** | Shows that one question is at least as difficult as another one |

## Exercises

1. **L2.** A staircase has ten steps. Ben takes one step or two at a time. In how many ways can he go up? Find the question that comes back.
2. **L2.** Trying all orders of twelve people takes ten seconds. How long do 15 people take, and how long 20?
3. **L2.** An eighth request comes in for Ben’s evening: H, from 19:00 to 21:30, for 40 euros. Which rows of the table change? What is the best evening now?
4. **L2.** A country has coins of 1, 5 and 12 cents. What is the smallest amount for which *the largest coin first* is wrong?
5. **L3.** In the small city, somebody has repaired the street between Ben and C. Now it takes only 4 minutes instead of 7. Go through the notes again. What is the quickest way to Ana?
6. **L3.** Ben wants a break of at least 30 minutes between two rides. Which function of `evening.py` do you have to change? Does the table need another column?
7. **L3.** The van can carry 10 kilograms. Five things weigh 6, 3, 4, 2 and 5 kilograms, and their owners pay 30, 14, 16, 9 and 24 euros if Ben brings them back. Which ones should he take? What is the state?
8. **L3.** What would you change in `typo.py`, so that it compares two versions of a file, as `git diff` does?
9. **L3.** You get the minutes at which requests came in, sorted. How many were there in the busiest 60 minutes, wherever they begin?
10. **L3.** Some parts of a city are not connected with the others by any street. How many parts are there, and how large are they?
11. **L4.** How does the work grow? (a) One half and a walk. (b) Four halves and a walk. (c) The same question with one thing less, and a walk. (d) Twice the same question with one thing less.
12. **L4.** Why does a search from both sides look at about half as many crossings? How is it in a single long street? And how is it among people, if everybody knows a hundred others?
13. **L5.** The estimates of A\* are multiplied by 1.1. Show that its way is never more than ten percent too long.
14. **L5.** Several tasks wait for one processor (chapter [4.3](03-operating-systems.md)). Show that the average waiting time is smallest if the shortest task always goes first.
15. **L5.** Six things weigh 4, 7, 3, 8, 2 and 6 kilograms. Can two vans carry exactly the same? Write a program that also answers this for a thousand things, although the question is NP-complete.

### Answer sketches

1. Look at his last move. Before it, he stood on step 9 or on step 8. So the ways to step 10 are those to step 9 and those to step 8 together. From the bottom on, this gives 1, 1, 2, 3, 5, 8, 13, 21, 34, 55 and **89**. Without a memory, a function needs 331,160,281 calls for 40 steps, and with one only 41.
2. For 15 people, there are 13 × 14 × 15 = 2,730 times as many orders. This makes seven and a half hours. For 20 people, there are again 16 × 17 × 18 × 19 × 20 = 1,860,480 times as many, and this makes about 1,600 years.
3. H ends after D and before E, so it becomes a new row between them, and the rows above do not change. Before H, only A is over: 40 + 15 = 55. Then E gives 55, F gives 14 + 55 = 69, and G gives 33 + 55 = 88. The best evening is A, H and G, with 88 euros.
4. 15 cents. The rule pays 12 + 1 + 1 + 1, and 5 + 5 + 5 is one coin less.
5. Ben: C 4, D 2. D: C would be 5, and this is not better, E 10. C: E 5. E: Ana 9. The quickest way is Ben, C, E, Ana, in 9 minutes.
6. Only `before` changes: a ride counts as over if it has ended 30 minutes before the next one begins. The state is still the number of rides, so the table stays as it is. The best evening is still A, D and G, because there are just 30 minutes between them. With a break of one hour, only C and G are left, with 56 euros.
7. The state is: how many things are left, and how many kilograms are still free? For each thing, leave it or take it. One row is enough here, too:

```python
    best = [0] * (most + 1)  # the highest reward for every weight so far
    for weight, reward in things:
        for load in range(most, weight - 1, -1):  # backwards, so nothing goes in twice
            best[load] = max(best[load], best[load - weight] + reward)
    return best[most]
```

The answer is 47 euros, with the things of 5, 3 and 2 kilograms. The rule *most euros per kilogram first* only gets 44. This question is called the **knapsack problem**, and it is NP-hard. The table is quick because 10 is a small number. If you weigh in grams, it becomes a thousand times as large.

8. The letters become lines. The function does not even notice, because it only asks whether two of them are equal. But a line does not become another one. It is taken out, and a new one is put in. So the third possibility is only allowed for equal lines. This is what `exercises.py` says:

```text
    - price = 4
    + price = 5
      price += distance
    + price += tip
      return price
```

9. A window that slides. Each request comes in on the right. Then throw out everything on the left that is 60 minutes old or more, and compare the size of the window with the largest one so far. Every request comes in once and goes out once, so this is a single walk.
10. Take a crossing that nobody has seen yet, and start a wave there. Everything that it reaches is one part. Then take the next crossing that nobody has seen. Our city has 13 parts: a large one with 312 crossings, and twelve very small ones. In interviews, this question often comes as *the number of islands*.
11. (a) The fraction is 1/2, so the first level decides: n. (b) The fraction is 2, so the last level decides: n to the power of log₂ 4, and this is n². (c) n + (n − 1) + (n − 2) and so on is about n²/2. (d) With each thing more, the work doubles: 2ⁿ.
12. A circle with the radius r has the area πr². Two circles with half of the radius have 2 × π(r/2)², and this is half as much. In a long street, there is nothing to win: twice the half is the whole. Among people, a wave reaches 100 of them after one step, 10,000 after two, and a million million after six. Two waves with three steps each reach only two million. The quicker a wave grows, the more you win.
13. Let L be the length of the quickest way. As long as the search is not at its goal, one crossing of the quickest way is waiting with its right note. For this one, the search expects its note, plus 1.1 times an estimate that was not too large. Together, this is at most 1.1 times L. The search always takes the smallest expectation. So when it takes the goal, the way to it is at most 1.1 times L, too.
14. Suppose that a longer task stands directly before a shorter one. Exchange them. The longer one now waits a little more, by the time of the shorter one. But the shorter one waits less, by the time of the longer one. For all others, nothing changes. So the sum becomes smaller, and the old order was not the best one. Only the sorted order has no such pair.
15. Yes: 7 + 8 = 15, and 4 + 3 + 2 + 6 = 15. For many things, use a single very long number as a table. Its bit n says whether some of the things weigh n kilograms together. Each new thing moves a copy of all bits to the left, by its weight:

```python
    sums = 1
    for weight in weights:
        sums |= sums << weight
    half, rest = divmod(sum(weights), 2)
    return rest == 0 and bool(sums >> half & 1)
```

For a thousand things of up to 50 kilograms, this number has 50,000 bits, and this is nothing. If the weights had thirty digits, it would not fit into all computers of the world. The question is only difficult with large numbers.

## Interview questions

- **L2. What does every recursive function need?** A smallest case that it can answer without asking. And a question that becomes smaller with every call, until it arrives there. If one of them is missing, the calls never end, and the stack overflows.
- **L2. What is the difference between a memory and a table?** Both answer every small question only once. With a memory, you ask from the large question down, and you only calculate what is needed. With a table, you go from the smallest question up. It needs no calls, it is usually quicker, and often one row of it is enough. But you must know the right order.
- **L3. How do you see that dynamic programming fits?** The question asks for the best one, for the number of ways, or whether something is possible. After each choice, the same question is left, only smaller, and different choices lead to the same smaller questions. Then look for the state: what do you have to know to go on? The number of states times the work for each of them is the time.
- **L3. How is this different from divide and conquer?** There, the parts have nothing to do with each other, like the two halves in merge sort. So there is nothing to remember. With dynamic programming, the same parts come again and again.
- **L3. How do you calculate the edit distance of two words?** Look at the last letters. Take one out, put one in, or change one into the other, and take the smallest result. The state is a pair of beginnings, so there is a table with m times n numbers, and each one needs three neighbours. For the distance alone, one row is enough.
- **L3. When is a greedy algorithm right?** When there is a proof. Usually, it is an exchange argument: every best answer can be turned into the answer of the rule, and nothing is lost. Examples that work are not a proof. If you have none, let the rule play against brute force.
- **L3. How does the algorithm of Dijkstra work, and what does it cost?** It always takes the place with the smallest note, calls it finished, and improves the notes of its neighbours. A heap knows which one is next. With n places and m streets, this needs about (n + m) log n steps.
- **L3. Why does it fail if a street has a negative cost?** It calls a place finished because every other way comes over a larger note. If a later street gives something back, such a way can still become cheaper. Then take the method of Bellman and Ford, or find another way to count, so that no street is negative.
- **L3. How do you bring tasks into an order if some of them need others?** With depth-first search: first everything that a task needs, and then the task itself. If you meet a task that you have begun and not finished, there is a circle, and no order exists. The other way: always take a task that does not wait for anything any more. Then you also see what can be done at the same time.
- **L3. Find two numbers in a list that make 100 together.** All pairs would be n². Instead, walk through the list once, and remember in a set what you have seen. For each number, ask whether 100 minus this number is already there. This needs n steps, and memory for the set. If the list is sorted, two fingers are enough, one from each end.
- **L3. What is a binary search for the answer?** Sometimes it is difficult to calculate a value, but easy to check whether it is enough. If every larger one is then enough, too, there is a single border between no and yes. Search for it by halving. An example is the smallest van that needs three tours at most.
- **L3. You have no idea how to solve this question. What do you do?** Say so, and go on aloud. Take a tiny example and solve it by hand. Write or describe the slow way, and say what it costs. Then ask what it calculates twice, and go through the five ideas.
- **L4. How do you test an algorithm that is cleverer than you?** With a slow twin that is certainly right, on thousands of small random examples. Add the empty case, one element, equal elements, and things that touch each other. Then measure with n and with 2n.
- **L4. How can a regular expression stop a server?** Many engines turn back when something does not fit. If two parts of the pattern can take the same letters, there are countless ways to share them, and a text that nearly fits makes the engine try them all. An engine that never turns back helps, and so does a limit for the length of the text.
- **L4. Your question is NP-hard. What now?** Ask how large it really is, because for 15 things, a table or a search that turns back early is enough. Look for something special in your own case. Otherwise, take a good answer instead of the best one, and say how far away it can be at most. For the well-known questions, there are solvers.
- **L4. How can a navigation service answer at once, although the map has millions of crossings?** It has prepared. Shortcuts or distances to important places are calculated once, and each question only looks at a few of them. The price is memory, and new work whenever the streets change.
- **L5. What do P, NP and NP-complete mean?** In P are the questions that can be answered in polynomial time. In NP are those for which an answer can be checked in polynomial time. The letters do not mean *not polynomial*. The NP-complete ones are the most difficult in NP: a quick method for one of them would give a quick method for all. Whether there is one, nobody knows.
- **L5. Why does the method of Karatsuba need about n to the power of 1.585 steps?** It makes three questions of half the size. After log₂ n levels, there are 3 to the power of log₂ n small multiplications, and this is n to the power of log₂ 3. The additions on each level do not change this, because the levels become larger, and the last one decides.

## Further reading

- **L2–L3.** The course [Introduction to Algorithms](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/pages/calendar) of MIT, with videos, notes and exercises. The lectures 10 to 19 belong to this chapter.
- **L2–L5.** [Algorithms](https://jeffe.cs.illinois.edu/teaching/algorithms/) by Jeff Erickson is a free book. It begins with recursion, and everything else grows out of it. The explanations are long, honest and funny.
- **L3.** The [Competitive Programmer’s Handbook](https://cses.fi/book/) by Antti Laaksonen is free, and it explains each idea on a few pages. It belongs to the [CSES Problem Set](https://cses.fi/problemset/).
- **L3–L4.** [The Algorithm Design Manual](https://link.springer.com/doi/10.1007/978-3-030-54256-6) by Steven Skiena. Its second half is a catalogue of questions. Look up yours, and you learn its name, and what others have found out about it.
- **L3.** [An interview with Edsger Dijkstra](https://cacm.acm.org/news/an-interview-with-edsger-w-dijkstra). He tells the story of the café himself, and says why it was good that he had no paper with him.
- **L4.** The [report of Cloudflare](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019) about the pattern that stopped so many websites. It is honest, and at the end it goes through the pattern step by step.
- **L4.** [Route Planning in Transportation Networks](https://arxiv.org/pdf/1504.05140) compares the methods for very large maps, and also those for buses and trains.
- **L4.** The [pages about the travelling salesman](https://math.uwaterloo.ca/tsp/index.html) of the University of Waterloo show the largest tours that were ever solved, and how it was done.
- **L5.** Lance Fortnow tells what has happened [in fifty years of P and NP](https://cacm.acm.org/?p=122811), and what artificial intelligence changes about it.

This is the end of Part IV. It began with one tap on a phone (4.1). Since then, you have followed this tap through the processor and the operating system, through names, keys and pages, to a server that you have written yourself. And now you also know what this server thinks about: which car is the nearest, and which way is the quickest.

But all our programs were small, and each of them had one author. Real programs live for many years, and hundreds of people change them. How do you write code that others can still understand, and dare to change? This is the question of Part V. It begins with the different ways to think about a program: programming paradigms (5.1).

---

[Contents](../README.md) · [Part IV](README.md) · [← 4.11 Data structures and algorithms](11-data-structures-and-algorithms.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
