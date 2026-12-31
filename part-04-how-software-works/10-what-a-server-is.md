# 4.10 What a server is

[Contents](../README.md) · [Part IV](README.md) · [← 4.9 Cryptography and HTTPS](09-cryptography-and-https.md) · [4.11 Data structures and algorithms →](11-data-structures-and-algorithms.md) · [Code](code/)

It is Friday evening in Lisbon, and it begins to rain. Within one minute, thousands of people take out their phones and ask the same question as Ana: what does a car cost now? All these questions travel to one address. At this address stands a computer with two cores. It has one door, and everybody comes at once.

In this chapter, you build what stands behind this door. Your first server has fewer than 30 lines, and a single rude visitor is enough to end it. The last one talks with ten thousand people in one thread, and survives all of them. On the way, you find out where a visitor waits before your program has even heard of him, why two of the best-known servers in the world mostly pass on what others have written, how one slow question can close a whole house, and how you replace a program while people are asking. At the end, you know how full a server may be, and how to test this without fooling yourself.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea, see for yourself | Say what people mean by “the server”, what stands in front of it, and why one computer is enough for so many |
| L2 | + Formal setup, the worked example, code | Write a server in Rust, first for TCP and then for HTTP, and calculate how many people it must talk with at the same time |
| L3 | + How it works inside, in practice, the first half of the Rust layer | Follow a question from the queue of the kernel to the app, choose between threads and an event loop, put nginx or Caddy in front of your app, and replace it while people are asking |
| L4 | + The event loop, guarantees and limits, at scale and in production | Build a server that survives its visitors, know whom it may believe, test it honestly, and see a rush before it hurts |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.1 What an application is](01-what-an-application-is.md) | The app, its server and its database | L1 |
| [4.8 HTTP and the web](08-http-and-the-web.md) | The letters, and a first server in Python | L1 |
| [4.5 Concurrency](05-concurrency.md) | Threads, pools, event loops, and queues with a limit | L2 |
| [4.6 Networks](06-networks.md) | Connections, ports, and how a connection ends | L2 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Our servers | L2 |
| [4.9 Cryptography and HTTPS](09-cryptography-and-https.md) | The lock, which ends at the server in front | L3 |

The programs were run with Python 3.15.2 and Rust 1.100.1 on Linux 6.18, on a machine with two cores. Our own server needs no package from outside. It grows around two crates that you know, `letters` from chapter [4.8](08-http-and-the-web.md) and the pool from chapter [4.5](05-concurrency.md). The two real servers are nginx 1.30.9 and Caddy 2.11.9. Times are ranges over four runs.

## [L1] The big idea

### Three things with one name

People say “the server” and mean three different things:

- **A role.** Whoever waits for questions and answers them is the server. Whoever asks is the **client**. One program can play both roles. Rides answers Ana, and to do this, it asks its database.
- **A program** that plays this role all day long, for example nginx. It has no window and no buttons. You notice it only when it is missing.
- **A computer** on which such programs run, day and night. It is an ordinary computer without a screen, in a rack between hundreds of others. Often it is only a rented part of a larger one.

