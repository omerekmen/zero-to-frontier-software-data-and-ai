# 5.11 Documenting and deciding

[Contents](../README.md) · [Part V](README.md) · [← 5.10 API design](10-api-design.md) · [5.12 Working as a software team →](12-working-as-a-software-team.md) · [Code](code/)

In the north of Japan, a narrow valley runs down to the sea. The village in it is called Aneyoshi. In 1896, a great wave came up the valley, and only [two people](https://www.ancient-origins.net/node/9491) were left. Others moved in, and built their houses in the same place, because the way to the boats was short there. In 1933, the next wave came. This time, four people were left.

Then those who were there did two things. They built their houses further up. And they put a stone beside the only road, a little more than a metre high. On it stands that high houses mean peace for our descendants, that one should remember the great waves, and then a sentence that no child can misunderstand: [*“Do not build your homes below this point!”*](https://www.nbcnews.com/news/amp/wbna42688590)

On March 11, 2011, the sea came once more. It ran up the valley, and stopped about 90 metres below the stone. In the village, no house was lost.

![A decision that stands where it is needed. A hill rises from the sea. The old village stood at the water, and was destroyed in 1896 and in 1933. The wave of 2011 came up to about 90 metres below the stone. Today, the village lies above the stone](images/11-1-a-decision-that-stands-where-it-is.png)

*A hill rises from the sea. The old village stood at the water, and was destroyed in 1896 and in 1933. The wave of 2011 came up to about 90 metres below the stone. Today, the village lies above the stone*

Look at how little is written there. Something has happened. So we do this. And this is what we get for it. There is no name on it, no date of a meeting, and no word about how good the idea is. It is not lying in a drawer, but beside the road, at exactly the place where somebody might get the idea to build further down.

There are [more than 300 such stones](https://www.amusingplanet.com/2015/03/ancient-tsunami-warnings-carved-in.html) along the coast. Most of them have not helped. Some only tell what has happened, and not what one should do. Many were simply [forgotten or passed by](https://doi.org/10.1007/s40572-019-00257-1). In Osaka, people knew this. On their stone from 1855, they ask everybody who comes later to fill the letters with black ink from time to time, so that they can still be read.

We do not build villages. But last week, Clara came to the team of Rides. She has fresh eyes, and she asks questions: *Why is the price in cents? Why is there no GraphQL? Why does the map live in a house of its own?* Everybody looks at Oscar, and Oscar looks at the ceiling. There were good reasons, he is sure of it. And one day, Oscar himself will not be here any more.

Whoever writes something down writes it for a person like Clara, and she cannot ask back. So one question goes through this whole chapter: ***what will somebody ask who was not in the room?***

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself | Say what the code can never tell you, which of four pages answers which question, and why *probably* is not an answer |
| L3 | + Formal setup, by hand, code | Turn a vague wish into one that you can check, draw a program from three distances, write down a decision on one page, and say how long to think about it |
| L4 | + A picture that stays true, who speaks first, in practice, Rust, guarantees and limits | Let a program compare pictures and pages with the code, lead a review in which every voice counts, and know what no page can hold |
| L5 | + Two logs, who may decide | Learn from the decisions of two large communities, say who in a company may decide what, and take back an old decision without losing its reasons |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [5.6 Refactoring and legacy code](06-refactoring-and-legacy-code.md) | A fence, and the question why somebody has built it | L2 |
| [5.9 Architectural styles](09-architectural-styles.md) | The rooms and houses of Rides, and the guard at the doors | L3 |
| [5.10 API design](10-api-design.md) | Bookmarks and keys, about which we have decided something | L3 |
| [1.1 Math warm-up](../part-01-mathematical-foundations/01-math-warm-up.md) | The logarithm, for one formula | L3 |
| [5.5 Testing software](05-testing-software.md) | What a test is, and what it proves | L4 |
| [1.7 Probability](../part-01-mathematical-foundations/07-probability.md) | Weighted means, and what independent estimates are worth | L4 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Traits, `Option`, and comments with three slashes | L4 |

Perhaps you have only written programs alone so far, and there has never been a room. Then read L2 all the same. After half a year, you have forgotten your own reasons, and you are the one who asks.

The programs were run with Python 3.15.2, pytest 9.2.0 and Rust 1.100.1 on Linux. Nothing in this chapter depends on the clock, and every program gives the same result every time.

## [L2] The big idea

### What the code cannot say

This line stands in the program of Rides:

```python
START, PER_KILOMETRE = 250, 110
```

You can see what happens. A ride begins with 250, and every kilometre costs 110. But try to answer these questions. 250 what? Why no point, as on every other price in the world? Has somebody tried something else, and what went wrong with it? And when would it be right to change this?

None of this can be seen in the code. It always tells you **what** happens, and never **why**. And it says nothing at all about the things that nobody has built.

In chapter [5.6](06-refactoring-and-legacy-code.md), we stood in front of a fence, and did not know why it was there. We had to dig for the reason in old letters. Today, we are on the other side. We are the ones who build the fence, and it takes ten minutes to put a sign on it.

### Four questions, four pages

Whoever was not in the room asks one of four questions, and each of them has a page of its own:

| Somebody asks | The page | It is written |
| --- | --- | --- |
| What should it do? | **Requirements**: wishes that one can check | before we build |
| What is it made of? | **Pictures**, from far away and from near | before, and changed with the code |
| Shall we build it like this? | A **design document**, for everybody who knows something about it | before, for a conversation |
| Why is it like this? | A **decision record**, one page for one decision | on the day of the decision |

If you do not separate them, you get a large folder in which everything can be found, and nobody finds anything.

### A map and a diary

The four pages do not grow old in the same way.

Wishes and pictures are like a **map**. It has to be right *today*. If a bridge is gone, and the map still shows it, the map is wrong, and somebody ends up in the river.

Decisions and design documents are like a **diary**. Every page belongs to its day. What you wrote in May 2024 does not become wrong because two years have passed. You do not go back and change it. You write a new page.

Most bad folders have mixed this up. Somebody has corrected the diary, so that nobody can see any more what people believed at that time. And nobody has touched the map for three years.

### Write for somebody who cannot ask you

In a layer of salt under the desert of New Mexico, there is radioactive waste, and nobody may dig there for ten thousand years. What do you write on a sign for people who are as far away from us as we are from the first farmers? They will not know our language, and perhaps not even our signs.

The [plan](https://www.epa.gov/sites/default/files/2015-05/documents/card43.pdf) has five steps. The first one only says that people have made something here. The second says that it is dangerous, and that nobody should dig. Then comes what lies here, and since when, in seven languages. Then all details with maps and tables. And at last, the papers in the archives.

You can use the same order for every page that you write. **First the largest thing, then the smaller ones.** Whoever turns away after three seconds has already got the most important sentence. So the title of a decision is the decision itself. *The map gets a house of its own* is a good title. *Architecture of the map* is a door with nothing written on it.

### Write down the no as well

A program shows only the idea that has won. All the others are invisible, and this is why they come back. Every six months, somebody says: *why do we not simply use GraphQL?* And a whole afternoon begins from the start, with the same reasons, or with worse ones, because nobody remembers the good ones.

Two lines save this afternoon: what we did not do, and why not. Ask Clara. None of her three questions is about how something works. All of them are about why it is not different.

## [L2] See for yourself

### A serious possibility

In March 1951, a group of experts in Washington wrote a report. An attack on Yugoslavia, it said, was a *serious possibility*. A few days later, somebody asked its author, Sherman Kent, what he had meant by this. About 65 to 35, he said, and the other man was shocked. He had read something much more harmless. Then Kent [asked his colleagues](https://kucharski.substack.com/p/possibly-a-serious-possibility). They had written the report together, and every one of them had agreed to these two words. Their numbers went from 20 percent to 80.

Nobody had lied. Everybody had been satisfied with the sentence, because everybody had read his own opinion in it.

### What do you hear?

Before you read on, write down a number for each of these: *likely*, *may happen*, *a realistic possibility*. How many percent?

Adam Kucharski has asked [5,174 people](https://github.com/adamkucharski/CAPphrase), and published their answers in 2026. The program `words.py` reads them:

```text
what do 5,174 people mean, in percent?
                        nine of ten say   the middle   two of them are far apart
  almost certain           85 to  99           95                1%
  highly likely            75 to  95           90                5%
  likely                   60 to  90           75               10%
  probable                 51 to  90           75               17%
  better than even         51 to  70           60                4%
  realistic possibility    20 to  85           60               43%
  may happen               10 to  70           40               36%
  unlikely                  5 to  40           20               14%
  highly unlikely           1 to  20            5                6%
```

![Two people read the same word, and hear something else. For nine expressions, a bar shows which numbers nine of ten people mean, and a dot shows the one in the middle. A realistic possibility and may happen have by far the longest bars](images/11-2-two-people-read-the-same-word-and.png)

*For nine expressions, a bar shows which numbers nine of ten people mean, and a dot shows the one in the middle. A realistic possibility and may happen have by far the longest bars*

With *almost certain*, nearly everybody means the same. But *a realistic possibility* is an empty bottle, and everybody fills it with his own wine. For nine of ten people, it is something between 20 and 85 percent. Take two of them, and in 43 of 100 cases, their numbers are more than 20 points apart.

The cure costs nothing. **Say the word, and put the number next to it:** *probably, about 70 percent*. And if somebody else says a word, ask him for his number.

### And is the app fast?

In our trade, the empty bottles are called *fast*, *soon*, *easy* and *robust*. The program `fast.py` invents a Friday on which 10,000 guests ask for a price. In two of a hundred cases, the map has fallen asleep, and has to be woken up first:

```text
10,000 guests ask for a price
  on average, they wait for       234 milliseconds
  50 of 100 wait for at most     166
  90 of 100 wait for at most     269
  99 of 100 wait for at most   3,224
  and 193 of them wait for more than 800

The app must be fast.                                    ?
On average, the price comes within 300 milliseconds.     yes
For 99 of 100 guests, it comes within 800 milliseconds.  no
```

It is the same app, and the same Friday. To the first wish, nobody can answer at all. The second one is fulfilled, and the third one is not. And 193 people have stared at an empty screen, although the average looks wonderful.

So do not argue about whether the app is fast. Argue about the wish, and do it before somebody builds something. If you are sitting in the room, you can still explain what you have meant. But ***what will somebody ask who was not in the room?*** *How fast? For how many? And who has measured it?* All three answers fit into one line.

## [L3] Formal setup

### Wishes that one can check

A **requirement** is a wish of which you can say afterwards whether it has been fulfilled. There are three kinds, and they need different questions:

- **Functional requirements** say what the program does. *A guest can cancel a ride.* Ask: what happens if it does not work?
- **Quality requirements** say how well it does it: how fast, how safe, how often it may fail. Ask for a number, and for how many of a hundred.
- **Constraints** were there before us. *The bank takes one file every night.* Ask who has said so, and whether it is still true.

Most wishes are bad because their sentences are bad. In 2009, Alistair Mavin and his colleagues at Rolls-Royce were working on the rules for the control of an aircraft engine, and found that [five forms of sentences](https://en.wikipedia.org/wiki/Easy_Approach_to_Requirements_Syntax) are enough for nearly everything. This way of writing is called **EARS**:

| When it counts | Sentence for Rides |
| --- | --- |
| Always | *The app shows every price with its currency.* |
| **When** something happens | *When a guest asks for a price, the app shows it within 800 milliseconds, for 99 of 100 guests.* |
| **While** something goes on | *While a guest is in the car, nobody else can see where the car is.* |
| **Where** there is something special | *Where a hotel has a program of its own, it can order without the app.* |
| **If** something goes wrong, **then** | *If the map does not answer, then the app shows the price of last week, and says so.* |

The last form is the one that everybody forgets, and it is the one about which somebody will be woken up at night.

Three small words decide how strong a wish is. [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119.html) has given them a fixed meaning. **Must**: without this, it is wrong. **Should**: there can be a good reason against it, but you have to know it. **May**: as you like. Whoever writes *should* because it sounds more polite gives away a *must*.

### Pictures from three distances

If you want to drive to a friend, you do not take one single map on which there are all countries and also his doorbell. You take several, one after the other. The **C4 model** of [Simon Brown](https://c4model.com/) does the same with programs:

| Level | It answers | On a map, this would be |
| --- | --- | --- |
| 1. System context | Who uses it, and with which strangers does it talk? | the country |
| 2. Containers | What runs on its own, and where does the data lie? | the city |
| 3. Components | Which rooms does one of them have? | one quarter |
| 4. Code | Which classes and functions? | one house |

A *container* is an app, a program or a database here. It has nothing to do with the containers of Docker from chapter [0.9](../part-00-orientation/09-your-workstation.md), although it sounds the same. The fourth level is hardly ever drawn, because your editor can show it at any time.

Much more important than the levels are [four rules](https://c4model.com/diagrams/notation) for every picture, whatever tool you use:

1. It has a **title** that says what we see, and from where.
2. Every **box** has a name, and one line about what it does. For everything that runs, it also says what it is made of.
3. Every **arrow** has one direction, and a verb: *orders a car at*, *reads and writes in*. The word *uses* is always true, so it says nothing.
4. If shapes or colours mean something, it says **what they mean**.

The test takes one minute. Show the picture to somebody who was not in the room, and say nothing.

### One page for one decision

In 2011, Michael Nygard described a [very small form](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions). He had noticed that a newcomer has only two ways to deal with an old decision that he does not understand. He can accept it blindly, or he can change it blindly. A **decision record** gives him a third one. People often say **ADR**, for *architecture decision record*. It has these parts:

- The **title** is the decision, as a sentence, and it has a number.
- **Status**: proposed, accepted, rejected, or superseded by a later one.
- **Context**: what was true on this day, without any opinion. Numbers, people, money, fears.
- **Decision**: *we will do this.* One paragraph.
- **Consequences**: what gets better, *and what gets worse*. If there is nothing bad, you have not thought long enough, or it was no decision.

We add two more parts, and in the next sections you will see why. **Not chosen**: every other idea that somebody will have again, and one sentence about why not. And **Look again when**: the event at which this page should be opened once more.

The life of a page is short:

```text
proposed ---> accepted ---> superseded by 11
         \--> rejected
```

It is a diary, so there is one iron rule. **Nobody changes an old page.** Whoever decides something else writes a new one with a new number. Of the old one, only the line with the status changes, and it names the new one. A rejected page stays in the folder, and it is often the most useful of all.

### A page before the decision

For something large, one page on the evening after it is too late. Then you want other people to say *stop* while it is still cheap. For this, there is the **design document**. At Google, [Malte Ubl](https://www.industrialempathy.com/posts/design-docs-at-google/) writes, it has ten to twenty pages for a large project, and one to three for a small one. It has the same bones as a decision record, and some flesh:

- **Context and goals.** What do we want to reach?
- **Non-goals.** What could one reasonably expect here, and we will *not* do it? *The app must not crash* is no non-goal. *Guests cannot plan a ride for next week* is one.
- **The design**, with one or two of the pictures from above.
- **The other ways**, and what they would cost. This is the most important part, because it shows whether there was a choice at all.
- **What can go wrong**, and what we do not know yet.

When the conversation is over, a decision record or two is left, and the design document joins the diary.

### How long should we think?

Every day of thinking costs something, because others wait for you. And whoever decides too early makes more mistakes. So there is a best day. We can write it down with four numbers. A day of waiting costs *c*. A wrong decision costs *W*. If we decide today, we are wrong with the probability *p*. And after every day of thinking, a part *r* of the doubt is still there. After *d* days, we have paid

```math
T(d) = c\,d + W\,p\,r^{d}
```

The first part grows, and the second one shrinks. The best day is the one on which another day costs just as much as it saves:

```math
d^{*} = \frac{\ln\!\left(\dfrac{W\,p\,\ln(1/r)}{c}\right)}{\ln(1/r)}, \qquad \text{and } d^{*} = 0 \text{ if this is negative}
```

The program `when.py` counts everything in days of work. Today we would be wrong in 4 of 10 cases, and every day of thinking leaves 80 percent of the doubt:

```text
a mistake costs   think for   and be wrong in   total   today   after 30 days
       5 days      0.0 days           40.0%        2       2          30
      50 days      6.7 days            9.0%       11      20          30
     500 days     17.0 days            0.9%       22     200          30
   5,000 days     27.3 days            0.1%       32   2,000          32

if the mistake is ten times as expensive, think 10.3 days longer
```

Nobody knows his real *r*, so do not believe the days. Believe the form:

- **If you can easily go back, decide now.** You will be wrong in 4 of 10 cases, and it is still the cheapest way.
- **A mistake that is ten times as expensive does not need ten times as much thinking.** It needs about two weeks more. After this, you learn nothing new, and it is only fear.
- **Do not make *d* larger. Make *W* smaller.** Whoever builds in such a way that he can go back does not have to think so long. This is what the clean rooms of chapter [5.9](09-architectural-styles.md) were good for.

Jeff Bezos calls the two kinds [one-way doors and two-way doors](https://rufuspollock.com/post/jeff-bezos-fast-high-quality-decision-making). Most doors have two ways, he writes, and for these, about 70 percent of the information that you would like to have must be enough.

This also tells us which decisions need a page. Not the large ones, and not the ones that were discussed for a long time, but the ones that are **expensive to change**. For everything else, the code is enough.

## [L3] Worked example by hand

### Why cents?

Clara asks why the price is in cents. Oscar thinks for a while, and writes this:

> We use integer cents for all amounts. This is best practice, and more robust.

Read it with her eyes. *Best practice* for whom? *Robust* against what? Does it cost us anything? And is it true for ever? She knows as much as before, only now it sounds as if she were not allowed to ask.

So we sit down with Oscar, and ask him what happened **on that day**. He remembers it after all. There were three rides, 3.10, 3.10 and 4.10. In the morning, the sum was 10.30. In the evening, somebody had sorted the list in another way, and Marta was looking for a cent.

Try it in Python:

```text
>>> 3.10 + 3.10 + 4.10
10.3
>>> 4.10 + 3.10 + 3.10
10.299999999999999
```

This is no best practice. This is a reason. With it, the page nearly writes itself:

```markdown
# 2. We count money in cents

- **Status:** accepted on 2024-05-06, written down on 2026-11-30
- **Who:** Oscar, Marta
- **Code:** rides/prices.py

## Context

On the list in the morning, three rides cost 10.30 EUR together. On the list
in the evening, the same three rides stood in another order, and cost
10.299999999999999 EUR. Marta looked for the missing cent for two hours.
Computers write 4.10 in halves, quarters and eighths, and it does not fit
exactly.

## Decision

Inside of our programs, money is always a whole number of cents. Only the last
line before a person turns it into euros.

## Not chosen

- **Numbers with a point** (`float`): This is where the trouble came from.
- **`Decimal`:** It would be right, too. But then the phone, the database and
  the bank would each need something of this kind, and they do not have the
  same one.

## Consequences

- Good: Every sum is right, in every order.
- Bad: Somebody will read 525 and think of 525 euros. So the name of every
  field says `cents`, or the currency stands next to it.
- Bad: We cannot have a price below one cent.

## Look again when

We open in a country where the money has no cents, or three digits behind the
point.
```

Look at four small things:

- **The context has a day, a number and a person.** Whoever reads it can check whether this can still happen to him.
- **The second idea was not bad.** The page says so, and says why we still did not take it. This is honest, and it saves a conversation.
- **There are two lines with *Bad*.** The price of a decision is a part of the decision.
- **The last part looks into the future.** Today, nobody plans to open in such a country. But if it happens, somebody will find this sentence. Remember it. We will need it before this chapter is over.

### A table that decides?

When there are several ways, many teams make a table. They write down their wishes, give points to each way, multiply and add. The table says who has won, and it looks very objective.

Let us do it. How shall Rides tell a guest that the car is there? There are three wishes, and ten points say how important each of them is: **3** for *it comes at once*, **3** for *it costs little*, and **4** for *it reaches everybody*.

|  | at once (3) | costs little (3) | everybody (4) | Sum |
| --- | --- | --- | --- | --- |
| SMS | 4 | 1 | 5 | 3·4 + 3·1 + 4·5 = 35 |
| Note in the app | 5 | 5 | 2 | 3·5 + 3·5 + 4·2 = **38** |
| E-mail | 2 | 4 | 4 | 3·2 + 3·4 + 4·4 = 34 |

The note in the app wins. Then Marta says: *many of our guests come from far away, and have no internet here. To reach everybody is more important than the cost.* She moves one single point, from 3, 3, 4 to 3, 2, 5. Now the SMS has 12 + 2 + 25 = **39**, the note has 15 + 10 + 10 = 35, and the e-mail 34.

Nobody has changed a fact. An SMS is as expensive as before. Only one point has moved, and somebody else has won.

![The points are facts, and the weights decide. A triangle of 66 dots, one for every way to give ten points to three wishes. Where the cost counts, the note in the app wins. Where reaching everybody counts, SMS wins. In between lies a small field for the e-mail. Our point lies directly at the border](images/11-3-the-points-are-facts-and-the-weights.png)

*A triangle of 66 dots, one for every way to give ten points to three wishes. Where the cost counts, the note in the app wins. Where reaching everybody counts, SMS wins. In between lies a small field for the e-mail. Our point lies directly at the border*

The program `table.py` tries all 66 ways to give ten points. Our own point lies directly at the border. So the table has not decided anything. **We** have decided it, at the moment when we wrote down the weights, and nobody has noticed.

Still, such a table is useful, if you use it in another way:

1. Fill in the points together. These are facts, and one can measure or look them up.
2. Everybody writes down his weights **alone**, before anybody has seen a sum. Why alone? You will see it in the section about who speaks first.
3. Look for the border. If the same way wins for all of you, you are done. If not, you know now what you really have to talk about. It is not about SMS or e-mail, but about guests without internet.
4. What *must* be fulfilled gets no weight. A way that breaks the law is crossed out, no matter how cheap it is.
5. The weights and their reason go onto the page. Because ***what will somebody ask who was not in the room?*** Not how you have added. He will ask why it was a 4.

## [L3] Code: a folder that answers

### Ten pages next to the code

The stone of Aneyoshi is not lying in a museum. It stands beside the road. In the same way, the decisions of Rides are not in a wiki for which you need a password and a good memory. They are ten small text files in the folder `decisions/`, right next to the code. This has three advantages. They arrive together with the code on every computer. They are read by a second person before they count, like every other change. And whoever searches for a word in the code finds the page as well.

The program `why.py` asks the folder. Without any words, it shows the titles. Read only them, and you already know the history of the house:

```text
  1. We write down what we decide                 accepted on 2026-11-30
  2. We count money in cents                      accepted on 2024-05-06
  3. One house with rooms                         accepted on 2025-02-10
  4. The map is a room like all the others        superseded by 5 on 2025-11-24
  5. The map gets a house of its own              accepted on 2025-11-24
  6. The list of rides has page numbers           superseded by 7 on 2026-01-19
  7. Bookmarks instead of page numbers            accepted on 2026-01-19
  8. Every order has a key                        accepted on 2026-01-21
  9. Strangers get REST, and no GraphQL           accepted on 2026-01-26
 10. No new language for the bills                rejected on 2025-06-16
```

Most of these pages were only written when Clara came, long after the decisions, and they say so. This is allowed. A page that comes two years late is much better than an Oscar who looks at the ceiling.

### A page is a piece of data

Because all pages have the same form, a program can read them with a few lines:

```python
def read(file: Path) -> Page:
    head, *rest = file.read_text(encoding="utf-8").split("\n## ")
    number, title = re.match(r"# (\d+)\. (.+)", head).groups()  # type: ignore[union-attr]
    facts = dict(re.findall(r"^- \*\*(.+?):\*\* (.+)$", head, re.MULTILINE))
    parts = {
        name: text.strip() for name, _, text in (part.partition("\n") for part in rest)
    }
    return Page(file.name, int(number), title, facts, parts)
```

Now Clara asks her third question:

```text
$ python3.15 why.py map house
  5. The map gets a house of its own
     accepted on 2025-11-24, written down on 2026-11-30
     The map becomes a program of its own, on computers of its own. We ask it over the network.

  3. One house with rooms
     accepted on 2025-02-10, written down on 2026-11-30
     It stays one program. Inside of it, every part gets a room with one front door, and a guard looks after every change.
```

### From the code to the reason

But Clara has to have the idea to ask at all. Usually, nobody looks into a folder first. One opens a file, is surprised, and begins to change it. So the sign must stand where the surprise is. The first line of `prices.py` is this:

```python
"""What does it cost? Always a whole number of cents, see decision 2."""
```

The three words at the end cost nothing, and they are the most important ones in the file. They say: *stop here for a moment, somebody has thought about this.* The other direction works as well:

```text
$ python3.15 why.py --code rides/door.py
  7. Bookmarks instead of page numbers
     accepted on 2026-01-19, written down on 2026-11-30
     Every page ends with a bookmark: *continue after this ride*.

  9. Strangers get REST, and no GraphQL
     accepted on 2026-01-26, written down on 2026-11-30
     They get four addresses with JSON, and a description in the form of OpenAPI.
```

### Is the folder in order?

A stone that has fallen over helps nobody. So the program can also check the folder, and it runs with the tests at every change. This is the most important part of it:

```python
def faults(self, page: Page) -> Iterator[str]:
    if not page.file.startswith(f"{page.number:04}-"):
        yield f"the file is called {page.file}"
    if not STATUS.fullmatch(page.status):
        yield f"what does the status {page.status!r} mean?"
    if empty := [name for name in PARTS if not page.parts.get(name)]:
        yield f"nothing is written under {', '.join(empty)}"
    if "- Bad:" not in page.parts.get("Consequences", ""):
        yield "a decision without a price"
    yield from self.neighbours(page)
    for file in () if page.later else page.code:
        if not (self.code / file).exists():
            yield f"there is no {file} any more"
        elif page.number not in self.named_in(file):
            yield f"{file} does not say that there is a reason"
```

It notices when a page has no bad side. It notices when two pages do not know each other, although one of them has taken the place of the other. And it notices when somebody has renamed a file or deleted the line with *see decision 2*.

Two things, it cannot notice: whether a reason is good, and whether it is still true. For the first one, you need a second person. For the second one, there is the part *Look again when*. No program reads it. But Clara will.

## [L3] Code: one description, three pictures

### Three pictures that contradict each other

Lena takes an hour, and draws Rides from three distances. After a month, somebody adds the bank to the first picture. On the second one, it is still missing. On the third one, there is a room that does not exist any more. Which of the three is right? Nobody knows, so nobody looks at any of them.

The way out is not to draw better. It is not to draw at all. **Write down once what there is, and who talks to whom, and let a program make the pictures.** In `rides.map`, every thing and every arrow is one line:

```text
box         Rides/Program         | takes orders and writes bills          | Python
box         Rides/Database        | keeps rides, keys and bills            | PostgreSQL
box         Rides/Map             | knows all streets of eleven cities     | Rust

room        Rides/Program/door    | speaks with the app and with strangers
room        Rides/Program/orders  | sends a car
room        Rides/Program/prices  | says what it costs
...
Hotel program         -> Rides/Program/door     | orders a car at               | JSON over HTTPS
```

### What do we see from here?

The hotel only knows the door of the program. How can the same line become an arrow to *Rides* in the first picture, and an arrow to *the program* in the second one? We only need one question: what do we see of a thing if we stand inside of another one?

It is as in real life. In your own house, you see every room. Of the house next door, you only see the house. Of the next town, you only see the town:

```python
def seen(name: str, inside: str) -> str:
    """What do we see of this thing if we stand inside of another one?

    Our own rooms, we see one by one. Of everything else, we see the largest box that we
    do not stand in.
    """
    way, here = name.split("/"), inside.split("/") if inside else []
    same = 0
    while same < min(len(way), len(here)) and way[same] == here[same]:
        same += 1
    return "/".join(way[: same + 1])
```

Try it with `Rides/Program/door`. If we stand outside, nothing is the same, and the first part is left: *Rides*. If we stand inside of `Rides`, the first part is the same, and we see one more: *Rides/Program*. Only when we stand inside of the program, we see the door itself.

Everything else is easy. The program moves both ends of every arrow to the place that we can see from here. If both of them land in the same box, the arrow lies inside, and we leave it out. `python3.15 zoom.py` prints the three pictures in words, and this is how they look when somebody draws them:

![One description, seen from three distances. Three pictures of the same program. From far away, there is only one box between guests, drivers, a bank and the program of a hotel. Inside of Rides, one can see an app, a program, a database and a map. Inside of the program, there are seven rooms. The order of the hotel is the same orange arrow in all three](images/11-4-one-description-seen-from-three-distances.png)

*Three pictures of the same program. From far away, there is only one box between guests, drivers, a bank and the program of a hotel. Inside of Rides, one can see an app, a program, a database and a map. Inside of the program, there are seven rooms. The order of the hotel is the same orange arrow in all three*

Three pictures on one page leave no room for the verbs, so please read them in the output of the program. A real picture needs them. What counts here is something else. The three can no longer contradict each other, because there is only one truth. If you add the bank, it appears in all three of them.

### A program that plays the stranger

The four rules for good pictures can be checked, too. The function `faults` in `zoom.py` asks what a stranger would ask:

```python
        if thing.kind == "box" and not thing.made_of:
            yield f"{thing.name}: what is it made of?"
...
        if arrow.says in ("", "uses", "calls"):
            yield f"{arrow.start} -> {arrow.end}: what for?"
```

An arrow on which only *uses* is written gets the answer *what for?*, and a picture with more than twelve boxes is told that nobody will look at it. For our map, a stranger has no questions.

With `python3.15 zoom.py Rides`, you get the same picture as a text for **Mermaid**, a small language for drawings. GitHub and many editors draw it when it stands in a page:

```text
flowchart LR
  Guest(["<b>Guest</b><br>wants to get from here to there"])
  ...
  Hotel_program -->|"orders a car at (JSON over HTTPS)"| Rides_Program
```

Our program has about 160 lines and is made for learning. For a large house, there is Structurizr, a tool by the same Simon Brown. It has the same idea, a language of its own, and many more kinds of pictures.

One description is a good beginning. But a map can also be wrong in all three distances at the same time.

## [L4] A picture that stays true

### Lena draws from memory

Lena has just moved a few things around in the program, and nobody knows its seven rooms better than she does. On the same evening, she draws them from memory, for Clara. The program `drift.py` compares her arrows with the code:

```text
the picture does not show    orders -> post
the program does not have    bills -> post
```

Only a few hours had passed, and the picture was already wrong in two places. She had always wanted the bills to write the letters. Then it had become easier in another way, and she had not noticed that this changed her map. **People draw what they have planned, and not what they have built.**

### The code draws itself

The arrows between the rooms are already written down, as imports. So a program can read them:

```python
def built(folder: Path) -> Arrows:
    """Who really imports whom?"""
    return {
        (file.stem, room) for file in folder.glob("[!_]*.py") for room in imports(file)
    }


def imports(file: Path) -> Iterator[str]:
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            yield from (
                [node.module] if node.module else [name.name for name in node.names]
            )
```

The rest is the difference of two sets. After Lena has repaired the picture, the program says *7 arrows, and the picture is true*, and from now on it runs with the tests. If somebody writes a new import, the test turns red, and he has two ways out. He draws the arrow, or he removes the import. Both are fine. Only one thing is no longer possible: to forget it.

In chapter [5.9](09-architectural-styles.md), a guard told us which arrows *may* exist. Here, a guard tells us which ones *do* exist. A small house needs only one of the two.

### How quickly does a picture grow old?

We wanted to know what happens without such a guard. For nine well-known programs in Python, we have taken the last finished version of every year from 2014 to 2026, and read all their imports, without installing or starting anything. For every year, this gives a picture that was perfectly true on that day. Then we imagined that somebody had printed it and hung it on the wall. This is `aging.py`:

```text
the picture is     not on it yet     not true any more
  1 year old            13%                   4%     (9 programs)
  2 years old           22%                   8%     (9 programs)
  3 years old           28%                  12%     (9 programs)
  5 years old           38%                  17%     (9 programs)
  7 years old           46%                  20%     (9 programs)
```

After one year, every eighth arrow is missing on the wall. After seven years, it is nearly half of them. But this is only the mean, and the nine are very different:

![How quickly does a true picture grow old? Nine lines begin at zero and rise with the age of a picture. After seven years, 13 to 14 percent of all arrows are missing for Celery and Django, 35 to 57 percent for five other programs, and more than 90 percent for Airflow and Superset](images/11-5-how-quickly-does-a-true-picture-grow.png)

*Nine lines begin at zero and rise with the age of a picture. After seven years, 13 to 14 percent of all arrows are missing for Celery and Django, 35 to 57 percent for five other programs, and more than 90 percent for Airflow and Superset*

Two things can be learnt from this:

- **An old picture does not lie. It keeps silent.** After seven years, four of five arrows on the paper are still right. But nearly half of what there is does not stand on it, and it does not say so. This is why old pictures are so dangerous. Whoever checks one arrow finds it, and believes the rest.
- **It depends on the age of the house.** Whoever builds fast needs a program that draws. In a house like Django, a picture made by hand is still good after many years.

One caution belongs to these numbers. We have only counted the folders on the first level, and only the lines with `import`. Nine programs are not all programs, and all of them are successful.

### A page that stays true

Pages with code have the same illness. Somebody changes the program, and the page goes on showing the old one. On the page that you are reading, there are many blocks with code and with outputs, and nearly all of them also exist as files. The program `honest.py` compares them. If a block does not stand in any file, it says which one is most like it, and where the difference is.

For the page that you are reading, it says this:

```text
35 of 36 blocks stand in a file
```

The one that is missing is the small drawing of the life of a page. And the block above is itself one of the 35.

We have let it run over the 80 chapters of this guide that were finished on that day. Of 1,600 blocks, 1,481 stood in a file, letter by letter. Of the other 119, nearly all are commands, short sketches, or examples of something that is wrong on purpose. But two were real mistakes. In chapter [1.4](../part-01-mathematical-foundations/04-calculus.md), the text said that an error was `3.0e-11`, and the program says `1.3e-11`. In chapter [4.6](../part-04-how-software-works/06-networks.md), a time came from an older run. Both are repaired now. Nobody had ever noticed them, and without the program, nobody ever would have.

So ***what will somebody ask who was not in the room?*** *Is this still true?* The best answer is not a promise. It is a test that was green this morning.

## [L4] Who speaks first?

### A question on Monday

Hotels want to pay once a month. How long will it take to build this? Seven people sit at the table. *Three weeks, I would say*, Oscar begins. *Three, perhaps four*, says Lena. *Yes, something like that*, says Rui. After five minutes, all of them agree, and everybody has a good feeling.

It took eleven weeks. And afterwards, three people said that they had thought of ten.

They had not been cowards. This happens to everybody. In [an experiment in Zürich](https://doi.org/10.1073/pnas.1008636108), 144 people estimated numbers that they could not know exactly. Whoever was shown the estimates of the others moved a little towards them. After a few rounds, the numbers were lying close together, and everybody was more sure than before. But they were not any nearer to the truth.

### How many people are seven people?

Let us calculate it. Each of the seven has an estimate of his own. Whoever has already heard others moves a part of the way towards their mean. Nobody is lying, and nobody notices it. How much does each of the seven estimates still count in the end?

```python
def speak(moves: float, people: int = PEOPLE) -> list[list[float]]:
    """Row by row: from whose estimates does this person's sentence consist?"""
    said: list[list[float]] = []
    for person in range(people):
        own = [float(other == person) for other in range(people)]
        if said:
            heard = [sum(column) / len(said) for column in zip(*said, strict=True)]
            own = [
                (1 - moves) * mine + moves * theirs
                for mine, theirs in zip(own, heard, strict=True)
            ]
        said.append(own)
    return said
```

The mean of all sentences consists of the seven estimates, with the shares *w*₁ to *w*₇. If the estimates are independent and equally good, the mean is worth as much as

```math
N = \frac{1}{w_1^2 + w_2^2 + \dots + w_7^2}
```

people who do not know each other. With seven equal shares of one seventh, this is 7. If one person has everything, it is 1. This is `first.py`:

```text
they move       the first counts   the last      worth       they seem to be
not at all                   14%        14%    7.0 people     100% as far apart
half the way                 42%         7%    4.3 people      52% as far apart
four fifths                  72%         3%    1.9 people      22% as far apart
```

![Whoever speaks first counts the most. Three bars, each cut into seven parts, one for each person. If nobody moves, all parts are equal. If everybody moves half the way towards what he has heard, the first speaker has 42 percent, and with four fifths of the way, 72 percent](images/11-6-whoever-speaks-first-counts-the-most.png)

*Three bars, each cut into seven parts, one for each person. If nobody moves, all parts are equal. If everybody moves half the way towards what he has heard, the first speaker has 42 percent, and with four fifths of the way, 72 percent*

If everybody moves only half the way, seven people are worth four. And the last column is the really bad one. They *seem* to agree twice as much as they really do. The room knows less, and it is more sure.

### Write first, then talk

The cure is a sheet of paper. Everybody writes down his number before the first one says a word. After this, they may talk as much as they like. Even if everybody then moves half the way towards the others, each of the seven still counts the same, and the room is worth seven people (exercise 11).

So a **review** of a design document or a decision goes like this in a good team:

1. **The page comes first, and everybody reads it.** At Amazon, a meeting begins with [silent reading](https://www.thendobetter.com/investing/tag/Besos). So nobody has to pretend that he has read the page before.
2. **Everybody writes his remarks next to the text**, before anybody speaks. Remarks come in three kinds, and it helps to write the kind in front of them. A *question*: I do not understand this. A *wish*: I would do it differently, but you decide. A *stop*: like this, something bad will happen, and I can say what.
3. **The one who is most important speaks last.** This is hardest for Oscar.
4. **The question is not whether somebody is against it.** Nobody wants to be against something. Ask this: *it is one year later, and it was a disaster. What has happened?* Now everybody may show how much he knows.
5. **At the end, one person decides, and says so.** And the page says who had another opinion, and why. If he was right, we want to know it later.

And ***what will somebody ask who was not in the room?*** *Did nobody see this coming?* Often, somebody did. He was only the seventh to speak.

## [L4] In practice

### Where does it stand?

The best page is useless if it stands where nobody walks by. This order has proved itself:

| What | Where | Map or diary |
| --- | --- | --- |
| What is this, how do I start it, whom can I ask? | `README.md`, the first page of the house. Five minutes, not more | map |
| How do I use it? | a folder `docs/`, next to the code | map |
| Pictures | one description, from which a program draws | map |
| Why is this line so strange? | a comment, directly above the line | map |
| Why did we decide it like this? | the folder `decisions/` | diary |
| Who does what this week? | tickets and chats. After a month, nobody can find it any more | neither |

The last line is the dangerous one. A decision that was only made in a chat has not been made. It has only been said.

For everything that explains how one uses a program, there is a second question: what does the reader want at this moment? [Diátaxis](https://diataxis.fr/) by Daniele Procida knows four answers. In a **tutorial**, he wants to learn something by doing it. In a **how-to guide**, he has a goal, and wants to reach it. In the **reference**, he looks for one number. In an **explanation**, he wants to understand. If you put all four onto one page, the beginner drowns, and the expert cannot find his number.

### Does this need a page?

The ten pages of Rides have about 170 words each. This is as much as fits on a screen, and it can be written in half an hour. Three questions tell you whether it is worth it:

1. Would it be expensive to change this again?
2. Was there a second way that a clever person could have taken?
3. Will somebody ask?

If you say yes twice, write it down, and best on the same day. Do not begin with an empty page. Copy the last one.

### Small rules for strangers

- **One thing has one name.** If it is called *ride*, *trip* and *tour*, a stranger looks for three things.
- **Dates, and not *recently*.** After two years, *the new system* is the oldest one in the house.
- **The reason stands next to the rule.** A rule without a reason is broken as soon as it hurts.
- **Every number says where it comes from.** *We have measured it*, and a link to the program that has done so.
- **Take things away.** A wrong page is worse than none. Nobody is praised for deleting pages, but everybody is happy about it.

And who should write the first page for newcomers? Not the one who knows most about the house. He has forgotten what one does not know. **The newest person writes it.** Whenever Clara has to ask something in her first week, there is a hole in a page, and she is the only one who can still see it. So her first task at Rides was to close these holes.

### An assistant that was not in the room

Today, an AI assistant can write ten beautiful pages in a minute. Be careful with them, and think of our question. The assistant can read the code. So it can tell you *what* is there, and this helps. But it was not in the room. Nobody has told it *why*. If you ask it for the reasons all the same, it will invent good ones: *for better performance*, although nobody has ever measured anything. Such a page is worse than Oscar who looks at the ceiling. He at least knows that he does not know.

So let it do the things that it can do. It may draw the first map. It may look for places where a page and the code contradict each other. And it may ask *you* questions until your page has no holes any more. The reasons come from you.

There is a second side, and it is getting more important every month. The assistant is also a **reader**. In 1985, [Peter Naur](https://pages.cs.wisc.edu/~remzi/Naur.pdf) wrote that the real program is not the text, but the understanding in the heads of the people who have built it. An [essay from October 2026](https://arxiv.org/pdf/2610.27693) answers him: an assistant remembers nothing from one session to the next, so for the assistant, this understanding has to stand in the files. It is a Clara who begins anew every morning. If `prices.py` says *see decision 2*, it will not build in a number with a point. If nothing stands there, it will do it with the best intentions, on a Thursday at four in the morning.

### What goes wrong

| What you see | What is behind it | What helps |
| --- | --- | --- |
| All pages are *accepted*, and none is *rejected* | Nobody writes down the no | Write a page when you say no to a good idea |
| A page is called *Database* | It is a topic, and no decision | The title is a sentence with a verb |
| *We take it because it is modern and robust* | Two empty bottles | A number, or a story from a certain day |
| There are three pages, and the newest one is two years old | It belongs to nobody | In every change, one line asks: does this need a page? |
| A design document has 40 pages, but no second way | It was written after the decision | First the other ways, then the design |
| Fourteen people, two hours, and no result | Nobody knows who decides | One name, before the meeting begins |
| A picture with fifty boxes | All distances at once | Three pictures |
| *See the wiki* | Somebody wanted to be left in peace | A link to the sentence |

## [L4] Rust: a page that is tested

### The oldest line in the house

In many projects, the example on the first page is the oldest line in the whole house. Everybody has read it once, and nobody has started it for years. In chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md), you have seen that Rust runs the examples in comments as tests. With one line, this also works for the README. The small crate `cents` puts decision 2 into a type, and it begins like this:

```rust
#![doc = include_str!("../README.md")]
#![deny(missing_docs, rustdoc::broken_intra_doc_links)]
```

The first line takes the whole README into the documentation. So its example becomes a test:

```rust
use cents::Cents;

let rides = [Cents(410), Cents(310), Cents(310)];
let total: Cents = rides.into_iter().sum();
assert_eq!(total.to_string(), "10.30 EUR");
```

These are the three rides of that morning. With whole numbers, their order does not matter any more, and from now on, somebody checks this example at every change.

### An example that must not work

Some of the most useful sentences on a page say what one *cannot* do. This can be tested, too:

````rust
/// ```
/// use cents::Cents;
///
/// let right = Cents(250) + Cents(275);
/// ```
///
/// Nobody can add euros by mistake. The compiler refuses it, and this example proves it:
///
/// ```compile_fail,E0308
/// use cents::Cents;
///
/// let wrong = Cents(250) + 2.75;
/// ```
````

The word `compile_fail` turns the test around. It is green if the compiler says no, and here, it does:

```text
error[E0308]: mismatched types
 --> euros.rs:4:30
  |
4 |     let wrong = Cents(250) + 2.75;
  |                 ----------   ^^^^ expected `Cents`, found floating-point number
  |                 |
  |                 expected because this is `Cents`
```

If somebody makes this sum possible one day, the page turns red. All examples of the crate together:

```text
test src/../README.md - (line 5) ... ok
test src/lib.rs - Cents (line 10) ... ok
test src/lib.rs - Cents (line 18) - compile fail ... ok
test src/lib.rs - Cents::from_euros (line 31) ... ok
test tests::refuses_what_is_no_price ... ok
test tests::writes_small_and_negative_sums ... ok
```

But there is a trap. Such a test only asks *whether* the compiler says no, and not *why*. The number E0308 is a note for the reader. The stable compiler does not compare it. We have written a wrong number there, and the test stayed green. Then we have written `cent` instead of `cents`, so that the example can never work, and it stayed green again. This is why its twin stands directly above it: the same lines, and they work. Only the forbidden thing is different.

### Three ways to forget something

What happens if somebody changes the code and forgets the page? We have tried it with three copies of the crate. In the first one, prices are now written as `€10.30`, and the README does not know it:

```text
test src/../README.md - (line 5) ... FAILED
assertion `left == right` failed
  left: "€10.30"
 right: "10.30 EUR"
```

In the second one, a function has a new name, and a link in the text leads nowhere. This is what `cargo doc` says:

```text
error: unresolved link to `Cents::from_text`
  --> src/lib.rs:24:71
   |
24 | /// Only at the very end, a number with a point becomes money, with [`Cents::from_text`].
   |                                                                       ^^^^^^^^^^^^^^^^ the struct `Cents` has no field or associated item named `from_text`
   |
```

In the third one, a public function has no comment at all:

```text
error: missing documentation for an associated function
  --> src/lib.rs:29:5
   |
29 |     pub fn from_euros(typed: &str) -> Option<Self> {
   |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
   |
```

The last two come from the line with `deny` at the top of the file. Without it, they would only be warnings, or nobody would say anything.

### The best page is no page

Before this crate, decision 2 needed a rule for people: *the name of every field says cents*. Now, a `Cents` cannot be mixed up with a number any more, and nobody has to know the rule. There is an order in this:

1. What the **compiler** knows, nobody has to read.
2. What a **test** knows, one notices at the next change.
3. What stands on a **page**, one finds if one looks for it.
4. What only **Oscar** knows, is gone when he goes.

Move every rule up as far as you can. But look at what stays behind. The type says that you may not add euros. It does not say why somebody has built it. So even in this file, the first line of the comment ends with *see decision 2*.

## [L4] Guarantees and limits

### What each page promises

| What you have | What you know for sure | What you do not know |
| --- | --- | --- |
| A decision record | On this day, these people believed this | Whether it was right, and whether it is still true |
| A picture made from the code | These arrows exist today | What they are good for, and whether anybody wanted them |
| An example that runs as a test | This one example works | Whether all the others do |
| A green check of the folder | Nothing is missing in the form | Whether the reasons are any good |
| A wish with a number | We can measure it | Whether somebody needs it |

There is no line in this table in which a page guarantees that somebody has understood something.

### What would Seppo do here?

In Finland, experts have been working for decades on a place deep in the rock, where the waste of the nuclear power plants will lie for a hundred thousand years. For about twenty years, one man led the calculations about its safety. In [the article](https://aip.brightspotcdn.com/PTO.v70.i10.48_1.online.pdf) of the researcher Vincent Ialenti, who has talked with many of his colleagues, he is called Seppo. He knew more than anybody else. He did not like to write down his assumptions, and everybody knew that.

Then he died in an accident. For a while, the work nearly stood still. His colleagues went through his folders, and through the notes that he had written at the edges of the pages. When they did not know how to go on, they asked each other: *what would Seppo do here?* It took them months until they could follow his calculations again.

These were some of the most careful people in the world, and their job was to think about a hundred thousand years. This should make us modest. Three things can be learnt from it:

- **Write down the assumptions first.** Everybody can calculate a result again. What somebody has taken for granted, nobody can guess.
- **Two people for every important thing.** A page does not answer when you ask it something. Today, a small group in Finland does what he did alone.
- **A page does not replace a conversation.** It makes it shorter and better, because one does not have to begin at zero.

### Half of the folders stay nearly empty

In 2023, Georg Buchgeher and his colleagues searched GitHub for decision records. In [about half of the projects](https://doi.org/10.1109/access.2023.3287654) that had any, there were only one to five of them. Somebody had begun with good intentions, and after a few weeks, it was over.

The reason is not laziness. Whoever writes the page pays for it today, and the profit goes to somebody else in two years. It was the same with the stone. The people who set it up did not need it. They had seen the wave.

So is it worth it? We can estimate it. Writing takes *w* minutes. If somebody asks and there is no page, this costs *t* minutes: his time, the time of the one who has to remember, and the time until both are back at work. If the question comes *q* times, the page is worth it as soon as

```math
q \, t > w
```

With half an hour for writing and an hour and a half for a question without a page, *q* must be larger than one third. **So two of three pages may never be read by anybody, and it was still a good idea to write all three.** And we have only counted the minutes here, not the fences that somebody has torn down because he did not know why they were there.

### What does not belong on a page

- **Passwords and keys.** Whoever can read the folder can read everything in it, and Git never forgets (chapter [0.9](../part-00-orientation/09-your-workstation.md)).
- **What the code says itself.** A second truth is one too many.
- **Who is to blame.** A record says what was known on this day. If it became clear later that it was wrong, this is no shame. We need the honest reason more than the culprit, and we only get it if nobody has to be afraid.
- **Everything else.** ***What will somebody ask who was not in the room?*** If you cannot think of any question, you do not need a page.

## [L5] Twenty-six years of yes and no

### Two communities without a room

The people who build the languages Python and Rust have never been in one room. They live everywhere, and many of them do this work in the evening. So they can only decide something if it is written down. In Python, such a page is called a [PEP](https://peps.python.org/pep-0001/), and they have existed since 2000. In Rust, it is an [RFC](https://github.com/rust-lang/rfcs), since 2014. Both folders are open to everybody. We have copied them on December 28, 2026, and counted. This is a part of `logs.py`:

```text
Python: 749 pages, 377 final, 131 rejected, 75 withdrawn, 53 draft
  206 are a no, and 117 of them are named by another page
  36 times, more than five years later:
    18.8 years   PEP 275, Switching on Multiple Values
               <- PEP 635, Structural Pattern Matching: Motivation and Rationale
    14.2 years   PEP 3103, A Switch/Case Statement
               <- PEP 635, Structural Pattern Matching: Motivation and Rationale
    13.7 years   PEP 416, Add a frozendict builtin type
               <- PEP 814, Add frozendict built-in type
  of 72 decisions, the one in the middle took 155 days
```

More than every fourth page is a no. Nobody has taken these pages away, and this was a good decision. More than half of them are named by another page, and 36 times by one that came more than five years later.

### A no that became a yes

In February 2012, Victor Stinner proposed a dictionary that nobody can change, the `frozendict`. The answer was no. And at the top of [PEP 416](https://peps.python.org/pep-0416/), Guido van Rossum wrote down why: only few people use such a thing. Threads can agree among themselves not to change a common dictionary. Several processes cannot have a common one anyway.

In November 2025, a new page appeared, [PEP 814](https://peps.python.org/pep-0814/), and one of its two authors was Victor Stinner again. It names the old page, and says what has happened since then. In 2024, Python learned to run threads that really work at the same time. In 2025, it got several interpreters in one process. Now there *is* somebody who would like to share a dictionary that nobody can change. And one of his own reasons from 2012 is gone. Nobody needs it any more, he writes.

![A no that became a yes. A line of time from 2012 to 2026. In 2012, the frozen dictionary is rejected, with reasons. In 2014, 2024 and 2025, Python learns new things, and some of these reasons become weaker. In 2026, a new page names the old one, and the answer is yes](images/11-7-a-no-that-became-a-yes.png)

*A line of time from 2012 to 2026. In 2012, the frozen dictionary is rejected, with reasons. In 2014, 2024 and 2025, Python learns new things, and some of these reasons become weaker. In 2026, a new page names the old one, and the answer is yes*

On February 11, 2026, the answer was yes. It is in the Python that you are using in this chapter:

```text
>>> price = frozendict(start=250, per_kilometre=110)
>>> price["start"] = 1
TypeError: 'frozendict' object does not support item assignment
```

Think about what would have happened without the old page. In 2025, somebody says: *we did not want this in 2012.* Somebody else asks why not, and everybody looks at the ceiling. With the page, they could go through the old reasons and ask of each one whether it was still true. The no of 2012 was not wrong. It was right for its day, and it still stands there today as *rejected*. **A good no is not a wall. It is a door with a sign that says when it may be opened.**

### One learns to write down the no

In the early years, only few pages said what had *not* been chosen. This has changed slowly:

```text
who writes about the ideas that were not chosen?
  2000 to 2002    16 of 120 PEPs   13%
  2003 to 2005    15 of  54 PEPs   28%
  2006 to 2008    11 of  65 PEPs   17%
  2009 to 2011    14 of  48 PEPs   29%
  2012 to 2014    33 of  79 PEPs   42%
  2015 to 2017    39 of  85 PEPs   46%
  2018 to 2020    54 of  94 PEPs   57%
  2021 to 2023    71 of  90 PEPs   79%
  2024 to 2026    88 of 112 PEPs   79%
```

Today, the rules ask for such a part, and they also say what it is good for: so that nobody has to have the same conversation twice. Rust began later, and learned from others: of its 127 accepted pages from 2014, 121 already had a part about other ways, and 108 had one about the drawbacks.

But Rust also shows the price. The accepted page in the middle had 897 words in 2014. In the years from 2024 to 2026, it had 2,798. Whoever wants to change something small is standing in front of a mountain today, and some people turn back. And while Python keeps its no in the folder, Rust only puts the yes there. The no lies in closed conversations. It is not gone, but you have to know that it exists.

Five months for one decision sounds terribly slow. Put it into the formula from above. Millions of programs use these languages, and hardly anything can be taken back, so *W* is enormous. For them, five months are right. For the colour of a button, they would be ridiculous.

## [L5] Who may decide?

### Two questions

With three teams, everybody can ask everybody. With thirty, this does not work any more. If all large decisions go to one group of wise people, there is a queue in front of their door, and the wise people have to decide about things that they do not know. If everybody decides as he likes, there are five databases after two years, and nobody can tell you why.

Most quarrels about this end when one asks two questions first:

![Two questions before every decision. Four fields. If it is easy to go back and only we are concerned, just do it. If others are concerned, do it and tell them. If it is hard to go back, ask somebody who knows it, and write a page. And if it is hard to go back and others are concerned, ask all of them, write a design document and a page, and one person decides](images/11-8-two-questions-before-every-decision.png)

*Four fields. If it is easy to go back and only we are concerned, just do it. If others are concerned, do it and tell them. If it is hard to go back, ask somebody who knows it, and write a page. And if it is hard to go back and others are concerned, ask all of them, write a design document and a page, and one person decides*

Most decisions of a day lie in the lower half, and there, every meeting is too expensive. Whoever treats all decisions like the ones at the top right gets a slow company. Whoever treats all of them like the ones at the bottom left will find out one day that his money has been counted with a point.

### Ask, and then decide yourself

And who decides in the upper half? Andrew Harmel-Law has described a rule that [works without a group of wise people](https://martinfowler.com/articles/scaling-architecture-conversationally.html). It is called the **advice process**, and it is surprisingly short. **Everybody may make every decision. But before, he has to ask two kinds of people: all those whom it concerns, and those who know something about it.**

He has to ask them, and he has to listen. He does not have to obey. Advice is not a permission. This sounds dangerous, and it works because of two things. Whoever has asked decides better than a group far away, because he knows the details, and he has to live with the result. And everything is written down: whom he has asked, what they have said, and why he has done something else. This is our decision record once more, with one part added to it, **Advice**.

The architects have a new job then. They are no longer the ones who decide. They look at the pages, they ask the question that nobody has asked, and they know who should talk to whom. And they write a few pages themselves, the ones that count for everybody: *we use one database, and whoever needs a second one tells us why.*

### Two countries, two answers

You have already seen two countries that had to answer the same question. There is a place deep under the earth that nobody may open for thousands of years. What do we write above it?

The United States want to mark the place in New Mexico so that nobody can overlook it, with 48 large monuments and with signs in seven languages. Finland will do [the opposite](https://theworld.org/stories/2013/08/15/finlands-nuclear-waste-disposal-dilemma). When the last tunnel is closed, nothing shall be left to see above the ground, and there will be no sign. The place shall be safe even if [everybody has forgotten it](https://bin.yhdistysavain.fi/1608821/6KC5tmUD9qGkStUsnofE0bN7le/petri_paju_forgetting_the_nuclear_waste_repository_for_good_as_the_Finnish_approach.pdf). A sign makes people curious. The warnings in the tombs of Egypt did not keep the robbers away.

The same question, the same careful thinking, and two answers that contradict each other. Who is right? We do not know, and nobody will know for a very long time. But both have written down their reasons, and so we can do something with them that we could not do with a bare rule. We can **disagree**. If somebody finds out in two hundred years that people do not dig where a sign is standing, he knows which of the two plans he has to look at again.

This is what a decision record is really for. It does not have to be right. It has to say what it depends on.

### Clara writes page 11

We have asked you to remember a sentence. It stands at the end of page 2, under *Look again when*: we open in a country where the money has no cents, or three digits behind the point.

Four weeks after her first day, Clara hears that Rides will open in Tunis in May. One dinar has 1,000 millimes, and not 100. Without the page, she would have said this: *cents do not fit any more, so let us take numbers with a point.* Nobody would have said anything against it, and by summer, Marta would have been looking for a lost millime.

But Clara reads page 2, and sees something. **The reason is still true. Only the unit is not.** Numbers with a point lose a little in Tunis, too. So she writes a new page. This is its heart:

```markdown
## Context

In May, we open in Tunis. A dinar has 1,000 millimes, and not 100. Whoever
counts in hundredths cannot write a price of 4.255 dinars. Page 2 has said
that this day would come. Its reason is still true: numbers with a point lose
a little in a sum.

## Decision

Money stays a whole number, but of the smallest coin of its country. It always
comes with its currency, and a table says how many digits stand behind the
point: two for the euro, three for the dinar, none for the yen.
```

She asks Marta and Oscar, because it concerns the bills. She puts the page into the folder, and the check tells her what is still missing. This is `clara.py`:

```text
Clara puts page 11 into the folder
   page 11: decision 2 does not know that this one takes its place
   page 11: rides/prices.py does not say that there is a reason

Clara changes one line of page 2, and nothing else in it
   page 11: rides/prices.py does not say that there is a reason
   rides/prices.py names decision 2, but now, 11 counts

Clara changes the first line of prices.py
   everything is in order
```

Page 2 is not wrong now. It is the second page of a diary. It says *superseded by 11*, and it still tells the story of the missing cent.

Two of her three questions still have their old answers. There is no GraphQL because one line has to be enough for a stranger. The map lives in a house of its own because it needs 9 GB of memory, and because the team of the map wants to deliver on its own days. And the one about the cents had a good answer for more than two years, and now it has a new one.

And Oscar? He has read her page on a Friday evening. He had only one remark, and it was a question: *what will somebody ask in two years, when neither of us is in the room?* They added one more line with *Bad*.

## Summary

- The code says what happens. It never says why, and it is silent about everything that nobody has built.
- Before you write, ask: *what will somebody ask who was not in the room?* If you cannot think of any question, you do not need a page.
- Four questions, four pages: **requirements** for what it should do, **pictures** for what it is made of, a **design document** for whether we shall build it like this, and a **decision record** for why it is like this.
- Wishes and pictures are a map, and have to be right today. Decisions are a diary, and nobody changes an old page.
- Say the word, and put the number next to it. For nine of ten people, *a realistic possibility* lies somewhere between 20 and 85 percent.
- A good page says what was not chosen, what gets worse, and when one should look again.
- A mistake that is ten times as expensive needs about two more weeks of thinking, and not ten times as much. It is even better to build in such a way that you can go back.
- A table with points does not decide anything. The weights do. Look for the border, and talk about it.
- An old picture does not lie, it keeps silent. In nine programs, an eighth of all arrows was missing after one year, and nearly half of them after seven. Let a program compare.
- Whoever speaks first counts the most. Write first, then talk.
- An assistant can read what is there. It does not know why, if nobody has written it down.
- A decision does not have to be right. It has to say what it depends on.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Requirement** | A wish of which one can say whether it is fulfilled. What it does, how well it does it, or what was there before us |
| **EARS** | Five forms of sentences for wishes: always, when, while, where, if and then |
| **C4 model** | Four distances for pictures: the system from far away, containers, components, code |
| **Mermaid** | A small language from which a program draws pictures |
| **Decision record**, ADR | One page for one decision: status, context, decision, consequences |
| **Superseded** | A newer page has taken the place of this one |
| **Design document** | A page *before* the decision, so that others can still say *stop* |
| **Non-goal** | Something that one could expect, and that we will not do |
| **One-way door** | A decision that one can hardly take back |
| **Review** | Others read a page or a change before it counts |
| **Diátaxis** | Four kinds of pages for users: tutorial, how-to guide, reference, explanation |
| **Doc test** | An example on a page that runs as a test |
| **`compile_fail`** | An example that must not compile |
| **Advice process** | Everybody may decide, if he has asked those whom it concerns and those who know something about it |
| **PEP**, RFC | The pages on which Python and Rust decide |

## Exercises

1. **L2.** Which page answers this question? (a) *Why do we not simply buy the map from a large company?* (b) *Until when does a driver have his money?* (c) *Which programs have to run so that a guest gets a car?* (d) *Shall we build a payment system of our own?* (e) *What does this function do?*
2. **L2.** A colleague writes: *there is a realistic possibility that we will probably be finished soon.* How many empty bottles are there? Write the sentence anew. And look at the last lines of `words.out`: 116 people had to say twice what is more, *likely* or *probable*. What does this tell you about these two words?
3. **L3.** Turn these three wishes into sentences with EARS, and write down how you will check them: *The app must be safe. Guests should find their car easily. Rides must always be available.*
4. **L3.** Take a system that you know, and draw its first two pictures, on paper, in ten minutes. Show them to somebody who does not know it, and say nothing for one minute. What was the first question?
5. **L3.** `wishes.py` has only one question about *The app must be safe*. What is missing? Repair it. Then write a function that finds numbers without a unit, as in *within 5*.
6. **L3.** A day of waiting costs 2, and a mistake costs 100. Today, we would be wrong in 3 of 10 cases, and every day of thinking leaves 70 percent of the doubt. When should we decide? And when, if a mistake costs only 10?
7. **L3.** The e-mail hardly ever wins in our table. Find weights with which it does. Then two colleagues propose a letter with the points 1, 3, 5, and a phone call with the points 3, 2, 4. One of the two can never win, whatever the weights are. Which one, and why?
8. **L3.** Find at least five mistakes on this page:

   > **Database.** Status: done. On Tuesday, we talked about databases. PostgreSQL is modern and scales well. Everybody agreed. Rui will call the hosting company next week. *Update in March:* we now use SQLite for the tests.
9. **L3.** Think of a decision in your last project that would surprise a stranger. Write the page for it, in half an hour, and not in more.
10. **L4.** `drift.py` compares arrows. What does it overlook? Write a function for it.
11. **L4.** All seven write down their number first. Then they talk, and everybody moves half the way towards the mean of all seven. How much does each of them count, and how far apart do they seem to be? What has the paper *not* repaired?
12. **L4.** Somebody wants to write `Cents(250) * 2` in the crate `cents`. Build it, with an example that is tested. Money times money must still be forbidden, and the page shall prove it. What has to stand next to this proof?
13. **L4.** Let `honest.py` run over the README of a project of your own. Which of its lines are interesting, and which are not? And a riddle: our page says that 35 of its 36 blocks stand in a file, and one of the 35 is the block that says so. What would have happened if we had written 34?
14. **L5.** Which rejected page of Python is named by the most other pages? Use `logs.py`. What does this say about the value of a no?
15. **L5.** In the first year, 13 percent of all arrows are missing. If every year were like the first one, how many would be missing after seven years? In reality, it is 46 percent. Why is this less?
16. **L5.** Half a year later, the team of the map has found a better way to store the streets. The map needs 700 MB now, and not 9 GB. On page 5 stands: *Look again when the map needs less than 1 GB again.* Write page 12. Does the map come back?

### Answer sketches

1. (a) A decision record, under *Not chosen*. (b) A requirement. (c) The second picture, with the containers. (d) A design document, and best before anybody has begun. (e) No page at all. A good name says it, or the code itself.
2. Three: *a realistic possibility*, *probably* and *soon*. For example: *we will be finished by Friday, January 15, and I am about 60 percent sure of it. If the bank has not answered by Wednesday, it will be one week later.* And 23 of the 116 people chose the other word at the second time. For most people, the two mean the same, with 75 percent in the middle. So choose one of them, and stay with it.
3. For example: *While somebody is not signed in, the app shows him no ride of anybody.* A test asks as a stranger. *When the car is less than 100 metres away, the app shows its number and its colour.* We test it with ten guests at the station on a Friday evening. *If one computer fails, then orders work again within 60 seconds.* On every first Monday of the month, we turn one off. *Always* is no number. 99.9 percent means that it may be away for 43 minutes in a month.
4. Usually, it is one of these: *what is this box?* *What happens on this arrow?* *Where does the data lie?* Each of them is one of the four rules that somebody has forgotten.
5. The word *safe* is not on the list, so only the last question is left: *how will we see that it is done?* A list of words is never complete, and this is why the last question is the most important one. For the numbers, see `without_unit` in `exercises.py`.
6. The logarithm of 1/0.7 is 0.357. Then 100 · 0.3 · 0.357 / 2 is 5.35, its logarithm is 1.68, and 1.68 / 0.357 is **4.7 days**. With a mistake of 10, we get 0.535. This is less than 1, so its logarithm is negative, and the answer is: now.
7. For example 0, 5, 5: the e-mail has 40, the note 35 and the SMS 30. It wins in 6 of 66 ways. The phone call can never win. Look at the mean of SMS and e-mail: it is 3, 2.5 and 4.5, and so at least as good as the call in all three wishes. Whatever the weights are, at least one of the two is as good as the call. The letter can win, for example with 0, 2, 8.
8. The title is a topic, and not a decision. *Done* says neither yes nor no, and there is no date. We do not learn which problem there was. *Modern* and *scales well* are empty bottles. No other way is named, and nothing bad. What Rui does next week does not belong here. The update in March has changed an old page, although it is a new decision. And nobody knows when one should look again.
9. Give it to somebody who was not there, and count his questions. If he only asks *and why not simply …?*, one line under *Not chosen* is missing.
10. A room without any arrow, for example a new file that imports nothing and is not imported by anybody. And a room that is on the picture and that nobody has built. These are two sets again, see `rooms` in `exercises.py`. The words on the arrows cannot be compared at all. A person has to read them.
11. Each of them still counts one seventh, because the mean of what they say at the end is the mean of what they have written. The room is worth 7.0 people. But they seem to be only 50 percent as far apart as they really are, so the good feeling is just as wrong as before. This is why you keep the papers, and look at the first numbers, and not at the last ones.
12. `impl Mul<i64> for Cents`, with the example `assert_eq!(Cents(250) * 2, Cents(500));`. For the proof, take `compile_fail` with `Cents(250) * Cents(2)`. Next to it stands its twin that works, because otherwise a slip of the pen would be a proof, too.
13. Commands and short sketches do not stand in any file, and this is fine. Interesting are the lines with *like …, but it says …*. There, somebody has changed the code, and has forgotten the page. And the riddle: the program writes its result into the file \`honest.out\`. If it says 34 there, our block stands in a file, and then it is 35. So the 34 makes itself wrong, and the 35 makes itself right.
14. PEP 325, a proposal of 2003 that generators can be closed. Six other pages name it. It was rejected because PEP 342 brought nearly the same thing in a better form. So a no can be a step on the way. Whoever goes the last step reads what the others have tried.
15. After seven years, 61 percent would be missing. The arrows are not all alike. Some of them come and go all the time, and they are already gone after the first years. Others have been standing there from the beginning, and will stay.
16. Both answers are possible, but without a new page, none of them is. The first reason of page 5 is gone. The second one is not: the team of the map delivers on its own days, and it would cost weeks to move back. A good title would be *The map stays in its own house, for another reason*. This page takes the place of page 5, and at its end stands something new: look again when the two teams become one.

## Interview questions

- **L2. We have Git and good commit messages. Why do we also need decision records?** A commit explains one change. A decision often stands behind fifty changes, and nobody reads fifty messages. And a *no* has no commit at all. The record stands in one place, it names the ways that we did not take, and it says when we should look again.
- **L2. What is the difference between a functional and a quality requirement?** The first one says what the program does, for example that a guest can cancel a ride. The second one says how well: how fast, how safe, how often it may fail. For the second kind, I always ask for a number and for how many of a hundred, because otherwise nobody can check it.
- **L2. What belongs on the first page of a project?** What it is good for, in one sentence. How I start it, with commands that really work. Where I find more, and whom I can ask. If I need more than five minutes for it, something is standing there that belongs somewhere else.
- **L3. What is in a decision record, and when do you write one?** The decision as a title, a status with a date, the situation on that day, what we do, what we have not chosen, the good and the bad consequences, and when one should look again. I write one when it would be expensive to go back, when there was a real second way, or when I already know that somebody will ask.
- **L3. A record turns out to be wrong. Do you correct it?** No. It says what we knew on that day, and this has not become wrong. I write a new page, and it names the old one. In the old one, only the status changes, to *superseded by*. Pictures and guides are different. They must be right today, so there I correct everything.
- **L3. Explain the C4 model.** Four distances for the same system, like four maps. From far away: who uses it, and which other systems are there? Then the containers, which means everything that runs on its own or holds data. Then the components inside of one of them. The fourth one is the code, and I let the editor show it. Most conversations need only the first two.
- **L3. How do you recognise a good architecture picture?** A stranger understands it without me. It has a title, every box says what it does, and what it is made of, and every arrow has a direction and a verb. If the colours mean something, it says what. And there are fewer than a dozen boxes on it.
- **L3. Somebody says: *the system must be highly available*. What do you ask?** Which part of it? For whom, and at what time? How long may it be away at a stretch, and how long in a month? What does it cost us if it is away for an hour? With 99.9 percent, it is 43 minutes in a month. And I ask how we will notice that it has been away.
- **L3. What is the difference between a design document and a decision record?** The design document comes before the decision, and it wants an answer. It is longer, it has pictures and open questions, and many people write their remarks into it. The record comes at the end, and it holds the result on one page. For small decisions, the record is enough.
- **L3. How do you compare three technologies?** First I write down the wishes, and cross out whatever does not fulfil a *must*. Then I give points, and everybody writes down the weights alone. But I do not trust the sum. I look at how far the weights can move until somebody else wins. If the border is near, we have to talk about the wish behind it, and not about the technology.
- **L4. How do you keep documentation up to date?** I make as little of it as possible depend on people. Examples run as tests. Pictures come from one description, and a test compares it with the imports. A check looks whether the files still exist that a page names. What is left belongs to somebody, and in every change stands the question whether a page has to change with it. And I delete.
- **L4. How do you lead a design review?** The page goes out before, or we read it in silence at the beginning. Everybody writes his remarks before anybody speaks, and says which kind they are: a question, a wish or a stop. I speak last. I ask what the disaster would look like in one year. At the end, one person decides, and we write down who had another opinion.
- **L4. The team says that there is no time for documentation. What do you do?** I do not ask for more pages. I count the questions of one week, and what they cost. Half an hour for a page is worth it even if only every third one is ever read. Then we begin with the one question that everybody had to answer three times, and with a rule: whoever asks writes down the answer.
- **L4. An assistant has written ten decision records from your code. What do you do with them?** I read them as questions, and not as answers. It can see what has been built, but not why, so the reasons are invented, even if they sound good. I go to the people who were there, and ask them whether it was like this. What nobody can confirm does not go into the folder, or it is marked as a guess.
- **L4. How do you test an example that must not compile?** In Rust with `compile_fail`. But the test is green for every error, also for a slip of the pen, because the stable compiler does not compare the number of the error. So I put the same example next to it in a form that works, and only the forbidden thing is different.
- **L5. How do thirty teams decide quickly, and still not everybody differently?** I separate decisions that one can take back from those that one cannot. The first kind, every team makes alone. For the second kind, I like the advice process: everybody may decide, but he has to ask those whom it concerns and those who know something about it, and he writes down what they have said. A few rules that count for all of us stand on pages, with their reasons.
- **L5. You come to a system that is ten years old, and there is no documentation. What do you do first?** I draw the picture from far away, together with the people who are still there. My own questions are the list of what is missing, so I write them down in the first week. For every surprise, I ask who still knows the reason, and I do this at once, because people leave. From today on, every new decision gets a page. I do not try to describe the last ten years.
- **L5. Tell me about a decision that you would make differently today.** Here, nobody wants to hear that I was wrong. One wants to hear how I decide. So I tell what we knew on that day, which other way there was, what we did not know, and how we noticed it. Then I say what I look at since then. Whoever keeps a diary of his decisions has three good answers to this question.

## Further reading

- **L2.** [Words of Estimative Probability](https://www.cia.gov/resources/csi/static/Words-of-Estimative-Probability.pdf) by Sherman Kent, 1964. The story of the *serious possibility*, told by the man who wrote it.
- **L3.** [Documenting Architecture Decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) by Michael Nygard, 2011. Two pages, and everything about decision records comes from here.
- **L3.** [The C4 model](https://c4model.com/) by Simon Brown. All levels with examples, and the rules for good pictures. His book of the same name came out in 2026.
- **L3.** [Design Docs at Google](https://www.industrialempathy.com/posts/design-docs-at-google/) by Malte Ubl, 2020. How it is really done in a large company, and when one should leave it out.
- **L3.** [Architecture Decision Record](https://www.martinfowler.com/bliki/ArchitectureDecisionRecord.html) by Martin Fowler. Short, and with links to many forms.
- **L4.** [Diátaxis](https://www.diataxis.fr/start-here/) by Daniele Procida. If you write for people who use your program, begin here.
- **L4.** [How social influence can undermine the wisdom of crowd effect](https://doi.org/10.1073/pnas.1008636108) by Jan Lorenz, Heiko Rauhut, Frank Schweitzer and Dirk Helbing, 2011. The experiment from Zürich (found through PubMed).
- **L4.** [Programming as Theory Building](https://pages.cs.wisc.edu/~remzi/Naur.pdf) by Peter Naur, 1985. Why a program is more than its text. It is forty years old, and is being read again because of the assistants.
- **L4.** [Documentation quality](https://dora.dev/capabilities/documentation-quality/) by DORA. What teams with good pages do differently, from many years of questions to thousands of people.
- **L5.** [Scaling the Practice of Architecture, Conversationally](https://martinfowler.com/articles/scaling-architecture-conversationally.html) by Andrew Harmel-Law, 2021. The advice process, and everything that one needs for it.
- **L5.** [Death and succession among Finland’s nuclear waste experts](https://aip.brightspotcdn.com/PTO.v70.i10.48_1.online.pdf) by Vincent Ialenti, 2017. The story of Seppo, and what became of his knowledge.
- **L5.** [PEP 416](https://peps.python.org/pep-0416/) from 2012 and [PEP 814](https://peps.python.org/pep-0814/) from 2025, one after the other. The most beautiful example of a no that somebody has read.
- **For everybody.** [Century-old warnings against tsunamis dot Japan’s coastline](https://www.smithsonianmag.com/smart-news/century-old-warnings-against-tsunamis-dot-japans-coastline-180956448/) from the Smithsonian Magazine, 2015. With the text that is written on the stone.

The people of Aneyoshi who set up the stone knew that one day, nobody would be able to ask them any more. Surely they had quarrelled. Some of them wanted to stay at the water, near their boats. There must have been many reasons, and many evenings. Nothing of this stands on the stone. It only says what a stranger has to know who is standing there with a cart full of wood: what has happened, what we do, and what we get for it. This was enough for more than seventy years.

In the folder of Rides, there are eleven pages now. It was a good month for them. When somebody asks why the price is a whole number, nobody looks at the ceiling any more. And on Thursday, somebody asked *Clara* something, and she knew where it was written.

But a page does not build anything. On Monday, five wishes lie on the table, there are seven people, and three of them want to begin with the same one. Selim says that his part will be finished on Friday. *Probably*, he adds. In the next chapter, [5.12](12-working-as-a-software-team.md), we look at how a few good people become a team: how they work on the same code without getting into each other’s way, how they read what the others have written, and why *Friday* is nearly always wrong.

---

[Contents](../README.md) · [Part V](README.md) · [← 5.10 API design](10-api-design.md) · [5.12 Working as a software team →](12-working-as-a-software-team.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
