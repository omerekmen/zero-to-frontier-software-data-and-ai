# 6.2 Async Rust

[Contents](../README.md) · [Part VI](README.md) · [← 6.1 The backend engineer’s job](01-the-backend-engineers-job.md) · [6.3 An HTTP service from scratch →](03-http-service-from-scratch.md) · [Code](code/)

In the mill towns of northern England, work began very early, and hardly anybody had an alarm clock that he could trust. So somebody walked through the dark streets and woke people up. This was a real job, and it had a name: the **knocker-up**.

One of them was Mrs Waters. Her husband had been hurt in a foundry, and never worked again. Then a man from the same works offered her half a crown a week, if she woke him up at three o’clock every morning except on Sundays. After a year, she had thirty customers, and after five years nearly eighty. Sometimes, there were ninety-five. She did this for thirty-five years, and in 1877, a [journal](https://www.gutenberg.org/ebooks/50841) wrote down what she told about it.

At first, she knocked at the doors. This woke up her customer, and half of the street as well: sick people who needed their sleep, and neighbours who had not paid. So she took a long, thin stick, like a fishing rod, and tapped on the window of the bedroom, “which no one hears but those who should.” Her customer tapped back, and then she knew that he was awake.

In the mining towns near Durham, there was even a slate next to the door. Before a miner went to bed, he wrote on it with chalk when he wanted to be woken up. In 2019, [three of these slates](https://netimesmagazine.co.uk/business/bernicia-preserves-ferryhill-mining-history-in-demolition-project/) were saved from old houses before they were pulled down.

![One is awake, so that everybody else can sleep. Four houses at night, each with a slate and a time next to its door. A woman stands in the street, and taps with a long stick on the window of the second house. In the last two houses, everybody sleeps](images/2-1-one-is-awake-so-that-everybody-else.png)

*Four houses at night, each with a slate and a time next to its door. A woman stands in the street, and taps with a long stick on the window of the second house. In the last two houses, everybody sleeps*

Think about what this means. Without her, ninety-five people would have slept with one eye open, and looked at a clock again and again, if they had one. With her, one was awake, and all others slept. It took only a slate with a time on it, and somebody with a stick.

At the end of chapter [6.1](01-the-backend-engineers-job.md), the house of Rides was full. On a rainy evening, 3,400 people are in it at the same time, and nearly all of them are waiting for the bank. For every phone, there is a thread, and this thread stands at the counter.

“And what do all these threads do?”, asks Clara.

“Nothing”, says Oscar. “They have one eye open.”

“Then send them to bed!”

This is what this chapter is about. But whoever sends somebody to bed has to answer two questions: ***who wakes him up, and what does he hold until then?*** The first one is about the stick. If nobody knocks, he sleeps for ever, and no message says so. The second one is about the bed. Whatever somebody takes along when he falls asleep needs room, and nobody else can have it until he wakes up. Nearly everything that goes wrong in an async program is a wrong answer to one of the two.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L3 | The big idea, see for yourself, formal setup, by hand, code: a sleeper made by hand | Say what really happens at an `await`, write a small future yourself, and count what a sleeping task costs |
| L4 | + Rides moves in, both looks inside, a real one, in practice, guarantees and limits | Build a server with Tokio in which every waiting has an end, which loses nothing when somebody hangs up, and which goes home politely |
| L5 | + Inside Tokio, is it worth it? | Explain why a program stands still although nobody works, read what a runtime does, and decide where async is worth its price |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.5 Concurrency](../part-04-how-software-works/05-concurrency.md) | Threads, locks, a queue with a limit, and the event loop in Python | L3 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Enums, `match`, closures, and who may borrow what | L3 |
| [6.1 The backend engineer’s job](01-the-backend-engineers-job.md) | The house of Rides, one truck for all, before, beside and after | L3 |
| [4.10 What a server is](../part-04-how-software-works/10-what-a-server-is.md) | The queue in front of the door, and the loop that listens to many phones | L4 |
| [4.3 Operating systems](../part-04-how-software-works/03-operating-systems.md) | What a thread costs, and how somebody tells a program to stop | L4 |

This chapter begins with L3. If threads are new to you, read chapter [4.5](../part-04-how-software-works/05-concurrency.md) up to L3 first. There, you have built an event loop, and in chapter [4.10](../part-04-how-software-works/10-what-a-server-is.md), it has learned to listen to phones. Here, we go one floor deeper, to the sleeper himself. Then we take a finished runtime, and the house of Rides moves in.

The programs were run with Rust 1.100.1, Tokio 1.53.4 and Python 3.15.2 on Linux, on a virtual machine with two cores. Everything up to the end of L3 needs no package of others. The bank and the couriers are still stand-ins that only take time, but now the server really waits for them.

## [L3] The big idea

### A slip of paper

A thread is like a person with a desk. When he waits, the whole desk waits with him. A **task** is only a slip of paper. On it stands what has to be done next, and what is needed for it. Somebody takes the slip, goes on as far as he can, writes down where he has stopped, and lays it back. Then he takes the next one.

In Rust, such a slip is called a **future**. It is a value that is not ready yet. Every function with the word `async` in front of it gives you one:

```rust
let wish = bring(720); // you hold the slip, and nothing has happened
let says = wish.await; // now somebody begins to work on it
```

The first line does nothing at all. Many people fall over this once, because in some other languages the work begins right here.

### Three people and a stick

A slip of paper cannot work by itself. You need a few people, and you know all of them already:

| In the street | In the program | What does he do? |
| --- | --- | --- |
| The sleeper | The **future** | He can answer a single question: *are you ready?* |
| The one who goes from bed to bed | The **executor** | He asks everybody who has been woken up, and nobody else |
| The one who is awake | The **reactor** | He knows who wants to be woken up, and when: at a certain time, or as soon as a letter arrives |
| The stick | The **waker** | You can give it to anybody. Whoever has it can wake up exactly one sleeper |

![Only one arrow brings a sleeper back. A cycle of four boxes. From the queue, the loop takes the next one and asks him whether he is ready. If not, he signs the slate and sleeps. A thick arrow, the waker, leads from the one who knocks back to the queue](images/2-2-only-one-arrow-brings-a-sleeper-back.png)

*A cycle of four boxes. From the queue, the loop takes the next one and asks him whether he is ready. If not, he signs the slate and sleeps. A thick arrow, the waker, leads from the one who knocks back to the queue*

The executor and the reactor together are a **runtime**. The standard library of Rust has none. It only has the words: `Future`, `Poll` and `Waker`. You bring the people yourself, and most programs take those of Tokio. This sounds like a gap, but it is on purpose. The same `async fn` runs on a large server and on a small chip without an operating system, each time with other people.

### At the door, or at the window?

Mrs Waters took a long stick because her knocking woke up the neighbours, too. In a program, the same question comes back. Ten thousand tasks are asleep, and something happens. Who has to look whether it was for him? With wakers, the answer is: only one. Everybody has a window of his own.

You can measure at once what a knock at the front door would cost.

## [L3] See for yourself: ten thousand sleepers and one thread

In the folder `street/` stands a small runtime of our own, in about 200 lines, and without any package. You will read it in a moment. First, let it work.

Many people tap in the same moment, and each of them waits for the bank, 250 milliseconds long. The program `crowd` plays this twice: once with a thread for each of them, and once with a single thread for all. Make a guess before you start it. If one thread has to look after ten thousand people, and each of them needs a quarter of a second, when does the last one have his answer?

```bash
cd street
cargo run --release --example crowd
```

```text
people    a thread for each    all of them in one thread
     1             250 ms                       250 ms
    10             250 ms                       250 ms
   100             252 ms                       250 ms
  1000             265 ms                       251 ms
 10000             369 ms                       261 ms
100000                  -                       366 ms
```

One after the other, it would have been 42 minutes. In truth, it is a quarter of a second and eleven thousandths. Nobody works here. All of them sleep, and sleeping is no work for anybody. With a thread for each, it even takes longer, because the system has to give ten thousand threads their turn. And a hundred thousand people in one thread are served as quickly as ten thousand people with a thread each.

### What does a knock at the front door cost?

The program `knocks` wakes people up one after the other, a tenth of a millisecond apart. In the first round, there is one waker for the whole street. At every knock, everybody who is still asleep has to look whether it was for him. In the second round, everybody has a waker of his own.

```text
houses    looks, at the door    looks, at the window    the last one is up after
    10                    53                      20          20 and   21 ms
   100                  4632                     200          30 and   30 ms
  1000                203200                    2000         121 and  121 ms
 10000               2306929                   20000        1029 and 1030 ms
```

At the window, everybody is looked at exactly twice: when he goes to bed, and when he gets up. At the door, ten thousand people had to look 2.3 million times.

This is no toy question. Whenever one task waits for many things at the same time, it is a house with a single door, and at every knock, it looks after all of them. For three things, nobody notices it. For ten thousand, give each of them a task of its own.

## [L3] Formal setup

### The words

| Word | What we mean by it |
| --- | --- |
| **Future** | A value that is not ready yet, and that you can ask |
| **To poll** | To ask a future: *are you ready?* It says `Ready` and gives you the result, or it says `Pending` |
| **Task** | A future that has been given to a runtime. From now on, the runtime looks after it, and you can only wait for its result |
| **Waker** | Whoever has it can put one certain task back into the queue |
| **To block** | To wait, and to keep the thread in the meantime. This is the opposite of sleeping |
| **To cancel** | To throw a future away before it is ready |

### One question, and two answers

This is all that the [standard library](https://doc.rust-lang.org/std/future/trait.Future.html) says about a sleeper:

```rust
pub trait Future {
    type Output;
    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output>;
}
```

In `cx` lies the waker. What `Pin` is good for, you will see in the second look inside. Between the one who asks and the one who is asked, there are three rules:

1. **If nobody asks, nothing happens.** A future does nothing by itself.
2. **Whoever says** `Pending` **has given his waker to somebody**, and this somebody will knock. No compiler checks this. It is the first half of our question: *who wakes him up?*
3. **After** `Ready`**, nobody asks again.**

And what does `await` do? It asks somebody else. If he says `Pending`, I say `Pending`, too, and we sleep together. As soon as somebody knocks, the question begins again at the outermost one, and goes down from one to the next, until it reaches the one who was waiting.

### How much does the house hold?

You know from chapter [6.1](01-the-backend-engineers-job.md) how many people are in a house: *L = λ · W*, wishes per second times the seconds that each of them stays. If everybody holds *m* bytes while he waits, then all of them together hold

```math
M = L \cdot m = \lambda \cdot W \cdot m
```

Let 10,000 wishes come in a second, and let the bank need three seconds. Then 30,000 people wait. In the server of chapter [6.1](01-the-backend-engineers-job.md), everybody who waits holds 13.6 KiB, and all together nearly 400 MiB. In the server of this chapter, it is 1.5 KiB for each, and 44 MiB for all. We cannot make the bank faster. But we can choose what somebody holds.

### How late is the knock?

Whoever has been woken up is not up yet. He stands in the queue, and those in front of him come first. If *r* people stand there, if nobody needs more than *s* for one step, and if *c* threads look after them, then he waits for at most about

```math
\text{late} \le \frac{r \cdot s}{c}
```

Ten thousand people in the queue, a millionth of a second for each step, and two threads: these are five milliseconds, and nobody will feel them. But a single one who does not step back for 300 milliseconds is enough, and everybody behind him comes 300 milliseconds too late. So keep *s* small. It is the only thing that all the others ask of you.

## [L3] Worked example by hand: two taps, one thread

Ana taps on *Bring it home*. Ten milliseconds later, João taps as well. For each of them, the bank and the couriers are asked at the same time. The bank needs 250 milliseconds, and the couriers need 90. Then it is stored, and this takes 3. There is only one thread for both of them.

Take a sheet of paper, and write the slate yourself, line by line:

| Time | Who knocks? | What happens? | He says | Now, the slate says |
| --- | --- | --- | --- | --- |
| 0 | Nobody. Her letter is here | Ana asks the bank and the couriers | `Pending` | 90 Ana, 250 Ana |
| 10 | Nobody. His letter is here | João asks the bank and the couriers | `Pending` | 90 Ana, 100 João, 250 Ana, 260 João |
| 90 | The couriers, for Ana | She has a courier. The bank is still missing | `Pending` | 100 João, 250 Ana, 260 João |
| 100 | The couriers, for João | The same for him | `Pending` | 250 Ana, 260 João |
| 250 | The bank, for Ana | Both are there, so it goes to the disk | `Pending` | 253 Ana, 260 João |
| 253 | The disk, for Ana | She has her answer | `Ready` | 260 João |
| 260 | The bank, for João | To the disk | `Pending` | 263 João |
| 263 | The disk, for João | He has his answer | `Ready` | Nothing |

The thread had to look eight times, for two wishes. Now look at the line at 90 milliseconds once more. The couriers have answered, and the bank has not. From here on, Ana holds something while she sleeps: a courier who waits for her. Keep this line in mind. In L4, it will cost us a sleepless night.

The program `trace` plays the same. It counts nine looks, because there, João sleeps from the beginning, and an alarm wakes him after ten milliseconds:

```text
   0 ms  Ana   Pending
   0 ms  João  Pending
  10 ms  João  Pending
  90 ms  Ana   Pending
 100 ms  João  Pending
 250 ms  Ana   Pending
 253 ms  Ana   Ready
 260 ms  João  Pending
 263 ms  João  Ready

9 looks in 263 ms, and together they took 152 µs
```

![In a quarter of a second, the thread is needed for eight short looks. Time lines of Ana and João. For each of them, a long bar for the bank and a shorter one for the couriers. Below, the line of the thread has only eight thin strokes, one for every look. Source: street/trace.out](images/2-3-in-a-quarter-of-a-second-the.png)

*Time lines of Ana and João. For each of them, a long bar for the bank and a shorter one for the couriers. Below, the line of the thread has only eight thin strokes, one for every look. Source: street/trace.out*

All looks together took 152 millionths of a second. For 99.9 percent of the time, the thread was asleep itself. What would change if we gave them a second one? Nothing at all. Nobody here is waiting for a thread.

## [L3] Code: a sleeper, made by hand

### What becomes of an async function?

This is a wish in five lines, from the file `by_hand.rs`. First the bank, and then the couriers:

```rust
/// As we write it.
pub async fn bring(cents: u32) -> String {
    let money = bank(cents).await;
    let courier = couriers().await;
    format!("{} comes, and the bank holds {} cents", courier.0, money.0)
}
```

The function can fall asleep in two places, in the middle of its work. How can it go on later? An ordinary function cannot do this. As soon as it goes back, all its local values are gone. So the compiler makes something else of it: a house with a room for every place where he can sleep. We have built the same house by hand. Without its comments, it looks like this:

```rust
pub enum Bring {
    Fresh { cents: u32 },
    AtTheBank { asked: Asked<Hold> },
    AtTheCouriers { money: Hold, asked: Asked<Courier> },
    Done,
}
```

![In every room lies only what is still needed. Four rooms in a row: Fresh with 720 cents, AtTheBank with the question to the bank, AtTheCouriers with the money that is held and the question to the couriers, and Done, which is empty. He sleeps in the two rooms in the middle](images/2-4-in-every-room-lies-only-what-is.png)

*Four rooms in a row: Fresh with 720 cents, AtTheBank with the question to the bank, AtTheCouriers with the money that is held and the question to the couriers, and Done, which is empty. He sleeps in the two rooms in the middle*

And this is how he goes from one room to the next, as far as he can:

```rust
    fn poll(mut self: Pin<&mut Self>, context: &mut Context<'_>) -> Poll<String> {
        loop {
            let next = match &mut *self {
                Bring::Fresh { cents } => Bring::AtTheBank { asked: bank(*cents) },
                Bring::AtTheBank { asked } => {
                    let money = ready!(Pin::new(asked).poll(context));
                    Bring::AtTheCouriers { money, asked: couriers() }
                }
                Bring::AtTheCouriers { money, asked } => {
                    let courier = ready!(Pin::new(asked).poll(context));
                    let says = format!("{} comes, and the bank holds {} cents", courier.0, money.0);
                    *self = Bring::Done;
                    return Poll::Ready(says);
                }
                Bring::Done => panic!("nobody asks after the answer"),
            };
            *self = next;
        }
    }
```

- **Every** `await` **is a** `ready!`. This small word means: if the other one says `Pending`, I say `Pending`, too. The waker in `context` goes along to him, so the bank will wake up *us*.
- **The room remembers where he was.** At the next look, `match` goes straight to the right place.
- **After** `AtTheBank`**, the price is gone.** Nobody needs it any more. In `AtTheCouriers`, a new thing has come: the money that the bank holds for us.

Both do exactly the same, and a test checks it. Ours needs 48 bytes, and the one from the compiler 56.

### What does he hold?

The compiler knows to the byte what somebody takes to bed. You can ask it with `size_of_val`, before the program ever runs. The example `sizes` asks for a few of them:

```text
an async fn that only sleeps                      32
holds a number                                    40
holds a letter of 8,192 bytes                   8224
holds the key of a cupboard                       40
waits for two letters, one after the other      8240
waits for two letters at the same time         32992
```

The third one has read a letter into an array, and sleeps with it in his arms. With 30,000 people in the house, these are 235 MiB for letters that nobody is reading. The second one has noted the only number that he needs, and has let go of the letter before he fell asleep. So the rule is short: **tidy up before you go to bed.**

The last line is a surprise. Two letters should need 16,448 bytes, and not twice as much. But our function `beside` is an `async fn` itself, and the compiler keeps two places for each of its arguments: the one where it came in, and the one where it is used. This weakness has been [known since 2019](https://github.com/rust-lang/rust/issues/62958), and with every further floor, it can double again. If a future is large, put it into a box of its own. From outside, it is 8 bytes then.

### The one who knocks

The bank is only a stand-in, and behind it is a nap. This is a whole sleeper:

```rust
impl Future for Nap {
    type Output = ();

    fn poll(self: Pin<&mut Self>, context: &mut Context<'_>) -> Poll<()> {
        if Instant::now() >= self.until {
            return Poll::Ready(());
        }
        wall().insert((self.until, self.number), context.waker().clone());
        NEWS.notify_one();
        Poll::Pending
    }
}
```

Is it time? Then he gets up. If not, he hangs his waker on the wall, next to the time, and says `Pending`. The function `wall` locks the slate for a moment. It is a `BTreeMap`, so the earliest one always stands on top. And this is the one who is awake:

```rust
fn knocker_up() {
    let mut slate = wall();
    loop {
        let now = Instant::now();
        slate = match slate.first_key_value() {
            None => NEWS.wait(slate).expect("nobody falls over"),
            Some((&(when, _), _)) if when > now => {
                NEWS.wait_timeout(slate, when - now).expect("nobody falls over").0
            }
            Some(_) => {
                let sleeper = slate.pop_first();
                drop(slate); // while he knocks, others can write on the slate
                if let Some((_, waker)) = sleeper {
                    waker.wake();
                }
                wall()
            }
        };
    }
}
```

In truth, he sleeps as well, but never longer than up to the first line on the slate. If somebody writes an earlier one, `NEWS` wakes him. Now only the loop is missing. For a single future, it is as short as this:

```rust
pub fn run<F: Future>(future: F) -> F::Output {
    let mut future = pin!(future);
    let waker = Waker::from(Arc::new(Bed(thread::current())));
    let mut context = Context::from_waker(&waker);
    loop {
        if let Poll::Ready(result) = future.as_mut().poll(&mut context) {
            return result;
        }
        thread::park(); // until somebody knocks
    }
}
```

This is a whole runtime: a slate, somebody who knocks, and a loop. Ours only knows the clock. The one from chapter [4.10](../part-04-how-software-works/10-what-a-server-is.md) also asks the kernel which line has something new. Tokio does both.

### The knock that nobody hears

Rule 2 sounds easy: whoever says `Pending` has given his waker to somebody. But *when* does he do it? Somebody waits for a letter. He looks into the box, and it is empty. Then he writes down that he wants to be woken up. These are two steps, and the postman can come in between:

```rust
    fn look_and_sign(&self, context: &Context<'_>) -> Poll<u32> {
        if let Some(letter) = self.look() {
            return Poll::Ready(letter);
        }
        self.sign(context);
        Poll::Pending
    }
```

The postman puts in the letter, and looks for somebody whom he should wake up. Nobody stands on the slate yet, so he goes on. A moment later, the other one signs and falls asleep. The letter lies in the box, and nobody will ever knock.

The example `gap` lets both of them run against each other, 200,000 times. In the second version, he signs first, and only then he looks:

```text
in 200000 rounds, nobody has woken him up, although the letter was there:
first look, then sign     756 times
first sign, then look       0 times
```

In 996 of 1,000 rounds, the wrong version is right. An hour later, on the same computer, it went wrong only 39 times. A test on your computer would have been green, and a server with a million letters a day would have lost a few thousand people for ever. So in a real project, take the finished parts, and do not write `poll` by hand. Whoever has to do it checks every possible order, with a tool such as [loom](https://docs.rs/loom). Tokio itself is tested with it.

## [L4] Code: Rides moves in

### Why Tokio, and why this one?

Our street has one loop, and it only knows the clock. A real house needs more: lines to the phones, several threads, somebody who looks after work that blocks, and the experience of many years. So here, for the first time in this part, we take a large package from others: [Tokio](https://tokio.rs).

And which version of it? On October 19, 2026, Tokio 1.54.0 came out. It had a mistake in its repeating alarm clocks. While the one who knocks was reading a line on the slate, somebody else could tear it off. This can [destroy the memory](https://rustsec.org/advisories/RUSTSEC-2026-0384.html) of a program. Two days later, 1.54.1 had repaired it, and 1.54.0 was withdrawn. Whoever lets others go first for two weeks, as chapter [0.9](../part-00-orientation/09-your-workstation.md) advises, has never met this version.

There is a second precaution. Tokio repairs a few of its lines [for a longer time](https://github.com/tokio-rs/tokio#bug-patching-policy) than the others, and 1.53 is one of them, until September 2027. So our `Cargo.toml` says `~1.53`: this line only, and always the newest version of it. Cargo knows about the two weeks from the file `.cargo/config.toml`, and it told us:

```text
Adding tokio v1.53.4 (available: v1.55.1, published 34 hours ago)
```

Twelve smaller packages come along with it. On December 29, none of the thirteen was on the [list of known problems](https://rustsec.org).

### The old truck in the new house

“Let us change as little as possible”, says Oscar. “Everybody gets a task instead of a thread. The archive stays as it is.”

This is the archive with the truck. Many people put their lines on it, and share one trip to the disk. The example `crowd` lets 10,000 people do this in the same moment:

```bash
cd rides
cargo run --release -p archive --example crowd -- /tmp/crowd.log
```

```text
 10000 people                                 trips   the last one waits
       a thread for each, the old truck        1041             493.4 ms
       a task for each, the old truck          6969             677.4 ms
       the same, on threads that may wait       191             114.4 ms
       a task for each, and a driver              3              12.4 ms
       a task for each, nobody stores             -               6.7 ms
```

![A task that blocks is slower than a thread. A task that sleeps is forty times as fast. Five bars. With a thread for each, the last one waits for 493 milliseconds. With tasks and the old truck, it is 677, on other threads 114, with a driver 12, and if nobody stores anything 7. Source: rides/crowd.out](images/2-5-a-task-that-blocks-is-slower-than.png)

*Five bars. With a thread for each, the last one waits for 493 milliseconds. With tasks and the old truck, it is 677, on other threads 114, with a driver 12, and if nobody stores anything 7. Source: rides/crowd.out*

Look at the second line. With tasks, it has become *slower*. How can this be?

The old truck waits with a `Condvar`, and a `Condvar` keeps the thread. So a task that waits there does not go to bed. It falls asleep at the counter, and nobody else can use this counter. Tokio has one **worker** for each core of the computer, and here, these are two. So there are never more than two lines on the truck, and it has to drive seven thousand times.

This is the most common mistake in async programs. It compiles, all tests are green, and with ten people, nobody notices anything.

- **The third line** sends everybody who has to wait to another thread, with `spawn_blocking`. Tokio keeps up to 512 threads for this. It helps, but 512 people who stand around are still a crowd.
- **The fourth line** is the solution. Only one waits for the disk, and this is the driver. All others sleep. Three trips are enough, and the last one has his receipt after 12 milliseconds instead of 493.

At the end of the truck in chapter [6.1](01-the-backend-engineers-job.md), half a second was left over, and it belonged to the crowd itself. We said that we could not repair this with a truck. Now it is gone.

### Whoever drives must not disappear

In chapter [6.1](01-the-backend-engineers-job.md), nobody was a driver by profession. Whoever came first drove, and he took along the lines of all others. We were proud of this. So we carried it over as well, line by line, and wrote `await` wherever somebody had waited before. Then we let Ana tap first, and her train went into a tunnel. The example `amateur` shows what happened to the others:

```text
Ana stays:    99 of 99 others get a receipt, and 100 lines are stored
Ana hangs up:  0 of 99 others get a receipt, and   1 lines are stored
```

One phone in a tunnel, and nobody in the house ever gets an answer again. Ana had come first, so her task was the driver. It wrote on the board that the truck was away. Then it waited for the disk, and in this moment, somebody threw it away. Now nobody is left who could wipe the board. All others see that the truck is away, and wait for it politely, for ever.

A thread cannot disappear while it waits. A task can, at every `await`. The next layer looks at this closely. For the truck, it means that we need a driver by profession after all. He is a task of his own, and nobody holds him in his hands:

```rust
async fn drive(file: File, shared: Arc<Shared>) {
    let file = Arc::new(file);
    loop {
        let (load, last, closed) = {
            let mut yard = shared.yard();
            (take(&mut yard.lines), yard.put, yard.closed)
        };
        if load.is_empty() {
            if closed {
                return;
            }
            shared.bell.notified().await;
            continue;
        }
        let road = Arc::clone(&file);
        let trip = move || (&*road).write_all(&load).and_then(|()| road.sync_data());
        let there = spawn_blocking(trip).await;

        let mut yard = shared.yard();
        yard.trips += 1;
        if !matches!(there, Ok(Ok(()))) {
            yard.broken = true;
            yard.slate.clear(); // whoever still waits hears that nobody will knock
            return;
        }
        yard.stored = last;
        let slate = take(&mut yard.slate).into_iter();
        let (now, later): (Vec<_>, Vec<_>) = slate.partition(|(line, _)| *line <= last);
        yard.slate = later;
        drop(yard);
        for (_, stick) in now {
            let _ = stick.send(()); // perhaps he does not wait any more
        }
    }
}
```

Ask our question at every place where somebody waits here:

- **Who wakes up the driver?** The `bell`, a `Notify` of Tokio. Whoever puts a line on the truck rings it. If he is away at this moment, the bell remembers one ring. So the gap from L3 cannot open here.
- **Who waits for the disk?** A thread in `spawn_blocking`, because `sync_data` blocks, and the kernel has no bell for files as it has one for lines.
- **Who wakes up the others?** Everybody who waits has left a stick on the slate, together with the number of his line. The driver knocks only for those lines that have arrived. In chapter [6.1](01-the-backend-engineers-job.md), `notify_all` was the knock at the front door.
- **And if the disk is broken?** Then he throws all sticks away. Whoever waits at the other end of a `oneshot` is woken up by this, too, and hears that nobody will come. So nobody waits for ever.

### The office never falls asleep

Now the bank and the couriers move in next door. This is what the office does when Ana taps:

```rust
    pub fn bring(self: &Arc<Self>, badge: &str, thing: Thing) -> Result<Wish, No> {
        let account = self.accounts.who(badge).ok_or(No::Stranger)?;
        let mut shelf = self.shelf();
        let lying = shelf
            .get_mut(&thing)
            .filter(|lying| self.is_hers(account, lying))
            .ok_or(No::Nothing)?;
        if let Some(news) = &lying.wish {
            return Ok(Wish { first: false, news: news.clone() }); // she has tapped twice
        }
        let hand = Arc::clone(&self.hands).try_acquire_owned().map_err(|_| No::Full)?;
        let (tell, news) = watch::channel(None);
        lying.wish = Some(news.clone());
        let what = lying.found.what.clone();
        tokio::spawn(Arc::clone(self).work(account, thing, what, tell, hand));
        Ok(Wish { first: true, news })
    }
```

Do you see an `await`? There is none, and this is not even an `async fn`. Here, somebody decides, and he holds the shelf while he does it. Whoever holds the shelf must not fall asleep. So the office only *begins* the work, and gives Ana a `Wish`. She can wait for it, or go away.

The work itself is a task of its own. This is the middle of it:

```rust
        let cents = bring_home(account.metres);
        let asked = (self.bank.hold(thing, cents), self.couriers.ask(thing));
        let (hold, courier) = tokio::join!(asked.0, asked.1);
        let result = match courier {
            None => Err(No::Courier),
            Some(_) => {
                let (Thing(n), Guest(g), Cents(c)) = (thing, account.guest, cents);
                let ticket = self.archive.put(&format!("bring {n} {g} {c} {what}"));
                let receipt = self.archive.wait(ticket).await.map_err(No::from);
                receipt.map(|receipt| OnItsWay { what, cents, receipt })
            }
        };
```

`join!` asks both neighbours at the same time, without a second thread. The news then goes to a `watch`, which is like a board on the wall: everybody who is interested sees the newest state. So twenty taps can wait for the same wish. The program `talk.py` plays an evening with this server:

```text
Ana, two taps at once      201  after  260 ms  {"on its way":"black umbrella","home":"7.20 euros"}
Ana, two taps at once      200  after  260 ms  {"on its way":"black umbrella","home":"7.20 euros"}
João's train is in a tunnel, and the line is dead.
João, a little later       200  after    0 ms  {"on its way":"a \"red\" wallet","home":"5.55 euros"}
```

João’s line was dead after 50 milliseconds, long before the bank had answered. His wallet is on its way all the same. And what if the bank becomes slow?

```text
Now the bank needs three seconds.
Ana                        202  after  500 ms  {"we are":"still working on it"}
Ana, three seconds later   200  after    0 ms  {"on its way":"black umbrella","home":"7.20 euros"}
```

After half a second, she hears a 202, *accepted*. She stops waiting, and the work does not even notice it. The accounts, the trips, the things, the words and the reader of letters have moved in from chapter [6.1](01-the-backend-engineers-job.md) without a single change. Rules do not care who waits, and how.

### Every waiting has an end

This is the server. Every phone gets a task, and nobody waits for anything without a limit:

```rust
pub async fn serve(office: Arc<Office>, door: TcpListener, stop: impl Future<Output = ()>) {
    let seats = Arc::new(Semaphore::new(SEATS as usize));
    let mut stop = pin!(stop);
    loop {
        let next = async {
            let seat = Arc::clone(&seats).acquire_owned().await;
            (seat, door.accept().await)
        };
        let (seat, phone) = tokio::select! {
            () = &mut stop => break,
            next = next => next,
        };
        match (seat, phone) {
            (Ok(seat), Ok((phone, _))) => {
                tokio::spawn(one_phone(Arc::clone(&office), phone, seat));
            }
            _ => sleep(Duration::from_millis(100)).await, // too many open lines. Not for ever
        }
    }
    drop(door);
    let quiet = async {
        let _ = seats.acquire_many(SEATS).await; // if we hold all seats, nobody sits any more
        office.quiet().await;
    };
    let _ = timeout(GOODBYE, quiet).await;
}
```

`select!` waits for two things at once, and goes on with the first one that is ready: the next phone, or somebody who tells us to stop. A `Semaphore` is a row of seats. Whoever comes in takes one, and when his task ends, for whatever reason, the seat is free again.

| Who waits? | For how long at most? | And then? |
| --- | --- | --- |
| We, for a whole letter | 10 seconds | We hang up |
| Ana, for her answer | Half a second | She hears that we are still working on it |
| A phone, for one of 15,000 seats | Until one is free | It waits in front of the door |
| A wish, for one of 20,000 hands | Not at all | *Too many people are here*, a 503 |
| We, for those who are inside, when we close | 5 seconds | We go home |

Do you remember the stranger from chapter [6.1](01-the-backend-engineers-job.md), who writes one sign every four seconds? He could hold a thread for nine hours, because nobody had ever been silent for too long. Now there is one limit around the whole letter, `timeout(LETTER, whole_letter(&mut phone))`. The program `strangers.py` sends five thousand of them to both servers:

```text
           threads   for each stranger   Ana waits   there after 15 s
6.1          5,001            13.6 KiB     0.09 ms             5,000
6.2              3             1.5 KiB     0.11 ms                 0
```

Look at the third column, too. Ana notices nothing, neither in the old house nor in the new one. Async makes nobody faster. It only makes waiting cheap.

### A queue that no log shows

We wanted to know whether we keep our promise: in 95 of 100 cases, an answer after half a second at most. So the example `burst` lets many people call in the same moment. With a hundred of them, everything was fine. With a thousand, it was not. Half of them had their answers after 0.27 seconds, but 95 of 100 only after 1.3. And in this long second, our server had nothing to do.

Where was the missing second? In front of the door. The system keeps a short queue there, for calls that nobody has accepted yet (chapter [4.10](../part-04-how-software-works/10-what-a-server-is.md)). Whoever opens his door with `TcpListener::bind` gets room for 128 of them, with Tokio as well as with the standard library. If the queue is full, the next call simply gets lost. Nobody says so, not to the phone, and not to us. Only the kernel counts it, under the name `ListenOverflows`, if you ask. *Who wakes up this phone?* Only its own alarm, after a whole second.

For this, we needed one more line, `door.listen(4_096)`:

![The missing second lies in front of the door. Two groups of bars for 3,400 people. With room for 128 calls in front of the door, 95 of 100 wait for up to 1,261 milliseconds. With room for 4,096 calls, it is 317, and this is less than the half second that was promised. Source: rides/burst.out](images/2-6-the-missing-second-lies-in-front-of.png)

*Two groups of bars for 3,400 people. With room for 128 calls in front of the door, 95 of 100 wait for up to 1,261 milliseconds. With room for 4,096 calls, it is 317, and this is less than the half second that was promised. Source: rides/burst.out*

Now 3,400 people can call at once, and the last one has his answer after 0.32 seconds. The phones even run on the same computer, and share its two cores with the server.

Our log would never have shown this. If you want to know how long people wait, measure where the people are.

### Going home

Every server stops one day, for example because a new version comes. The system says so with a signal, `SIGTERM`, and most programs fall over on the spot. Ours receives it in `main.rs`, and hands it to `serve` as a future with the name `stop`. Then the loop ends, and the door is closed. And how do we know when the last one has gone? We ask for *all* seats. As soon as we have them, nobody sits any more. It is the same with the hands that work on a wish.

```text
Ana taps, and 50 milliseconds later somebody says stop (SIGTERM).
João comes too late: the door is closed.
Ana                        201  after  250 ms  {"on its way":"black umbrella","home":"7.20 euros"}
The server: 'everybody has gone home', code 0
The last line of day.log: '\nbring 3 1 720 black umbrella\n'
```

This is called a **graceful shutdown**. Chapter 6.16 will need it for every new version.

## [L4] How it works inside: what if it stops exactly here?

### To cancel means to throw away

This question comes from chapter [6.1](01-the-backend-engineers-job.md), and nobody asks it as often as async Rust. A future is only a slip of paper, and whoever holds it can throw it away. No error flies, and nobody is told. The sleeper simply never wakes up again. This is called **cancelling**, and it happens more often than you think:

| Who throws something away? | What is it? |
| --- | --- |
| `timeout(..)` | The work, as soon as the time is up |
| `select!` | Every branch that has lost the race |
| `handle.abort()` | A whole task, at its next `await` |
| The end of `main` | All tasks that are still running |

It can only happen at an `await`. After it, everything that the sleeper held in his hands is tidied up: files are closed, locks are opened, and a `Nap` wipes its line off the slate. This is very convenient. But the world outside does not hear anything of it.

### Every stop, one after the other

This is Ana’s wish, as most people would write it at first:

```rust
async fn in_her_hands(world: World) {
    let asked = (world.bank.hold(UMBRELLA, PRICE), world.couriers.ask(UMBRELLA));
    let (hold, courier) = tokio::join!(asked.0, asked.1);
    if courier.is_none() {
        return world.bank.give_back(hold).await;
    }
    world.put();
    world.receipt().await;
}
```

What is left of it if it stops exactly here? For the worker in chapter [6.1](01-the-backend-engineers-job.md), we had to put a finger on every line. Here, a program can do this for us, because a future is only a value. The example `stops` lets the wish take one look, and throws it away. Then it takes a new wish and lets it have two looks, then three, and so on. After every stop, the world goes on for a minute. Then we look into the books of the bank and of the couriers.

```text
in her hands
  stops after look 0 (  0 ms)   right, and nothing has happened
  stops after look 1 (  0 ms)   WRONG: money held, courier booked
  stops after look 2 ( 90 ms)   WRONG: money held, courier booked
  stops after look 3 (250 ms)   right, and he comes
  done  after look 4 (253 ms)   right, and he comes
```

After the first look, both letters are in the post, and nobody can take them back. A moment later, the bank holds 7.20 euros, a courier is on his way to our office, and nobody in our house knows anything about it. After the second look, it is the line at 90 milliseconds from our sheet of paper. Ana holds a courier in her hands, and when she is thrown away, he falls to the ground.

From the third look on, everything is right. The line lies on the truck, and the driver brings it to the disk, whether somebody waits for it or not. This is the **point of no return**. Before it, you have to undo everything, and after it, you have to finish everything.

![Only a task of its own survives every stop. A table with four stops and three ways to write a wish. In her hands, two of the four stops leave her money held and a courier who waits. With a guard, it is better in one of them. With a task of its own, all four stops are right. Source: rides/stops.out](images/2-7-only-a-task-of-its-own-survives.png)

*A table with four stops and three ways to write a wish. In her hands, two of the four stops leave her money held and a courier who waits. With a guard, it is better in one of them. With a task of its own, all four stops are right. Source: rides/stops.out*

### Two ways out

**A guard.** Whoever knows Rust thinks of destructors first. As soon as a promise arrives, we give it to a `Guard`. If the guard is thrown away, he sends the promise back. This helps, but only for promises that have already arrived. No guard knows about an answer that is still on its way. And a destructor cannot `await`, so he cannot even wait for his own letter. He has to give it to somebody else.

**A task of its own.** This is the third column, and it is a single line:

```rust
async fn a_task_of_its_own(world: World) {
    let _ = tokio::spawn(in_her_hands(world)).await;
}
```

The work is the same as before, with all its holes. But Ana does not hold it in her hands any more. She only holds a handle, and if somebody throws the handle of a task away, the task [goes on](https://docs.rs/tokio/1.53.4/tokio/task/struct.JoinHandle.html). Our office does it like this.

Is everything safe now? Against tunnels, yes. But if somebody pulls the plug of our server, all tasks stop at once, exactly where they are, and we are back in the first column. Against this, only a slip on the disk helps, and it has to be written *before* the letter to the bank. The chapters 6.11 and 6.12 are about this slip.

### In Python, he is woken up once more

Python has another answer. If somebody cancels a task there, the sleeper is woken up one last time, with a `CancelledError`, exactly where he sleeps. He may tidy up, and he may even wait while he does it. This is `tidy` from the program `others.py`:

```python
    try:
        await ask_both(world)
    except asyncio.CancelledError:
        await world.post(BANK, "money held", take_back=True)
        await world.post(COURIERS, "courier booked", take_back=True)
        raise
    world.books.add("stored")
```

```text
tidy
  stops after 10 ms  right, and nothing has happened
  stops after 70 ms  right, and nothing has happened
  done               right, and he comes
```

This has its price, too. Whoever tidies up may need a long time, or never come to an end, and a careless `except` can swallow the message. In Rust, throwing away is certain, and it takes no time. But Rust 1.100 has no destructor that can wait. Each of the two languages has only one half of what you would like to have.

### Half a letter

There is a smaller sister of this problem, and she lives in loops. João writes slowly. First half a line arrives, and a little later the other half. In between, a bell rings three times, and our loop does something else for a moment:

```rust
    loop {
        let read = async {
            let mut text = String::new();
            let _ = line.read_line(&mut text).await;
            text
        };
        tokio::select! {
            text = read => return text,
            _ = bell.tick() => {}
        }
    }
```

It looks harmless. The example `half_letter` compares it with two others:

```text
a new reader after every ring:  "/4/bring\n"
the text stays on the table:    "POST /things/4/bring"
the same reader goes on:        "POST /things/4/bring\n"
```

At every ring, `select!` throws the reader away, and with him the half line that he was holding. The next reader begins with an empty sheet. In the second version, the text lies on the table: it belongs to `lines`, and nobody throws this away. In the third version, the same reader goes on after every ring, because `select!` only gets `&mut read`.

If you may throw a future away and begin again without any harm, it is called **cancel safe**. Tokio [says it](https://docs.rs/tokio/1.53.4/tokio/macro.select.html#cancellation-safety) for its functions:

| If you throw this away | You lose |
| --- | --- |
| `recv()` of a channel, `accept()`, `read()`, `next_line()`, `tick()` | Nothing |
| `read_exact()`, `read_line()`, `write_all()` | What has already been read, or how much has been written |
| `send(letter)`, when the channel is full | The letter |
| `lock()`, `acquire()` | Your place in the queue |

For your own functions, ask the second half of our question. *What does it hold until then?* If it holds nothing that exists only there, you may throw it away.

## [L4] How it works inside: what does he hold while he sleeps?

### The key of the shelf

Somebody takes the key of the shelf, which is a lock, and then waits for the bank:

```rust
    tokio::spawn(async move {
        let mut things = shelf.lock().unwrap();
        sleep(Duration::from_millis(250)).await; // the bank
        things.clear();
    });
```

The compiler refuses this. Its answer is long, and this is the middle of it:

```text
note: future is not `Send` as this value is used across an await
   --> src/bin/key.rs:12:43
    |
 11 |         let mut things = shelf.lock().unwrap();
    |             ---------- has type `std::sync::MutexGuard<'_, Vec<&str>>` which is not `Send`
 12 |         sleep(Duration::from_millis(250)).await; // the bank
    |                                           ^^^^^ await occurs here, with `mut things` maybe used later
```

Read it slowly. It is the second half of our question. The compiler knows exactly what he holds when he falls asleep, and it does not like it.

Why not? Because nobody knows in which bed he will wake up. Tokio has several workers, and whoever has nothing to do takes the next one from the queue. The example `beds` lets 10,000 people take five naps each. With two workers, somebody woke up in another thread after 23,431 of 50,000 naps. So everything that he holds must be allowed to change the thread, and this is what the word `Send` means. The key of a standard lock is not. The thread that has closed it must open it again.

This error protects you from something worse. Imagine that it were allowed. Ana sleeps with the key in her hand, and waits for the bank. João wants to look at the shelf, and blocks one worker. Somebody else blocks the other one. Now the bank answers. But no worker is left who could look at Ana, and she has the key. The whole house stands still.

So **decide while you are awake, and let go before you sleep.** Our office does it like this. Then the ordinary lock of the standard library is the right one, also in an async program, and Tokio [says so itself](https://docs.rs/tokio/1.53.4/tokio/sync/struct.Mutex.html). Tokio has a `Mutex` that you may hold while you sleep. You need it only if the thing behind the lock has to wait itself, for example a line to a database. And even then, it is often better to give this thing to a task of its own, as we have done with the truck.

### A list that belongs to somebody else

```rust
    let things = vec!["black umbrella"];
    tokio::spawn(async { println!("{} things", things.len()) });
```

```text
error[E0373]: async block may outlive the current function, but it borrows `things`, which is owned by the current function
```

A task can live longer than the function that has begun it. Whatever it has only borrowed could be gone when it wakes up. So a task must own everything that it holds. Write `async move`, or give it a copy, or an `Arc` if several people need the same thing. If you do not need a task, it is easier. `join!` may borrow, because nobody goes on before all of them are ready.

### A finger that points at himself

Now we come to the strange word `Pin`. Look at what this one holds when he falls asleep:

```rust
    let mut work = async {
        let text = *b"black umbrella";
        let what = &text[6..]; // it points at words that lie in the same task
        std::future::ready(()).await;
        println!("{}", String::from_utf8_lossy(what));
    };
```

He holds a text, and a finger that points into this text. What happens if somebody carries him to another place in the meantime? The example `moved` tries it, with a note that we have made by hand:

```text
on my table, it points at the umbrella: true
in the cupboard, it still does:         false
carried in a cupboard, with the key:    true
```

In Rust, moving something means that its bytes are copied to another place. The finger still points at the old place, and something else may lie there by now. It is the same in the street. The one who knocks knows only the house. If somebody moves to another house in his sleep, the stick taps on the wrong window.

`Pin` is a promise against this: **from now on, nobody carries him away.** This is why `poll` wants a `Pin<&mut Self>`, and not simply a `&mut Self`. Before the first look, you may carry a future wherever you like. After it, he stays where he is. There are two ways to promise it:

- `pin!(work)` keeps him in this function, up to its end.
- `Box::pin(work)` puts him into a box. You may give away the key of the box, as in the third line above, and he himself stays in his place.

In your own code, you will meet this in three places only. The first is a `select!` in a loop that goes on with the same future, such as `&mut stop` in our server. The second is a list of futures, and the third is a `poll` that you write by hand. If you forget it, the compiler says that something `cannot be unpinned`, and it recommends `pin!` or `Box::pin` itself.

## [L4] A real one: six places where somebody waits

The people behind Tokio have written a small server for learning, [mini-redis](https://github.com/tokio-rs/mini-redis). It is a cupboard with labels on its drawers. You put something in, you ask for it, and if you like, it disappears after a while. Most of it stands in two files, [server.rs](https://github.com/tokio-rs/mini-redis/blob/3d93b42bc363220f85af4fc9e1bebd35b588a4a3/src/server.rs) and [db.rs](https://github.com/tokio-rs/mini-redis/blob/3d93b42bc363220f85af4fc9e1bebd35b588a4a3/src/db.rs). We have read them as they were on December 29, 2026, and wherever somebody waits, we have asked our question:

| Where does somebody wait? | Who wakes him up? | What does he hold until then? |
| --- | --- | --- |
| `acquire_owned()`, for one of 250 seats | A connection that ends, and gives its seat back | Nothing |
| `accept()`, for the next call | The kernel | One seat |
| `sleep(..)`, after a mistake at the door | The clock, after 1, 2, 4 and up to 64 seconds | One seat |
| `read_frame()`, for the next letter, or for the end of the day | The kernel, or somebody who closes the house | Nothing that could get lost |
| `shutdown_complete_rx.recv()`, until everybody has gone | The last task that drops its `Sender` | Nothing |
| `sleep_until(when)` or `notified()`, until the next drawer has to be emptied | The clock, or somebody who brings an earlier time | Nothing |

Three of them are worth a second look.

- **The fourth one is cancel safe, and this is no luck.** When the house is closed, `select!` throws `read_frame()` away in the middle of a letter. But the half letter is not in its hands. It lies in a buffer of the connection, like our text on the table.
- **The fifth one listens to a silence.** Every connection holds a `Sender`, and none of them ever sends anything. When the last one has gone, the channel is over, and this wakes up the receiver. We have asked for all seats instead. The idea is the same.
- **The last one is Mrs Waters.** One task sleeps until the first time on a list. If somebody brings a thing that has to disappear even earlier, `notify_one` wakes him up, and he looks at his list again. If it is later than the first one, nobody disturbs him.

Both files together have 739 lines, and most of them are comments that explain exactly such things. If you have one afternoon for async Rust, spend it there.

## [L4] In practice

### Which tool knocks?

In an async program, somebody always sleeps until somebody else has news for him. Tokio has a [tool](https://docs.rs/tokio/1.53.4/tokio/sync/index.html) for every kind of news. Inside, all of them work like our slate from L3: a list of wakers, and somebody who goes through it.

| What do you want? | Take | Where have you seen it? |
| --- | --- | --- |
| Send many letters to one | `mpsc`, a letter box | The clerk, a few lines further down |
| Give one answer to one person | `oneshot` | The driver tells somebody that his line has arrived |
| Show everybody the newest state | `watch`, a board on the wall | Twenty taps wait for the same wish |
| Tell everybody every single piece of news | `broadcast` | Not yet. Perhaps for the live map in chapter 6.13 |
| Say only: *look again* | `Notify`, a bell | Something lies on the truck |
| Let only so many in | `Semaphore`, a row of seats | Phones in the house, and wishes in our hands |
| Wait for all of them | `join!`, or a `JoinSet` for many tasks | The bank and the couriers |
| Wait for the first of them | `select!` | The next phone, or the end of the day |

### A clerk with a letter box

If many people want to change the same thing, chapter [4.5](../part-04-how-software-works/05-concurrency.md) recommends one owner. In async Rust, this is a task with a letter box. In the example `clerk`, the free couriers belong to him:

```rust
async fn clerk(mut letters: mpsc::Receiver<Letter>) {
    let mut free = VecDeque::from(["Rui", "Inês"]);
    while let Some(letter) = letters.recv().await {
        match letter {
            Letter::Need(answer) => {
                if let Err(Some(courier)) = answer.send(free.pop_front()) {
                    free.push_front(courier); // nobody waits for him any more, so he stays free
                }
            }
            Letter::Back(courier) => free.push_back(courier),
        }
    }
}
```

Whoever needs a courier writes a letter. He puts a `oneshot` into it, like a stamped envelope for the answer:

```rust
async fn ask(post: &mpsc::Sender<Letter>) -> Option<Courier> {
    let (answer, window) = oneshot::channel();
    post.send(Letter::Need(answer)).await.ok()?;
    window.await.ok()?
}
```

There is no lock that somebody could hold while he sleeps. When the last `Sender` is gone, `recv` says `None`, and the clerk goes home. His box has room for 32 letters. If it is full, `send` sleeps until there is room again. So whoever writes too much is slowed down, and this is the backpressure from chapter [4.5](../part-04-how-software-works/05-concurrency.md). There is also a box without a limit, `unbounded_channel`. It never makes anybody wait. It fills the memory instead.

Now the second half of our question. João asks for a courier, and then he disappears:

```text
João goes away before his letter has been read:       Maya gets Some("Inês")
João goes away when the answer is already in his box: Maya gets None
```

In the first line, the clerk notices it. Nobody waits for this answer any more, so `send` gives him the courier back. In the second line, the answer already lies in the box of João, and nobody will ever open it. Inês is lost, although every single line of the program is right. Exercise 10 brings her home.

### Seven habits

1. **Give every waiting an end.** Put the limit around the whole thing, such as a whole letter, and not around every small step.
2. **Decide while you are awake.** Nobody falls asleep with a key in his hand. The checker `clippy` helps with this, under the name `await_holding_lock`.
3. **If something must be finished, give it a task of its own.** For everything else, it is good that you can throw it away.
4. **Keep the handles.** If a task falls over, all others go on. This is good for them, but apart from a line in the log, nobody hears of it. Only the handle knows, so somebody has to ask it.
5. **Step back.** From one `await` to the next, it should not take longer than 10 to 100 millionths of a second. This rule of thumb comes from [Alice Ryhl](https://ryhl.io/blog/async-what-is-blocking), who works on Tokio. Whoever needs more time goes to `spawn_blocking`, or to a thread of his own.
6. **Tidy up before you go to bed.** What somebody holds at an `await`, he holds as often as there are people who wait. If you ask `clippy` for `large_futures`, it shows you the heaviest ones.
7. **Give a limit to everything that can grow:** seats, hands, letters and boxes. And look at the queue in front of your door, too.

### A clock that jumps

How do you test that a stranger has to go after ten seconds? You do not want to wait for ten seconds, and with a hundred such tests, you cannot. For this, Tokio lets the clock stand still, with its feature `test-util`:

```rust
#[tokio::test(start_paused = true)]
async fn one_sign_every_four_seconds_is_too_slow() {
    let rides = house("slow-letter", 25, 1).await;
    let begin = Instant::now();
    let mut phone = TcpStream::connect(rides.address).await.unwrap();
    let mut signs = 0;
    while phone.write_all(b"x").await.is_ok() && signs < 100 {
        signs += 1;
        sleep(Duration::from_secs(4)).await;
    }
    assert!((3..=6).contains(&signs), "{signs} signs in {:?}", begin.elapsed());
}
```

Whenever everybody sleeps, the clock [jumps](https://docs.rs/tokio/1.53.4/tokio/time/fn.pause.html) to the first line on the slate. So ten seconds take no time at all, and a test that needs exactly 250 milliseconds says the same on every computer. The example `stops` lets the world go on for a minute after every stop, and it is ready at once.

Be careful with real lines, however. The clock does not know that a letter is on the road, and it may jump while nobody is asleep in truth. For the neighbours, take stand-ins.

### A letter that is late

Our own first version had a mistake, and all tests were green. No courier is free, so Ana hears *sorry*, and we write to the bank that it should give the money back. She taps again at once. A courier has just come home, and the new wish holds her money for the second time. No test complained, because in our small world, every letter needed the same time.

On a real road, one letter can overtake another. Then the old letter, *give it back*, arrives after the new one, *hold it*. The bank gives back the new money. The courier comes, and nobody has paid him. Since then, our bank has a function for the tests, `next_letter_is_late`, and Ana may only try again when the old money is really back.

So do not only test what your neighbour says. Test when he says it, and in which order.

### What goes wrong

| What do you see? | What is behind it? | What helps? |
| --- | --- | --- |
| Nothing happens, and there is no error | Nobody has asked the future | Take the warning *futures do nothing* seriously. And do not hide it with `let _ =` |
| `future cannot be sent between threads safely` | He falls asleep with something that must not change the thread | Let go before the `await` |
| `may outlive the current function` | A task has only borrowed something | `move`, a copy or an `Arc` |
| `cannot be unpinned` | Somebody could still carry him away | `pin!` or `Box::pin` |
| Everybody is slow at the same time, and the processor is busy | Somebody calculates, and does not step back | `spawn_blocking` |
| Everything stands still, and the processor has nothing to do | Nobody knocks, or two wait for each other | Ask *who wakes him up?* at every `await`. A tool such as [tokio-console](https://github.com/tokio-rs/console) shows you all tasks |
| The memory grows from hour to hour | Tasks or letter boxes without a limit | A `Semaphore`, and a box with a limit |
| Now and then, somebody waits for exactly one second | The queue in front of the door is full | A longer one, with `listen` |
| Money is held, and nobody comes | Somebody was thrown away in the middle | A task of its own, and a slip on the disk (chapter 6.12) |

## [L4] Guarantees and limits

What can you rely on now, and how do we know it?

| What happens? | What does the server do? | How do we know? |
| --- | --- | --- |
| Ana taps twenty times | One courier comes, and one line stands on the disk | A test |
| Somebody says *he comes* | Only somebody with a `Receipt` can say it, and only the disk gives one | The compiler |
| Her phone is gone in the middle | The work goes on, and the next tap finds the answer | A test, and `talk.py` |
| The bank needs three seconds | After half a second, she hears that we are still working on it | A test, and `talk.py` |
| No courier is free | She hears it, and her money goes back | A test |
| She taps again at once, and an old letter is late | Nothing gets mixed up | A test |
| Somebody writes one sign every four seconds | He has to go after ten seconds | A test, and `strangers.py` |
| 3,400 people come at the same time | The last one has his answer after 0.32 seconds | `burst` |
| A new version comes | Whoever is inside gets his answer first | A test, and `talk.py` |

And what can it still not do? The first four lines of this list are serious.

| What happens? | What is left? | Where does it go on? |
| --- | --- | --- |
| Somebody pulls the plug between the bank and the disk | Her money is held, a courier waits, and nobody knows why | 6.11 and 6.12 |
| Two servers work with the same folder | Two couriers come, as in chapter [6.1](01-the-backend-engineers-job.md). Each of them keeps the shelf in its own memory | [6.5](05-relational-databases-in-depth.md) |
| The work itself falls over, because of a mistake of ours | The line may already be stored. Still, Ana hears *please try again later* for ever, up to the next morning | Exercise 14, and 6.12 |
| Somebody finds out her badge | He gets everything that is hers | [6.9](09-authentication-and-authorization.md) |
| The house is full | Whoever comes now waits in front of the door, and does not know why | 6.10 and 8.11 |

The first line is the real price of asking the bank and the couriers. As long as we only wrote to our own disk, there was one single point of no return. Now there are three houses with books of their own, and no `await` in the world can close them in the same moment. Async helps you to wait for others. It does not help you to agree with them.

## [L5] Inside Tokio

### Two workers, and three queues

Our street had one loop, and one queue. Tokio starts a worker for each core. If all of them took their people from the same queue, they would stand in each other’s way. So everybody has a queue of his own, and there is one more for all:

![Whoever has nothing to do takes half of what his neighbour has. Two workers, each with a queue of his own, and one queue for everybody above them. Worker 1 has eight people in his queue, and worker 2 has none. A thick arrow leads from one to the other: he takes half of them. If there is nothing to take, he sleeps at the kernel](images/2-8-whoever-has-nothing-to-do-takes-half.png)

*Two workers, each with a queue of his own, and one queue for everybody above them. Worker 1 has eight people in his queue, and worker 2 has none. A thick arrow leads from one to the other: he takes half of them. If there is nothing to take, he sleeps at the kernel*

The [rules](https://docs.rs/tokio/1.53.4/tokio/runtime/index.html#detailed-runtime-behavior) are written down, although they may change:

- **Whoever is woken up by somebody who has his turn right now comes next.** The two probably have something to do with each other, and what they need still lies on the desk. But this works at most three times in a row. Otherwise, two friends could pass the turn to each other for ever.
- **Whoever is woken up from outside goes to the common queue.** This is the case for everybody who waits for `spawn_blocking`, for example.
- **Whoever has nothing to do takes half of a neighbour’s queue.** This is called **work stealing**. It is the reason why nobody knows in which bed he will wake up, and why everything that he holds has to be `Send`.
- **And if there is nothing to take?** Then the worker goes to sleep himself. One of them does it at the kernel, with a list of all lines, and with the first time on the slate. So the one who knocks has no job of his own in Tokio. He is a worker who has nothing else to do.

If there is always something to do, somebody looks after the lines and the slate from time to time, after 61 people at the latest.

The slate itself is more clever than ours. Our `BTreeMap` has to look for the right place for every line. In Tokio, it is a wheel with six rows of 64 places. In the first row, every place is one millisecond, in the second one 64, and so on, and the six rows reach for two years. This is quick, but it only knows whole milliseconds. So nobody is woken up too early, and many a little too late.

### A heart that stops

Now you can explain something that many people never understand. In the example `heart`, one task beats like a heart, every ten milliseconds. Meanwhile, others do something for 300 milliseconds. There are two workers:

```text
while others do this                          the longest pause of the heart
1000 x tokio::time::sleep(..).await              10 ms
   1 x std::thread::sleep(..)                    10 ms
   2 x std::thread::sleep(..)                   300 ms
   2 x a calculation                            300 ms
   2 x a calculation in spawn_blocking(..)       13 ms
   2 x a calculation with yield_now().await      10 ms
```

A thousand people who sleep disturb nobody. A single one who blocks often disturbs nobody either, and this is the mean part of it: your test has a single one. Only if it is the worker who listens to the lines, one is enough, and chapter [6.3](03-http-service-from-scratch.md) measures this. With the second one, both workers are gone. Now nobody goes from bed to bed any more, and nobody stands in the street. The heart does not stop because it is ill. Nobody is awake who could knock.

The formula from L3 says the same: *r · s / c*. For the heart, two people with 300 milliseconds each stand in front of two workers, and so the knock is 300 milliseconds late.

### A budget for everybody

Can somebody write `await` in every line, and still never step back? Yes. Imagine a letter box with three million letters. Whenever he asks for the next one, it is already there. So he never sleeps, and never says `Pending`.

This is why Tokio gives everybody a [budget](https://tokio.rs/blog/2020-04-preemption). After 128 letters, the box says `Pending`, although there is another one, and wakes him up again at once. He goes back to the end of the queue, and the others have their turn. The example `greedy` empties such a box on a single thread, with a budget and without one:

```text
with a budget       58 ms, and in this time, the others have  23437 turns
without a budget    49 ms, and in this time, the others have      0 turns
```

Three million letters divided by 128 are 23,437. It costs nine milliseconds, and nobody has to starve. But the budget only helps where you wait for things of Tokio. For a calculation, nobody can take the pen out of your hand.

### Woken up, and still not asked

The last one is the most difficult, and it has got its name only recently. Clara is in the cellar, and she has the key. Oscar asks for it. After a tenth of a second, he does not want to stand around any more. He begins with something else, and needs the key for this as well:

```rust
async fn both_questions(key: &Mutex<()>) {
    let mut first = pin!(cellar(key));
    tokio::select! {
        () = &mut first => {}
        () = sleep(SHORT) => cellar(key).await, // `first` still lives, but nobody looks at it
    }
}
```

```text
his first question waits   Clara has gone home: true, Oscar still waits after an hour
he takes it back           Clara has gone home: true, Oscar is ready
```

Clara has gone home long ago. Nobody is in the cellar. Still, Oscar waits after an hour, and he would wait for ever. What has happened?

When Clara came out, she gave the key to the first one in the queue. This was Oscar’s first question. The stick knocked, as it should, and Oscar woke up. But he is in the other branch by now, and he only asks his second question. The second one waits for the key. The first one *has* the key, and nobody will ever ask it again.

Everybody has kept the rules here, and nobody has forgotten to knock. **To be woken up is not enough. Somebody has to ask.** At the company Oxide, a small mistake of this kind stopped nearly every request to a server. They have [described it](https://rfd.shared.oxide.computer/rfd/609), and given it a name: **futurelock**.

What can you do about it?

- **Give the first question to a task of its own**, and wait for its handle. Then the runtime asks it, whatever you do in the meantime.
- **Or take it back** before you wait for something else. In the second line above, `select!` holds the future itself, and not only a `&mut` to it. So the first question is thrown away together with its place in the queue.
- **Be careful with this shape:** a `select!` with `&mut future` in one branch, and an `await` behind the arrow of another one. This is where it happens.

## [L5] Is it worth it?

### What we paid, and what we got

“So”, asks Clara, “was it a good idea?” Let us put both houses side by side:

|  | The house of 6.1 | The house of 6.2 |
| --- | --- | --- |
| One person, alone in the house | 0.09 ms | 0.11 ms |
| 5,000 strangers who write slowly | 5,001 threads, 66 MiB | 3 threads, 7 MiB |
| How long can one of them stay? | Nine hours | Ten seconds |
| 10,000 lines on the truck, up to the last receipt | 493 ms | 12 ms |
| Lines of code for the truck, the office and the server, without tests | 330 | 444 |
| Packages of others | 0 | 13 |

Look at the second line honestly. 66 MiB are nothing for a server with a few gigabytes. Many people begin with async because of the memory, and for 3,400 guests, this is no good reason. A house with threads would have carried them, too.

The good reasons are others:

- **You can stop everything.** A thread that waits, for example in a `read`, cannot simply be sent away. A future can, at every `await`. All our limits come from this, and so does the polite way home.
- **You can wait for two things at once.** The bank and the couriers, the next phone or the end of the day: these are single lines here. With threads, each of them needs a helper of its own.
- **The crowd is gone.** Nobody has to give ten thousand threads their turn any more, only to tell them that they may go on sleeping.
- **Your neighbours speak async.** `hyper`, `axum`, `sqlx` and `tonic`, which we need in the next chapters, are made for it.

And this is the bill: `Pin`, `Send`, thirteen packages, and a new kind of mistake at every `await`. *What is left if it stops exactly here?* In the old house, only a crash could ask this question. In the new one, every tunnel asks it.

### When is a thread better?

| What do you have? | What do you take? |
| --- | --- |
| Some hundred guests, and code that is easy to read | A thread for each of them. This is not old-fashioned |
| A long calculation, or a model | As many threads as there are cores, and nobody else on them |
| A small program that does one thing after the other | Nothing at all. A `main` is enough |
| One single thing that blocks, such as a disk or an old library | One thread, or `spawn_blocking`, and a channel to it |
| Many guests who mostly wait, and neighbours who are slow | Async |

Both can live in the same program. Our driver does it: he sleeps like a task, and sends a thread to the disk.

Before you write the first `async`, ask four questions:

1. How many people wait at the same time?
2. Do they wait, or do they calculate?
3. Do you have to stop something in the middle, or to wait for two things at once?
4. What do the packages speak that you need anyway?

### What others do

Every language has the same three problems, and each of them has chosen other answers:

| Language | When does the work begin? | Who steps back? | How do you stop it? |
| --- | --- | --- | --- |
| Rust | When somebody asks | You, at an `await` | You throw it away, and it hears nothing |
| Python | When somebody asks, or as soon as it is a task | You, at an `await` | It is woken up once more, [with an exception](https://docs.python.org/3/library/asyncio-task.html#task-cancellation) |
| JavaScript | [At once](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Statements/async_function), up to the first `await` | You, at an `await` | You send a signal along, and it has to look at it |
| C# | [At once](https://learn.microsoft.com/dotnet/csharp/language-reference/keywords/async), up to the first `await` | You, at an `await` | The same, with a `CancellationToken` |
| Go | At once | The runtime, [even in the middle of a loop](https://go.dev/doc/go1.14#runtime) | The same, with a `context` |
| Java, with [virtual threads](https://openjdk.org/jeps/444) | At once | The runtime, wherever it waits | You interrupt it, and it is woken up with an exception |

Of these six, only Rust lets you throw away any work at an `await`, without asking it. This is why a `timeout` is so easy here, and why this chapter needed a whole layer for the question of what is left.

Which way is better? People argue about it with good reasons. Armin Ronacher has written that [threads beat async](https://lucumr.pocoo.org/2024/11/18/threads-beat-async-await/), and one of those who have built async Rust has answered, long before, with [an explanation](https://without.boats/blog/why-async-rust/) of why it had to look like this. Read both. For a server that will meet many slow neighbours, we stay with Tokio, and from here on, the whole of Part VI does.

## Summary

- Most people in a house wait. If one is awake and has a stick, all others can sleep. At every `await`, ask: ***who wakes him up, and what does he hold until then?***
- A future is a slip of paper. It does nothing until somebody asks it, and it can only say `Ready` or `Pending`. Whoever says `Pending` has given his waker to somebody.
- The compiler turns an `async fn` into a house with a room for every place where he can fall asleep. In each room lies only what is still needed, and you can ask for its size.
- One thread was enough for a hundred thousand people who wait. Async makes waiting cheap. It makes nobody faster.
- A task that blocks is worse than a thread that blocks. With the old truck, ten thousand people waited longer than before. With a driver, it was 12 milliseconds instead of 493.
- To cancel means to throw away. It can happen at every `await`, nobody is told, and letters in the post cannot be taken back. If something must be finished, give it a task of its own.
- Nobody goes to bed with a key in his hand. A task owns what it holds, everything in it may change the thread, and after the first look, nobody carries it away.
- Every waiting has an end, and everything that can grow has a limit. This also holds for the queue in front of the door, which no log shows.
- Two people who do not step back can stop a whole house with two workers, and even the one who knocks.
- To be woken up is not enough. Somebody has to ask.
- For a few hundred guests, threads are still a good choice. The best reason for async is not the memory. You can stop everything, and wait for several things at once.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Future** | A value that is not ready yet, and that you can ask |
| **Poll** | The question *are you ready?* |
| **Waker** | The stick. Whoever has it can wake up one certain task |
| **Executor** and **reactor** | The one who goes from bed to bed, and the one who knows when somebody has to be woken up |
| **Runtime** | Both of them together, such as Tokio |
| **Task** | A future that belongs to a runtime |
| **To block** | To wait, and to keep the thread |
| **To cancel** | To throw a future away before it is ready |
| **Cancel safe** | You may throw it away and begin again, and nothing is lost |
| **Point of no return** | Before it, you have to undo everything. After it, you have to finish everything |
| **`Send`** | It may change the thread |
| **`Pin`** | From now on, nobody carries it away |
| **Semaphore** | A row of seats |
| **Graceful shutdown** | Close the door, and wait until everybody has gone |
| **Work stealing** | Whoever has nothing to do takes half of a neighbour’s queue |
| **Budget** | How many steps somebody may take before he has to step back |
| **Futurelock** | Woken up, and still not asked |

## Exercises

1. **L3.** Who wakes him up? (a) `sleep(time).await` (b) `phone.read(..).await` (c) `letters.recv().await` (d) `key.lock().await` (e) `handle.await` (f) `std::future::pending::<()>().await`
2. **L3.** Take your sheet of paper again. Ana, João and Maya tap at 0, 10 and 20 milliseconds. The bank needs 200 now, the couriers 50, and the disk 3. Write the slate line by line. How often does the thread have to look? When does Maya have her answer?
3. **L3.** Somebody reads a letter of 8,192 bytes into an array, counts its lines, and then takes a nap. After the nap, he only needs the number. How many bytes does he hold? A colleague writes `drop(letter);` before the nap. Does this help? Guess, and then ask `size_of_val`.
4. **L3.** Write two bad sleepers. The first one says `Pending`, and gives his waker to nobody. The second one rings his own alarm at once, with `context.waker().wake_by_ref()`, and says `Pending`. What happens to each of them? How often is the second one asked in 250 milliseconds?
5. **L3.** `Bring` asks the bank, and then the couriers. Build it so that both are asked at the same time. What lies in the rooms now? How long does a wish take before and after?
6. **L4.** A neighbour needs 100 milliseconds for every letter. How long do these take, and why? (a) `ask().await; ask().await;` (b) `let (a, b) = (ask(), ask()); a.await; b.await;` (c) `join!(ask(), ask());` (d) the same as (b), but with `spawn(ask())` twice.
7. **L4.** The bank needs three seconds, and our office has 20,000 hands. How many new wishes a second can we take for ever? And if 10,000 come in a second, when does the first one hear *too many people are here*?
8. **L4.** In the example `stops`, the guard lets go of the money and the courier as soon as the line lies on the truck. Somebody finds this careless, and moves both `keep()` behind the receipt. At which stop is it wrong now, and why?
9. **L4.** These futures stand in a `select!` in a loop, and are made anew in every turn. Which of them may you throw away? (a) `letters.recv()` (b) `phone.read_exact(&mut letter)` (c) `post.send(letter)` (d) `sleep(ten_seconds)`, next to a bell that rings every five seconds.
10. **L4.** Inês lies in the letter box of João, and he will never open it. Bring her home.
11. **L4.** In `office.rs`, let Ana try again as soon as she has heard *sorry*, and not only when her money is back. Which test becomes red, and what has happened in it?
12. **L4.** Break the server twice, and guess first which tests notice it. (a) A letter may take as long as it likes. (b) In the yard, nobody rings the bell. What do you learn about tests from (b)?
13. **L5.** Maya wants to compare the photo of an umbrella with all other photos. This is a calculation of 300 milliseconds, and she calls it in the middle of `route`. There are two workers, and five such letters come in a second. What do all other guests notice? What if seven come? What do you suggest to her?
14. **L5.** We make a mistake, and the work falls over just after the disk has said yes. What does Ana hear at her next taps? What stands on the disk? Why does `catch_unwind` not simply solve it?
15. **L5.** Repair Oscar’s two questions in three different ways. Which one would you choose for a large program with many authors?
16. **L5.** Threads, async, or nothing of both? (a) A program that makes 10,000 photos smaller every night. (b) A chat with 200,000 open lines. (c) A script that reads one file, and writes another one. (d) A service that asks four neighbours for every wish, and may wait for at most 200 milliseconds. (e) An old library that needs two seconds for every call, and does not allow two calls at the same time.

### Answer sketches

1. (a) The clock, through the slate. (b) The kernel, as soon as signs arrive, or the line is closed. (c) Whoever sends a letter, or the last `Sender` that goes away. (d) Whoever gives the key back. (e) The task, when it is done, has fallen over, or was stopped. (f) Nobody, ever. This is useful for a branch of `select!` that should never be ready.
2. Twelve looks, four for each of them. Maya has her answer at 223 milliseconds, and this is 203 after her tap. The program counts 14, because there, João and Maya sleep from the beginning, and an alarm wakes them for their tap.
3. 8,232 bytes, although nobody needs the letter any more. And `drop` does not help. An array of numbers can be copied, so `drop` gets a copy, and the original stays in bed. The compiler even warns you. With a block around it, or in a function of its own that is not `async`, it is 40 bytes.
4. The first one sleeps for ever, and no message says so. The second one is right, and gets up in time. But he is asked about three million times, and the thread never sleeps. A nap needs two looks.
5. One room for both, `AtBoth`, with the two questions and a place for each answer. As soon as both places are full, he goes on. 340 milliseconds become 250.
6. (a) 200. (b) 200 as well. Nobody has asked `b` before `a` was ready, so nothing has begun. (c) 100. (d) 100. A task begins without being asked. In JavaScript, (b) would need 100.
7. Everybody stays for 3.003 seconds, so 20,000 hands are enough for about 6,660 wishes a second. With 10,000, all hands are full after two seconds.
8. At the third stop. The line already lies on the truck, and the driver will store it. But the guard has just given back the money and sent the courier home. It is promised, and nobody comes. After the point of no return, nothing may be undone any more.
9. (a) Yes. (b) No. A part of the letter is already in the buffer, and nobody knows how much. (c) No, the letter is lost if the box is full. First `reserve()` a place, and then put it in. (d) Nothing is lost, but the patience begins from the start in every turn. So the ten seconds are never over. Make one `sleep` before the loop, and use `&mut`.
10. Make a courier out of the name, with a destructor that writes the letter `Back`. Now it does not matter who drops her, and where. She goes home by herself.
11. `a_new_try_does_not_meet_the_old_one`. The letter *give it back* was late, and has given back the money of her new wish. The courier comes, and the bank holds nothing.
12. (a) `one_sign_every_four_seconds_is_too_slow`. (b) None becomes red. The tests simply do not end, and after a minute, they are still waiting. A forgotten knock is not an error. It is a silence. So your tests need an end for every waiting, too.
13. Five letters need 1.5 seconds of work in every second, and there are only two for it. So the workers are busy for 75 percent of the time, and again and again, both are gone at once. Then everybody else waits for 300 milliseconds, and sometimes for longer. With seven, it is more than there is, and the queue grows without an end. She should put the photo aside, and give it to a worker (chapter [6.1](01-the-backend-engineers-job.md)), or at least to `spawn_blocking`, with a `Semaphore` that has as many seats as there are cores.
14. A 500, *please try again later*, at every tap, and `bring 3 1 720` stands on the disk. Only a new start in the morning puts it right. You can catch the fall. But then you have to know whether the line was stored, and the one who knew it has just fallen over. So look into the archive, and not into your memory. Chapter 6.12 builds on this.
15. Give the first question to a task of its own, and wait for its handle. Or take it back before you ask again. Or do not wait inside of a branch: let `select!` only say what has happened, and go on after it. The first way is the safest one for many authors. The runtime asks everybody, and nobody has to remember anything. In our example, Oscar is ready after 300 milliseconds.
16. (a) As many threads as there are cores. (b) Async. (c) Nothing of both. (d) Async, with a `timeout` around all four. (e) One thread that owns the library, and a channel to it.

## Interview questions

- **L3. What happens if you call an `async fn`, and do not wait for it?** Nothing. I get a value that knows what has to be done, and no line of it has run. The compiler warns me about it.
- **L3. What is the difference between a thread and a task?** A thread has a stack of its own, and the kernel decides when it runs. A task is a value of a known size. It runs on a thread of somebody else, and gives it back whenever it has to wait.
- **L3. How does an `await` work inside?** The function has become an `enum` with a room for every `await`. The runtime asks it whether it is ready. It asks the one for whom it waits, and if he says `Pending`, everybody says `Pending`. He has kept the waker, and when it is time, he uses it. Then the question comes again.
- **L3. What is a waker for?** So that nobody has to ask again and again. It puts one certain task back into the queue. If somebody says `Pending` without giving his waker away, he sleeps for ever.
- **L3. Does async make a server faster?** Not for a single person. It makes waiting cheap, so many more people can wait at the same time. If the processor is the limit, it does not help at all.
- **L3. Why must you not block in an async function?** Because the thread belongs to everybody. With two workers, two tasks that block are enough, and everything stands still, even the clock.
- **L3. `join!` or `spawn`?** With `join!`, both stay in my hands. They may borrow from me, and if I am thrown away, they are, too. With `spawn`, it becomes a task of its own. It has to own everything, may run on another core, and goes on without me.
- **L4. What does it mean to cancel a future, and what is left?** Somebody drops it at an `await`. Its destructors run, and nothing else. What it has already done outside stays as it is: a letter in the post, or money that is held.
- **L4. How do you make sure that a payment is not stopped in the middle?** I give it a task of its own, and the one who waits only holds the handle. Against a crash, this is not enough. For this, I write down before the first letter what I am going to do.
- **L4. What does *cancel safe* mean?** I may throw the future away and begin again, and nothing is lost. `recv` is, and `read_exact` is not, because it may already have read a part.
- **L4. When do you use the `Mutex` of Tokio?** Only if I have to hold it across an `await`. For ordinary data, I take the one of the standard library, and let go before I wait. Often, a task that owns the thing is even better.
- **L4. The compiler says that your future is not `Send`. What do you do?** I look for what lives across the `await`. Mostly, it is the guard of a lock, or an `Rc`. I end its life before, with a block, or in a function of its own.
- **L4. What is `Pin` good for?** An async function can hold a reference to its own values. If somebody moved it, this reference would point at the old place. `Pin` promises that nobody moves it any more. I need it when I want to go on with the same future in a `select!`.
- **L4. How do you protect a server against people who are very slow?** With one limit around the whole letter, and not only around every single read. And with a limit for how many people are inside.
- **L4. How do you stop a server without losing anybody?** I close the door first. Then I wait until everybody inside has his answer, but not longer than a few seconds. Work that goes on without a guest counts as well.
- **L5. A server stands still, and the processor has nothing to do. Where do you look?** At those who sleep. Who should wake them up? I look for a lock that somebody holds across an `await`, for two who wait for each other, and for a future that has been woken up but is not asked any more.
- **L5. Some guests wait for exactly one second longer than all others. What could it be?** One second is no number of ours, so I look at the system. When a call finds no place in the queue in front of the door, the phone calls again after one second. I measure from outside, because our own log does not see it.
- **L5. How does Tokio share the work between the cores?** Every worker has a queue of his own, and there is one for all. Whoever has nothing to do takes half of a neighbour’s queue. And whoever finds nothing at all sleeps at the kernel, and is the one who knocks.
- **L5. When would you not use async?** With a few hundred guests, with long calculations, or if nobody has to be stopped in the middle. Then threads are easier to read, and there are fewer ways to make a mistake.

## Further reading

- **For everybody.** [Chambers’s Journal of November 17, 1877](https://www.gutenberg.org/ebooks/50841). Two pages in which Mrs Waters tells about her work, her customers and her stick. And a [photograph](https://dre.durham.gov.uk/Image/ByKeyword/Leasingthorne%20Colliery/SMR3258640) of one of the slates near Durham, from July 1972.
- **L3.** [Asynchronous Programming in Rust](https://rust-lang.github.io/async-book/). The book of the Rust project. It is still being written, but its first part is a good second explanation of this chapter.
- **L3.** [The tutorial of Tokio](https://tokio.rs/tokio/tutorial). It builds mini-redis, the house with the six waiting places, step by step.
- **L3.** [What is blocking?](https://ryhl.io/blog/async-what-is-blocking) by Alice Ryhl. If you read only one page about async Rust, take this one.
- **L4.** [Dealing with cancel safety in async Rust](https://rfd.shared.oxide.computer/rfd/400) by Rain Paharia, from the company Oxide. What can be left behind at an `await`, with examples from a real system.
- **L4.** [Canceling asynchronous Rust](https://lwn.net/Articles/1036924/) by Daroc Alden, 2025. The same question, on a few pages. It separates what a single future can promise from what only the whole program can.
- **L4.** [Using Rust async for query execution and cancelling long-running queries](https://datafusion.apache.org/blog/2025/06/30/cancellation/) by Pepijn Van Eeckhoudt, 2025. Somebody presses *stop*, and the database DataFusion goes on calculating. The budget of Tokio has helped.
- **L4.** [Task cancellation](https://docs.python.org/3/library/asyncio-task.html#task-cancellation), from the documentation of Python. The other way to say stop.
- **L5.** [Reducing tail latencies with automatic cooperative task yielding](https://tokio.rs/blog/2020-04-preemption), 2020. How the budget came into Tokio.
- **L5.** [Futurelock](https://rfd.shared.oxide.computer/rfd/609), from Oxide as well. Woken up, and still not asked. Read it with a pencil in your hand.
- **L5.** [Why async Rust?](https://without.boats/blog/why-async-rust/) and [Let futures be futures](https://without.boats/blog/let-futures-be-futures/), by one of those who have built it. Where `Pin` comes from, and why it could hardly be otherwise.
- **L5.** [Threads beat async/await](https://lucumr.pocoo.org/2024/11/18/threads-beat-async-await/) by Armin Ronacher, 2024. The best case for the other side.

One question is still open, and there is even an old tongue twister about it. If the knocker-up wakes up everybody else, who wakes up the knocker-up?

Mrs Waters had an answer. In the first years, her husband did it, with the help of an alarm clock. After six or seven years, she did not need them any more. Every night at half past two, she woke up by herself.

In our house, the same question comes back on every floor. Ana’s task sleeps, and the loop wakes it up. The loop sleeps, and the kernel wakes it up. When nobody in the whole computer has anything to do, the kernel goes to bed, too. Before it does, it sets an alarm in a small chip that can do nothing but count. When the chip has finished, it pulls at a wire, and everybody gets up again, floor by floor, until a window lights up in Ana’s phone. So at the very bottom, there is always somebody who does not need a stick.

It has become late. 3,400 people are in the house, and Clara looks at the list of its threads. This time, it has three lines.

“And what do they do?”, asks Oscar.

“Nothing”, says Clara. “But now, they sleep.”

Then she looks at the letters that lie on the table. Our reader only understands them if they look as we have expected: one line, a badge, and an empty line at the end. Real phones write in many other ways. Their letters bring photos along, come in pieces, or arrive one after the other on the same line, and some of them are wrong on purpose. In chapter [6.3](03-http-service-from-scratch.md), we learn to read all of them, first by hand, then with `hyper`, and then with `axum` and `actix-web`. And wherever you meet an `await` there, you will know what to ask.

---

[Contents](../README.md) · [Part VI](README.md) · [← 6.1 The backend engineer’s job](01-the-backend-engineers-job.md) · [6.3 An HTTP service from scratch →](03-http-service-from-scratch.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