At first, the web had one single server. It was the computer on the desk of Tim Berners-Lee at CERN, and [a label written by hand](https://home.cern/science/computing/the-birth-of-the-web/short-history-web/) asked everybody not to switch it off. In the same way, your laptop is a server as soon as a program on it opens a port and waits.

So when somebody calls and says “the server is down”, ask which of the three is meant. The computer may be fine, and only the program has ended. Or the program may be fine, and nobody finds the way to it.

### A waiter, and not a cook

How can one computer talk with thousands of people? Look at a good waiter. He takes an order, brings it to the kitchen, and goes to the next table while the kitchen cooks. If he stood beside the stove until each dish was ready, he could serve one table.

A server is in the same position. To calculate a price, it needs a few millionths of a second. The rest of the time, it waits: for the letter of a phone in a tunnel, for the database, for somebody who reads slowly. So the art of building a server is the art of waiting. A bad server waits for one visitor at a time. A good one waits for all of them together.

But a waiter has only two hands, and a kitchen has only so many places. If more people come than the house can serve, a queue grows, and it grows quickly. Then the most polite sentence is: *not now, please try again.* A server that cannot say this lets everybody wait, until nobody gets an answer in time.

### The reception

When you ask `rides.example` for a price, you hardly ever speak with Rides itself. In front of it stands another server, like the reception of a large house:

![Everybody speaks with the reception, and nobody with the house behind it. What stands behind the names rides.example and museum.test · blue: the server in front, a reverse proxy](images/10-1-everybody-speaks-with-the-reception-and.png)

*What stands behind the names rides.example and museum.test · blue: the server in front, a reverse proxy*

It opens the closed letters of chapter [4.9](09-cryptography-and-https.md), so that nobody behind it needs a key. It hands out everything that is the same for all, such as pictures. It knows who lives where, and passes every other question on. If one copy of Rides does not open, it asks the second one. And it has all the patience for slow visitors that the app does not have.

Such a server is called a **reverse proxy**. A *proxy* speaks for others. An ordinary one speaks for the visitors, for example for everybody in an office. This one stands at the other end, and speaks for the house. The best-known ones are nginx and Caddy, and you will run both of them.

## [L1] See for yourself

### Who has answered?

Many servers write their name into the answer. Open a page on your computer, press F12, choose *Network*, load the page again, and click on its first line. Among the headers of the answer, look for `Server`, `Via`, and names that begin with `X-`. This is what two sites said on December 24, 2026:

| Site | What stands in the answer | What it tells |
| --- | --- | --- |
| `nodejs.org` | `server: cloudflare`, `x-powered-by: Next.js` | In front stands Cloudflare, a reverse proxy in hundreds of cities. Behind it works a program made with Next.js. |
| `pypi.org` | `server: gunicorn`, `x-served-by:` with three names | Three caches, one behind the other, have passed the question on. At the end stands Gunicorn, a server for apps in Python. |

You meet the reception, and behind it often a second and a third one. Some sites remove these lines. This is no protection, but it tells strangers a little less.

### How busy is it?

People imagine that a server works like an engine at full speed. Let us calculate. A day has 86,400 seconds.

| Questions on one day | On average, per second |
| --- | --- |
| 100,000 | 1 |
| 1 million | 12 |
| 10 million | 116 |
| 1 billion | 11,574 |

If 50,000 people take a ride with Rides every day, and the app asks 40 questions for each of them, this makes two million questions, or 23 per second. The small server that you build in this chapter can answer a hundred thousand per second. So one computer would be enough, and most of the time it would sleep.

Real sites show the same. In 2022, the whole of Stack Overflow, with about 6,000 questions per second, [ran on nine web servers](https://www.datacenterdynamics.com/en/news/stack-overflow-still-on-prem-runs-qa-platform-off-just-nine-servers/). Why does anybody need more than one, then? Because computers break, because programs must be replaced, and because it rains on Friday evening. An average knows nothing of all this.

## [L2] Formal setup

### The words

| Word | What it means |
| --- | --- |
| **Door** (*listening socket*) | A port at which a program waits. It never carries a question itself. It only gives out connections. |
| **Connection** | The line to one visitor. Today, a visitor usually keeps it for many questions. |
| **Backlog** | The queue in front of the door: connections that wait until the program accepts them |
| **Request** | One question, together with its answer |
| **Handler** | The function that finds the answer. It belongs to the app, and everything else belongs to the server. |
| **Worker** | Whoever runs the handler: a process, a thread or a task |

### Three numbers

For every server, you should know three numbers. The first is the **throughput**: how many questions does it answer per second? The second is the **latency**: how long does one visitor wait for the answer? The third is the one that many people forget, the **concurrency**: how many questions are inside of the server at the same time?

You only have to measure two of them, because a simple law connects them:

```math
\text{people inside} = \text{people per second} \times \text{seconds that each of them stays}
```

Imagine a museum. Every minute, two people come in, and each of them stays for 30 minutes. Then there are 60 people inside, no matter in which order they come and go. This is **Little’s law**. John Little [proved it in 1961](https://doi.org/10.1287/opre.9.3.383), and since then it has been used for shops, factories and computers. Only one thing is necessary: over a longer time, as many must leave as come in.

A fourth number says how close you are to the end of your strength. Which part of the time do your workers have something to do?

```math
\text{busy} = \frac{\text{questions per second} \times \text{seconds of work for each}}{\text{number of workers}}
```

If four threads need 5 ms for each question, they can answer 800 per second. With 400, they are busy half of the time. With 900, the result is larger than one, and this is impossible. The questions that nobody has time for wait in a queue, and it grows until somebody stops it.

## [L2] Worked example by hand

On a usual evening, 200 questions per second reach Rides, and each of them stays in the server for 50 ms. Most of this time, it waits for the database. How many questions are inside?

| The evening | Per second | Each one stays | Inside at the same time |
| --- | --- | --- | --- |
| As always | 200 | 0.05 s | 200 × 0.05 = 10 |
| It rains | 1,000 | 0.05 s | 1,000 × 0.05 = 50 |
| It rains, and the database is slow | 1,000 | 2 s | 1,000 × 2 = 2,000 |

On the first evening, ten threads are busy on average, and on the second one 50. Then somebody starts a large report in the database, and suddenly every answer takes two seconds. The visitors do not come more often than before, and our program is still the same. And yet, it must hold 40 times as many questions.

What happens if we have 100 threads? Each of them can now answer one question in two seconds, so together they answer 50 per second. But 1,000 arrive. The queue grows by 950 questions, every second. After ten seconds, 9,500 people stand in front of the door, and the last one of them will wait for

```math
\frac{9{,}500\ \text{people}}{50\ \text{per second}} = 190\ \text{seconds}
```

Nobody looks at a white page for three minutes. After ten seconds, people press the button again, and now they stand in the queue twice. When the database is quick again, our threads work for a long time for people who have already left.

Remember two things from this calculation. Slow answers are more dangerous for a server than many questions. And a queue without a limit does not help anybody. In the last layer of this chapter, you will see the same with real measurements.

## [L2] Code: the first server

### Fewer than 30 lines

A visitor sends a line with a city and a distance, and gets back a price. You know the calculation from chapter [4.1](01-what-an-application-is.md). Here it is in Rust:

```rust
/// The price in cents, if Rides can offer this ride.
pub fn price(city: &str, km: &str) -> Option<u32> {
    let (_, start, per_km) = FARES.iter().find(|(name, ..)| *name == city)?;
    let km: f64 = km.parse().ok()?;
    (0.0 < km && km <= 100.0).then(|| start + (per_km * km).round() as u32)
}
```

Everything else is the server. This is the complete program `first.rs`:

```rust
use server::rides::price;
use std::io::{self, BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};

/// Belongs to one visitor, and waits whenever the visitor waits.
fn serve(visitor: TcpStream) -> io::Result<()> {
    let mut out = visitor.try_clone()?;
    for question in BufReader::new(visitor).lines() {
        let question = question?;
        let cents = question.split_once(' ').and_then(|(city, km)| price(city, km));
        match cents {
            Some(cents) => writeln!(out, "{cents} cents")?,
            None => writeln!(out, "Rides cannot offer this ride")?,
        }
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let door = TcpListener::bind("127.0.0.1:8000")?;
    for visitor in door.incoming() {
        serve(visitor?)?;
    }
    Ok(())
}
```

- `bind` opens the door. From now on, the kernel accepts connections for us.
- `incoming` gives us one visitor after the other. Inside of it, the famous call `accept` does the work.
- `try_clone` makes a second handle for the same line, because we want to read with one hand and write with the other.
- `lines` waits until the end of a line has arrived. TCP is a stream of bytes, and it knows nothing of our questions (chapter [4.6](06-networks.md)).

Start it with `cargo run --release --bin first`, and talk with it in a second window with `nc localhost 8000`:

```text
Lisbon 6.4  ->  933 cents
Paris 6.4   ->  Rides cannot offer this ride
```

### A rude visitor

Now somebody opens a connection, and closes it without a goodbye. TCP calls this a **reset**, and it happens all day long, for example when an app is closed while an answer is still on its way. The program `waiting.py` does it on purpose, and our server says:

```text
the first server has ended: Error: Os { code: 104, kind: ConnectionReset, message: "Connection reset by peer" }
```

It has ended, and not only for this visitor. Look for the reason in the code. It is a single character. Inside of `serve`, the question mark passes the error on to the caller, and this is right. But in `main`, the second question mark passes it on once more, and now there is nobody left but the operating system. One visitor without manners has closed the shop for everybody.

This is the first rule for every server: **the error of a visitor stays with this visitor.**

The second hole is harder to see. `lines` collects a line in the memory until its end arrives. And if somebody sends characters for hours, but never the end of a line? Then the memory of our computer is full one day. So whatever you read from a stranger needs a limit. The second server, `second.rs`, reads 100 bytes at most:

```rust
    loop {
        let mut question = String::new();
        visitor.by_ref().take(LONGEST).read_line(&mut question)?;
        if !question.ends_with('\n') {
            return Ok(()); // the visitor has left, or the line is too long
        }
```

### Somebody says nothing

Ana opens a connection, and then she puts the phone into her pocket. Ben wants to know a price. How long does he wait? The second server can run the same function `serve` in three ways:

```rust
        match kind.as_str() {
            "one" => work(),
            "threads" => _ = thread::spawn(work),
            _ => pool.run(work),
        }
```

The silent visitors leave after two seconds. This is what Ben notices:

```text
one      1 silent, and Ben waits  1.9 s
threads  4 silent, and Ben waits  0.0 s
pool     3 silent, and Ben waits  0.0 s
pool     4 silent, and Ben waits  1.9 s
```

- **One after the other.** A single silent visitor stops everybody.
- **A thread for each.** Nobody waits for anybody. But every visitor costs a thread, and nothing limits their number.
- **A pool of four threads**, as in chapter [4.5](05-concurrency.md). The number of threads has a limit now, and this protects the computer. But look at the last line. Four people who say nothing are enough, and the server stands still.

A pool counts visitors, and not work. Remember this line, because many real servers have stood still for the same reason. In level L3, you will repair it.

## [L2] Code: from lines to letters

Our server speaks a language that nobody else knows. With the letters of chapter [4.8](08-http-and-the-web.md), every browser in the world understands it. The crate `letters` can read a question and write an answer. We only need what stands between the two.

### The app is a function

The app should not have to know anything about connections. It gets a question, and it returns a reply:

```rust
/// The application. Many threads may ask it at the same time.
pub type Handler = dyn Fn(&Question) -> Reply + Send + Sync;
```

So the heart of Rides is one `match` over the method and the path:

```rust
        match (question.head.method, path) {
            ("GET" | "HEAD", "/") => Reply::new(200, "text/html; charset=utf-8", self.page()),
            ("GET" | "HEAD", "/price") => match order(query) {
                Some((_, cents)) => Reply::text(200, euros(cents)),
                None => Reply::text(422, "Rides cannot offer this ride\n"),
            },
            ("POST", "/rides") => match str::from_utf8(question.body).ok().and_then(order) {
                Some((city, cents)) => {
                    self.list.lock().unwrap().push(format!("{city}, {}", euros(cents)));
                    Reply::text(201, format!("Your ride costs {}", euros(cents)))
                }
                None => Reply::text(422, "Rides cannot offer this ride\n"),
            },
```

The words `Send + Sync` in the type say that many threads may call this function at the same time. The compiler takes them seriously. It accepts our list of rides only because a lock protects it. In Python, a forgotten lock is a mistake that you find on a busy evening (chapter [4.5](05-concurrency.md)). Here, the program does not compile.

### The server is a loop

The server reads, answers, and writes, until one of the two has had enough. You have seen this loop in Python in chapter [4.8](08-http-and-the-web.md):

```rust
/// Belongs to one visitor, and waits whenever the visitor waits.
pub fn serve(mut visitor: TcpStream, handler: &Handler) -> io::Result<()> {
    visitor.set_nodelay(true)?;
    visitor.set_write_timeout(Some(PATIENCE))?;
    let (mut talk, mut out, mut room) = (Talk::default(), Vec::new(), [0; 8_192]);
    loop {
        let until = Instant::now() + PATIENCE;
        let step = loop {
            match talk.next(handler, &mut out) {
                Step::Listen => {}
                step => break step,
            }
            // So long it may still take, and not so long for every single byte.
            let rest = until.checked_duration_since(Instant::now()).ok_or(ErrorKind::TimedOut)?;
            visitor.set_read_timeout(Some(rest))?;
            match visitor.read(&mut room)? {
                0 => return Ok(()), // the visitor has left
                size => talk.hear(&room[..size]),
            }
        };
        visitor.write_all(&out)?;
        out.clear();
        if step == Step::Leave {
            return hang_up(visitor);
        }
    }
}
```

The value `talk` collects the bytes that have arrived. When it holds a complete question, `talk.next` asks the app and puts the answer into `out`. If something is missing, it says `Listen`, and we read more. Everybody has ten seconds for one question, no matter in how many parts it comes.

This is all. Start the server with `cargo run --release --bin rides threads 127.0.0.1:8000`, and ask it something:

```text
$ curl -s "localhost:8000/price?city=Lisbon&km=6.4"
9.33
$ curl -s -d "city=Lisbon&km=6.4" localhost:8000/rides
Your ride costs 9.33
$ curl -s -i localhost:8000/taxi
HTTP/1.1 404 Not Found
Content-Type: text/plain; charset=utf-8
Content-Length: 22

There is nothing here
```

Then open `http://localhost:8000` in your browser. You see a small form. Order a ride, go back, and load the page again, and your ride stands in the list. The whole program, with everything that it needs, is a file of 0.8 MB.

## [L3] How it works inside: in front of the door

### The kernel says hello for you

Who greets a visitor? Not our program. When a phone opens a connection, three short messages go there and back (chapter [4.6](06-networks.md)), and the kernel answers them alone. Our program may even be asleep. The finished connection stands in a queue in front of the door, and `accept` takes out the oldest one.

The program `in_front.py` makes this visible. It opens a door with four places in the queue, and then it does not call `accept` at all:

```text
The program has opened its door, but it does not call accept:
  visitor 1 is connected after 0 ms, and has asked
  visitor 2 is connected after 0 ms, and has asked
  visitor 3 is connected after 0 ms, and has asked
  visitor 4 is connected after 0 ms, and has asked
  visitor 5 is connected after 0 ms, and has asked
  visitor 6 still waits after 500 ms
  ss says: LISTEN on 127.0.0.1:8000, Recv-Q 5, Send-Q 4
  the kernel has ignored a visitor 1 time
Now it begins to accept, 300 ms after the next visitor has come:
  the queue is empty after 300 ms
  visitor 7 is connected after 1011 ms, and has asked
```

![A full queue costs a visitor a whole second. Above: five visitors stand in the queue of the kernel, and the sixth one gets no answer. Below: the seventh one waits for his second greeting · measured by in_front.py](images/10-2-a-full-queue-costs-a-visitor.png)

*Above: five visitors stand in the queue of the kernel, and the sixth one gets no answer. Below: the seventh one waits for his second greeting · measured by in\_front.py*

Three things are surprising:

- **Five people have a connection, and nobody is there.** They have even sent their questions, and the kernel keeps them. So an open connection proves only that the *computer* is alive. A check that merely connects to a port will call a frozen program healthy. Ask it a real question instead.
- **The sixth one gets no answer at all.** Linux lets in one more than the number says, and then it ignores every greeting. There is no error, on neither side. For the visitor, it looks as if a packet had been lost.
- **The seventh one loses a second for nothing.** After 300 ms, there is room again. But his own computer believes that the greeting was lost on the way, and it repeats it only after one second. If your measurements show some answers after a little more than one second, and hardly any after half a second, look at this queue first.

### How long should the queue be?

The program asks for a length, and the kernel [caps it at a number of its own](https://man7.org/linux/man-pages/man2/listen.2.html). Since Linux 5.4 this limit is 4,096, and before it was 128. The standard library of Rust asks for 128 places, and [nginx for 511](https://nginx.org/en/docs/http/ngx_http_core_module.html#listen).

A longer queue helps when many people come in the same moment, and the server can serve all of them soon. It does not help a server that is too slow. Then it only makes more people wait, and without telling them. You can look at it at any time. In the answer of `ss -ltn`, `Recv-Q` is the number of people who are waiting now, and `Send-Q` is the number of places. And `nstat -az TcpExtListenOverflows` counts how often somebody was ignored since the computer was started. This number should not grow.

## [L3] How it works inside: ten thousand silent visitors

### What does silence cost?

A browser keeps its connection open after an answer, because a new one would cost several trips (chapters [4.8](08-http-and-the-web.md) and [4.9](09-cryptography-and-https.md)). So a server has many more connections than questions, and nearly all of them are silent. In chapter [4.5](05-concurrency.md), we compared some designs while everybody was asking. Now we let 50 visitors ask without a break, and thousands of others say nothing. The program `designs.py` tries this with four designs of our server in Rust:

| Answers per second | No silent visitors | 1,000 of them | 10,000 of them | Memory for each silent one |
| --- | --- | --- | --- | --- |
| A thread for each visitor | 180,000 to 226,000 | 103,000 to 145,000 | 102,000 to 134,000 | 22 KiB |
| A pool of 100 threads | 167,000 to 224,000 | 0 | 0 |  |
| An event loop | 124,000 to 160,000 | 90,000 to 157,000 | 120,000 to 151,000 | 0.8 KiB |
| A loop, and a pool of 4 for the work | 60,000 to 76,000 | 61,000 to 68,000 | 57,000 to 71,000 | 0.8 to 0.9 KiB |

- **The pool stands still.** Each of its 100 threads has taken a visitor who says nothing, and it waits until our patience of ten seconds is over. Then it takes the next silent one. With 10,000 of them, somebody who really wants to ask something has to wait for a quarter of an hour.
- **A thread for each visitor works**, but 10,000 threads need more than 200 MB, only to wait.
- **For the event loop**, the same crowd is 8 MB. (The kernel needs some memory for each connection, too, but this is the same for all four designs.)

Look at the first column, too. An event loop does not make a server faster. Ours uses only one of the two cores, and with few visitors, the threads win. What becomes cheap is the silence. The last design looks slow, because it hands every question to another thread and back. But it is still far more than Rides will ever need, and in the Rust layer you will see what we get for it.

And do not take such numbers too seriously. When we repeated everything an hour later, the same machine was slower, and the threads answered only 100,000 to 163,000 questions per second. The order of the designs was still the same. So compare two programs only if you have measured them in the same hour, and best of all in turns.

### Who speaks?

How can a single thread know which of 10,000 visitors is saying something? It asks the kernel. The old question is called `poll`. The program hands over a list of all its lines, and the kernel looks at every one of them, every time. In 1999, Dan Kegel collected everything that stood in the way of a server with ten thousand visitors, and called it [the C10K problem](http://www.kegel.com/c10k.html). This list was one of the reasons.

Linux has had a better question since 2002, and it is called **`epoll`**. The list now lives in the kernel. When something arrives on a line, the kernel writes this down at once. Whoever asks hears only of the lines that have changed:

![poll looks at everybody, and epoll only hears who speaks. How long it takes to find the one visitor who says something, with up to 9,000 silent ones · middle values of four runs of watch.py](images/10-3-poll-looks-at-everybody-and-epoll.png)

*How long it takes to find the one visitor who says something, with up to 9,000 silent ones · middle values of four runs of watch.py*

With 9,000 silent lines, `poll` needs 583 to 837 µs to find the one who speaks, and `epoll` needs less than one. All servers that we have mentioned are built on this idea. On a Mac it is called `kqueue`, and Windows has something similar.

## [L3] How it works inside: somebody reads slowly

Maya sits in a train, and her phone gets 100 KB per second. She asks Rides for the map of the city, a picture of 400 KB. How long is our server busy with this? The answer is ready after a few thousandths of a second. But then it must be handed over. The kernel takes a part of it into its own memory, and the rest has to wait until the phone has read enough. Until then, `write_all` does not come back, and the thread belongs to Maya.

The program `slow.py` plays this scene over a line with 60 ms there and back. The app has a pool of four threads. Four people like Maya ask for the map, and half a second later, Ben asks for a price:

```text
without a server in front: Ben waits 3.17 s, and the map takes 4.2 s
with nginx in front: Ben waits 0.06 s, and the map takes 4.2 s
nginx has written down for whom it worked, and for how long:
  /map    the visitor 3.070 s, the app 0.004 s
  /price  the visitor 0.000 s, the app 0.000 s
```

![With nginx in front, a slow phone no longer occupies the app. Four slow phones fetch a map of 400 KB, and Ben asks for a price after half a second · measured by slow.py](images/10-4-with-nginx-in-front-a-slow.png)

*Four slow phones fetch a map of 400 KB, and Ben asks for a price after half a second · measured by slow.py*

Without a server in front, Ben waits for more than three seconds, and the calculation for him takes less than a thousandth of one. With nginx, he waits for 0.06 seconds, and this is only the trip there and back.

What does nginx do? It takes the whole answer from the app, as quickly as the app can give it. It keeps it in its memory, or in a file if it is large, and then it feeds the slow phones. This is called **buffering**. For the four people in the train, nothing has changed. But for nginx, a slow phone is only a small entry in an event loop, and not a whole thread.

This is the oldest reason to put a server in front of an app, and still one of the best. The app needs as many workers as there is work, and not as many as there are slow phones. In the other direction, it helps in the same way. When somebody sends a photo over a bad line, nginx first collects all of it, and only then does it call the app.

Two things to remember:

- **Look at two times.** nginx can write down how long the visitor needed (`$request_time`) and how long the app needed (`$upstream_response_time`). Their difference tells you whether your app is slow, or the lines of your visitors.
- **Sometimes you do not want this.** If an answer should arrive in small pieces, such as the position of a car every second, the buffer holds them back. The app can switch it off for one answer, [with the header `X-Accel-Buffering: no`](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering). Chapter 6.13 needs this.

## [L3] How it works inside: one door, many houses

In chapter [4.7](07-dns-domains-and-hosting.md), two names shared one address, and we promised a server that passes each name on to its own program. It is a server and a client at the same time. `front.py` needs about 110 lines, because it can use the server and the reader of chapter [4.8](08-http-and-the-web.md).

### Who lives where?

The line `Host` says whom the visitor wants to see. The reception has a table with the addresses of the programs behind it, and several of them may do the same work:

```python
HOUSES: dict[str, list[Address]] = {
    "rides.example": [("127.0.0.1", 8001), ("127.0.0.1", 8002)],
    "museum.test": [("127.0.0.1", 8003)],
}
```

The program `houses.py` starts all three, puts the reception in front of them, and asks for some names:

```text
Who answers?
  rides.example ->  Rides, copy 1
  rides.example ->  Rides, copy 2
  museum.test   ->  the museum
  cafe.example  ->  421 Nobody with this name lives here
The first copy of Rides has ended:
  rides.example ->  Rides, copy 2
  rides.example ->  Rides, copy 2
And now the second one:
  rides.example ->  502 Nobody opens
  museum.test   ->  the museum
```

This is also how you move a site without a break. Until everybody knows the new address (chapter [4.7](07-dns-domains-and-hosting.md)), a reception stays in the old house, and the only line in its table is the new one.

### Write a new letter

It would be easy to pass the bytes of the visitor on as they are. It would also be wrong. Some lines of a letter are meant only for the next one on the way, for example whether the connection stays open. Other lines are claims that nobody has checked. So the reception reads the letter, and then it writes a new one:

![The reception writes a new letter, and never passes on the old one. Somebody at 203.0.113.9 claims to be 8.8.8.8 · blue: the lines that the reception writes itself](images/10-5-the-reception-writes-a-new-letter.png)

*Somebody at 203.0.113.9 claims to be 8.8.8.8 · blue: the lines that the reception writes itself*

```python
def rewrite(request: Request, visitor: str) -> bytes:
    """Never pass the bytes of a stranger on. Write down what you have understood."""
    named = request.headers.get("connection", "").lower().split(",")
    away = NEXT_ONE_ONLY | {name.strip() for name in named}
    headers = {
        name: value
        for name, value in request.headers.items()
        if name not in away and "_" not in name  # some apps read X_Name as X-Name
    }
    headers |= {  # our own lines come last, so nobody can replace them
        "host": request.headers["host"],
        "x-forwarded-for": visitor,
        "x-forwarded-proto": "http",
        "connection": "close",
        "content-length": str(len(request.body)),
    }
    method = "GET" if request.method == "HEAD" else request.method
    path = f"{request.path}?{request.query}" if request.query else request.path
    lines = [f"{method} {path} HTTP/1.1"]
    lines += [f"{name}: {value}" for name, value in headers.items()]
    return "\r\n".join([*lines, "", ""]).encode("latin-1") + request.body
```

- **The lines for the next one only** are called *hop-by-hop*. The standard [names them](https://www.rfc-editor.org/rfc/rfc9110#section-7.6.1), and a visitor can add more names in the line `Connection`.
- **`X-Forwarded-For`** tells the app who has asked. Without this line, the app would believe that all its visitors live in the reception.
- **`X-Forwarded-Proto`** tells it whether the visitor came with HTTPS. The lock has ended at the reception, and behind it everything looks open (chapter [4.9](09-cryptography-and-https.md)). An app that does not know this writes `http://` into its links, or it sends people round in circles.
- **The end of the body** is written anew. It has exactly one length, even if the visitor has sent it in chunks.

### Who opens?

The rest is a loop over the copies. Each of them has a turn, and those that did not open lately come last:

```python
        for house in self.in_order(name):
            try:
                line = socket.create_connection(house, KNOCK)
            except OSError:
                self.rests[house] = time.monotonic() + REST
                continue  # this house has not heard the question, so we ask the next one
            with line:
                try:
                    return give_back(ask(line, letter))
                except TimeoutError:
                    failure = Answer(504, b"The answer takes too long\n")
                except (OSError, EOFError, ValueError, Refused):
                    failure = Answer(502, b"The answer was cut off\n")
            if request.method not in TWICE_IS_FINE:
                break  # it has heard the question, and perhaps it has already obeyed
        return failure
```

Look at the difference between the two `except` parts. If a copy does not open, it has not heard the question, and we may ask the next one. If it has opened, and then something goes wrong, we do not know what it has already done. For a price, this does not matter. For an order, it does, so we rather give the visitor an error (chapter [4.8](08-http-and-the-web.md)).

Now you know what the two statuses of the reception mean. **502** says: *behind me, nobody opens, or the answer is broken.* **504** says: *somebody is there, but the answer takes too long.* In both cases, the server that sends you this message is healthy.

Our reception opens a new connection for every question. Real ones keep their lines to the app open, because this saves a trip and some work. nginx does so by itself [since version 1.29.7](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#keepalive).

## [L3] In practice

### Who does what?

| Part | What it does | Well-known ones |
| --- | --- | --- |
| **Web server** | Speaks with the world: HTTPS, HTTP/2 and HTTP/3, files, slow visitors, many names | nginx, Caddy, Apache |
| **App server** | Runs the app, with processes, threads or an event loop | Gunicorn and Uvicorn for Python, Puma for Ruby, Tomcat for Java |
| **App** | Finds the answer | Rides |

In Rust, Go and Node.js, the app server is a library inside of your program. In Python and Ruby, it is a program of its own, and a contract stands between it and the app. The contract of Python is called [WSGI](https://peps.python.org/pep-3333/), and an app that keeps it is one function:

```python
def app(environ: WSGIEnvironment, start_response: StartResponse) -> list[bytes]:
    """The application. It has never heard of sockets, threads and bytes on the way."""
    query = parse_qs(environ["QUERY_STRING"])
    start, per_km = FARES[query["city"][0]]
    cents = round(start + per_km * float(query["km"][0]))
    start_response("200 OK", [("Content-Type", "text/plain")])
    return [f"{cents / 100:.2f}, says {environ['SERVER_SOFTWARE']}\n".encode()]
```

Every server that keeps the contract can run every app that keeps it. The program `contract.py` shows this with two servers that know nothing of each other. One comes with Python, and the other one is our `web.py` from chapter [4.8](08-http-and-the-web.md):

```text
theirs  9.33, says WSGIServer
ours    9.33, says our web.py
```

So you can change the server without touching the app, and the other way round. WSGI knows only one question and one answer in one thread. For event loops and long conversations, there is a younger contract, [ASGI](https://asgi.readthedocs.io/en/latest/specs/main.html).

The small servers that come with a language or a framework are made for your own computer. Python [says it openly](https://docs.python.org/3/library/http.server.html) about its `http.server`: it is not recommended for production.

### A tested one in front

Our own reception is good for learning. For real visitors, take one that has already seen millions of them. This is the file `rides.conf` for nginx:

```nginx
upstream rides {
    server 127.0.0.1:8001 max_fails=5;
    server 127.0.0.1:8002 max_fails=5;
}

server {
    listen 80;
    server_name rides.example;
    client_max_body_size 1m;

    location /files/ {
        root /srv/rides;
    }

    location / {
        proxy_pass http://rides;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 1s;
        proxy_read_timeout 2s;
        proxy_next_upstream error;
    }
}
```

The lines for HTTPS come from chapter [4.9](09-cryptography-and-https.md). And this is the same for Caddy, which takes care of the lock itself:

```text
rides.example {
	handle /files/* {
		root /srv/rides
		file_server
	}
	handle {
		request_body {
			max_size 1MB
		}
		reverse_proxy 127.0.0.1:8001 127.0.0.1:8002 {
			lb_policy round_robin
			lb_try_duration 1s
			max_fails 5
			fail_duration 10s
			transport http {
				dial_timeout 1s
				response_header_timeout 2s
			}
		}
	}
}
```

| What we want | nginx | Caddy |
| --- | --- | --- |
| Files come directly from the disk | `location /files/` | `file_server` |
| The app learns the name, the visitor, and whether he uses HTTPS | Three lines with `proxy_set_header`. Without them, the app sees only nginx. | By itself |
| Nobody waits for ever | Two limits. Without them, [each is 60 seconds](https://nginx.org/en/docs/http/ngx_http_proxy_module.html). | Two limits. [Without the second one](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy), it waits as long as the app wants. |
| If one copy is closed, ask the other one | By itself | Only with `lb_try_duration` |

The program `fronts.py` starts the real nginx and the real Caddy with these files, and checks what they do. Both give the same answers:

```text
nginx
  the app sees:     host: rides.example, x-forwarded-for: 127.0.0.1, x-forwarded-proto: http
  who answers:      one two one two one two
  a file:           nginx has answered this itself
  2 MB:             413
  a slow question:  504 after 2.0 s
  the app crashes:  502, and two has heard the order
  one app is left:  50 times 200
  and now nobody:   502
```

In the first line, the visitor had claimed to be 8.8.8.8 and to use HTTPS. Neither of the two servers has believed it.

### One slow question closes both doors

Two settings in `rides.conf` look harmless: `max_fails=5` and `proxy_next_upstream error`. They are the result of a surprise. Rides has one page that needs three seconds, and nginx waits for only two. What do the others notice when a single visitor opens this page? The program `one_slow.py` asks once for the slow page, and then ten times per second for a price:

```text
as nginx does it usually
  the slow question: 504 after 4.0 s
  all the others:    72 times 200 48 times 502
ours
  the slow question: 504 after 2.0 s
  all the others:    120 times 200
```

One slow question, and 48 of the next 120 visitors get an error, although both copies of the app are healthy and have nothing to do. How is this possible?

1. The first copy does not answer within two seconds. nginx notes a failure, and believes that this copy is ill.
2. The visitor should not suffer, so nginx gives the same question to the second copy. It is too slow as well, and now both are ill.
3. An ill copy gets no questions for ten seconds. So for everybody else, nobody is at home.

The mechanism is made for copies that have died, and there it is excellent. But from outside, a slow page looks just like a dead program. Engineers at Google call a question that brings down one server after the other a [query of death](https://sre.google/sre-book/addressing-cascading-failures/). With our two settings, nginx no longer repeats a question that was too slow, and it needs five failures in ten seconds before it gives up a copy. Even better, do not let a page be so slow. Start the work, answer at once, and let people fetch the result later (chapter 6.11).

### Replace the app while people are asking

Every program must be replaced one day. The program `restart.py` lets 100 people ask every second. After one second, it replaces the app by a new one, which needs half a second to get ready. It does this in four ways:

```text
                           old     new refused     cut  longest wait
pull the plug               95     343      56       6         54 ms
polite end                 101     339      60       0         52 ms
the door stays open        158     342       0       0         55 ms
two behind a front         163     337       0       0         55 ms
```

- **Pull the plug.** The answers that the old app is working on are cut off. And until the new one opens its door, everybody is refused.
- **A polite end.** The app hears the signal `SIGTERM` (chapter [4.3](03-operating-systems.md)), closes its door, and answers its last visitors. Nobody is cut off any more, but the door is still closed for more than half a second.
- **The door stays open.** Another program has opened the door, and lends it to the app as an open file. The new app gets the same door. When it is ready, the old one ends politely. Nobody notices anything. nginx works in this way when you change its settings with [`nginx -s reload`](https://nginx.org/en/docs/control.html), and systemd can hold the door for your own programs (chapter 9.2).
- **Two behind a front.** One copy after the other is replaced, and the reception asks the one that is open. This works with every app, and also on many computers. Large sites do it several times a day.

For a polite end, a few lines are enough:

```python
    while not leaving.is_set():
        try:
            visitor, _ = door.accept()
        except TimeoutError:
            continue  # nobody is there, so look again whether we should leave
        threading.Thread(target=visit, args=[visitor]).start()
    door.close()  # nobody new comes in
    # Python only ends when the last thread has given its answer.
```

The last two ways have a price. For some time, the old and the new version work side by side, and both use the same database. So the old one must be able to live with everything that the new one has changed (chapter [6.6](../part-06-backend-engineering-with-rust/06-data-access-in-rust.md)).

### What you see, and what it may mean

| What you see | What it often means | What you do |
| --- | --- | --- |
| 502 | Behind the reception, nobody opens. Or the app has crashed in the middle of its answer. | Is the program running? Read its last words in its own log |
| 504 | The app is alive, but too slow | Look for the slow page or the slow database, and not for a larger limit |
| A single 502 now and then, without a pattern | The app closes silent connections [sooner than the server in front](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html), and a question was just on its way | The app must have more patience than the reception |
| *Connection refused* | No program listens at this port | `ss -ltnp` shows who listens where |
| Some answers take exactly one second longer | The queue in front of the door was full | `ss -ltn` and `nstat`, as above |
| The app is quick, but people wait | Silent or slow visitors occupy the pool | Compare the times of the app with those of the reception |
| All visitors come from 127.0.0.1 | The app looks at the connection, and there always stands the reception | Read `X-Forwarded-For`, but not without care (L4) |
| *Too many open files* | Every connection is an open file (chapter [4.3](03-operating-systems.md)) | Raise the limit, and hang up on silent visitors |

### Five habits

- **Put a tested server in front**, and let the app open its door only at `127.0.0.1` or in a private network. Otherwise, strangers simply walk around the reception.
- **Give every waiting an end**, and let the inner one end first. If the reception waits for two seconds, the app may wait for its database for one.
- **Give every queue a length**, and say 503 when it is full.
- **Keep nothing in the memory that must survive** (chapter [4.1](01-what-an-application-is.md)). Then you may replace every copy at any time.
- **Practise the restart** on a quiet morning, and count what gets lost.

## [L3–L4] Rust: a server that survives its visitors

### A conversation without a socket

The crate `server` contains the four designs that we have measured: with a thread for each visitor, with a pool, with an event loop, and with both. They share the same heart, the type `Talk`. It knows nothing of sockets and clocks, just like the two ends of chapter [4.6](06-networks.md). Somebody tells it which bytes have arrived, and it says what to do next:

```rust
/// What is to be done next?
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Step {
    /// Wait for more bytes. The question is not complete.
    Listen,
    /// Send the answer, and then ask again. The next question may be here already.
    Send,
    /// Send the answer, and hang up.
    Leave,
}
```

First it looks whether a complete question is there. This is also the place for our limits. Every refusal is a status of HTTP:

```rust
    pub fn find(&self) -> Result<Option<(Head<'_>, usize)>, u16> {
        let head = match Head::read(&self.data) {
            Ok(Some(head)) => head,
            Ok(None) if self.data.len() <= LONGEST_HEAD => return Ok(None),
            Ok(None) => return Err(431),
            Err(_) => return Err(400),
        };
        let length = match head.ending {
            Ending::Length(length) if length <= LONGEST_BODY => length,
            Ending::Length(_) => return Err(413),
            Ending::Chunks => return Err(411),
        };
        let end = head.size + length;
        Ok((self.data.len() >= end).then_some((head, end)))
    }
```

Then it asks the app:

```rust
    pub fn next(&mut self, handler: &Handler, out: &mut Vec<u8>) -> Step {
        let (head, end) = match self.find() {
            Ok(Some(found)) => found,
            Ok(None) => return Step::Listen,
            Err(status) => return refuse(status, out),
        };
        let question = Question { head: &head, body: &self.data[head.size..end] };
        let reply = catch_unwind(AssertUnwindSafe(|| handler(&question)))
            .unwrap_or_else(|_| Reply::text(500, "This is our mistake, and not yours\n"));
        let last = head.header("Connection").is_some_and(|word| word.eq_ignore_ascii_case("close"));
        reply.write(head.method, last, out);
        self.data.drain(..end);
        if last { Step::Leave } else { Step::Send }
    }
```

- **Nothing is copied.** The app reads the method, the path and the body directly from the bytes that have arrived. The line `drain` throws these bytes away. If you move it in front of the app, the program does not compile, because the app would read from a memory that is no longer there.
- **A mistake in the app costs one answer.** When the app panics, `catch_unwind` catches it, and this one visitor gets a 500. A pool needs this even more. Without it, every mistake costs one thread for ever (chapter [4.5](05-concurrency.md)).
- **After a refusal, we hang up.** If we do not understand a letter, we do not know where the next one begins.

Because there is no socket, a test can let the bytes arrive in every possible way:

```rust
        let letters = [GET, POST, GET].concat();
        for size in 1..=letters.len() {
            let (mut talk, mut out) = (Talk::default(), Vec::new());
            for part in letters.chunks(size) {
                talk.hear(part);
                while talk.next(&parrot, &mut out) == Step::Send {}
            }
            assert_eq!(bodies(&out), ["GET ", "POST city=Lisbon", "GET "], "in parts of {size}");
        }
```

Five more tests send difficult people over real connections. Most of them visit three servers: one with threads, one with a loop, and one with a loop and a pool. There are 200 silent visitors, one who sends a single byte every 20 ms and never finishes, one who triggers a mistake, 50 who leave in the middle of a large answer, and more people than we can serve. The tests check what happens to each of them, and that all others still get their answers in time.

### [L4] An event loop of your own

In chapter [4.5](05-concurrency.md), we built a loop for tasks that only slept. Now it learns to wait for visitors. The standard library of Rust does not ask the kernel this question, so we do it ourselves, with three functions of C:

```rust
unsafe extern "C" {
    safe fn epoll_create1(flags: c_int) -> c_int;
    unsafe fn epoll_ctl(epoll: c_int, order: c_int, line: c_int, event: *mut Event) -> c_int;
    unsafe fn epoll_wait(epoll: c_int, events: *mut Event, room: c_int, ms: c_int) -> c_int;
}
```

The compiler cannot look into the kernel. So each of these calls stands in an `unsafe` block, with a comment that says why it is right. One file of about 70 lines contains all of them, and for all others `unsafe` is forbidden. Outside of this file, nobody can use it in a wrong way.

Everything else is built on one idea. **Try it first. If it is too early, leave a note, and step back:**

```rust
    /// Tries something. If it is too early, the task steps back until the line has changed.
    async fn patiently<T>(
        &self,
        line: &impl AsRawFd,
        mut attempt: impl FnMut() -> io::Result<T>,
    ) -> io::Result<T> {
        poll_fn(|context| match attempt() {
            Err(error) if error.kind() == ErrorKind::WouldBlock => {
                let waker = context.waker().clone();
                self.lines.borrow_mut().insert(line.as_raw_fd() as u64, waker);
                Poll::Pending
            }
            answer => Poll::Ready(answer),
        })
        .await
    }
```

The attempt can be an `accept`, a `read` or a `write`. The note is a **waker**, and it lies in a table under the number of the line. The loop itself has only three things to do: everybody who can go on takes one step, then the thread sleeps in the kernel, and then it wakes those whose lines have changed:

```rust
        while !self.tasks.borrow().is_empty() {
            let ready = take(&mut self.shared.ready.lock().unwrap().tasks);
            ready.into_iter().for_each(|task| self.step(task));
            let changed = self.epoll.wait(&mut events, self.how_long())?;
            self.shared.ready.lock().unwrap().asleep = false;
            for who in changed {
                if who == BELL {
                    while (&self.ear).read(&mut [0; 64]).is_ok() {}
                } else if let Some(waker) = self.lines.borrow_mut().remove(&who) {
                    waker.wake();
                }
            }
```

With this loop, the function for one visitor looks nearly the same as the one with threads. Compare it with `serve` in level L2:

```rust
/// The same as in `blocking.rs`, but at every await, the thread belongs to the others.
async fn serve(line: Line, handler: Arc<Handler>, pool: Option<Rc<Pool>>) -> io::Result<()> {
    let (mut talk, mut out) = (Talk::default(), Vec::new());
    loop {
        let until = Instant::now() + PATIENCE;
        let step = loop {
            match next(&mut talk, &mut out, &handler, pool.as_deref()).await {
                Some(Step::Listen) => {}
                Some(step) => break step,
                None => return say_no(&line).await,
            }
            let rest = until.saturating_duration_since(Instant::now());
            let bytes = line.read(|bytes| talk.hear(bytes));
            if line.events.within(rest, bytes).await.ok_or(ErrorKind::TimedOut)?? == 0 {
                return Ok(()); // the visitor has left
            }
        };
        let answer = line.write_all(&out);
        line.events.within(PATIENCE, answer).await.ok_or(ErrorKind::TimedOut)??;
        out.clear();
        if step == Step::Leave {
            return hang_up(&line).await;
        }
    }
}
```

The compiler turns this function into a small value that remembers where it has stopped. A silent visitor costs only this value, and not a whole stack. This is why he needs less than a kilobyte.

### [L4] Slow work goes elsewhere

One visitor asks for the report of the month, and our program calculates for 200 ms. In a loop, everybody else has to wait for this. The program `busy.py` asks for a price every 10 ms, while somebody orders such reports:

```text
an event loop            typical   0.3 ms, longest  200.0 ms
a loop and a pool of 4   typical   0.4 ms, longest    0.8 ms
```

The second line shows the design that most real servers use today: **a loop for the waiting, and a pool for the work.** This is how a question gets from one to the other:

```rust
    let Some(pool) = pool else { return Some(talk.next(&**handler, out)) };
    if let Ok(None) = talk.find() {
        return Some(Step::Listen); // only complete questions go to the pool
    }
    // The whole conversation moves to another thread, and comes back.
    let (mut talk_there, mut out_there, handler) = (take(talk), take(out), Arc::clone(handler));
    let work = move || {
        let step = talk_there.next(&*handler, &mut out_there);
        (talk_there, out_there, step)
    };
    let step;
    (*talk, *out, step) = elsewhere(pool, work).await?;
    Some(step)
```

Look at the word `move`. The conversation belongs to exactly one thread at a time, like a baton in a relay race. It needs no lock, and the compiler makes sure that the loop does not touch it while it is away. If the queue in front of the pool is full, `elsewhere` returns nothing, and the visitor gets a 503 at once.

The comment about complete questions has a story. Our own first version sent every visitor to the pool, also the silent ones. Then a test opened 200 silent connections, and our server said that it had too many questions at once, although nobody had asked anything.

### Is this a real server?

It is a real one, and it is still not one for real visitors. It does not speak HTTPS or HTTP/2, it refuses bodies in chunks, it has no polite end, and nobody else has examined it. In your projects, you take [Hyper](https://hyper.rs) for the letters, [Tokio](https://tokio.rs) for the loop, and axum for the app. Chapters [6.2](../part-06-backend-engineering-with-rust/02-async-rust.md) and [6.3](../part-06-backend-engineering-with-rust/03-http-service-from-scratch.md) build Rides with them. There, you will meet everything again that you have built here, from the waker up to the pool for slow work.

## [L4] Guarantees and limits

### What you can rely on

| You can rely on this | Do not rely on this |
| --- | --- |
| Whoever has a connection has reached the computer | That the program has noticed him |
| If the door of a copy was closed, this copy has not heard the question | If an answer was cut off, that the order was not carried out |
| The address of the neighbour at the other end of the line | Addresses that stand in the letter, unless one of your own servers has written them |
| A reception that writes a new letter gives it one single meaning | That two servers read the same strange letter in the same way |
| A full queue can say no at once | That somebody who has waited for a minute still wants the answer |

### Whom can you believe?

Behind a reception, every connection comes from the reception. Who the visitor is stands only in the header `X-Forwarded-For`, and every server on the way adds the address that it has seen. But the visitor can write this header as well. In `whom.py`, one visitor asks 200 questions, and each time he claims another address. A rule allows five questions for each address:

```text
careless  198.51.100.0   200 of 200 get in
careful   203.0.113.9      5 of 200 get in
```

The careless function takes the first address of the list, and many examples in the internet do the same. The careful one goes backwards, as long as one of our own servers has written:

```python
def careful(forwarded: str, neighbour: str) -> str:
    """Goes back from the end, as long as one of our own servers has written it down."""
    way = [address.strip() for address in forwarded.split(",") if address.strip()]
    for address in reversed([*way, neighbour]):
        if address not in OURS:
            return address
    return neighbour
```

Two more things belong to it:

- **The first server on the way replaces the header**, as our `rides.conf` does with `$remote_addr`. The variable `$proxy_add_x_forwarded_for`, which you see in many places, only adds an address to the list. Then the claim of the visitor stays at its beginning.
- **Look out for underscores.** In the contract WSGI, the name `X-Forwarded-For` becomes `HTTP_X_FORWARDED_FOR`. But so does `X_Forwarded_For`, and now two headers have the same name. Our `rewrite` drops all names with an underscore, and [nginx does this, too](https://nginx.org/en/docs/http/ngx_http_core_module.html#underscores_in_headers).

The same is true for every header with which the reception tells something to the app, for example who is logged in. If the visitor can write it, too, he can be anybody.

### One letter, two readers

If two servers read the same letter in two ways, a stranger can hide one question inside of another one. Chapter [4.8](08-http-and-the-web.md) has called this *request smuggling*. Do real servers agree with each other? The program `strict.py` sends six strange letters to three servers. A number from 400 to 499 is a refusal:

```text
                             ours, in Rust           nginx           Caddy
a length and chunks                    400             400         201 (!)
two lengths                            400             400             400
Content-Length: +5                     400             400             400
a space before the colon               400             400             400
a line that ends with \n               400         201 (!)         201 (!)
two hosts                              400             400             400
```

Two of the best-known servers of the world do not agree about the first letter, and we are stricter than both of them in the fifth one. None of them breaks a rule. The standard [allows a line that ends with `\n` alone](https://www.rfc-editor.org/rfc/rfc9112#section-2.2), and it allows a server to believe only the chunks.

This is no hole, as long as everybody follows one rule: **never pass on the bytes of a stranger.** The app behind Caddy refuses a letter with a length and chunks, and still it has answered here with 201. So it has never seen both. Caddy has read the letter, and has written a new one with a single end. The dangerous places are those where a server only looks at a letter, and then passes the original on.

### May the reception ask again?

A copy of the app dies while it works on an order. Has it already called the car? The reception cannot know. In the check with `fronts.py`, both servers gave the visitor a 502, and only one copy has heard the order. This is not politeness. The standard [forbids](https://www.rfc-editor.org/rfc/rfc9110#section-9.2.2) a proxy to repeat such a question on its own.

| What has happened | A question like `GET` | An order with `POST` |
| --- | --- | --- |
| The copy did not open | Ask the next copy | Ask the next copy, because nobody has heard it |
| It has heard the question, and then it hung up | Ask the next copy | Answer with 502 |
| Half of the answer is already on its way to the visitor | Hang up | Hang up |

The last line surprises many people. Why not a 502 here, too? Because the status 200 has left the house long ago, and nobody can call it back. The visitor only notices that the answer is shorter than its length says. So a list of your statuses can look perfect, while people get half a page.

### Every limit needs a number

| What can run out | Who uses it up | The limit in our server |
| --- | --- | --- |
| Connections, which are open files | Silent visitors | 10 seconds for one question, and `ulimit -n` |
| Memory | Letters without an end | 16 KB for the head, 1 MB for the body |
| Workers | Slow work | Four threads in the pool |
| Places in the queue | A rush | 1,000 places, and then a 503 |
| The patience of people | All of this together | 2 seconds, at the reception |

How long should a queue be? If people come evenly, the engineers of Google [recommend a short one](https://sre.google/sre-book/addressing-cascading-failures/), with at most half as many places as there are threads. A long queue only hides that you are too slow. Ours may have 1,000 places, because a price needs only some millionths of a second. If every question needed 200 ms, the last one in this queue would wait for 50 seconds. If you have never chosen a number for one of these lines, there is one nevertheless. You will learn it on a bad evening.

## [L4] At scale and in production

### The last free places are expensive

How full may a server be? The program `curve.rs` asks our last design, the loop with a pool of four threads. A question needs 5 ms of work on average, sometimes less and sometimes much more, so the server can answer 800 per second. The visitors come at random moments, as in real life:

![The last free places of a server are the expensive ones. How long people wait for an answer · every dot is one evening of curve.rs, and the lines are a formula from 1917](images/10-6-the-last-free-places-of-a.png)

*How long people wait for an answer · every dot is one evening of curve.rs, and the lines are a formula from 1917*

Up to 60 percent, nobody notices anything. One visitor in a hundred waits for about 25 ms, because his question needs so long. At 80 percent, it is 33 to 42 ms, and at 90 percent 57 to 82. And at 95 percent, nobody can say it any more. One evening ends with 110 ms, and the next one with 304. The server works as quickly as before. Only the queue in front of it has grown.

The lines in the picture were not drawn through the dots. They come from a formula of Agner Erlang, who worked for the telephone company of Copenhagen. He [published it in 1917](https://plus.maths.org/agner-krarup-erlang-1878-1929), when people who wanted to call somebody had to wait for a free line.

Two rules follow from this picture:

- **Plan for 60 to 70 percent in the busiest hour.** The rest is not wasted. It is the price for the fact that nobody has to wait.
- **Twenty percent more visitors can be nothing, or a disaster.** From 50 to 60 percent, nobody feels them. From 80 to 96, they do not fit any more. This is why a server that has worked well for months can break down within some minutes.

### A test that is too polite

Before the big evening, you want to test your server, and the usual way of doing this is wrong. The program `honest.rs` compares two groups of testers. Both want to ask 400 questions per second, for 20 seconds. In the polite group, everybody waits for the answer before asking again. In the honest group, somebody asks when it is time to ask, no matter what has become of the other questions. After ten seconds, the server stands still for one second, as it can happen when a program cleans up its memory:

```text
       questions     typical   one of 100     longest
polite      7560      5.8 ms     15.9 ms     1015 ms
honest      8000      5.5 ms    908.3 ms     1005 ms
```

![The polite testers stop asking when it gets bad. How long the questions of both tests wait for their answers, before, during and after the second in which the server stands still · one run of honest.rs](images/10-7-the-polite-testers-stop-asking-when.png)

*How long the questions of both tests wait for their answers, before, during and after the second in which the server stands still · one run of honest.rs*

The polite testers report: 99 of 100 visitors wait less than 16 ms. The honest ones report nearly a second. It was the same server, with the same pause. While it stood still, each of the ten polite testers had one open question, and asked nothing else. So there are ten bad answers among 7,560, and they disappear. Real people do not know each other, and they kept coming. After the pause, 400 of them stood in the queue, and it took one more second until it was empty.

This mistake is called **coordinated omission**: the test and the server agree to leave out the bad moments. Researchers have [compared both kinds of tests](https://www.usenix.org/legacy/event/nsdi06/tech/schroeder.html) in 2006. The results had little in common, and hardly anybody had paid attention to the difference. So take a tool that asks at a fixed rate, and that counts from the moment at which a question should have left, for example [wrk2](https://github.com/giltene/wrk2). Chapter 6.15 tests Rides in this way.

### One of a hundred

One slow answer in a hundred sounds harmless. But a page consists of many answers, and it is ready with the last one. With 30 answers, one page in four is slow, because 1 − 0.99^30 is 26 percent. At Google, a single question goes to many computers at once. Jeffrey Dean and Luiz André Barroso [have calculated](https://research.google/pubs/pub40801/) what this means. If each computer is slow only once in a hundred times, and a question needs 100 of them, then 63 percent of the people wait for a slow one.

This is why nobody who runs a large site looks at the average. They look at the **99th percentile**, the time that only one visitor in a hundred exceeds.

### One large computer, or many small ones?

If one server is not enough, there are two ways:

- **Up**: a larger computer, with more cores and more memory. Nothing in the program has to change, and today’s computers are very large. For many sites, this is enough for ever.
- **Out**: several copies behind a reception. One of them may fail, and you can replace them one by one. But nothing that must survive may stay inside of a copy, the database soon becomes the narrow place, and the reception needs a good rule whom it asks. Exercise 13 shows a rule that ends in a disaster as soon as one copy is a little slower.

Most sites do both. They run two or three copies because computers fail, and not because of the many visitors. Then they make each copy as large as necessary. Chapter 8.2 continues here.

### What to watch

The engineers of Google recommend [four numbers for every service](https://www.oreilly.com/radar/monitoring-distributed-systems), and they call them the *golden signals*:

| Signal | The question | For our server |
| --- | --- | --- |
| Traffic | How many people ask? | Questions per second |
| Latency | How long do they wait? | A typical visitor, and one in a hundred. Count errors separately, because a quick error makes the numbers look better. |
| Errors | How often does it go wrong? | Statuses from 500, and answers that were cut off |
| Saturation | How full is it? | Questions inside, places in the queue, busy threads, open files |

The first three tell you that something is wrong. The last one tells it before.

One group stands in none of your logs: those who never came in. They were refused, or the kernel ignored them, because its queue was full. Your server does not know anything about them. So also look at it from outside. A small program at another place asks one real question every minute, and it calls you when the answer is wrong or late (chapter 9.9).

### When it begins to rain

Now you are ready for the evening of the first page. What do you do in the minute when everybody asks at once?

1. **Say no early.** Whoever finds no place in the short queue hears 503 at once, best with a header `Retry-After` that says when it makes sense to come back.
2. **Hand out what is the same for all.** The page, the pictures and the prices of this minute can come from the reception, without asking the app (chapters [4.8](08-http-and-the-web.md) and [6.8](../part-06-backend-engineering-with-rust/08-caching.md)).
3. **Leave out what is only nice to have**, such as the weather or the list of the last rides (chapter [4.5](05-concurrency.md)).
4. **Then start more copies.** This is the last step, and not the first one, because a new copy needs minutes, and the rush is here now.

And two days before, on a quiet morning, you test all of this with honest visitors.

## Summary

- “The server” can mean a role, a program or a computer. When something is down, ask which one.
- A server mostly waits. The art is to wait for thousands of people at the same time, and not for one after the other.
- People inside = people per second × seconds that each one stays. So slow answers are more dangerous than many questions.
- The error of a visitor stays with this visitor. Whatever comes from a stranger has a limit, in bytes and in seconds.
- The kernel opens connections before your program has heard of them. If its queue is full, it says nothing, and the visitor loses a second.
- A silent visitor costs 22 KiB with a thread, and less than one with a task. A pool counts visitors, and not work, so silent people can stop it.
- Most real servers of today use a loop for the waiting, and a pool for the work.
- In front of the app stands a reception, the reverse proxy. It opens the closed letters, hands out files, and is patient with slow people. It never passes on the bytes of a stranger. It writes a new letter.
- 502 means that nobody opens behind the reception, and 504 that the answer takes too long.
- An app can be replaced without losing a question, if the door stays open, or if two copies stand behind a reception.
- The last free places of a server are the expensive ones. And a test with polite visitors does not show you this.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Listening socket** | The door: a port at which a program waits for connections |
| **Backlog** | The queue of finished connections in front of the door |
| **Throughput** | Answers per second |
| **Latency** | The time from the question to the answer |
| **Concurrency** | Questions that are inside at the same time |
| **Little’s law** | People inside = people per second × seconds that each one stays |
| **Handler** | The function of the app that finds an answer |
| **epoll** | A list of lines that lives in the kernel of Linux, which says whose line has changed |
| **Reverse proxy** | A server that stands in front of others, and speaks for them |
| **Upstream** | The programs behind it, in the language of nginx |
| **App server** | The program that runs an app, for example Gunicorn |
| **WSGI, ASGI** | The contracts between an app server and an app in Python |
| **Hop-by-hop** | Lines of a letter that are only for the next one on the way |
| **Health check** | A question that a server asks regularly, to see who is still alive |
| **Graceful shutdown** | The polite end: nobody new comes in, and everybody inside still gets an answer |
| **Percentile** | A place in the row of all visitors. At the 99th percentile, one of a hundred waits longer. |
| **Coordinated omission** | A test that waits politely, and so never measures the bad moments |

## Exercises

1. **L1.** A friend calls: “The server of Rides is down!” Which three things can this mean? How can you find out more with nothing but a phone?
2. **L1.** A shop gets three million questions on one day, and half of them between six and nine in the evening. How many is this per second, on average, and in these three hours?
3. **L2.** 400 questions arrive every second, and at every moment, 120 of them are inside of the server. How long does each of them stay?
4. **L2.** Four threads need 8 ms for each question. How many questions can they answer per second? How busy are they with 450?
5. **L2.** Repair `first.rs`, so that a rude visitor no longer ends it. What else could still end the program?
6. **L2.** Add a page `/alive` to Rides. It says for how many seconds the server has been running.
7. **L3.** On a busy evening, `ss -ltn` shows `Recv-Q 129` and `Send-Q 128` for your server. What has happened, and what do your visitors notice? Name two possible reasons.
8. **L3.** Your app closes a silent connection after 5 seconds, and the reception keeps it for 60. About once an hour, an order fails with 502. Explain step by step how this happens. Why do you see it only with orders? What do you change?
9. **L3.** Write the settings of nginx for two names. `rides.example` goes to two copies of an app, and `museum.test` is a folder with files.
10. **L3.** One copy behind `front.py` hangs. It still opens its door, but it never answers. What do the visitors notice? How would you teach the reception to recognise this copy?
11. **L4.** Our server in Rust breaks a rule. Every answer should have a line `Date`, for example `Date: Thu, 24 Dec 2026 13:12:12 GMT`. The standard library has no calendar. Write the function yourself, and compare it with another language.
12. **L4.** A visitor sends one byte after the other. What does `Talk` do with each of them? Measure it with `cargo run --release --bin drip`, and repair it.
13. **L4.** Behind the reception stand four copies with one thread each, and they are busy for 80 percent of the time. Whom should the reception ask next: anyone by chance, everybody in turns, or the one with the fewest open questions? Compare this with one common queue for all. What changes if one of the four has only half the speed? Write a small simulation.
14. **L4.** One of a hundred answers is slow. A page needs 30 questions, and it is finished when the last answer is here. How many pages are slow? And with 100 questions?
15. **L4.** Rides runs on several equal computers. Even if one of them fails, the others should be busy for at most 80 percent of the time. How busy may they be on a usual evening, with two, five or ten computers?

### Answer sketches

1. The role (nobody answers), the program (it has ended or hangs), or the computer (it is off, or no way leads to it). Open another site. If this does not work either, the problem is on your side. If you see a page with 502, the reception is alive, and only the app is missing. If nothing comes at all, the computer or the way to it is the problem.
2. 35 per second on average, and 139 in the evening. An average over a day says little about the evening.
3. 120 / 400 = 0.3 seconds.
4. At most 4 / 0.008 = 500 per second. With 450, they are busy for 90 percent of the time, and this is already too much.
5. In `main`, replace `serve(visitor?)?` by code that looks at the error and goes on, as in `second.rs`. The first question mark, behind `visitor`, can also end the program, for example when too many files are open. And a line without an end can fill the memory.
6. The struct `Rides` gets a field `begin: Instant`, and the `match` gets one more line: `("GET", "/alive") => Reply::text(200, format!("{}\n", self.begin.elapsed().as_secs()))`. With several copies behind a reception, every question can get another number.
7. The queue is full: 128 places, and Linux lets in one more. New visitors are ignored, and they come in after one second at best. Either the program does not call `accept` any more, for example because its only loop calculates. Or all workers are occupied, and it cannot take anybody in.
8. After five silent seconds, the app hangs up. At the same moment, an order leaves the reception on this line. Instead of an answer, a reset comes back. With a `GET`, the reception quietly asks again on another line. An order must not be repeated, so the visitor sees a 502. The app must have more patience than the reception, for example 75 seconds against 60.
9. Two blocks `server` with different names. The first one is that of `rides.conf`. In the second one, the line `root /srv/museum;` is enough.
10. Every second visitor waits for two seconds. With a `GET`, he then gets the answer of the other copy, and with an order a 504. The reception could count answers that came too late, as nginx does, with all its dangers. Better, it asks every copy every few seconds a small question of its own. This question should need everything that a real one needs, for example the database, and it must be cheap.
11. The file `exercise_11.rs` counts first the years and then the months. For 5,006 moments, its result is the same as that of Python. January 1, 1970, was a Thursday.
12. After every byte, it reads the whole letter from the beginning. For a head of 16,000 bytes, this makes 128 million steps, or more than 40 ms of work for a single visitor. The file `exercise_12.patch` remembers whether the end of the head has been seen, and how many bytes are missing. Then it takes less than half a millisecond.
13. The program `exercises.py` counts in units of the usual work, so 1.0 means that nobody had to wait:

```text
Exercise 13: four equal houses, busy for 80%   mean   one of 100
  by chance              4.9        22.6
  in turns               3.2        14.7
  fewest open            2.0         8.6
  one queue for all      1.8         6.8
            one of four houses has half the speed
  by chance           5176.6     40096.3
  in turns            5502.6     42396.9
  fewest open            2.2        10.6
  one queue for all      2.0         8.5
```

One common queue is the best, as at an airport. The rule with the fewest open questions comes close to it, and a reception can follow it. In nginx, it is one line, `least_conn`. With a slow copy, turns and chance end in a disaster. The slow copy gets as many questions as the others, but it can only do half of them, so its queue grows without an end. The large numbers only say how long our simulation has run.

14. 1 − 0.99^30 = 26 percent, and with 100 questions 63 percent.
15. When one of n computers fails, the others take over its work, so each of them gets n / (n − 1) times as much. Two computers may be busy for 40 percent of the time, five for 64, and ten for 72. Many small computers can be used better than two large ones.

## Interview questions

- **L1. What is a reverse proxy, and what is it good for?** A server that stands in front of others and speaks for them. It ends the encryption, hands out files, passes questions on by name or path, and spreads them over several copies. It keeps slow visitors away from the app, and it lets you replace a copy while people are asking.
- **L2. How are throughput, latency and concurrency connected?** By Little’s law: concurrency = throughput × latency. With 1,000 questions per second and 0.05 seconds for each, 50 are inside. If the latency grows to two seconds, it is 2,000, although nobody asks more often.
- **L2. Why not simply start a thread for every visitor?** For some hundred visitors, this is a good and simple design. But each thread needs memory, 22 KiB in our measurement, nobody limits their number, and most of them only wait. With many silent visitors, an event loop needs a small part of this memory.
- **L3. You can open a connection to a server, but no answer comes. What do you know?** The computer is alive, and its queue had a place. The kernel opens connections without the program. The program may hang, all its workers may be occupied, or it waits for something behind it. A health check must therefore ask a real question.
- **L3. What does the number in `listen` mean, and what happens when the queue is full?** It is the number of finished connections that may wait until the program accepts them. If the queue is full, Linux ignores new greetings, and the visitor tries again after a second. You see it in `ss -ltn`, and in the counter `ListenOverflows`.
- **L3. Why can a pool of 100 threads stand still, although its processor has nothing to do?** 100 visitors keep their connections open and say nothing, or they read slowly. Each of them occupies a thread. Remedies: an event loop for the waiting, a server in front that buffers, and a time limit for silence.
- **L3. What is the difference between `poll` and `epoll`?** With `poll`, the program hands over the whole list each time, and the kernel looks at every line. With `epoll`, the list lives in the kernel, and only the lines that have changed come back. With 9,000 silent lines, this was 0.7 ms against less than a microsecond.
- **L3. Where do you look first when you see 502, and where with 504?** With 502, nobody opens behind the reception, or the answer has broken off. So is the app running, and what are its last words? With 504, it is alive but too slow, so look for the slow page or the slow database.
- **L3. How do you replace a running service without losing a request?** Start the new version first, and wait until it answers. Then no new visitors for the old one, let it finish its answers, and end it. The door must stay open meanwhile, because a parent program holds it, or because a reception stands in front of two copies. Both versions must be able to use the same database.
- **L3. What does an app server do that a web server does not?** It runs the code of the app, with processes, threads or an event loop, and it keeps a contract with it, for example WSGI. The web server speaks with the outside world. In Rust, Go and Node.js, a library inside of the program does the first job.
- **L4. How do you find the address of a visitor behind two proxies?** From the back to the front: take the address of the neighbour, and as long as it belongs to one of your own servers, go to the next one in `X-Forwarded-For`. The first foreign address is the answer. Everything in front of it may be a lie of the visitor.
- **L4. When may a proxy send a question a second time?** When it is sure that nobody has heard it, for example because the connection could not be opened. Or when twice does no more than once, as with `GET`. Never after an order that has been sent, and never when a part of the answer has already gone to the visitor.
- **L4. Your load test says that 99 of 100 answers need less than 16 ms. The users complain about seconds. How is this possible?** Perhaps the test is polite, and waits for each answer before it asks again. During a pause of the server, it asks nothing, so it measures only a handful of bad moments. Real people keep coming. Ask at fixed moments, and count the time from the moment at which the question should have left.
- **L4. How busy may a server be?** It depends on how much waiting you accept. With four workers and random visitors, one in a hundred waits hardly longer up to about 60 percent, one and a half times as long at 80, and at 95 five times as long, or even more. And if one of several computers fails, the others must have room for its work.
- **L4. A single slow page brings down the whole site. How, and what do you do?** The slow questions occupy all workers, or the proxy takes every copy for dead after a few timeouts. Give slow pages a pool and a limit of their own, let them answer 503 when it is full, move long work into the background, and do not let a single timeout decide about a copy.

## Further reading

- **L1–L2.** [What is a web server?](https://developer.mozilla.org/en-US/docs/Learn_web_development/Howto/Web_mechanics/What_is_a_web_server) on MDN explains the computer, the program, and the difference between files and an app.
- **L2–L3.** The last chapter of the Rust book [builds a web server with a pool](https://doc.rust-lang.org/stable/book/ch21-00-final-project-a-web-server.html), step by step and with a polite end. It is a good companion to our level L2.
- **L3.** [The C10K problem](http://www.kegel.com/c10k.html) by Dan Kegel is a piece of history from 1999. It asks how one computer can serve ten thousand people at once, and collects the answers of its time.
- **L3.** Marek Majkowski of Cloudflare describes [both queues in front of the door](https://blog.cloudflare.com/syn-packet-handling-in-the-wild/), also the one that attackers like to fill.
- **L3.** The [guide for beginners](https://nginx.org/en/docs/beginners_guide.html) of nginx is short. For Caddy, read the page about [`reverse_proxy`](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy).
- **L4.** [The Tail at Scale](https://research.google/pubs/pub40801/) by Jeffrey Dean and Luiz André Barroso shows why rare slow answers become frequent in large systems, and what Google does about it.
- **L4.** [Open Versus Closed: A Cautionary Tale](https://www.usenix.org/legacy/event/nsdi06/tech/schroeder.html) compares the two kinds of load tests. The page of [wrk2](https://github.com/giltene/wrk2) explains the trap of the polite testers.
- **L4.** The chapters [Handling Overload](https://sre.google/sre-book/handling-overload/) and [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/) of the free book by the engineers of Google are the best preparation for a bad evening.

Our event loop finds one of ten thousand wakers in a moment, and it always knows which alarm rings next. For the first task it uses a table, and for the second one a tree. Why these two, and why are they so quick? The next chapter opens them: data structures and algorithms (4.11).

---

[Contents](../README.md) · [Part IV](README.md) · [← 4.9 Cryptography and HTTPS](09-cryptography-and-https.md) · [4.11 Data structures and algorithms →](11-data-structures-and-algorithms.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
