# 4.11 Data structures and algorithms

[Contents](../README.md) · [Part IV](README.md) · [← 4.10 What a server is](10-what-a-server-is.md) · [4.12 Algorithmic problem solving →](12-algorithmic-problem-solving.md) · [Code](code/)

In one of the most successful online games of the world, people had to wait for six minutes before they could play. This went on for seven years. Computers became quicker in this time, but the waiting did not end. In February 2021, a player had enough, and looked at [what the program was doing all the time](https://nee.lv/2021/02/28/How-I-cut-GTA-Online-loading-times-by-70/). It was reading a list with 63,000 things for sale. Before it wrote down a new one, it compared it with all that it already had. This makes nearly two billion comparisons, only to find things that occur twice. There was not a single one.

A second function made the same mistake in another way. It measured the length of a very long text again and again, once for every thing. When the player had repaired both, the six minutes became less than two. Two weeks later, the company gave the repair to everybody, and thanked the player with 10,000 dollars. No quicker computer was needed, and no clever trick. The program only had to keep its things in another way.

This chapter is about ways to keep things. You put away the lost umbrellas of Lisbon, build a hash table, a tree and a heap with your own hands, and find the way through a city. You look into the memory of a real dictionary, and you see why nobody can sort faster than today. At the end, you read a few lines of a program, and you know whether it will still be quick when a million people come.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea, see for yourself | Explain why the order of things matters more than a quick computer, and find one of a million numbers with 20 questions |
| L2 | + Formal setup, the worked example, code | Say how the work grows with the data, build a hash table with a pencil and in Python, and search in a sorted list without a mistake |
| L3 | + How it works inside, in practice, the first part of the Rust layer | Choose the right structure for a task, explain what a dictionary, a tree and a sort do inside, and find the line that makes a program slow |
| L4 | + The rest of the Rust layer, guarantees and limits, at scale and in production | Build a hash table and a B-tree in Rust, know when their promises end, and work with more data than fits into the memory |
| L5 | + Proofs, and what is still open | Prove why nobody can sort faster, why growing is cheap, and how full a table may be |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| 2.1 and 2.2, Python | Lists, dictionaries, functions and classes | L2 |
| [4.2 How a computer runs a program](02-how-a-computer-runs-a-program.md) | Memory, caches, and why some looks cost more than others | L3 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Our own table and our own tree | L3 |
| [4.10 What a server is](10-what-a-server-is.md) | An event loop, whose table and alarms we now understand | L3 |
| [1.7 Probability](../part-01-mathematical-foundations/07-probability.md) | How likely it is that two things want the same place | L5 |

The programs were run with Python 3.15.2 and Rust 1.100.1 on Linux 6.18, on a machine with two cores. They need no package from outside. Times are ranges over four runs. Your computer gives other numbers, but the differences between the ways will be similar.

## [L1] The big idea

### The lost-property office

On Friday evening, it has rained in Lisbon (chapter [4.10](10-what-a-server-is.md)). On Saturday morning, the cars of Rides are full of forgotten things. Ben works in the lost-property office. The drivers bring him 4,000 things, and each of them has a label with the number of its ride. On Monday, somebody comes for the umbrella 4746. How quickly can Ben find it? This is not decided on Monday. It is decided on Saturday, when he puts the things away:

- **As they came, one beside the other.** This is the least work on Saturday. But on Monday, Ben has to read one label after the other. With 4,000 things, he needs 2,000 looks on average, and 4,000 if the thing is not there at all.
- **On a shelf, sorted by number.** Now he begins in the middle. If the number there is too small, the umbrella can only stand on the right side, and half of the shelf is out of the question. Then he takes the middle of the rest. After 12 looks at most, he knows the place. The price is paid on Saturday: whenever a new thing belongs between two others, everything behind it has to move.
- **On hooks with numbers, as in the cloakroom of a theatre.** The number of the ride says on which hook a thing hangs. On Monday, Ben does not search at all. He goes to the right hook, and takes the umbrella. Only if two things want the same hook, he needs a second look.

![The more order, the fewer looks. Ben looks for the umbrella 4746 in a row of eight things, on a sorted shelf, and on hooks with numbers · blue: here he has to look](images/11-1-the-more-order-the-fewer-looks.png)

*Ben looks for the umbrella 4746 in a row of eight things, on a sorted shelf, and on hooks with numbers · blue: here he has to look*

These three ways have names. The first one is a **list**, or an *array*. The second one is a **sorted list**. And the third one is a **hash table**, the most useful invention of this chapter. Python calls it a dictionary.

### Two words

The way in which you keep things is a **data structure**. The steps with which you do something, for example find a thing, are an **algorithm**. They belong together. You may only begin in the middle if the shelf is sorted.

No structure is the best one for everything. Before you choose, ask four questions:

1. How often does something new come in?
2. How often does somebody search, and for what?
3. Do you ever need the things in order?
4. How many things are there, and how many will there be in a year?

### Why a quicker computer does not help

The office becomes famous, and gets a hundred times as many things: 400,000. With the first way, Ben now needs 200,000 looks for one umbrella. On the shelf, he needs 19 instead of 12. And with enough hooks, it is still one or two.

A quicker computer makes each look cheaper, perhaps by one half. A better structure makes nearly all of the looks unnecessary. This is why the game at the beginning of this chapter stayed slow for seven years. Every new computer was busy with two billion looks that nobody needed.

## [L1] See for yourself

### Twenty questions

Ask a friend to think of a number between 1 and 1,000,000. You find it with 20 questions, and your friend only says yes or no. Always ask in the middle of what is left. The program `guess.py` plays this game with you. This is how it begins to look for the number 271,828:

```text
Is it larger than 500,000? no
Is it larger than 250,000? yes
Is it larger than 375,000? no
Is it larger than 312,500? no
```

Each answer throws away half of the numbers. After the first one, 500,000 are left, then 250,000, then 125,000, and after the last one it is a single number:

```text
It is 271,828. I have asked 20 questions.
```

How many questions do you need if there are more numbers?

| One of so many | Questions |
| --- | --- |
| 1,000 | 10 |
| 1,000,000 | 20 |
| 1,000,000,000 | 30 |
| All people on Earth, more than eight billion | 33 |

If there are twice as many numbers, you need one question more. This is what makes the sorted shelf so strong. In mathematics, this number is called the **logarithm** to the base 2, written log₂ or simply log.

### One small word

In Python, `number in numbers` asks whether a number is there. The word `in` looks the same for a list and for a **set**. But a set is a hash table without values, only hooks with names. The program `look.py` measures how long one question takes:

| So many numbers | In a list | In a set |
| --- | --- | --- |
| 10 | 0.05 to 0.08 µs | 0.01 to 0.02 µs |
| 1,000 | 3.4 to 5.2 µs | 0.02 to 0.03 µs |
| 100,000 | 0.7 to 1.1 ms | 0.04 to 0.07 µs |
| 10,000,000 | 243 to 391 ms | 0.10 to 0.25 µs |

With ten million numbers, the set is more than a million times faster. And you would never see this in the text of the program. This is why you have to know what stands behind a small word.

### The list of the game

Now we can play the scene from the beginning of this chapter. The program `game.py` puts 63,000 things into a list. Before each of them, it asks whether the thing is already there, first with a list, and then with a set:

```text
1,984,468,500 comparisons
with a list   16.524 s
with a set     0.006 s
```

Both ways do the same work, and give the same result. The second one is faster than you can blink.

## [L2] Formal setup

### Counting steps

How long does a program take? In seconds, the answer depends on your computer, and on the hour. So we ask another question, and its answer is the same everywhere: **what happens if there is twice as much data?** This is what the letter O is for:

| Written | Name | Twice as much data means | Example |
| --- | --- | --- | --- |
| O(1) | constant | the same work | Going to the right hook |
| O(log n) | logarithmic | one step more | Beginning in the middle of a sorted shelf |
| O(n) | linear | twice the work | Reading one label after the other |
| O(n log n) |  | a little more than twice | Sorting |
| O(n²) | quadratic | four times the work | Comparing everybody with everybody |
| O(2ⁿ) | exponential | one thing more is already twice the work | Trying all possible selections |

Here, n is the number of things. We say “of the order n”, or simply “O of n”. We only write down the part that grows fastest, and we leave out fixed factors. If a program needs 3n + 50 steps, this is O(n), because for large n, the 50 does not matter, and the 3 also depends on what you call a step. If you like it precisely: a function f is in O(g) if there are two fixed numbers c and m with

```math
f(n) \le c \cdot g(n) \quad \text{for all } n \ge m
```

### The most important table of this chapter

The differences look harmless as long as n is small. Imagine a computer that needs a billionth of a second for each step:

| Things | O(log n) | O(n) | O(n log n) | O(n²) |
| --- | --- | --- | --- | --- |
| 1,000 | 10 ns | 1 µs | 10 µs | 1 ms |
| 1 million | 20 ns | 1 ms | 20 ms | 17 minutes |
| 1 billion | 30 ns | 1 s | 30 s | 32 years |

Look at the last column. With 1,000 things, nobody notices that the program is quadratic. It passes every test, and everybody is content. Then the company grows. This is why such mistakes sleep for years, and wake up on the best day of your business.

### Three ways to be honest

The same program can need few steps or many, depending on the data. So say what you mean:

- **The worst case**: more steps are impossible. In a row of n things, this is n looks.
- **The expected case**: so many on average, if chance is not against us. For a hash table, this is one look or two.
- **Amortized**: a single step can be expensive, but not many of them in a row. A list has to move into a larger room once in a while. If you spread this over all additions, each of them is cheap.

### Eight structures

| Structure | In our office | What it is good at |
| --- | --- | --- |
| **List**, array | Places side by side, with numbers | Place 17 is found at once, and a new thing is quickly put at the end |
| **Linked list** | Each thing carries a note that says where the next one lies | Putting something between two others, if you already stand there |
| **Stack** | Boxes on top of each other | The last one in is the first one out |
| **Queue** | People at the counter | The first one in is the first one out |
| **Hash table** | Hooks with numbers | Finding something by its name |
| **Search tree** | A sign at every corner: smaller numbers to the left, larger ones to the right | Finding, and everything between two numbers, in order |
| **Heap** | A pile with the most urgent thing on top | Who is next? |
| **Graph** | The map of the city | What is connected with what? |

A stack and a queue are not new structures. They are a list with good manners: you may only take from one end. The other ones follow in this chapter, one after the other.

## [L2] Worked example by hand

Ben begins with a small wall of ten hooks. The last digit of the ride says on which hook a thing belongs. If two things want the same hook, this is called a **collision**. Then he takes the next one, and after hook 9 comes hook 0. Take a pencil, and hang up six things:

| Thing | Its hook | What happens |
| --- | --- | --- |
| 4711, an umbrella | 1 | The hook is free |
| 4718, a phone | 8 | Free |
| 4721, a hat | 1 | Taken by the umbrella, so hook 2 |
| 4732, keys | 2 | Taken by the hat, so hook 3 |
| 4739, a book | 9 | Free |
| 4748, a scarf | 8 | Taken, and hook 9 is taken, too, so hook 0 |

![Whoever finds his hook taken goes to the next one. The six things of the example on ten hooks, and the way of the question for 4751 · blue: hangs on its own hook, orange: had to go on](images/11-2-whoever-finds-his-hook-taken-goes.png)

*The six things of the example on ten hooks, and the way of the question for 4751 · blue: hangs on its own hook, orange: had to go on*

On Monday, people come and ask:

- **4711.** Ben goes to hook 1, and there it is. One look.
- **4748.** He goes to hook 8, then to 9, then to 0. Three looks.
- **4751.** On hook 1 hangs the umbrella, on 2 the hat, on 3 are the keys, and hook 4 is empty. If this thing were here, it would hang on hook 4 at the latest. So it is not here. An empty hook ends every search.

Look at the keys. They belong on hook 2, and nobody else has a number that ends with 2. And yet, the hook was taken, because the hat had to go there. The rows of taken hooks grow together, and the longer a row is, the faster it grows. So a wall must never become nearly full.

**Taking something away** has a trap. The owner of the umbrella comes, and hook 1 becomes empty. Then somebody asks for the hat, 4721. Ben goes to hook 1, finds it empty, and says: it is not here. But it hangs on hook 2. So whenever he takes something away, he must also look at the things behind it, up to the next empty hook, and hang up each of them again. The hat moves to hook 1, and the keys move to hook 2.

**A larger wall.** Now six of ten hooks are taken. Before the seventh thing comes, Ben buys a wall with 20 hooks, and hangs up everything again. The hook is now the rest after a division by 20, so 4711 goes to hook 11, and 4721 goes to hook 1. The two will never meet again. In our example, every single thing now hangs on its own hook.

This is a hash table. The dictionary of Python works in the same way, apart from some refinements that you see in level L3.

## [L2] Code

### A hash table of our own

Now we write down what Ben has done. The wall is a list, and each place holds a thing or `None`. Two functions do nearly all of the work:

```python
    def way(self, key: int) -> Iterator[int]:
        """The hook that belongs to this key, and then the next ones, in a circle."""
        first = hash(key) % len(self.hooks)
        yield from range(first, len(self.hooks))
        yield from range(first)

    def find(self, key: int) -> int:
        """The hook on which this key hangs, or the first empty one on its way."""
        for place in self.way(key):
            thing = self.hooks[place]
            if thing is None or thing[0] == key:
                return place
        raise AssertionError("one hook is always empty")
```

The function `hash` turns a key into a number. For a small number, this is the number itself. For a text, it is a large number that looks like chance. The sign `%` gives the rest after the division, and this is the hook. The key is the name under which we find a thing, here the number of the ride. What hangs on the hook is called the value.

With `find`, everything else is short:

```python
    def __setitem__(self, key: int, value: str) -> None:
        if 3 * (self.count + 1) > 2 * len(self.hooks):
            self.grow()
        place = self.find(key)
        self.count += self.hooks[place] is None
        self.hooks[place] = (key, value)

    def grow(self) -> None:
        """Everything moves to a new wall with twice as many hooks."""
        old, self.hooks = self.hooks, [None] * (2 * len(self.hooks))
        for thing in old:
            if thing:
                self.hooks[self.find(thing[0])] = thing

    def __delitem__(self, key: int) -> None:
        place = self.find(key)
        if self.hooks[place] is None:
            raise KeyError(key)
        self.hooks[place] = None
        self.count -= 1
        # Those behind it may hang there only because this hook was taken.
        while thing := self.hooks[place := (place + 1) % len(self.hooks)]:
            self.hooks[place] = None
            self.hooks[self.find(thing[0])] = thing
```

The names with two underscores connect our class with the language. Because of them, `table[4711] = "umbrella"` and `del table[4711]` work as with a real dictionary. The program `hooks.py` hangs up the six things of our example, and says the same as your pencil:

```text
4711 umbrella  hook 1
4718 phone     hook 8
4721 hat       hook 1 -> hook 2
4732 keys      hook 2 -> hook 3
4739 book      hook 9
4748 scarf     hook 8 -> hook 9 -> hook 0
```

Is it always right? The test gives 20,000 random orders to our table and to a real dictionary, and both must always answer the same. Do this with every structure that you build. Somebody slow and simple knows the truth.

### The middle of the shelf

The search on a sorted shelf is called **binary search**, because it cuts the rest into two parts each time:

```python
def place(numbers: Sequence[int], number: int) -> int:
    """The first place whose number is not smaller than the one we look for."""
    low, high = 0, len(numbers)
    while low < high:
        # All before low are smaller. From high on, none is smaller.
        middle = (low + high) // 2
        if numbers[middle] < number:
            low = middle + 1
        else:
            high = middle
    return low
```

These few lines are famous for the mistakes that people make in them. Is it `<` or `<=`? Is it `middle` or `middle + 1`? The medicine is the comment in the middle. It is a sentence that is true at every moment, and it is called an **invariant**. At the beginning, it is true, because nothing stands before place 0, and nothing behind the end. Each step keeps it true, and makes the rest between `low` and `high` smaller. When nothing is left between them, `low` is exactly the place that we want. In your own programs, take the function `bisect_left` of the module `bisect`, which does the same.

```text
4748 stands at place 5 after looks at 4 6 5
        1,000 numbers: 10 looks
    1,000,000 numbers: 20 looks
1,000,000,000 numbers: 30 looks
```

### A list that grows

A list keeps its places side by side in the memory (chapter [4.2](02-how-a-computer-runs-a-program.md)). If it needs one more, and the room behind it belongs to somebody else, the whole list must move. How large should the new room be? The program `grow.py` asks a real list, and then it tries four rules:

```text
the rooms of a list: 0 4 8 16 24 32 40 52 64 76 92 108 ...
a million things:            moves           carried
  one place more            999,996   499,999,499,994
  a thousand more             1,000       499,504,000
  an eighth more (Python)        85         8,445,096
  twice as many (Rust)           18         1,048,572
```

If the room grows by one place each time, 500 billion things have to be carried. A thousand places more sounds generous, and it is still quadratic. But if the room grows by a part of its own size, everything becomes cheap. Python carries each thing eight times on average, and Rust only once. This is what *amortized* means: some additions are expensive, and all of them together are cheap. In level L5, you prove it.

The end of a list is a good place to work, and its beginning is a bad one. `append` and `pop()` touch only the last place, so a list is a perfect stack. But `pop(0)` takes out the first thing, and then all others must move by one place. For a queue, take a `deque` from the module `collections`. It is cheap at both ends.

## [L3] How it works inside: a real dictionary

### A wall with small numbers

The dictionary of Python keeps two things. The first one is a wall, and on each hook there is only a small number. The second one is a list of entries, and each entry holds a key and its value. The number on the hook says which entry you have to look at. The program `inside.py` reads both from the memory of a real dictionary, after it has put in five things of our example, and then the sixth:

```text
5 entries, and 8 hooks:
  hooks   . 2 . 4 3 . 1 0
6 entries, and 16 hooks:
  hooks   . 2 . 4 . . . 0 . . 5 . 3 . 1 .
  entries 0: umbrella 1: phone 2: hat 3: keys 4: book 5: scarf
  4711 umbrella  tries 7
  4718 phone     tries 14
  4721 hat       tries 1
  4732 keys      tries 12
  4739 book      tries 3
  4748 scarf     tries 12 1 10
```

You see the wall of Ben again, with four refinements. They all stand in [one file of CPython](https://github.com/python/cpython/blob/v3.15.2/Objects/dictobject.c), and its comments are worth reading:

- **The number of hooks is a power of two.** So the processor does not have to divide. It only takes the last bits of the hash. In binary, 4711 ends with 0111, and this is hook 7 of 16.
- **At most two thirds of the hooks are taken.** With five entries, a wall of eight hooks is full, and for the sixth one, everything moves to 16 hooks.
- **The next hook is not the neighbour.** The scarf wants hook 12. There hang the keys, so it tries hook 1, and then hook 10. This way depends on all digits of the number, so the rows do not grow together as on our wall.
- **The order is kept.** The entries stand one behind the other, as they came. So a dictionary gives you its things in this order, and Python promises that this stays so.

The hash table of Rust looks different inside, and you will build it in level L4.

### What does one look cost?

In every book, you read that finding something in a hash table is O(1): always the same, no matter how many things there are. The program `find` in the crate `structures` has measured it:

![A hash table is quick even with ten million things, but not for free. How long it takes to find one thing among ten up to ten million, in four structures · middle values of four runs in Rust, both axes in steps of ten](images/11-3-a-hash-table-is-quick-even.png)

*How long it takes to find one thing among ten up to ten million, in four structures · middle values of four runs in Rust, both axes in steps of ten*

Up to 10,000 things, the line of the hash table is really flat, at 10 ns. Then it rises, up to 150 ns for ten million. The number of looks is still the same. But the things no longer fit into the caches (chapter [4.2](02-how-a-computer-runs-a-program.md)), so each look has to go to the main memory, and this takes much longer. The letter O counts looks. It does not know how far the way is.

The sorted list and the tree need about 24 looks among ten million things, and most of them are far away from each other. This is why they need four times as long as the hash table.

Look at the left side, too. With ten things, there is hardly any difference. The program `small` compares more closely, with short numbers of 32 bits. Reading all of them is quicker than a hash table, as long as there are at most 128 of them: 7 to 14 ns against 14 to 16. The hash must be calculated first, and the processor reads several neighbours in one step. **For a handful of things, a simple list is the best structure.**

## [L3] How it works inside: trees

### What a hash table cannot do

A hash table knows nothing about order. Which things were lost between ride 4700 and ride 4800? Which alarm rings next? Which streets begin with “Rua do”? For such questions, it would have to look at everything. A sorted list answers them easily, but every new thing pushes half of the others aside. A **search tree** can do both.

### A sign at every corner

Imagine a park. At every corner stands a sign with a number: smaller ones to the left, larger ones to the right. Whoever looks for a number goes down from corner to corner. A new number goes down in the same way until it finds an empty place, and nobody has to move for it. The program `tree.py` lets 5,000 numbers grow into such a tree:

```text
5,000 numbers in order:        5000 steps down
the same in a random order:    30 steps down
the same in a random order:    29 steps down
the same in a random order:    31 steps down
```

If the numbers come in a random order, everything is reached in about 30 steps. But if they come in their natural order, each one goes to the right of the one before it. The tree becomes a chain, and all its advantages are gone. This is not a rare accident. Rides, orders and visitors get their numbers one after the other. So a good tree must take care of its own form.

### Wide nodes

The most successful answer comes from Rudolf Bayer and Edward McCreight, who worked for Boeing. They [published it in 1972](https://doi.org/10.1007/BF00288683), and called it the **B-tree**. A corner of the tree is called a **node**, and here, a node holds many numbers in order, and between them the ways further down:

![Wide nodes make a low tree. The same fifteen numbers in a tree with one number in each node, and in a B-tree with three · blue: the way to the number 11](images/11-4-wide-nodes-make-a-low-tree.png)

*The same fifteen numbers in a tree with one number in each node, and in a B-tree with three · blue: the way to the number 11*

If a node becomes too full, it is cut in two, and its middle number moves up to the node above. So the tree grows at its top, and never at its bottom. All ways down have the same length, no matter in which order the numbers come.

Why should a node be wide? Because a step costs more than a look. Each step leads to another place in the memory. The numbers inside of one node lie side by side, and a binary search among them is nearly free. The program `wide` builds B-trees with two million numbers:

| Numbers in a node, at most | Steps down | To put one in | To find one |
| --- | --- | --- | --- |
| 2 | 17 | 2.2 to 2.7 µs | 2.3 to 2.4 µs |
| 11 | 7 | 0.8 to 1.4 µs | 0.5 to 1.0 µs |
| 127 | 4 | 0.4 to 0.9 µs | 0.2 to 0.5 µs |
| 2,047 | 2 | 0.9 to 1.3 µs | 0.2 to 0.4 µs |

With wide nodes, the tree is lower, and the search is quicker. But a new number must push others aside, inside of its node. This is why very wide nodes make it slower again to put something in. The `BTreeMap` of Rust takes 11 numbers at most. A database keeps its trees on a disk, where a step is much more expensive, so there a node is a whole page of 8 KB with hundreds of numbers. If each node has 300 ways down, three steps lead to 27 million rows, and four steps to eight billion (chapter [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md)).

### The answer to chapter 4.10

At the end of chapter [4.10](10-what-a-server-is.md), we asked why our event loop uses a table for one task and a tree for the other. Now you know it. The loop asks: *who waits for line 17?* This is a question for a name, and a hash table answers it in one look. And it asks: *which alarm rings next?* This is a question about order. A tree always has its smallest number at the far left.

## [L3] How it works inside: sorting

### Merging two piles

How do you sort playing cards in your hand? You take one card after the other, and put it into its place among those that you hold already. This is **insertion sort**. For ten cards, nothing is better. But for the 4,000 labels of Ben, each new one has to pass half of those before it. These are four million steps, and the way is quadratic.

The better way begins with a simple observation: two *sorted* piles quickly become one. Put both on the table, with the smallest card on top. Take the smaller one of the two uppermost cards, again and again:

```python
def merge(left: list[int], right: list[int]) -> list[int]:
    """Two sorted piles become one. Only the two uppermost cards are ever compared."""
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if right[j] < left[i]:
            result.append(right[j])
            j += 1
        else:  # if both are equal, the left one goes first
            result.append(left[i])
            i += 1
    return result + left[i:] + right[j:]


def merge_sort(numbers: list[int]) -> list[int]:
    if len(numbers) < 2:
        return numbers
    middle = len(numbers) // 2
    return merge(merge_sort(numbers[:middle]), merge_sort(numbers[middle:]))
```

The function `merge_sort` cuts the cards into two halves, sorts each of them in the same way, and merges both. A single card is always sorted, so the cutting ends there. This is **merge sort**:

![Two sorted piles quickly become one. Eight cards are sorted in three rounds: first pairs, then two piles of four, then one pile of eight · 17 comparisons in total](images/11-5-two-sorted-piles-quickly-become-one.png)

*Eight cards are sorted in three rounds: first pairs, then two piles of four, then one pile of eight · 17 comparisons in total*

In each round, every card is touched once, and there are log n rounds. This makes O(n log n).

### What Python does

Real data is seldom in a random order. Often it is nearly sorted, or ten sorted lists stand one behind the other. The sort of Python looks for such sorted pieces first, and then it merges them. The program `sorting.py` counts how often it compares two numbers:

```text
100,000 numbers, and how often Python compares two of them:
  in random order       1,531,770
  ten sorted lists        440,001
  sorted, and ten more    100,308
  backwards                99,999
  sorted already           99,999
No way needs less for a random order than 1,516,704.
```

If everything is sorted already, Python notices this in a single walk. So sorting something once more costs nearly nothing. And for a random order, it needs only one percent more than the smallest number that is possible at all. In level L5, you prove this limit.

Tim Peters wrote this sort in 2002. His [explanation](https://github.com/python/cpython/blob/v3.15.2/Objects/listsort.txt) is part of the source code of Python, and one of the best texts about an algorithm that you can read.

### Two promises

The standard library of Rust has two sorts. The program `sorts` gives a million numbers to both, and to our own merge sort in Rust. These are the times for one number:

| A million numbers | Our merge sort | `sort` | `sort_unstable` |
| --- | --- | --- | --- |
| In a random order | 151 to 160 ns | 25 to 34 ns | 20 to 23 ns |
| Sorted, but one of a hundred is new | 46 to 52 ns | 20 to 23 ns | 19 to 20 ns |
| Sorted already | 44 to 47 ns | 2 to 6 ns | 1 to 6 ns |
| Only ten different numbers | 77 to 102 ns | 8 to 9 ns | 4 to 6 ns |

Both are a few times faster than ours, because they respect the processor: the memory, the caches, and its guesses (chapter [4.2](02-how-a-computer-runs-a-program.md)). More important is the difference in their promise. `sort` is **stable**: things that are equal keep their old order. Sort your rides by price, and then the result once more by city. With a stable sort, the rides inside of each city are still sorted by price. The sort of Python is always stable. `sort_unstable` does not promise this, and it needs no additional memory.

In both languages, you say *by what* you want to sort: `sorted(rides, key=lambda ride: ride.price)` in Python, and `rides.sort_by_key(|ride| ride.price)` in Rust.

## [L3] How it works inside: who is next, and the way through the city

### A heap

Not everything may stay in the office for the same time. A sandwich must leave after one day, a passport after a week, and an umbrella after a month. Every morning, Ben has a single question: what is next? He never needs everything in order, so he does not pay for it. He keeps a **heap**.

A heap is a tree with one rule: nobody is larger than the two that stand below him. So the smallest one always stands at the top. Everywhere else, there is a lot of disorder, and nobody minds. Best of all, this tree needs no nodes. It lies in an ordinary list:

![A heap is a tree that lies in a list. Seven things and the days until they must leave, as a tree and as a list · blue: place 1 and the two below it, places 3 and 4](images/11-6-a-heap-is-a-tree-that.png)

*Seven things and the days until they must leave, as a tree and as a list · blue: place 1 and the two below it, places 3 and 4*

These two functions of `soon.py` keep the rule:

```python
    def push(self, item: int) -> None:
        items, place = self.items, len(self.items)
        items.append(item)  # at the very end, and then upwards
        while place > 0 and items[place] < items[above := (place - 1) // 2]:
            items[place], items[above] = items[above], items[place]
            place = above

    def pop(self) -> int:
        items = self.items
        first, last = items[0], items.pop()
        if items:
            items[0], place = last, 0  # the last one takes his place, and then sinks
            while (below := 2 * place + 1) < len(items):
                if below + 1 < len(items) and items[below + 1] < items[below]:
                    below += 1  # the smaller one of the two
                if items[place] <= items[below]:
                    break
                items[place], items[below] = items[below], items[place]
                place = below
        return first
```

Both walk along one single way between the top and the bottom. With a million numbers, these are 20 steps at most.

In Python, the module `heapq` does this with your own list: `heappush` and `heappop`. If you want the ten cheapest of a million rides, `heapq.nsmallest(10, prices)` finds them without sorting all the others. In Rust, a `BinaryHeap` gives you the *largest* one first. If you want the smallest one, wrap your numbers in `Reverse`.

### The map of the city

The umbrella must go back to Ana. How does the driver find a way? The map of a city is a **graph**: a number of points, and lines between some of them. Here, the points are crossings, and the lines are streets. In Python, a dictionary is enough. It says for each crossing which other ones are one street away.

Which way has the fewest streets? Throw a stone into the water where Ben stands. The wave first reaches all crossings that are one street away, then those that are two streets away, and so on. When it touches Ana for the first time, it has come on the shortest way:

```python
def wave(city: City, start: Crossing) -> dict[Crossing, Crossing]:
    """From where does the wave reach each crossing for the first time?"""
    came_from = {start: start}
    queue = deque([start])
    while queue:
        here = queue.popleft()
        for there in city[here]:
            if there not in came_from:
                came_from[there] = here
                queue.append(there)
    return came_from
```

![A wave from Ben finds the shortest way to Ana. The city of city.py with 336 crossings and 402 open streets · blue: the wave, the lighter the later, orange: the shortest way from Ben to Ana, 41 streets](images/11-7-a-wave-from-ben-finds-the.png)

*The city of city.py with 336 crossings and 402 open streets · blue: the wave, the lighter the later, orange: the shortest way from Ben to Ana, 41 streets*

Two structures do the work. The queue keeps the order: first those who are near, and then those who are farther away. The dictionary remembers where the wave has already been, and from where it came. Without it, the program would run in circles for ever. At the end, you begin at Ana, and always go back to the crossing before, until you are at Ben.

This is called **breadth-first search**. It looks at every crossing once, and at every street once from each side. If you replace the queue by a stack, the program does not spread like a wave. It runs into one direction as far as it can, and then returns to the last corner. This is **depth-first search**. It does not find the shortest way, but it answers other questions, for example whether there is a circle (chapter [4.12](12-algorithmic-problem-solving.md)).

In our city, all streets count the same. If some of them take longer than others, the next crossing is not the one that has waited longest, but the one that is reached first. *Who is next?* You know a structure for this question, and chapter [4.12](12-algorithmic-problem-solving.md) puts it into the wave.

## [L3] In practice

### Which one do I take?

| You want to | In Python | In Rust |
| --- | --- | --- |
| Keep things, walk through them, and add new ones at the end | `list` | `Vec` |
| Find something by its name, or ask whether it is there | `dict`, `set` | `HashMap`, `HashSet` |
| Put things in and take them out at both ends | `collections.deque` | `VecDeque` |
| Always take the smallest one next | `heapq` | `BinaryHeap` with `Reverse` |
| Have everything in order, while new things come | A sorted list with `bisect`, or a database | `BTreeMap`, `BTreeSet` |
| Count how often something occurs | `collections.Counter` | `HashMap` with `entry` |
| Keep a handful of things, for any purpose | `list`, `tuple` | `Vec`, an array |

Most of the time, two of them are enough: a list, and a hash table as soon as you search for a name. The [documentation of Rust](https://doc.rust-lang.org/std/collections/index.html) begins with the same advice.

### What does a wish cost?

The program `costs` puts one million numbers into five structures of Rust, and then it has four wishes:

| One million numbers | Put one more in | Find one | Take out the smallest | All of them in order |
| --- | --- | --- | --- | --- |
| `Vec` | 3 to 4 ns | 176 to 251 µs | 458 to 595 µs | 30 to 34 ms |
| `Vec`, always sorted | 173 to 182 µs | 145 to 169 ns | 2 to 5 ns | 0.5 to 0.7 ms |
| `BTreeSet` | 363 to 411 ns | 312 to 344 ns | 30 to 31 ns | 9 to 10 ms |
| `HashSet` | 50 to 62 ns | 65 to 90 ns | 2.7 to 3.3 ms | 26 to 35 ms |
| `BinaryHeap` | 14 to 16 ns | 216 to 366 µs | 212 to 266 ns | 134 to 169 ms |

Read it row by row. Each structure is excellent at something, and bad at something else. Only the tree is never the best, and never bad. This is why databases like it so much. For Python, an [official page](https://docs.python.org/3/builtins/time-complexity.html) lists what every operation on a list, a dictionary or a text costs.

### Six traps

Each of these lines looks harmless. The program `traps.py` runs them with a number of things, and then with twice as many:

| The line, inside of a loop | Things | Time | Twice as many | Better | Twice as many |
| --- | --- | --- | --- | --- | --- |
| `if x not in list` | 10,000 | 0.3 to 0.5 s | 1.3 to 2.0 s | A `set` beside the list | 2 to 4 ms |
| `list.pop(0)` | 100,000 | 0.8 to 0.9 s | 3.1 to 3.6 s | `deque.popleft()` | 9 to 16 ms |
| `list = list + [x]` | 10,000 | 78 to 142 ms | 0.3 to 0.6 s | `list.append(x)` | 1 to 2 ms |
| `data += part`, with bytes | 10,000 | 0.2 to 0.3 s | 1.3 to 1.6 s | A `bytearray`, or `b"".join(parts)` | 1 to 2 ms |
| Another loop, to match two lists | 3,000 | 0.1 to 0.2 s | 0.6 to 1.0 s | A `dict` for one of them | 2 to 4 ms |
| `list.remove(min(list))` | 5,000 | 0.2 to 0.3 s | 0.7 to 1.2 s | `heapq` | 3 to 6 ms |

Twice as many things need four times as long, and with the bytes even more, probably because the longer text no longer fits into the quick caches. This is the fingerprint of a quadratic program, and you can take it without understanding the program: **measure once with n things, and once with 2n.** If the time is doubled, everything is fine. If it is four times as long, look for a line that walks through everything, inside of a loop that also walks through everything.

Some of these traps are so common that a tool finds them. When we wrote `sorting.py`, `ruff` complained about a line of ours: *Avoid quadratic list summation*. It was right.

### The nearest car

In chapter [4.2](02-how-a-computer-runs-a-program.md), a page of Rides was slow, because it looked at all 200 drivers for every request. Now there are 100,000 cars, and all of them move. Which structure helps? A sorted list does not, because a place has two numbers, one to the east and one to the north. But we can cut the city into squares. For each square, a hash table knows the cars that stand in it:

```python
    def move(self, car: int, place: Place) -> None:
        if car in self.places:
            self.squares[self.square(self.places[car])].discard(car)
        self.places[car] = place
        self.squares[self.square(place)].add(car)

    def nearest(self, here: Place) -> int:
        """First our own square, then the ring around it, and so on."""
        if not self.places:
            raise LookupError("there are no cars")
        x, y = self.square(here)
        best, nearest = math.inf, -1
        for ring in count():
            for dx, dy in around(ring):
                for car in self.squares.get((x + dx, y + dy), ()):
                    if (metres := distance(here, self.places[car])) < best:
                        best, nearest = metres, car
            if best <= ring * self.side:  # whoever stands further outside is not nearer
                return nearest
```

| Cars | Look at all of them | With squares | One car moves |
| --- | --- | --- | --- |
| 200 | 28 to 39 µs | 5 to 6 µs | about 1 µs |
| 5,000 | 0.7 to 0.9 ms | 8 to 9 µs | about 1 µs |
| 100,000 | 17 to 23 ms | 22 to 25 µs | 3 µs |

Let every car report its place every four seconds, and let 1,000 people ask for a car every second. With squares, this is about a tenth of a second of work per second, for a single thread of Python. If the program looked at all cars, it would need more than 17 processors. Real services do the same with [hexagons](https://github.com/uber/h3), because all six neighbours of a hexagon are equally far away.

### What you see, and what it may mean

| What you see | What it often means | What you do |
| --- | --- | --- |
| It was quick for years, and this month it is slow | A quadratic line has met enough data | Measure with n and with 2n |
| One core works at 100 percent, and the data is small | A search inside of a loop | Let a profiler show you the line (chapter [4.2](02-how-a-computer-runs-a-program.md)) |
| All requests are quick, and a single one takes very long | A large table has moved to a new wall | Reserve the room at the beginning (L4) |
| `KeyError`, although you see the key | The key has changed, or `"7"` is not `7` | Use keys that cannot change, all of the same type |
| *unhashable type: ‘list’* | A list can change, so Python refuses it as a key | A tuple, or a `frozenset` |
| The order of the results is different in every run | You walk through a set | Sort before you show or compare them |
| You delete most things, and walking through the rest is still slow | A table keeps its hooks when things leave | Build a new table from the rest |

### Five habits

- **Begin with a list and a dictionary.** Look for something else when you have a reason.
- **Know your n.** Write down how many things there are today, and how many there will be in two years.
- **Stop at every loop.** How often does it run, and what does each line in it cost?
- **Test with twice as many.** Four times the time is a warning.
- **Take what is there.** The structures of the standard library have been examined by thousands of people. Write your own one to learn, or when a measurement demands it.

## [L3–L4] Rust: structures from the inside

### The type says what a key must be able to do

In Rust, every structure says openly what it needs from its keys. A `HashMap` wants `Hash + Eq`: a key must have a hash, and two keys must be equal or not. A `BTreeMap` wants `Ord`: of two keys, it must be clear which one comes first. The type `f64` for decimal numbers has neither `Eq` nor `Ord`, because its value *not a number* is not even equal to itself. So a table with such keys does not compile. In Python, the same surprise waits until the program runs.

The compiler also knows whether somebody is walking through a structure. This program wants to put new things into a table, while a loop walks through it:

```rust
    let mut table = HashMap::from([(4711, "umbrella"), (4718, "phone")]);
    for number in table.keys() {
        table.insert(number + 1, "a copy");
    }
```

What should the loop do if everything moves to a larger wall in the meantime? Python stops the running program with an error. Rust does not even begin:

```text
error[E0502]: cannot borrow `table` as mutable because it is also borrowed as immutable
```

### [L4] Eight hooks at once

The `HashMap` of Rust does not look at one hook after the other. It follows a design from Google called the **Swiss table**, and so do the maps of Go [since 2025](https://go.dev/blog/swisstable). We build a small one in the crate `structures`. Eight hooks form a group, and on each hook there is a label of one byte. The label says whether the hook is empty. If something hangs there, the label holds seven bits of its hash.

Why is this quicker? Because eight labels of one byte are together a single number of 64 bits, and the processor can compare all of them in one step:

```rust
/// Compares eight labels in one step. A hook may be named by mistake, but none is forgotten.
fn similar(labels: [u8; 8], label: u8) -> impl Iterator<Item = usize> {
    let differences = u64::from_le_bytes(labels) ^ (ONES * u64::from(label));
    let mut found = differences.wrapping_sub(ONES) & !differences & TOPS;
    iter::from_fn(move || {
        let place = found.trailing_zeros() / 8;
        found &= found.wrapping_sub(1); // removes the lowest one
        (place < 8).then_some(place as usize)
    })
}
```

The number `ONES` has a 1 in each of its eight bytes, so `ONES * label` is our label written eight times. After the `^`, a byte is 0 where the labels are equal. The next line is an old trick: subtract 1 from every byte, and the highest bit of a byte that was 0 becomes 1. Now the search only looks at hooks with the right label:

```rust
        for group in self.way(hash) {
            let Group { labels, hooks } = &self.groups[group];
            for place in similar(*labels, label(hash)) {
                if hooks[place].as_ref().is_some_and(|(other, _)| other.borrow() == key) {
                    return Some((group, place));
                }
            }
            if has_empty(*labels) {
                break; // otherwise it would hang here
            }
        }
        None
```

If a thing is not there, one label in 128 fits by chance. So most of these searches end without a single look at a key.

Taking something away is easier than on Ben’s wall:

```rust
        let Group { labels, hooks } = &mut self.groups[group];
        // As long as a hook of this group is empty, nobody has ever had to go past it.
        let unknown = has_empty(*labels);
        labels[place] = if unknown { EMPTY } else { GONE };
```

If the group was full at some time, others may have gone past it to the next group. Then the label says GONE: something hung here once, so go on. Nothing has to be hung up again.

Our table has 160 lines, and none of them is `unsafe`. In the measurement `find`, it needs 12 to 17 ns to find one of 1,000 things, and the real one needs 9 to 10. The real one compares 16 labels in one step. The tests give 60,000 random orders to both tables, and they must always answer the same. Another test counts whether each thing is thrown away exactly once at the end.

### [L4] A B-tree

A tree fits well to the rules of Rust. Every node belongs to exactly one other node, so it can simply lie in its list:

```rust
struct Node<K, V> {
    keys: Vec<K>,
    values: Vec<V>,
    below: Vec<Node<K, V>>, // empty at the bottom, otherwise one more than there are keys
}
```

Putting something in is a walk to the bottom. On the way back, every node looks whether the one below it has become too large, and cuts it in two:

```rust
    /// The node below has become too large. It is cut in two, and its middle key comes up.
    fn split(&mut self, place: usize) {
        let left = &mut self.below[place];
        let middle = left.keys.len() / 2;
        let right = Self {
            keys: left.keys.split_off(middle + 1),
            values: left.values.split_off(middle + 1),
            below: left.below.split_off(left.below.len().min(middle + 1)),
        };
        self.keys.insert(place, left.keys.pop().expect("the middle one"));
        self.values.insert(place, left.values.pop().expect("and its value"));
        self.below.insert(place + 1, right);
    }
```

This is the whole secret of a B-tree. Only when the root itself becomes too large, a new root is put on top of it, and the tree is one step higher everywhere at the same time.

### [L4] Numbers instead of pointers

A city is different. A crossing belongs to nobody, and many streets lead to it, also in circles. If you try to connect crossings with references, the compiler refuses, because nobody owns them. The way out is simple, and it is even faster. A crossing is only a number. All streets stand in one long list, and a second list says where those of each crossing begin:

```rust
pub struct City {
    first: Vec<u32>, // where the streets of each crossing begin in the list below
    goals: Vec<u32>,
}
```

The wave now needs no dictionary, because the number of a crossing is also its place in the list of distances:

```rust
        while let Some(here) = queue.pop_front() {
            for &there in self.streets(here) {
                if distances[there as usize] == NOWHERE {
                    distances[there as usize] = distances[here as usize] + 1;
                    queue.push_back(there);
                }
            }
        }
```

The program `streets` sends a wave through a city with four million crossings, and this takes 116 to 123 ms. Then it gives a new number to each crossing, drawn by lot. It is still the same city, with the same streets, and the program does the same work. But now it needs 420 to 588 ms, because neighbours no longer lie side by side in the memory. So a good structure is not only a question of what is connected. It is also a question of what lies beside what.

## [L4] Guarantees and limits

### What you can rely on

| You can rely on this | Do not rely on this |
| --- | --- |
| A `dict` gives its things back in the order in which they came | That a `set` has any order, or the same one in the next run |
| `sorted` in Python and `sort` in Rust keep equal things in their old order | That `sort_unstable` does the same |
| The first place of a heap holds the smallest thing | That the places behind it are sorted |
| All additions to a list are cheap together | That every single one of them is cheap |
| A hash table is quick on average | That it stays quick if a stranger chooses the keys |
| A B-tree is low, no matter in which order things come | That a simple tree is low, too |

### Broken promises

Every structure relies on something that *you* have promised. Often you do not even know about it. The program `surprises.py` breaks six of these promises, and Python complains about only one:

```text
a table changes while we walk through it: dictionary changed size during iteration
remove all even numbers from 2 4 6 7 8:   [4, 7]
the key changes. Is it in the set?        False 1
10 in a shelf that is not sorted:         False
sorted, but one of them is not a number:  [3.0, nan, 1.0]
three keys, one entry:                    {1: 'c'}
```

- **The 4 has survived.** The loop has removed the 2, all others have moved by one place, and the next step went past the 4. Never remove from a list while you walk through it. Build a new one: `[n for n in numbers if n % 2]`.
- **The set has one thing in it, and cannot find it.** The ticket hangs on the hook of its old number. A key must never change.
- **A binary search believes you.** It does not check whether the shelf is sorted. It only gives a wrong answer.
- **Nothing comes before or after *not a number*.** One such value in a list, and the result is not sorted.
- **1, 1.0 and `True` are equal in Python**, so they are the same key.

### Numbers with a pattern

A hash table hopes that the numbers spread over all hooks. The program `unlucky.py` gives 5,000 numbers to our own table in Python and to a real dictionary, and each time they have another pattern:

```text
                         our table        dict
drawn by lot                  7 ms      0.2 ms
one after the other           6 ms      0.1 ms
all end with 0000            18 ms      0.2 ms
steps of 10,240             843 ms      0.3 ms
```

Look at the last row. Our table has 10,240 hooks at the end, and every one of these numbers wants hook 0. Each of them has to go past all others, and the table is quadratic. Such steps are common in real life: addresses in the memory, sizes of pictures, blocks of numbers for every city. The real dictionary does not even notice it, because its way to the next hook depends on all digits.

### And if somebody does it on purpose?

On December 28, 2011, two researchers showed at a congress in Berlin that this is more than bad luck. If you know how a language calculates its hashes, you can choose thousands of names that all want the same hook. A single question with such names [kept a web server busy for minutes](https://blog.qualys.com/vulnerabilities-threat-research/2011/12/28/new-dos-attack-on-php-asp-java-disclosed-at-ccc-congress-updated). Many languages [were affected](https://www.cisa.gov/news-events/alerts/2011/12/28/multiple-programming-language-implementations-vulnerable-hash-table), and Microsoft published an unplanned repair on the next day. The danger was not new. It had already [been described in 2003](https://www.kb.cert.org/vuls/id/903934).

The answer is a secret. When a program starts, it draws a random number, and mixes it into its hashes. The program `seeds.py` starts Python three times. Each time, it asks for the hash of “Ana” (only the last three digits), for the hash of 4711, and for a set of four words:

```text
60 4711 {'keys', 'hat', 'phone', 'umbrella'}
462 4711 {'phone', 'keys', 'umbrella', 'hat'}
707 4711 {'umbrella', 'hat', 'phone', 'keys'}
```

Now nobody outside can know which names meet on the same hook. You also see why the order of a set changes from run to run. But look at the second column. The hash of a number is always the number itself, so Python protects texts, and not numbers. Rust mixes a secret into the hash of every key, and pays for it with some time.

This gives you two rules. Do not invent a hash of your own for names that come from strangers. And limit how many of them a single question may bring.

### The average hides a pause

The program `pause` puts twenty million things into a structure of Rust, one after the other, and looks at the clock each time:

| Twenty million things go into | On average | The slowest one |
| --- | --- | --- |
| A vector | 34 to 40 ns | 13 to 18 ms |
| A hash table | 289 to 320 ns | 292 to 335 ms |
| A hash table with room for all of them | 316 to 368 ns | 2 to 5 ms |

One of these things had to wait for a third of a second, because everything else moved to a larger wall. A report at night does not mind. But on a server, hundreds of visitors stand still in this moment (chapter [4.10](10-what-a-server-is.md)). If you know how many things will come, reserve the room: `HashMap::with_capacity(n)`. The database Redis solves it in another way. It keeps the old wall and the new one side by side, and every question [moves a few things](https://github.com/redis/redis/blob/unstable/src/dict.c) from one to the other.

### Even experts make these mistakes

- **2006.** Joshua Bloch [reported](https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/) that the binary search in the library of Java was wrong. He had written it himself. In Java, the sum of two large numbers can become negative, and this happens in `(low + high) / 2`, as soon as a list has more than a billion things. The mistake had been lying there for about nine years, and no test with a small list could find it. The usual repair is `low + (high - low) / 2`.
- **2015.** A group of researchers wanted to prove that the sort of Java and Python is right. They [could not do it](https://ercim-news.ercim.eu/en102/r-i/fixing-the-sorting-algorithm-for-android-java-and-python), because it was wrong. The program relied on a sentence about the lengths of its sorted pieces, and in rare cases, this sentence was not true. This code was running on billions of computers and phones.

Both programs had been tested for years, by the best people. In both cases, an invariant was broken. This is why it is worth writing it down, and asking whether it is true for *every* n.

## [L4] At scale and in production

### More data than memory

Rides wants to sort the rides of ten years. The file has 500 GB, and the computer has 16 GB of memory. Merge sort knows a way, because it only ever looks at the uppermost card of each pile. So the piles may lie on the disk. Read as much as fits into the memory, sort it, and write it into a file of its own. In the end, merge all these files:

```python
def in_pieces(source: Path, goal: Path) -> None:
    with source.open() as lines, tempfile.TemporaryDirectory(dir=goal.parent) as folder:
        pieces: list[Iterator[str]] = []
        while piece := sorted(islice(lines, PIECE)):
            path = Path(folder, str(len(pieces)))
            path.write_text("".join(piece))
            pieces.append(path.open())
        with goal.open("w") as out:
            out.writelines(heapq.merge(*pieces))  # holds one line of each piece
```

The program `pieces.py` does this with four million rides, once in the simple way, and once with 20 pieces:

```text
a file of 91 MB
all       3.3 s, and  314 MB of memory
pieces    3.4 s, and   57 MB of memory
```

With one fifth of the memory, it takes hardly longer. Inside of `heapq.merge`, a heap knows which of the 20 pieces has the smallest line at its top. This is called an **external sort**. Databases work in this way, and also the command `sort` of chapter [4.4](04-linux-and-the-shell.md).

If you do not want to sort a large file, but to *find* something in it, you need a B-tree on the disk. This is the index of a database (chapter [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md)).

### A small list that is nearly right

In the cellar of the office lie 500,000 older things. Before Ben walks down, he would like to know whether it is worth it. A complete list of all names is too large for his pocket. A **Bloom filter** is enough for him. It is a row of bits, and at first all of them are 0. For every thing, some places are calculated from its name, for example seven, and these bits become 1. If somebody asks for a thing, Ben looks at the places that belong to its name. If one of the bits is 0, the thing has *certainly* never been here. If all of them are 1, it is *probably* here, because the bits can also come from other things:

```text
a set:                 43.2 MB, and never wrong
 5 bits for each:       0.3 MB, wrong for  9.19% of the others (formula: 9.18%)
10 bits for each:       0.6 MB, wrong for  0.83% of the others (formula: 0.82%)
15 bits for each:       0.9 MB, wrong for  0.08% of the others (formula: 0.07%)
```

With ten bits for each thing, no matter how long its name is, Ben walks down for nothing less than once in a hundred times. And he never misses a thing that is there. Many databases keep such filters in the memory, to save the way to the disk for rows that do not exist.

### Two structures are better than one

In real services, you nearly always meet two structures that help each other:

| The task | The combination |
| --- | --- |
| An event loop (chapter [4.10](10-what-a-server-is.md)) | A hash table for the lines, and a tree for the alarms |
| The nearest car | A hash table of squares, and a set of cars in each of them |
| A memory that forgets what nobody has used for a long time, an **LRU cache** | A hash table to find things, and a linked list for their order (exercise 9) |
| A table in a database | The rows as they came, and a B-tree for each column that you search |
| The search in many texts | A hash table that leads from each word to a sorted list of texts |

### Before it becomes slow

- **Write n beside the time.** A curve that shows only the milliseconds tells you too late. Together with the number of things, it tells you what will happen next year.
- **Test with the data of the day after tomorrow.** Fill your test database with ten times as many rows as you have today (chapter 6.15).
- **Give everything a limit.** A table that remembers all answers and never forgets one will fill the memory, some day.
- **Look for the loop that you cannot see.** One question to the database for each row of a list is a loop in a loop, too (chapter [6.6](../part-06-backend-engineering-with-rust/06-data-access-in-rust.md)).
- **Count before you become clever.** If there will never be more than fifty things, the simplest way is the right one.

## [L5] Proofs, and what is still open

### Nobody sorts faster by comparing

Merge sort needs about n log n comparisons. Will somebody find a quicker way tomorrow? No, and the proof fits on one page. Imagine a program that sorts n cards. It may only ask questions of one kind: *is this card smaller than that one?*

1. The cards can lie in n! different orders: n possibilities for the first place, n − 1 for the second one, and so on. For each of these orders, the program must do something else. If it treated two of them in the same way, one would come out wrong. So it needs n! different ways to its end.
2. Every question has two answers. After one question, the program can be in two different situations, after two questions in four, and after k questions in 2ᵏ at most.
3. So 2ᵏ must be at least n!. This means:

```math
k \;\ge\; \log_2(n!) \;\approx\; n \log_2 n - 1.44\,n
```

For 100,000 cards, these are 1,516,704 questions. The sort of Python has needed 1,531,770. You know this argument from the game with the twenty questions. There, every answer threw away half of the numbers. Here, it throws away half of the orders, and there are very many of them.

There is only one way out: do not compare. If your prices are all between 0 and 99.99 euros, there are only 10,000 different ones. Count how often each of them occurs, and write them down again. This is called **counting sort**. In our measurement, it needs 1.1 to 1.5 ns for each of a million prices, and `sort_unstable` needs 10 to 14. The proof is still right. We have broken its rule.

### Growing is cheap

A list with room for n things was built up one by one, and its room was doubled each time. How many things were carried? The last move carried fewer than n of them, the move before it only half as many, and so on:

```math
n + \frac{n}{2} + \frac{n}{4} + \frac{n}{8} + \dots \; \lt \; 2n
```

So each thing was carried less than twice on average, no matter how large the list is. With the rule of Python, the room grows by one eighth, and the same calculation gives less than 9n. We have counted 8.4 million for a million things. But if the room grows by a fixed number c, the sum is c + 2c + 3c and so on, up to n. This is about n²/2c, and it is quadratic for every c, no matter how generous you are.

The price for a large factor is empty room. After doubling, up to one half of the places are empty. With one eighth, it is only one ninth. Python and Rust have chosen differently, and both had good reasons.

### How full may the wall be?

The part α of all hooks that is taken is called the **load factor**. If the things are spread by pure chance, how many hooks must a question look at? For our simple rule, *take the next hook*, Donald Knuth found the answer when he was a student. He later called it his [first analysis of an algorithm](https://www.cs.auckland.ac.nz/~mcw/Teaching/refs/hashing/knuth-OALP.pdf):

```math
\text{it is there: } \frac{1}{2}\left(1 + \frac{1}{1-\alpha}\right) \qquad \text{it is not there: } \frac{1}{2}\left(1 + \frac{1}{(1-\alpha)^2}\right)
```

The program `full.py` hangs random numbers on 65,536 hooks, and counts:

![The last free hooks are the expensive ones. How many hooks a question must look at, from an empty wall to one that is 95 percent full · dots: four runs of full.py, lines: the formulas of Knuth](images/11-8-the-last-free-hooks-are-the.png)

*How many hooks a question must look at, from an empty wall to one that is 95 percent full · dots: four runs of full.py, lines: the formulas of Knuth*

At one half, everything is fine: 1.5 looks for a thing that is there, and 2.5 for one that is not. At 90 percent, it is 5.5 and 50. You have seen this curve before. In chapter [4.10](10-what-a-server-is.md), the last free places of a server were the expensive ones, and the reason is the same. Where many already stand, more will have to stand. This is why Python moves at two thirds. The real table of Rust can wait until seven eighths of its hooks are taken, because it looks at 16 of them in one step.

### What is still open

One might think that everything about hash tables is known. Hans Peter Luhn of IBM [described the first one in 1953](https://go.dev/blog/swisstable). In 1985, Andrew Yao assumed that a certain large family of them cannot become any better. In a table that is 99 percent full, the worst search would always need about 100 looks. For nearly 40 years, most experts believed this.

Then Andrew Krapivin, a student at Rutgers University, played with an idea for smaller pointers. [He was not looking for it](https://www.quantamagazine.org/undergraduate-upends-a-40-year-old-data-science-conjecture-20250210/), but his table was quicker than it should have been. In January 2025, he published [the proof](https://arxiv.org/abs/2501.02305) with Martín Farach-Colton and William Kuszmaul. The assumption was wrong. If the table has 1/x of its hooks free, the worst search does not need about x looks, but only about (log x)².

Sorting is not finished either. In 2023, a program of DeepMind, AlphaDev, found new ways to sort very short lists, and they are now part of a standard library for C++. This is what the [paper in Nature](https://doi.org/10.1038/s41586-023-06004-9) says, according to its summary in PubMed. So these old questions are still worth your time.

## Summary

- How quickly you find a thing is decided when you put it away. A better structure makes most of the looks unnecessary. A quicker computer only makes them cheaper.
- Big-O says what happens with twice as much data: the same work, one step more, twice, or four times the work.
- A quadratic program passes every small test. Measure once with n things, and once with 2n. Four times the time is its fingerprint.
- A hash table calculates the place of a thing from its name. It needs one look or two, no matter how many things there are. But it knows nothing about order, and it must never become nearly full.
- On a sorted shelf, 20 looks find one of a million things. A search tree can do the same, and new things come in cheaply. A B-tree stays low, because its nodes are wide.
- Sorting needs n log n steps, and nobody can do it with fewer comparisons. What is sorted already costs nearly nothing.
- A heap only knows who is next, and this is why it is so cheap.
- A graph says what is connected with what. A wave with a queue finds the shortest way.
- If a list doubles its room, all additions are cheap together. But a single one can take a third of a second.
- Every structure relies on your promises: keys that never change, a shelf that is really sorted, and numbers without a pattern.
- For a handful of things, a simple list is the best structure.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Data structure** | A way to keep things |
| **Algorithm** | The steps with which you do something |
| **Big-O** | How the work grows with the number of things |
| **Amortized** | Spread over many operations: single ones may be expensive, all of them together are not |
| **Invariant** | A sentence about the program that is true at every moment |
| **Binary search** | Always look into the middle of the rest |
| **Hash table** | A table in which the place of a thing is calculated from its key |
| **Key and value** | The name under which you find something, and what you find there |
| **Collision** | Two keys want the same place |
| **Load factor** | The part of a hash table that is taken |
| **Search tree** | Smaller ones to the left, larger ones to the right |
| **B-tree** | A search tree with wide nodes, which always stays low |
| **Stable sort** | Equal things keep their old order |
| **Heap** | A tree in a list, with the smallest thing at the top. Also called a priority queue |
| **Graph** | Points, and lines between them |
| **Breadth-first search** | A wave that reaches the near points first |
| **External sort** | Sorting in pieces, if the data does not fit into the memory |
| **Bloom filter** | A few bits that say *certainly not* or *probably* |
| **LRU cache** | A memory that forgets what nobody has used for the longest time |

## Exercises

1. **L1.** A library has five million books, sorted by number. How many looks do you need at most to find one? And if it buys five million more?
2. **L1.** How would you keep these things, and why? (a) 10,000 blocked phone numbers, and the only question is whether a number is one of them. (b) The last ten places to which Ana has travelled, the newest one first. (c) All rides, to show those between five and six in the evening. (d) Reminders, of which the next one must ring in time.
3. **L2.** A report needs two seconds for 10,000 rides, and eight seconds for 20,000. How does the work grow? How long does a million rides take?
4. **L2.** Take an empty wall with ten hooks. Hang up 4715, 4725, 4735 and 4716, in this order. How many looks do you need to find 4716? Then take 4725 away, and leave its hook empty, without caring about the others. What goes wrong?
5. **L2.** In a list of prices, find two that make exactly 20 euros together. A million prices should be no problem.
6. **L3.** You want to delete all old entries from a dictionary while you walk through it. Why does it help to write `for key in list(table)`? What does it cost?
7. **L3.** You sort a list of rides first by price, and then the result by city. In which order do the rides of one city stand now? What could happen with `sort_unstable`?
8. **L3.** The event loop of chapter [4.10](10-what-a-server-is.md) always wants only the next alarm. Why does it keep them in a tree, and not in a heap?
9. **L3.** Write a memory for 1,000 prices. When it is full and a new one comes, it forgets the price that nobody has asked for the longest time. Every operation must be O(1). Why is a plain `dict` not enough, although it knows the order?
10. **L3.** Ana wants to know which of several cars is the nearest one, counted in streets. Change the wave. Can you answer this question for all crossings of the city at once?
11. **L4.** How high can a B-tree with two million numbers become, if a node holds 11 of them at most?
12. **L4.** In our table in Rust, seven of the eight hooks of a group are taken. You search for something that is not there. How often do you have to look at a key?
13. **L4.** How many bits for each thing does a Bloom filter need, if it may be wrong only once in a thousand times?
14. **L5.** How many questions do you need at least to sort five cards? Find a way that never needs more.
15. **L5.** How many different visitors has Rides had today? Many of them come several times. A set of all names is too large. Can you do it with 2 KB of memory, if an error of a few percent does not matter?

### Answer sketches

1. The logarithm of five million is 22.3, so 23 looks are enough. For ten million, it is one more.
2. (a) A set. (b) A `deque` with `maxlen=10`: the new place comes in at one end, and the oldest one falls out at the other. (c) Something sorted by time: a sorted list or a tree, or the index of a database. (d) A heap or a tree.
3. Twice as many rides, and four times the time: it is quadratic. A million rides are 100 times as many as 10,000, so they need 10,000 times as long. These are 20,000 seconds, or five and a half hours.
4. The first three hang on the hooks 5, 6 and 7. The 4716 wants hook 6, goes past 7, and hangs on 8, so you need three looks. If hook 6 becomes empty, the search for 4735 ends there, and also the search for 4716. Both things are still on the wall, but nobody can find them.
5. Walk through the prices once, and put each of them into a set. Before that, ask the set whether the missing part has already been there:

```python
def pair(prices: list[int], total: int) -> tuple[int, int] | None:
    """Exercise 5: two prices that make this total together."""
    seen: set[int] = set()
    for price in prices:
        if total - price in seen:
            return total - price, price
        seen.add(price)
    return None
```

6. `list(table)` copies all keys before the loop begins. The loop walks through the copy, so the table may change. This costs one more walk, and some memory for the keys. It is linear, and harmless.
7. By price, because a stable sort keeps the old order of equal things. With `sort_unstable`, the rides of one city could stand in any order.
8. Because most alarms never ring. The visitor answers in time, and his alarm must be taken out. A tree finds any alarm in log n steps. A heap only knows the one at its top, and it would have to look through all the others.
9. A hash table finds the price, and a linked list keeps the order. Whoever is asked goes to the end of the list, and whoever stands at its beginning is forgotten. In Python, an `OrderedDict` contains both: `move_to_end` and `popitem(last=False)`, see `lru.py`. A plain `dict` knows the order, too. But when things leave at its beginning, their entries stay empty, and the next search for the oldest one has to walk past all of them. To take out 40,000 things from the front, a `dict` needs 309 to 540 ms, and an `OrderedDict` 4 to 7.
10. Begin at Ana, and stop at the first crossing with a car. For all crossings at once, put all cars into the queue at the beginning. Then many waves start at the same time, and each crossing is reached first by the nearest car.
11. Every node except the root holds at least five numbers, so there are at least six ways down. This makes eight steps at most. In our measurement, there were seven.
12. Each of the seven labels fits by chance once in 128 times. Seven of them make 7/128, or 5.5 percent, so you look at a key in vain about once in 18 searches.
13. The number of bits is log₂(1000) / ln 2 = 14.4, and each thing marks ten places. Our measurement with 15 bits agrees: it was wrong for 0.08 percent.
14. There are 120 orders, and log₂ 120 = 6.9, so you need at least seven questions. Seven are enough. Sort two pairs, and then compare the larger ones of both. After these three questions, three cards stand in a row, a < b < d, and you know that c < d. Put the fifth card into this row with two questions, beginning in the middle. Then put c among those that stand before d, again with two questions. The program `exercises.py` tries all 120 orders.
15. Let every visitor throw a coin until it shows tails. Ten heads in a row come only once in about a thousand attempts, so the longest row tells you roughly how many visitors there were. The hash of the name is the coin, so the same visitor always throws the same row, and is counted once. A single record is very inexact. So distribute the visitors over 2,048 cups, keep one record in each, and calculate the mean. This is called **HyperLogLog**, and `count.py` needs one byte for each cup:

```text
     different     guessed    error
           100          98    -1.7%
        10,000      10,398     4.0%
     1,000,000     992,075    -0.8%
```

## Interview questions

- **L1. What is the difference between a list and a set in Python, and when do you take which?** A list keeps the order and may hold the same thing twice. To find something, it looks at one element after the other. A set is a hash table. It holds everything only once, promises no order, and finds a thing in one look. If you often ask whether something is there, take a set.
- **L2. Why does a hash table find something in O(1)? Is this always true?** The hash of the key says where the thing is, so nobody has to search. This is only true on average. It needs a good hash, and enough free places. In the worst case, all keys want the same place, and then it is O(n).
- **L2. What happens if two keys have the same hash?** Both can still be in the table. The second one goes to another place, or into a small list at the same place. The table compares the keys themselves, and not only their hashes. So the answer stays right, and it only takes longer.
- **L2. What must be true before you may use a binary search?** The list must be sorted, by the same rule that the search uses. The search does not check this. If it is not true, it silently gives a wrong answer.
- **L2. What does it mean that `append` is amortized O(1)?** Most calls only write into the next free place. Sometimes the list must move into a larger room, and this is O(n). But the room grows by a part of its size, so these moves become rare, and the cost for each element stays constant on average.
- **L3. How does the `dict` of Python remember the order of its keys?** It has two parts. The entries stand in a list, in the order in which they came. The hash table itself only holds the numbers of these entries. Whoever walks through the dictionary walks through the list.
- **L3. When do you take a tree instead of a hash table?** When order matters: the smallest one, everything between two values, the next larger one, or a walk in order. And when no single insertion may take very long, because a tree never has to move completely.
- **L3. Why do databases use B-trees, and not simple binary trees?** On a disk, a step to another place is expensive, and reading a whole page at this place is not. A node with hundreds of keys fills one page. So three or four steps are enough for billions of rows. And the tree stays low, no matter in which order the rows come.
- **L3. What is a stable sort, and when do you need it?** Equal elements keep their old order. You need it if you sort by one value after the other, for example by price and then by city, or if a table on the screen should not jump when somebody sorts it again.
- **L3. How do you find the 100 largest of a billion numbers?** Walk through them once, and keep a heap with the 100 largest ones so far, with the smallest of them at the top. Only a number that is larger than this one comes in, and pushes it out. This needs hardly any memory, and nothing has to be sorted.
- **L3. Breadth-first or depth-first?** Breadth-first uses a queue, spreads like a wave, and finds the way with the fewest steps. It may have to remember a very wide wave. Depth-first uses a stack, needs less memory in wide graphs, and is good for circles, for an order between tasks, and for trying out possibilities.
- **L3. A page needed 50 ms last year, and today it needs ten seconds. The program has not changed. What do you do?** The data has grown, so look for something quadratic. Measure with n and with 2n, and let a profiler show the line. Usually it is a search in a list, or a question to the database, inside of a loop. A hash table or an index helps. Then ask why no test has seen it.
- **L4. How can names from strangers make a hash table slow, and what protects you?** If the hash is known, somebody can choose thousands of keys that all want the same place, and one request then needs quadratic time. The language protects you by mixing a random secret into the hash at the start of the program. You protect yourself by limiting how many keys one request may bring.
- **L4. How do you sort a file that is larger than the memory?** Read as much as fits, sort it, and write it to the disk. When everything is written, merge the sorted pieces, with a heap that knows which piece has the smallest line at its top. From each piece, only a small part is in the memory.
- **L4. What can a Bloom filter do, and what can it not do?** It says *certainly not there* or *probably there*, with about ten bits for each element and one percent of mistakes. It never forgets an element. But it cannot list its elements, and the simple form cannot remove one, because a bit may belong to several of them.
- **L5. Why can no sort by comparing be faster than n log n? And why can counting sort?** There are n! orders, and each comparison has two answers. So k comparisons can tell at most 2ᵏ orders apart, and k must be at least log₂(n!). Counting sort never compares. It uses that there are only a few possible values.

## Further reading

- **L2–L3.** The course [Introduction to Algorithms](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/pages/calendar) of MIT, with videos, notes and exercises. The lectures 2 to 9 belong to this chapter.
- **L2–L4.** [Open Data Structures](https://open.umn.edu/opentextbooks/textbooks/open-data-structures-an-introduction) by Pat Morin is a free book. It explains each structure briefly and exactly, with code and proofs.
- **L3.** The [costs of all built-in types](https://docs.python.org/3/builtins/time-complexity.html) in the documentation of Python, and [which collection to take](https://doc.rust-lang.org/std/collections/index.html) in that of Rust.
- **L3.** Tim Peters [explains the sort of Python](https://github.com/python/cpython/blob/v3.15.2/Objects/listsort.txt), with all the ideas that did not work.
- **L4.** The Go team [builds a Swiss table](https://go.dev/blog/swisstable) step by step, and explains what makes it difficult in a real language.
- **L4.** [The Ubiquitous B-Tree](https://users.cs.utah.edu/~pandey/courses/cs6530/fall24/papers/trees/p121-comer.pdf) by Douglas Comer shows the many forms of this tree. It is old, and still one of the best introductions.
- **L4–L5.** [Algorithms](https://jeffe.cs.illinois.edu/teaching/algorithms/) by Jeff Erickson is free, too. It is the right book for the next chapter.
- **L5.** [How a student disproved an old assumption](https://www.quantamagazine.org/undergraduate-upends-a-40-year-old-data-science-conjecture-20250210/) about hash tables, told by Quanta Magazine for everybody.

Now you can keep things so that you find them again. But some questions are harder than *where is it?* Which way is the quickest, if some streets are slow? Which rides should a car accept, to earn the most in one evening? For such questions, no structure has the answer ready. The next chapter is about finding it: algorithmic problem solving (4.12).

---

[Contents](../README.md) · [Part IV](README.md) · [← 4.10 What a server is](10-what-a-server-is.md) · [4.12 Algorithmic problem solving →](12-algorithmic-problem-solving.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
