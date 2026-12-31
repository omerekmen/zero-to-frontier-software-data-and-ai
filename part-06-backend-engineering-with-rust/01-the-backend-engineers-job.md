# 6.1 The backend engineer’s job

[Contents](../README.md) · [Part VI](README.md) · [6.2 Async Rust →](02-async-rust.md) · [Code](code/)

In 1912, a restaurant without waiters opened in Manhattan. There was only a wall, and in the wall there were many little doors of glass. Behind every door stood something good: a sandwich, a salad, a piece of pie. You put a nickel into a slot and turned a knob, and a few seconds later the pie was yours. Nobody asked what you wanted, and nobody let you wait. The [Automat](https://www.smithsonianmag.com/history/meet-me-at-the-automat-47804151/) came from Philadelphia, and at its best time, the company behind it fed 800,000 people a day. Bankers and poor people sat at the same tables.

It looked as if a machine had made the pie. But let us look at it from the side.

![The guest does not wait, because the pie has been waiting for him. A guest stands in front of a wall with little doors, a nickel in his hand. Behind the wall, somebody fills the empty chambers, and farther back stands a big kitchen with a truck](images/1-1-the-guest-does-not-wait-because-the.png)

*A guest stands in front of a wall with little doors, a nickel in his hand. Behind the wall, somebody fills the empty chambers, and farther back stands a big kitchen with a truck*

Behind the wall stood people. The doors belonged to [drums that could turn](https://www.collectorsweekly.com/articles/coin-op-cuisine/), and somebody filled them from behind. As soon as a chamber was empty, a new piece of pie stood in it. It came from one big kitchen, and trucks brought it several times a day. So the wall was the smallest part of the house. The guest did not wait, because others had worked before he came.

This had its price. What nobody had bought could not stay overnight. It went to special shops, which sold it for less on the next day. Even the coffee had its hour. Whoever made it wrote down the time on a card, and [after twenty minutes](https://www.mentalfloss.com/article/29508/automatic-people-remembering-automat-restaurants), the rest was poured away.

Either the guest waits for the pie, or the pie waits for the guest. This whole chapter grows out of this one sentence.

It is a rainy evening, and Ana opens the app of Rides. Last week, a driver found her black umbrella, and now there is a button: *Bring it home, 7.20 euros*. She taps on it. Half a second later, she reads: *It is on its way.*

What has happened in this half second? Somebody had to find out who she is. Somebody had to look whether this umbrella is hers, and how far it is to her house. The bank had to promise the money. A courier had to be free. All of it had to be written down in such a way that not even a power cut can take it back. And in the same second, ten thousand other people wanted something, too.

“Where does all this happen?”, asks Clara. She has been at Rides for a few weeks, and she has only seen the pages in front.

“Behind the wall”, says Oscar. “Come, I will show you the house.”

He has one question that he asks at every door in this house: ***who is waiting, and for what?*** If Ana is waiting, it has to be quick. If nobody is waiting, it only has to be certain. And if one program is waiting for another one, while Ana is waiting for both, then somebody should go and look why.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea, see for yourself, what does she do all day | Say what runs behind an app, and why some of the work is done before the tap, and some of it after the answer |
| L2 | + The words, by hand, the life of a request, before, beside and after | Follow one tap through a server, measure where its time goes, and decide what Ana has to wait for |
| L3 | + Ten thousand at once, the workspace, a real one, in practice, guarantees and limits | Let many people share one way to the disk, cut a backend into crates, find your way in a strange one, and say how long it may be closed in a month |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.1 What an application is](../part-04-how-software-works/01-what-an-application-is.md) | Client, server, and what stands between them | L1 |
| [4.8 HTTP and the web](../part-04-how-software-works/08-http-and-the-web.md) | Methods, status codes and headers | L2 |
| [4.10 What a server is](../part-04-how-software-works/10-what-a-server-is.md) | One socket, and many guests at once | L2 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Structs, enums, `Result` and `?` | L2 |
| [5.10 API design](../part-05-software-design-and-construction/10-api-design.md) | Why it is good if two taps are one wish | L2 |
| [4.5 Concurrency](../part-04-how-software-works/05-concurrency.md) | Threads, a lock, and waiting for a signal | L3 |
| [5.8 Application architecture](../part-05-software-design-and-construction/08-application-architecture.md) | Who may know whom | L3 |

The neighbours of Rides (the bank, the map, the couriers) are not real in this chapter. Small programs play their parts, and they only take time. How long they take is made up, but of the right size. Everything inside our own house is real, and measured.

The programs were run with Rust 1.100.1 and Python 3.15.2 on Linux, on a virtual machine with two cores. The server needs no package of others. We have read the backend of crates.io as it was on December 28, 2026.

## [L1] The big idea

### Before, now, or after

Somebody wants a piece of pie. There are only three ways to give it to him.

| When is the work done? | Who is waiting? | At Rides, for example | What it costs |
| --- | --- | --- | --- |
| **Before.** The pie is ready when he comes | The work waits for Ana | The price already stands on the button | Some of it is thrown away, and some of it is too old |
| **Now.** Somebody makes it while he waits | Ana waits for the work | Is this umbrella really hers? | Her time |
| **After.** He gets a slip of paper, and the pie comes in the evening | Nobody | The letter to the courier, the mail to Ana | The slip must never get lost |

A backend is good when every piece of work stands in the right row. Beginners put everything into the second one, because this is how we write programs, one line after the other. Then Ana looks at a turning wheel, while somewhere a program is waiting for the mail server.

### What stands behind the wall?

The **front end** is what people see and touch. Part VII is about it. The **backend** is everything behind the wall: programs that run day and night, and the data that they look after. A **backend engineer** builds these programs, and she answers for them when they run.

![What stands behind the wall, and in which chapter we build it. Ana's phone stands in front of a wall. Behind it lie eight rooms: the door, the guard, the office, the archive, the open line, the quick shelf, the list for later, and the workshop. Each one carries the number of its chapter](images/1-2-what-stands-behind-the-wall-and-in.png)

*Ana's phone stands in front of a wall. Behind it lie eight rooms: the door, the guard, the office, the archive, the open line, the quick shelf, the list for later, and the workshop. Each one carries the number of its chapter*

Hardly anybody builds this whole house at once, and we will not do it, either. The numbers in the picture are the chapters in which we build every room. Today we build four of them, and we build them very small: a door, an office, an archive that does not forget, and a workshop. This is enough to follow Ana’s tap from her phone to the disk, and back.

### Five promises

Ana will never see this house. What does she expect from it?

| The promise | If nobody keeps it | More about it |
| --- | --- | --- |
| **It is right** | The button says 7.20 euros, and the bank takes 14.40 | [6.4](04-rest-and-grpc-apis-in-rust.md) to [6.6](06-data-access-in-rust.md), 6.15 |
| **It is in time** | The wheel turns for nine seconds, and she taps again | 6.2, [6.8](08-caching.md) |
| **Nothing gets lost** | She has read *It is on its way*, and at Rides nobody knows about it | [6.5](05-relational-databases-in-depth.md), 6.11, 6.12 |
| **It is only for her** | A stranger can see what she has lost, and where she lives | [6.9](09-authentication-and-authorization.md), 6.10 |
| **It is there tonight, and next year** | The server has stopped on Saturday, and the first person who notices it is Ana | 6.14 to 6.16 |

If a page looks wrong, everybody can see it. If one of these promises is broken, nobody sees it, until it hurts. This is the difficult side of this job. So a backend engineer spends much of her time on things that make the invisible visible: tests, logs and numbers.

## [L1] See for yourself: how many pies should be ready?

“If nobody should wait”, asks Clara, “why do we not simply put a hundred pies behind the glass?”

You can try it. The program `automat.py` plays the wall and the kitchen. Guests come by chance, about one in a minute. A new piece of pie needs ten minutes in the kitchen. Behind the glass, it stays good for twenty minutes, and then somebody throws it away. As soon as a door is empty, the kitchen begins with a new piece. *Ahead* says how many pieces are ready or on their way.

Make a guess before you start it. A piece needs ten minutes, and one guest comes in a minute. Are ten pieces enough?

```bash
python3.15 automat.py
```

```text
One guest in a minute. A new piece needs 10 minutes, and is good for 20.

ahead   of 100 guests wait   for so long   of 100 pieces thrown away
    0                  100      10.0 min                           0
    5                   97       5.2 min                           0
   10                   54       2.3 min                           0
   12                   30       1.8 min                           0
   15                    8       1.2 min                           0
   20                    0       0.7 min                           1
   25                    0       0.3 min                           5
   30                    0       0.0 min                          12
```

Ten pieces sound like enough. But more than half of the guests stand in front of an empty door. They do not come like a clock, once a minute. They come by chance, and in some minutes, three of them come together. You need a few pieces more for these minutes. With 15 pieces, only 8 of 100 guests wait. With 20, hardly anybody does. From there on, every further piece only fills the bin.

### Three doors

Now the same kitchen works for three different doors. At the first one, 6 guests come in an hour, at the second one 20, and at the third one 60.

![A busy door needs no waiting and no waste. A quiet door has to choose. Three doors, with 6, 20 and 60 guests in an hour. The more pieces are ready, the fewer guests wait, and the more pieces are thrown away. Only at the busiest door, both numbers can be small. Source: automat.out](images/1-3-a-busy-door-needs-no-waiting-and.png)

*Three doors, with 6, 20 and 60 guests in an hour. The more pieces are ready, the fewer guests wait, and the more pieces are thrown away. Only at the busiest door, both numbers can be small. Source: automat.out*

Look for a place where both lines are low. At the busy door, there is one: with 16 pieces ahead, 5 of 100 guests wait, and nothing is thrown away. At the quiet door, there is none. As long as few people wait, the bin is full.

What does it cost if at most one of 100 guests may find an empty door?

| Guests in an hour | Pieces ahead | Of 100 pieces, so many end in the bin |
| --- | --- | --- |
| 6 | 6 | 55 |
| 20 | 10 | 19 |
| 60 | 19 | 1 |
| 200 | 49 | 0 |
| 600 | 125 | 0 |

Nobody has made a mistake at the quiet door. Work that is done before only pays if somebody comes for it in time. This is why the front page of a newspaper is always ready, and why the list of *your* lost things is made when you ask for it.

Keep this picture in mind. In chapter [6.8](08-caching.md), it comes back under the name *cache*, and it will be the same two questions: how often does somebody ask, and how quickly does it get old?

## [L1] What does she do all day?

### One day

Clara sits next to Oscar for a day, and writes down what he does. The day is invented, but nothing in it is unusual.

| Time | What Oscar does |
| --- | --- |
| 9:00 | He looks at the numbers of the night. Between two and three o’clock, all answers were slow. In the same hour, a big copy of the data was made |
| 9:40 | He reads a change of Paula. It asks the bank before it asks whether the umbrella is Ana’s at all. He writes a question next to it |
| 10:30 | Fatma has a new wish: guests want to choose when the courier comes. They write down what happens if he comes too late |
| 11:30 | He writes a test that fails, and then forty lines of Rust |
| 14:00 | The table of lost things needs one more column. It has two million rows, and nobody may notice anything |
| 15:00 | The neighbour with the map will write his answers in another way from next month on. What of ours depends on them? |
| 16:00 | His change goes out, first to one server of ten. He looks at the numbers for a while. Then the other nine get it, too |
| 16:40 | He writes down for the colleagues of the night what is new, and what to do if it goes wrong |

Clara counts. New code was one line of eight.

### A whole year

Is this only Oscar? We can measure it. Whoever writes Rust gets packages from [crates.io](https://github.com/rust-lang/crates.io), and the people behind it work in public. We have read all changes of one year, from December 28, 2025, to December 28, 2026. 1,826 of them were made by programs, which mostly bring in new versions of packages. 2,264 were made by people, and 1,146 of these touched the backend.

![Nearly every second change also touches a test. Bars for nine parts of a real backend. Tests come first with 47 of 100 changes, then helper crates with 35, the doors with 29, work for later with 18, and the database with 14. Source: real/measure.out](images/1-4-nearly-every-second-change-also-touches-a.png)

*Bars for nine parts of a real backend. Tests come first with 47 of 100 changes, then helper crates with 35, the doors with 29, work for later with 18, and the database with 14. Source: real/measure.out*

A change can touch several parts, so the numbers add up to more than 100. The doors, where letters come in and answers go out, are what most people have in mind when they hear the word backend. They only come third. Nearly every second change touches a test. And more than every sixth one is about work that nobody waits for.

Be careful with such a picture. It is one house and one year, and the drawers are ours (you find them in `real/measure.py`). A young company looks different. But nobody builds only doors.

### Behind the wall, or on both sides?

In the [survey of Stack Overflow](https://survey.stackoverflow.co/2025/) in 2025, 14 percent of the developers called themselves back-end developers. 27 percent called themselves full-stack developers, and these work on both sides of the wall. So if you learn what stands behind it, you will not be alone there. Chapter [0.8](../part-00-orientation/08-roles-and-careers.md) describes the roles, and how people grow in them.

## [L2] Formal setup: the way of a request

Oscar draws the half second on a sheet of paper. He needs a few words for it.

| Word | What we mean by it |
| --- | --- |
| **Request**, **response** | The letter that a phone writes to us, and our answer |
| **Endpoint** | One kind of wish that the house understands, for example `POST /things/3/bring` |
| **Station** | One piece of work on the way of a request |
| **Latency** | The time from her tap until she sees the answer |
| **Server**, **worker** | The program that answers letters, and the program that does what is left for later. Both can be the same program, started in two ways |
| **Throughput** | How many requests are answered in a second |

### How long does Ana wait?

A station *s* takes the time *t(s)*. Before it can begin, some other stations have to be finished. We call them *N(s)*, the stations that it needs. If everything begins as early as possible, it is finished at the time *f(s)*:

```math
f(s) = t(s) + \max_{n \,\in\, N(s)} f(n)
```

If it needs nobody, the maximum is 0. Ana waits until the last station on her way is finished, the way back to her phone. So she does not wait for the sum of all stations. She waits for the longest chain of stations that need each other. It is called the **critical path**.

This says at once what can help, and what cannot:

- You can make a station faster that lies on the longest chain.
- You can take a station out of the chain, and do it before the tap, or after the answer.
- If you make a station faster that does not lie on it, Ana will not notice anything.

### Who can let her down?

Every neighbour gives an answer with some probability *p*. If the bank, the map and the couriers have nothing to do with each other, all of them answer with the probability

```math
P = p_{\text{bank}} \cdot p_{\text{map}} \cdot p_{\text{couriers}}
```

Three neighbours who answer 999 times out of 1,000 make a house that answers only 997 times. So every station before the answer costs twice. It takes time, and it can also be the reason that there is no answer at all.

### How many people are in the house?

If *λ* wishes come in every second, and each of them stays for *W* seconds, then on average *L* of them are inside:

```math
L = \lambda \cdot W
```

This is [Little’s law](https://doi.org/10.1287/opre.9.3.383). You have met it in chapter [5.12](../part-05-software-design-and-construction/12-working-as-a-software-team.md), there for the open tasks on a board. It holds for a server, too. In the evening, 10,000 wishes a second come to Rides. If each of them stays for 0.3 seconds, 3,000 are in the house at the same time. One day, the bank becomes slow, and needs three seconds. Now 30,000 are in the house. Nobody has sent a single wish more than before.

So a slow neighbour does not only make Ana wait. He fills our house with people who are waiting for him, until there is no room for anybody else. In this way, a healthy backend falls over because of somebody else.

### What is a tenth of a second worth?

In 2009, Google wrote about [an experiment](https://research.google/blog/speed-matters/). For some of its users, it held back every page with search results for a moment. With 400 milliseconds, these people made 0.44 percent fewer searches in the first three weeks, and 0.76 percent fewer in the next three. You would hardly see such a moment on a clock. But people felt it, and they did not get used to it.

This is why good teams decide how long somebody may wait *before* they write the first line. This is a **latency budget**. At Rides, it says: *She taps, and in 95 of 100 cases she sees the answer after half a second at most.* From now on, every station has to say what it takes out of this purse.

## [L2] Worked example by hand: half a second

“How long does it take now?”, asks Clara. Oscar looks into the first version of the program. It does twelve things, one line after the other. Next to each line he writes down how many milliseconds it needs.

| Station | Milliseconds | What it needs before |
| --- | --- | --- |
| The way in, from her phone to us | 40 |  |
| Who is she? | 2 | the way in |
| Find the umbrella | 3 | who she is |
| Is it hers? | 2 | the umbrella |
| The map: how far is it? | 120 | that it is hers |
| The bank: hold 7.20 euros | 250 | the price, so also the map |
| Is a courier free? | 90 | that it is hers |
| Write it down | 3 | the bank and the courier |
| A letter to the courier | 180 | that it is written down |
| A mail to Ana | 160 | that it is written down |
| The board in the office | 30 | that it is written down |
| The way back | 40 | that it is written down |

Together, this is 920 milliseconds. The purse has only 500. Now Oscar goes through the table, and at every line he asks his question.

### After: nobody is waiting

Who is waiting for the letter to the courier? The courier, but not Ana. Who is waiting for the mail? She will read it in the evening. For the board, nobody is waiting at all. So these three stations can come *after* the answer.

920 − 180 − 160 − 30 = **550 milliseconds**

### Beside: two who do not need each other

The bank needs the price, but it does not need the courier. And the courier does not care about the bank. In the program, one of them stands above the other, but only because we have to write one line after the other. If we ask both at the same time, only the slower one counts. We save the 90 milliseconds of the courier.

550 − 90 = **460 milliseconds**

### Before: she has already seen it

The bank waits for the price, and the price waits for the map. But the price already stood on the button when Ana tapped on it. So somebody must have asked the map before. We only have to keep what it has said.

460 − 120 = **340 milliseconds**

![The same work, and Ana waits 340 instead of 920 milliseconds. Four time lines of the same wish. In a row, Ana waits for 920 milliseconds. With the rest after the answer, it is 550, with bank and courier side by side 460, and with the map before the tap 340. Source: plan.out](images/1-5-the-same-work-and-ana-waits-340.png)

*Four time lines of the same wish. In a row, Ana waits for 920 milliseconds. With the rest after the answer, it is 550, with bank and courier side by side 460, and with the map before the tap 340. Source: plan.out*

No station has become faster, not by a single millisecond. We have only changed who waits for whom.

### What does it cost?

Nothing is free here. Every one of the three steps has its price:

| Step | What can go wrong now |
| --- | --- |
| **After** | Ana has read *It is on its way*, and the letter has not been written yet. If the server falls over in this moment, nobody may forget it. So it has to be stored before she gets her answer |
| **Beside** | The bank already holds her money, and then no courier is free. Somebody has to give it back |
| **Before** | She has seen a price, and has moved to another house since then. The pie has been standing behind the glass for too long |

The first price is the smallest one, and it brings the most. This is why you always begin with *after*.

### It also fails less often

In the first version, Ana needs six neighbours for her answer. Let us say that the bank gives an answer in 9,995 of 10,000 cases, the map, the couriers and the board in 999 of 1,000, and the two that send letters and mails in 995 of 1,000. Then the first version fails 13 times for 1,000 taps. In the last one, she only needs two of them, and it fails 1.5 times. The mail server can stand still for a whole morning, and she will not even notice it.

### What should we make faster now?

The longest chain of the last version is: way in, our house, bank, our house, way back. If the bank becomes twice as fast, Ana waits 125 milliseconds less. If the couriers become twice as fast, she waits exactly as long as before, because the bank is still not finished. And if Oscar works for a month until our own four stations need no time at all, she gets 10 milliseconds. Look at the chain before you make anything faster.

## [L2] Code: the life of a request

In the folder `rides/` stands a small backend that really works: eight crates, about 1,100 lines, and not a single package of others. We will look at it from outside first. In the folder `evening/` lies everything that Rides knows this evening, in three small files. The number at the end is the day.

```bash
cd rides
cp -r ../evening /tmp/evening
cargo run --release -- server /tmp/evening 8080 12
```

In a second window, you play Ana's phone:

```bash
curl -H 'authorization: Bearer ana-17' localhost:8080/things
curl -X POST -H 'authorization: Bearer ana-17' localhost:8080/things/3/bring
```

```text
[{"thing":3,"what":"black umbrella","home":"7.20 euros"}]
{"on its way":"black umbrella","home":"7.20 euros"}
```

### What goes over the line?

The program `talk.py` starts the same server, writes letters to it, and shows them as they are. This is João, who wants to know whether something of his was found:

```text
GET /things HTTP/1.1
host: localhost
authorization: Bearer joao-04
```

And Rides answers:

```text
HTTP/1.1 200 OK
content-type: application/json
content-length: 59
connection: close

[{"thing":4,"what":"a \"red\" wallet","home":"5.55 euros"}]
```

Every letter shows a **badge**. Today it is only a word, and everybody who has heard it can use it. Chapter [6.9](09-authentication-and-authorization.md) makes it safe.

### The office decides

What happens when Ana taps? This is the heart of the server, from the file `office.rs`:

```rust
    pub fn bring(&self, badge: &str, thing: Thing, watch: &Watch) -> Result<OnItsWay, No> {
        let account = watch.station("who", || self.accounts.who(badge));
        let account = account.ok_or(No::Stranger)?;
        let decided = watch.station("decide", || self.decide(account, thing))?;
        let (what, cents, ticket, first) = decided;
        let receipt = watch.station("store", || self.kept.wait(ticket))?;
        Ok(OnItsWay {
            what,
            cents,
            first,
            receipt,
        })
    }

    /// While somebody decides, nobody else can touch the shelf. So two taps never meet here.
    fn decide(&self, account: Account, thing: Thing) -> Result<(String, Cents, Ticket, bool), No> {
        let mut shelf = self.shelf();
        let lying = shelf
            .get_mut(&thing)
            .filter(|lying| self.is_hers(account, lying))
            .ok_or(No::Nothing)?;
        let (what, cents) = (lying.found.what.clone(), bring_home(account.metres));
        if let Some(ticket) = lying.on_its_way {
            return Ok((what, cents, ticket, false)); // she has tapped twice
        }
        let (Thing(n), Guest(g), Cents(c)) = (thing, account.guest, cents);
        let ticket = self.kept.put(&format!("bring {n} {g} {c} {what}"));
        lying.on_its_way = Some(ticket);
        Ok((what, cents, ticket, true))
    }
```

It asks four questions, and their order matters:

1. **Who is she?** If nobody has this badge, the way ends here.
2. **Is it hers?** If it belongs to João, she gets the same words as for a thing that does not exist: *nothing here*. Otherwise, she could try all the numbers, and learn who has lost something.
3. **Has she already tapped?** Then she gets the same answer once more, and nothing new happens. Two taps are one wish.
4. **Has the disk got it?** `put` only lays a line down. `wait` comes back when it really stands on the disk, and it brings a **receipt**. Without this receipt, nobody can build an `OnItsWay`, and so nobody can say yes too early.

There is one more thing, and it is easy to overlook. During `decide`, nobody else may touch the shelf, and this is right. But when does this lock end? It ends with the function `decide`, before the waiting begins. If Ana held the shelf while she waits for the disk, everybody else in the house would wait together with her.

### Somebody pulls the plug

```text
Ana                 GET /things            200  [{"thing":3,"what":"black umbrella","home":"7.20 euros"}]
Ana                 POST /things/3/bring   201  {"on its way":"black umbrella","home":"7.20 euros"}
Ana, once more      POST /things/3/bring   200  {"on its way":"black umbrella","home":"7.20 euros"}
Ana: João's wallet  POST /things/4/bring   404  {"error":"nothing here"}
Ana: no such thing  POST /things/99/bring  404  {"error":"nothing here"}
a stranger          GET /things            401  {"error":"who are you?"}

Somebody pulls the plug (kill -9), and a new server starts.

Ana, once more      POST /things/3/bring   200  {"on its way":"black umbrella","home":"7.20 euros"}
```

Look at the numbers in the third column. The first tap gets a 201, *created*. The second one gets a 200 with the same words, because nothing new has happened. And João’s wallet looks exactly like a thing that does not exist. Both are a 404, and from outside, nobody can tell one from the other.

The new server has never seen Ana. But in the file `day.log`, the last line says `bring 3 1 720 black umbrella`, and this is enough. A server that can be stopped at any moment and simply started again needs no goodbye. This idea is called [crash-only software](https://www.usenix.org/conference/hotos-ix/crash-only-software).

### Where does the time go?

Every station is measured, and the server writes one line for each letter. The numbers are millionths of a second:

```text
request=3 "POST" "/things/3/bring" status=201 read=3 who=0 decide=2 store=559 answer=13
```

One letter says little. This was the first one that had to be stored, and on our computer, the first one is slower than the others. So the program `life.py` lets Ana tap 5,000 times, for 5,000 different things. In its table, typical means that half of the letters were quicker than this:

```text
station   what happens                                 typical    1 of 100 needs more than
read      read the letter                                 1 µs                   3 µs
who       who is she?                                     0 µs                   0 µs
decide    is it hers? what does it cost? is it free?      1 µs                   1 µs
store     wait until the disk has it                     88 µs                 253 µs
answer    write the answer                               11 µs                  31 µs

inside the house, all together 101 µs
and for a phone on the same table 191 µs
```

![Inside our house, she waits for the disk. One bar for the time in our house: 88 of 101 millionths of a second belong to the disk. Below it, the time that a phone on the same computer sees, 191 millionths. Source: life.out](images/1-6-inside-our-house-she-waits-for-the.png)

*One bar for the time in our house: 88 of 101 millionths of a second belong to the disk. Below it, the time that a phone on the same computer sees, 191 millionths. Source: life.out*

The thinking, on which we have worked so carefully, takes about one millionth of a second. Nearly everything else is waiting for the disk. And even all of this together is nothing against the 330 milliseconds that Ana spends on the way and at the bank. If we drew her whole wish in the size of this picture, it would be more than 1,600 times as wide.

On his sheet of paper, Oscar had written down 10 milliseconds for our own four stations. It was a guess, and it was a hundred times too much. Here, everything lies in the memory of one computer. As soon as a database moves in (chapter [6.5](05-relational-databases-in-depth.md)), it will be a few milliseconds again. In both cases, it helps to measure before you believe.

## [L2] Code: before, beside, and after

The small server has no bank and no couriers yet. The program `half_second.rs` plays them. Every neighbour is a **stand-in**, who does nothing but take his time.

### Beside

This is the last one of Oscar’s four versions. The price is already known, and two neighbours are asked at the same time:

```rust
fn price_is_known(city: &City, kept: &Kept, price: Cents) -> Result<Receipt, No> {
    let (money, courier) = thread::scope(|s| {
        let money = s.spawn(|| city.hold(price));
        let courier = city.a_free_courier();
        (money.join().expect("the bank is fine"), courier)
    });
    if !courier {
        city.give_back(money); // this is what it costs to ask both at once
        return Err(No::Courier);
    }
    Ok(city.write_it_down(kept)?)
}
```

`s.spawn` gives the bank to a second thread. In the meantime, the first one asks for a courier. `thread::scope` lets nobody go on before both have come back.

The line with `give_back` is easy to forget. In the first version, the courier was asked after the bank, too, and also there, somebody had to give the money back. This is why the money that the bank holds has a type of its own, `Hold`, with the word `#[must_use]` above it. If somebody never touches it again, the compiler warns him.

```bash
cargo run --release -p rides --example half_second -- /tmp/half.log
```

```text
4 the distance before the tap: yes after 338 ms, and everything is done after 668 ms
way in                    40 ms  ##
who, what, is it hers?     7 ms    #
a free courier?           90 ms    #####
bank: hold the money     250 ms    #############
write it down              0 ms                 #
way back                  40 ms                 ##
letter to the courier    180 ms                 #########
mail to Ana              160 ms                          ########
board of the office       30 ms                                  #
```

The four versions need 918, 548, 458 and 338 milliseconds. On the sheet of paper, it was 920, 550, 460 and 340. The two that are missing belong to the disk. Oscar had given it three milliseconds, and it needs far less than one.

Then the program plays the same tap once more, and this time no courier is free:

```text
4 again, but no courier is free: sorry after 587 ms, and everything is done after 587 ms
way in                    40 ms  ##
who, what, is it hers?     7 ms    #
a free courier?           90 ms    #####
bank: hold the money     250 ms    #############
bank: give it back       250 ms                 ############
way back                  40 ms                             ##
```

Here, something is still not as it should be. Ask Oscar’s question at the fifth line. You will repair it in exercise 8.

### After

Who writes the letter to the courier? In our small backend, this is not the job of the server. Somebody else does it, the **worker**. It reads the same file `day.log` that the server writes, and it goes on where it stopped the last time. Its place stands in a file of its own.

```bash
cargo run --release -- worker /tmp/evening
```

It says `done=1`, and in the file `mails.txt` stands a new letter:

```text
To the courier: please bring thing 3 (black umbrella) to guest 1
```

This is the end of the worker, from `worker.rs`:

```rust
    let jobs: Vec<String> = new[..whole].lines().filter_map(mail).collect();
    if !jobs.is_empty() {
        let mut post = OpenOptions::new()
            .create(true)
            .append(true)
            .open(folder.join("mails.txt"))?;
        post.write_all((jobs.join("\n") + "\n").as_bytes())?;
        post.sync_data()?;
    }
    let fresh = folder.join("worker.place.new");
    let mut file = File::create(&fresh)?;
    writeln!(file, "{}", begin + whole as u64)?;
    file.sync_all()?;
    fs::rename(&fresh, &place)?; // the old place, or the new one, and nothing in between
    Ok(jobs.len())
```

First it writes the letters, and then its new place. Why not the other way round? For this question, there is a simple exercise that you will do again and again in this part. Put your finger on every line, and ask: *what if it stops exactly here?*

| The worker falls over | What the next one does |
| --- | --- |
| before the letters are written | It begins at the old place, and writes them. Nothing has happened |
| after the letters, and before the new place | It begins at the old place, and writes them once more. The courier gets his letter **twice** |
| after the new place | It goes on with the next lines |

If the place came first, there would be a moment in which the place is new, and the letters do not exist. The courier would **never** get his letter, and no log in the world would say so. Twice is annoying. Never is a broken promise. And if every letter carries the number of the thing, the courier sees at once that he has already read it. This idea is so important that two whole chapters belong to it, 6.11 and 6.12.

### Before

The price on the button was made when Ana opened her list. The server keeps nothing of it. When she taps, it works out the price again, from the same numbers. This is cheap, because the way to her house is already known. If it had to ask the map again, it would keep the answer, and next to it the time, like the people who made the coffee: *asked at 19:04, good for twenty minutes*. A pie without a time on it is a pie that nobody dares to throw away.

## [L3] Ten thousand people in the same second

Until now, Ana was alone in the house. But on a rainy evening, ten thousand people tap in the same moment. What happens at the disk?

### Everybody drives alone

One trip to the disk takes about a tenth of a millisecond here. `sync_data` only comes back when the line is really stored, and no program can make this way shorter. If everybody drives alone, one after the other, the last of ten thousand people waits for 9,999 trips of others.

### One truck for all

Nobody brought a single piece of pie from the big kitchen to the Automat. They came with a truck, and it was full. We can do the same. Whoever wants to store a line puts it into the yard, where the truck is loaded. If nobody is driving, he drives himself, and he takes along everything that lies there, also the lines of the others. If the truck is away, he waits until it comes back.

This is the whole truck, from the crate `kept`:

```rust
    pub fn wait(&self, ticket: Ticket) -> Result<Receipt, Broken> {
        let mut yard = self.yard();
        loop {
            if ticket.0 <= yard.stored {
                return Ok(Receipt(()));
            }
            if yard.broken {
                return Err(Broken);
            }
            if yard.away {
                yard = self.back.wait(yard).expect(CALM);
                continue;
            }
            yard.away = true;
            yard.trips += 1;
            let load = std::mem::take(&mut yard.lines);
            let last = yard.put;
            drop(yard); // while the truck is away, others can put something here
            let there = (&self.file)
                .write_all(&load)
                .and_then(|()| self.file.sync_data());
            yard = self.yard();
            yard.away = false;
            match there {
                Ok(()) => yard.stored = last,
                Err(_) => yard.broken = true,
            }
            self.back.notify_all();
        }
    }
```

- **Every line has a number.** The first one is number 1. `stored` says up to which number everything has arrived. So a glance is enough to know whether my line is among them.
- **`drop(yard)` is the most important line.** It opens the gate of the yard before the truck leaves. While it is away, others can load. We have also tried it with a gate that stays closed. Then ten thousand people need about 8,000 trips instead of 155, and all tests stay green.
- **`notify_all` calls everybody.** The truck is back, and each of them looks at his number again.
- **Nobody is a driver by profession.** Whoever comes first and finds the truck at home drives. So there is no program in the background that can fall over.
- **If the disk says no, nobody gets a receipt any more.** After such a mistake, it is [hard to say](https://www.usenix.org/conference/atc20/presentation/rebello) what stands in the file. An honest archive closes its door then, and waits for a new beginning.

Databases do the same, and call it **group commit**. We will meet it again in chapter [6.5](05-relational-databases-in-depth.md).

### What does it bring?

```bash
cargo run --release -p kept --example truck -- /tmp/truck.log
```

```text
          everybody drives alone     one truck for all          nobody drives
people    trips   the last waits     trips   the last waits     the last waits
     1        1           0.1 ms         1           0.2 ms             0.0 ms
    10       10           1.1 ms         2           0.4 ms             0.1 ms
   100      100          10.6 ms         2           2.6 ms             1.4 ms
  1000     1000         112.3 ms        73          40.1 ms            27.7 ms
 10000    10000        1376.7 ms       155         490.0 ms           371.8 ms
```

![Ten lines need two trips to the disk instead of ten. Above: ten people need ten trips if everybody drives alone, and two trips if they share a truck. Below: with 10,000 people, the last one waits for 1,377, 490, or, if nobody stores anything, still 372 milliseconds. Source: rides/truck.out](images/1-7-ten-lines-need-two-trips-to-the.png)

*Above: ten people need ten trips if everybody drives alone, and two trips if they share a truck. Below: with 10,000 people, the last one waits for 1,377, 490, or, if nobody stores anything, still 372 milliseconds. Source: rides/truck.out*

Ten people need two trips. The first one drives with his own line only, and while he is away, the other nine load the truck. With a hundred people, the last one waits for 2.6 milliseconds instead of 10.6. With ten thousand, it is half a second instead of nearly one and a half. And the more people come, the more of them share a trip. This is a rare and beautiful thing: a queue that moves faster the longer it is.

### And now look at the last column

There, nobody stores anything. Ten thousand threads are woken up, they do nothing at all, and they go home. The last one is finished after 0.37 seconds.

So most of the half second has nothing to do with the disk any more. It is the crowd itself. Our server gives every phone a thread of its own, and a computer with two cores needs a long time until ten thousand threads have had their turn. When you remove one queue, you find the next one behind it. And this one, we cannot repair with a truck.

## [L3] A workspace for services

Our backend is one program. Why does it consist of eight crates?

### One folder, eight crates

A **workspace** is a folder with several crates that belong together. They have one `Cargo.lock`, so all of them use the same versions of other packages, and they share one folder for the compiler. This is the root of ours:

```toml
[workspace]
members = ["crates/*"]
default-members = ["crates/rides"]
resolver = "3"

[workspace.package]
version = "0.1.0"
edition = "2024"
rust-version = "1.100"
license = "MIT"
publish = false

# Every part is written down once, here. The parts only say whom they need.
[workspace.dependencies]
accounts = { path = "crates/accounts" }
door = { path = "crates/door" }
kept = { path = "crates/kept" }
things = { path = "crates/things" }
trips = { path = "crates/trips" }
watch = { path = "crates/watch" }
words = { path = "crates/words" }

[workspace.lints.rust]
missing_docs = "warn"
unsafe_code = "forbid"

[workspace.lints.clippy]
unwrap_used = "warn" # a server that stops because of one letter is no server
```

The first lines say what belongs to it: every folder in `crates/`. `default-members` says which crate is meant if you name none, so a simple `cargo run` starts `rides`. And `resolver` says how cargo chooses the versions of packages. Normally, it follows from the `edition` of the package. But the root has no package of its own, so it has to say it here.

Three things stand here only once, for all of them: what a crate of ours looks like (`workspace.package`), where the parts lie (`workspace.dependencies`), and what we do not want to see in our code (`workspace.lints`). The file of a single crate becomes short. This is all of `trips`:

```toml
[package]
name = "trips"
description = "Who has booked which ride?"
version.workspace = true
edition.workspace = true
rust-version.workspace = true
license.workspace = true
publish.workspace = true

[dependencies]
words.workspace = true

[lints]
workspace = true
```

The line under `[dependencies]` is the interesting one. It says whom `trips` may know: the common words, and nobody else.

### Who may know whom?

![One crate knows everybody, and four know nobody. Eight crates and their arrows. rides stands on top and knows all the others. accounts, trips and things only know words. words, door, kept and watch know nobody](images/1-8-one-crate-knows-everybody-and-four-know.png)

*Eight crates and their arrows. rides stands on top and knows all the others. accounts, trips and things only know words. words, door, kept and watch know nobody*

In the lowest row stand four crates that know nobody. `words` holds the common words, such as `Guest` and `Cents`. `door`, `kept` and `watch` do not even know that Rides exists. You could take them into another program tomorrow. In the middle stand three rules of the house, and none of them knows the others. Only `rides` knows everybody. It says how the house fits together.

You know this drawing from chapter [5.8](../part-05-software-design-and-construction/08-application-architecture.md). There, every ring became a crate of its own, and the compiler looked after the arrows. A whole backend is built in the same way. It only has more rooms.

### Three mistakes that nobody can make

The program `walls.py` copies the workspace, makes a mistake, and asks the compiler. It does this three times.

**The words want to know the things.** Then both would need each other, and it would be a circle:

```text
error: cyclic package dependency: package `words v0.1.0 (.../crates/words)` depends on itself. Cycle:
package `words v0.1.0 (.../crates/words)`
    ... which satisfies path dependency `words` (locked to 0.1.0) of package `things v0.1.0 (.../crates/things)`
    ... which satisfies path dependency `things` (locked to 0.1.0) of package `words v0.1.0 (.../crates/words)`
    ... which satisfies path dependency `words` (locked to 0.1.0) of package `accounts v0.1.0 (.../crates/accounts)`
```

Between two modules of one crate, Rust allows such a circle. Between two crates, it does not. So whoever cuts a program into crates cannot tie a knot between them any more.

**The things look into the accounts.** Nobody has written it into their `Cargo.toml`:

```text
error[E0432]: unresolved import `accounts`
 --> crates/things/src/lib.rs:5:5
  |
5 | use accounts::Accounts;
  |     ^^^^^^^^ use of unresolved module or unlinked crate `accounts`
```

Of course, somebody can add this line. But then it stands in a file that hardly ever changes, and whoever reads the change will ask why.

**The office writes its own receipt.** The disk is slow today, and somebody wants to say yes a little earlier:

```text
error[E0423]: cannot initialize a tuple struct which contains private fields
   --> crates/rides/src/office.rs:117:23
    |
117 |         let receipt = Receipt(());
    |                       ^^^^^^^
    |
    = note: a struct named `Receipt` exists in another namespace
note: constructor is not visible here due to private fields
   --> crates/kept/src/lib.rs:28:20
    |
 28 | pub struct Receipt(());
    |                    ^^ private field
```

The promise *nothing gets lost* does not stand in a document that somebody has to remember. It stands in a type.

### Walls also save time

If you change a crate, the compiler has to build it again, and every crate that knows it. All others stay as they are:

| A change in | is a reason to build again |
| --- | --- |
| `rides` | 1 of 8 crates |
| `accounts`, `trips`, `things`, `door`, `kept` or `watch` | 2 of 8: itself, and `rides` |
| `words` | 5 of 8: itself, `accounts`, `trips`, `things`, and `rides` |

In our small house, nobody feels this. In a big one, it decides whether you wait for seconds or for minutes after every change. It also shows where you should be careful. Whatever stands in `words` is known to half of the house. So put very little into it, and only things that hardly ever change.

### One program, two jobs

The crate `rides` becomes a single program that can be started in two ways. This is from `main.rs`:

```rust
        ["server", folder, port, day] => {
            let office = Office::open(Path::new(folder), Day(day.parse()?))?;
            let door = TcpListener::bind(("127.0.0.1", port.parse()?))?;
            println!("open at {}", door.local_addr()?);
            server::serve(&office, &door);
            Ok(())
        }
        ["worker", folder] => loop {
            let done = worker::once(Path::new(folder))?;
```

Why not two programs? Both have to understand the same file. If they are built together, they always speak the same language. And why do we start it twice? If the worker chokes on a strange letter, Ana should still get her answer. So they share the code, but not their fate.

### When is a new crate worth it?

Eight crates for 1,100 lines are too many. We have built them so that you can see the walls. In a real project, begin with one crate and good modules. A new crate is worth it if one of these sentences is true:

- Another program needs this part, too.
- It should not know the rest, and people forget this again and again.
- It is changed rarely, takes long to build, and everybody waits for it.
- It has tests of its own that need nothing of the rest.

## [L3] A real one: the house behind `cargo publish`

An umbrella is a small thing. Do big houses work like this, too? Let us go into one. Whoever writes a Rust package for others sends it to crates.io with `cargo publish`. The [code](https://github.com/rust-lang/crates.io) of this backend is public, and so is a [description of the whole house](https://github.com/rust-lang/crates.io/blob/18ce7c5c148b2719a4818378d3dc9ae680a829c0/docs/ARCHITECTURE.md). We have read both as they were on December 28, 2026.

We do not have to learn everything in it. We only ask Oscar’s question.

| When | What happens there | Who is waiting? |
| --- | --- | --- |
| **Before** | The files that `cargo` needs lie ready on computers in many countries, a so-called CDN. A normal download never comes to the backend at all | The file waits for you |
| **Now** | Who are you? Does this package belong to you? Is the file in order? Then it is stored, and written into the database | You |
| **After** | The new version is written into the list that every `cargo` reads. Mails are sent. The README becomes a page. A program looks whether the name is dangerously similar to a well-known one | Nobody |

We have counted in the [file that does it](https://github.com/rust-lang/crates.io/blob/18ce7c5c148b2719a4818378d3dc9ae680a829c0/src/controllers/krate/publish.rs). If you publish a new package with a README, up to eleven jobs are put aside, and only then you get your answer.

### A piece of work that has moved

Once, this server counted every download itself. For this, every download had to come to it first. It was only one small line in the database, but somebody waited for it. When the database was slow, the downloads stood in a queue behind it, although they needed nothing from it but this one line. Sometimes, somebody on duty had to be called.

Today, a download goes past the backend. The numbers are counted later, from the lists that the other computers write. So the number on the page of a package is always a little old. Nobody waits for it, and a slow database can no longer hold up a download.

Perhaps this is the most valuable kind of change that a backend engineer can make. She has not made anything faster. She has seen that somebody was waiting for something that he did not need.

### How big is it?

```bash
python3.15 real/measure.py
```

```text
   88,916  lines of Rust
       29  crates of its own
      876  packages of others and its own
       66  wishes that it knows
       35  kinds of work for later
       35  tables
      301  changes of the tables so far
    1,528  tests

The main crate needs 25 of the 28 others.
14 of these 28 need none of the others.
```

The shape is the one that you know. One crate in the middle knows nearly everybody, and half of the others know nobody. It is a single program, too, and it is started in two ways, as `crates-io server` and as `crates-io background-worker`. And next to 66 kinds of wishes stand 35 kinds of work that nobody waits for.

### How to find your way in a strange house

On your first day in a new team, you will stand in front of such a house. Do not begin in the cellar, and do not read everything. Take one wish, and follow it.

1. Look for the list of all wishes. Here, it stands in `src/router.rs`. Choose one that you understand.
2. Follow it from the door to the disk, and write down every station, like Oscar.
3. Look for the place where work is put aside. Here, the word is `enqueue`. What happens after the answer?
4. Read a test for this wish. It shows you a real letter, and the answer that somebody wanted.
5. Ask a colleague only then. Your questions will be much better.

After one afternoon, you know one way through the house. This is worth more than a short look into every room.

## [L3] In practice

### Eight questions before the first line

Oscar has a card on his desk. Whenever a new wish comes, he goes through it, and mostly this takes ten minutes.

| The question | For Ana’s tap |
| --- | --- |
| Who is waiting, and for what? | Ana, for one sentence: *It is on its way* |
| How long may it take? | Half a second, in 95 of 100 cases |
| What has to be true before we say yes? | It is hers, the money is held, a courier is free, and it is stored |
| What can come later? | The letter, the mail, and the board |
| What do we already know? | The price. It stands on the button |
| What happens if she taps twice? | She gets the same answer, and nothing new happens |
| What if it stops exactly here? | Asked at every line. After a crash, a letter may be written twice, but it is always written |
| Who notices it at night if it goes wrong? | One line for every letter, and somebody who counts these lines |

### The page is only polite

The page shows Ana nothing but her own things. Do we still have to check behind the wall whether the umbrella is hers? Always. The page runs on her phone, and whoever holds the phone can change it. You have done this yourself a few minutes ago: with `curl`, you wrote to the server without any page. What the page checks is a kindness for people who have made a mistake. What the house checks is the rule.

### How long may the house be closed?

Every house is closed sometimes. For a month, the numbers look like this:

| It is open for | It may be closed in a month for |
| --- | --- |
| 99 percent of the time | 7 hours and 18 minutes |
| 99.9 percent | 43.8 minutes |
| 99.99 percent | 4.4 minutes |

Maya decides what Rides does, and she wants to hear 100. In its [book about running big systems](https://sre.google/sre-book/embracing-risk/), Google says why this is a bad idea: “100% is probably never the right reliability target.” Between Ana and us, there is also her phone, and the network in her train. She cannot tell our last tenth of a minute from theirs. But for us, every further nine costs new computers, and people who are awake at night.

So you choose a number, and then something nice happens. With 99.9 percent, you have 43.8 minutes in a month that you may *spend*, on new versions, on trying something out, and on mistakes. This is an **error budget**. As long as there is something in it, the team may be brave. When it is empty, everybody works on calm.

And do not forget the neighbours. If the bank is there for 99.95 percent of the time, and Ana needs it for her answer, we cannot promise her 99.99.

### What goes wrong

| What you see | What has happened | What helps |
| --- | --- | --- |
| All answers are slow, and our computer has nothing to do | It waits for a neighbour | One number for every station in the log, and a limit for every waiting (chapter 8.11) |
| Only the mail server is down, and Ana gets an error | Somebody waits for it before the answer | Put it behind the answer |
| The courier comes twice | The first answer was late, so the phone asked once more | Two taps are one wish (chapters [5.10](../part-05-software-design-and-construction/10-api-design.md) and 6.12) |
| It said yes, and in the morning nobody knows about it | It was told first, and then stored | A receipt from the disk |
| On Monday it works, on Friday evening it does not | Ten times as many people, and one place where all of them wait | Look for the queue, and not for the slow line |
| The new server writes something that the old worker cannot read | Both were not renewed in the same second | The reader must be able to live with the old and with the new (chapter 6.12) |

## [L3] Guarantees and limits

What can Ana really rely on, if she only had our small house?

| It promises | Because | It does not hold if |
| --- | --- | --- |
| If she has read *It is on its way*, it is stored | There is no answer without a receipt, and no receipt without `sync_data` | the disk itself breaks. There is only one (chapter 8.4) |
| Twenty taps are one wish | Only one can decide at a time, and a test taps twenty times at once | two servers work on the same folder. Each of them has a shelf of its own in its memory |
| The courier gets every letter at least once | First the letter, and then the new place | somebody deletes the file |
| A stranger cannot find out what others have lost | The same answer for *not yours* and for *does not exist* | she steals a badge (chapter [6.9](09-authentication-and-authorization.md)) |
| A strange letter does not stop the server | At most 8,192 bytes, at most five seconds of silence, and no `unwrap` | many strangers come at once, and each of them sends one sign every four seconds. They hold their threads for hours (chapters 6.2 and 6.10) |

The second line is the most important one. Our house stands on one computer, and it decides in its memory. We have started it twice. Both servers said yes to Ana, and two couriers were on their way with one umbrella. This is the reason why nearly every backend gives its memory away, to a database that all servers share. Chapter [6.5](05-relational-databases-in-depth.md) does this.

### What our tests do not prove

The program `talk.py` pulls the plug with `kill -9`, and nothing gets lost. This sounds like a proof, but it is a weak one. Only our program dies. The operating system lives on, and a moment later, it writes to the disk what it already has in its hands. We have tried it: all tests stay green, also this one, if we forget `sync_data`. Only a real power cut would show it. A person who reads the code can see it, too, and this is one of the reasons why people read each other’s code.

We have also left out a lot: the bank, a database, an encrypted line, and more than one computer. The whole part is about these things. But the four rooms stay where they are.

## Summary

- Either the guest waits for the pie, or the pie waits for the guest. So ask at every door: ***who is waiting, and for what?***
- Behind the wall, somebody keeps five promises: it is right, it is in time, nothing gets lost, it is only for her, and it is there tonight and next year.
- Every piece of work can be done before, now, or after. *Before* costs waste, and the pie can be too old. *Now* costs her time. *After* needs a slip of paper that nobody ever loses.
- What is done before only pays if somebody comes for it in time. A busy door can do this, and a quiet one cannot.
- Ana does not wait for the sum of all stations. She waits for the longest chain. Look at it before you make anything faster.
- Every neighbour who stands before the answer costs time, and he can also be the reason that there is no answer.
- First stored, then told. And after a crash: better twice than never.
- In our own house, thinking took one millionth of a second, and waiting for the disk 88.
- Many people can share one way. With a truck, ten thousand lines needed 155 trips. And when one queue is gone, you see the next one.
- In a workspace, the compiler knows who may know whom. A promise can stand in a type.
- A big backend has the same shape as our small one: one program with two jobs, one crate that knows nearly everybody, and many that know nobody.
- 99.9 percent means 43.8 minutes in a month. Choose a number, and then spend it.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Backend** | Everything behind the wall: programs that run day and night, and their data |
| **Endpoint** | One kind of wish that the house understands |
| **Latency** and **throughput** | How long one wish takes, and how many are done in a second |
| **Critical path** | The longest chain of stations that need each other |
| **Latency budget** | How long somebody may wait, decided before the first line |
| **Server** and **worker** | One answers people who wait, the other one does what nobody waits for |
| **Stand-in** | Something that plays a neighbour, so that we can try things out |
| **Receipt** | Proof that something is stored. Only the archive can write one |
| **Idempotent** | Two taps are one wish |
| **Crash-only software** | It can stop at any moment, and it simply starts again |
| **Group commit** | Many people share one way to the disk |
| **Little’s law** | In the house = coming in per second · seconds for each of them |
| **Workspace** | Several crates in one folder, with one `Cargo.lock` |
| **CDN** | Computers in many countries that keep ready what everybody asks for (chapter 8.3) |
| **Error budget** | The minutes that you may be closed, and may spend |

## Exercises

1. **L1.** Before, now, or after? And who is waiting? (a) The price on the button. (b) Does this badge exist? (c) The bill of the month for the tax office. (d) A small copy of the photo of the umbrella. (e) The list of all cities in which Rides drives. (f) Is somebody already on his way with this umbrella?
2. **L1.** At a door with 60 guests in an hour, at most 5 of 100 may wait. How many pieces do you keep ahead? Then a rainy day comes, with 10 guests in an hour, and nobody tells the kitchen. What happens?
3. **L1.** Which of the five promises is broken? (a) After a power cut, nobody knows about Ana’s wish. (b) Her answer comes after nine seconds. (c) João can read where Ana lives. (d) The bank takes the money twice. (e) Since Saturday, no mail has gone out, and nobody has noticed it.
4. **L1.** Open a page that you use every day, together with the developer tools of your browser (chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md)). Which answer took the longest? What could it have been waiting for?
5. **L2.** João writes *I have left my wallet in a car*, and sends a photo. The stations in milliseconds: way in 40, who is he 2, which ride was it 4, is it on the shelf 3, write it down 3, ask the phone of the driver 300 (it answers in 97 of 100 cases), make the photo small 220, a mail to João 160 (995 of 1,000), way back 40. How long does he wait if everything stands in a row? What does he really need for his answer? How long does he wait then, and how often does it fail before and after?
6. **L2.** The bank offers a new door that needs only 60 milliseconds. How long does Ana wait now in version 4? And with a bank that needs 10?
7. **L2.** In version 4, the bank answers in 9,995 of 10,000 cases, and the couriers in 999 of 1,000. Somebody says: *If no answer comes, let us simply ask once more.* How often does it fail then? What does the bank have to understand before you may do this?
8. **L2.** If no courier is free, Ana only hears *sorry* after 587 milliseconds. Who is waiting for *give it back*? Repair it. What has to be stored before she gets her answer?
9. **L2.** Somebody changes three things, one after the other. (a) The office only remembers a tap after it has been stored. (b) The worker first writes its new place, and then the letters. (c) The first tap gets a 200, too. Which tests become red? Guess first, and then try it.
10. **L2.** 10,000 wishes come in a second, and each of them stays for 0.34 seconds. How many are in the house? Then the bank needs 3 seconds instead of 0.25. How many are there now? There is only room for 5,000. What do you do with the others?
11. **L3.** Keep the gate of the yard closed. For this, take two lines out of `wait`: `drop(yard)`, and the one that opens the yard again when the truck is back. What do the tests say? What does the example `truck` say?
12. **L3.** Every night at three, the server is closed for five minutes, because a new version comes. How many percent is this? You have promised 99.9. What do you do?
13. **L3.** Take `sync_data` out of `kept`. Which tests become red? Then start two servers on the same folder, and tap once at each of them. What have you learned about tests?
14. **L3.** Rides gets a real bank. Where does the crate `bank` stand in our drawing, and whom may it know? Where do you put the trait that says what a bank can do?
15. **L3.** A stranger writes his letter very slowly, one sign every four seconds. Our server reads at most 8,192 signs, and allows five seconds of silence. How long does he hold his thread? Which limit is missing?
16. **L3.** Follow one wish through the code of crates.io: somebody takes back a version of his package (the word for it is *yank*). What is asked at the door? What is written down? What comes after the answer? And what happens if he says it twice?

### Answer sketches

1. (a) Before. (b) Now, Ana. (c) After. It has time until the tenth of the month. (d) After. Until then, the page shows the big one. (e) Before. It hardly ever changes. (f) Now, Ana. Here, an old answer would be a wrong one.
2. 16 pieces, and hardly anything is thrown away. On the rainy day, 69 of 100 pieces end in the bin. What lies ready has to follow the number of guests.
3. (a) Nothing gets lost. (b) In time. (c) Only for her. (d) It is right. (e) It is there tonight, and somebody notices if it is not.
4. It is different for every page. Often, it is something that you did not want at all, such as a counter or an advertisement. Does the page wait for it before it shows you what you came for?
5. In a row, 772 milliseconds, and 35 of 1,000 letters fail. For the answer, it is enough that his letter is stored: *We have written it down, and we are looking for it.* Then he waits for 92 milliseconds, and no neighbour can spoil it.
6. 180 milliseconds in both cases. The longest chain now goes through the couriers, who need 90.
7. In 0.0012 of 1,000 cases instead of 1.5. But this only holds if both tries have nothing to do with each other, and a bank that is closed is also closed a second later. And the bank must understand that it is the same wish. Otherwise, it holds 14.40 euros. For this, the wish needs a number of its own (chapter [5.10](../part-05-software-design-and-construction/10-api-design.md)).
8. Nobody. Ana wants to hear *sorry*, and the bank can hear it a minute later. So it becomes a job for the worker, and she waits for 337 milliseconds. But the line *give 7.20 euros back* has to be stored first. Otherwise, the server falls over between the two, and the bank holds her money for days.
9. (a) `twenty_taps_are_one_wish`. While the first tap waits for the disk, the second one knows nothing about it. (b) Only `if_a_mail_cannot_be_written_the_job_is_not_forgotten`. The test with the power cut stays green, because it only knows one way of falling over. (c) `twenty_taps_are_one_wish`, and the test with the next server.
10. 3,400, and then 30,900, because each of them now stays for 3.09 seconds. The others get an answer at the door, at once: *Too many people are here. Please come back in a minute.* A quick no is better than a slow nothing (chapter 8.11).
11. All tests stay green, and ten thousand people need about 8,000 trips instead of 155. A test says whether it is right. Whether it is quick, only a clock says.
12. 99.65 percent, or 152 minutes in a month instead of 43.8. With two servers, one of them always answers, while the other one gets its new version (chapter 9.8). But then they must not decide in their own memory any more.
13. None. Even after `kill -9`, the new server still knows Ana’s wish. And two servers both say 201, and send two couriers. A test proves only what it has tried.
14. At the bottom, next to `door` and `kept`. It may know `words`, because it needs `Cents`, and nobody else. The trait cannot stand in `rides`. Then `bank` would have to know `rides`, and this is a circle. It stands in `bank` itself, or in a small crate that both may know.
15. For 9.1 hours. Every sign comes in time, so the silence is never too long. What is missing is a limit for the whole letter, for example ten seconds, and a limit for how many letters one stranger may write at the same time.
16. He has to be an owner of the package. Then one line in the table of versions is changed. If nothing changes, because the version has already been taken back, it ends right here, so twice is once. Otherwise, it is written down who has done it, and up to three jobs are put aside: the two lists that `cargo` reads, and the question which version is shown first now.

## Interview questions

- **L1. What is a backend?** Everything that people use without seeing it: programs that answer their phones and browsers, programs that work when nobody waits, and the data that both look after.
- **L1. What does a backend engineer do all day?** She writes new code, but this is the smaller part. She tests, reads the changes of others, looks at how the system is doing, changes tables without anybody noticing it, and thinks about what happens when something stops in the middle.
- **L1. What is the difference between a server and a worker?** Somebody waits for a server, so it has to be quick. Nobody waits for a worker, so it has to be certain. If something goes wrong there, it can simply try again.
- **L2. What happens between the tap on a phone and the answer?** The letter comes in and is read. Who is it, and may she do this? Then the rules decide, the result is stored, and only then we say yes. Mails and everything else that she does not need for her answer come afterwards.
- **L2. A page needs 900 milliseconds. How do you begin?** I measure every station, and draw them on a line. Then I ask for each one whether somebody has to wait for it at all. What can go behind the answer goes there first. Then I ask those at the same time who do not need each other. Only at the end, I make something faster, and only on the longest chain.
- **L2. When may you say yes to a user?** When it is stored in such a way that a crash cannot take it back. Not when it is in memory, and not when it has been sent to somebody who should store it.
- **L2. What does idempotent mean, and why do you need it?** If the same wish comes twice, it has the same effect as once. Phones ask again when no answer comes, and workers begin again after a crash. Both happen every day.
- **L2. The mail server is down. What does the user notice?** Nothing, if I have done my work. The mail lies on a list, and goes out later. If the user sees an error, somebody has put the mail before the answer.
- **L2. Can the throughput become better while the latency becomes worse?** Yes. If many lines share one way to the disk, a single line sometimes waits a little longer for the truck, but many more lines arrive in a second.
- **L3. A worker has done a job, and dies before it can write this down. And now?** The next one does it again. So I first do the job, and then I write down that it is done, and I make sure that doing it twice does no harm. The other order loses jobs, and nobody sees it.
- **L3. Why is it expensive to store something safely, and what do you do about it?** The way to the disk takes its time, and no code makes it shorter. But everybody who is waiting can go together. Databases call it group commit.
- **L3. Your neighbour becomes slow, and *your* server falls over. Why?** Because everybody who waits for him stands in my house. Ten times as long means ten times as many people inside. I need a limit for how long I wait, and a limit for how many I let in.
- **L3. What does a cargo workspace give you?** One place for versions and rules, one `Cargo.lock`, and walls. A crate can only use what stands in its `Cargo.toml`, and circles are impossible. And after a change, only a part has to be built again.
- **L3. When do you make a new crate?** If somebody else needs it, if it should not know the rest, or if it is changed rarely and takes long to build. Otherwise, a module is enough.
- **L3. What does 99.9 percent mean?** Closed for less than 44 minutes in a month. It is also a purse from which I pay for new versions and for mistakes. And if I need a neighbour for every answer, I cannot promise more than he does.
- **L3. All tests are green. What do you still not know?** Whether it is quick enough, what happens in a real power cut, what happens with two servers at the same time, and everything else that nobody has tried.
- **L3. You are new in a team, and there are 90,000 lines of Rust. What do you do?** I take one wish that I understand, and follow it from the door to the disk, and then to the work that comes later. I read its tests, and write down every station. After this, I know what to ask.

## Further reading

- **For everybody.** [Meet Me at the Automat](https://www.smithsonianmag.com/history/meet-me-at-the-automat-47804151/) in Smithsonian Magazine, and [Coin-Op Cuisine](https://www.collectorsweekly.com/articles/coin-op-cuisine/) in Collectors Weekly. The second one has many photographs, also from behind the wall.
- **L1.** [The architecture of crates.io](https://github.com/rust-lang/crates.io/blob/18ce7c5c148b2719a4818378d3dc9ae680a829c0/docs/ARCHITECTURE.md). A real house, described in one evening’s reading. Read the end first, where three wishes are followed through all the rooms.
- **L2.** [Speed Matters](https://research.google/blog/speed-matters/) by Jake Brutlag, 2009. One page about people who did not get used to waiting.
- **L2.** [Processes](https://12factor.net/processes), from *The Twelve-Factor App*. Why a server should keep nothing in its own memory. It is a page long.
- **L2.** [What HTTP says about asking twice](https://www.rfc-editor.org/rfc/rfc9110#section-9.2.2). Which kinds of letters may simply be sent again.
- **L3.** [Embracing Risk](https://sre.google/sre-book/embracing-risk/), from Google’s book about running big systems. How one chooses the number, and how one spends it.
- **L3.** [The Tail at Scale](https://research.google/pubs/pub40801/) by Jeffrey Dean and Luiz André Barroso, 2013. If you need a hundred neighbours, and each of them is slow in one of a hundred cases, then 63 of 100 wishes are slow. What can you do?
- **L3.** [Crash-Only Software](https://www.usenix.org/conference/hotos-ix/crash-only-software) by George Candea and Armando Fox, 2003. If your program has to survive a crash anyway, why should it have another way to stop?
- **L3.** [Can Applications Recover from fsync Failures?](https://www.usenix.org/conference/atc20/presentation/rebello) by Anthony Rebello and others, 2020. What stands in the file after the disk has said no. The answer is not a comfortable one.
- **L3.** [A Proof for the Queuing Formula L = λW](https://doi.org/10.1287/opre.9.3.383) by John Little, 1961. The law, in his own words.
- **L3.** [Workspaces](https://doc.rust-lang.org/cargo/reference/workspaces.html), from the Cargo book. Everything that can stand in the file of the root.
- **L3.** [Large Rust Workspaces](https://matklad.github.io/2021/08/22/large-rust-workspaces.html) by Alex Kladov (matklad), 2021. Why he puts all crates next to each other in one folder, and not into each other.

The last Automat in New York closed in 1991. Many people still remember the little doors, and how it felt to turn the knob. Hardly anybody remembers those who stood behind the wall. This was the whole point. If they did their work well, nobody noticed that there was a kitchen at all.

At half past eight, a bell rings at Ana’s door. It is a courier, and he has a black umbrella in his hand. It is still raining. For her, the whole story has two parts, one tap and one bell. She does not know that a bank has held 7.20 euros for her, that her wish has shared a truck with many others, and that a worker has written a letter long after her phone was back in her pocket.

Behind the wall, Clara looks at the server once more. 3,400 people are in the house at this moment, and each of them has a thread of his own. She looks at what these threads do. One of them is waiting for the bank. The next one is waiting for the bank, too. So is the one after it.

“Who is waiting, and for what?”, asks Oscar.

“This time, it is us”, says Clara.

In a restaurant with waiters, nobody would do it like this. A waiter does not stand next to one table until the guests have chosen, and then until they have eaten. He takes the order, and goes to the next table. In chapter [6.2](02-async-rust.md), our server learns this, too. It is called **async**, and with it, very few waiters are enough for a very full house.

---

[Contents](../README.md) · [Part VI](README.md) · [6.2 Async Rust →](02-async-rust.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
