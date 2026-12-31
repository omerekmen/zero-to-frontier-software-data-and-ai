# 4.5 Concurrency

[Contents](../README.md) · [Part IV](README.md) · [← 4.4 Linux and the shell](04-linux-and-the-shell.md) · [4.6 Networks →](06-networks.md) · [Code](code/)

It is Friday evening. Near the station, only one driver is still free, and in the same second two people order a ride. Both phones answer: “Your driver is Rui.” One of the two will stand in the rain. The developer reads the program for hours and finds no mistake, because every single line is right. The mistake lies between the lines, where something else can happen at the same time. This chapter is about programs that do several things at once: why we want them, what goes wrong when they share something, and how to build them so that it cannot go wrong. You will see a server lose count of its own visitors, write a program that tries every possible order, catch two threads that wait for each other for ever, build a lock and an event loop by hand, and watch a processor change the order of your own lines.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, formal setup, the worked example, code | Say what threads and tasks are, find and repair a race, and let a program wait for many things at once |
| L3 | + How it works inside, one server built in three ways, in practice | Explain locks, deadlocks and event loops, choose between processes, threads and tasks, and look into a program that hangs |
| L4 | + Rust, guarantees and limits, at scale and in production | Build a lock, a pool and tasks in Rust, know what the processor and the language promise, and choose the size of a pool |
| L5 | + Architecture | Decide who may change which data, and choose the design of a service |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.3 Operating systems](03-operating-systems.md) | Processes, threads, the scheduler and system calls | L2 |
| [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Code; its last layer explains the lock inside Python | L2 |
| [4.2 How a computer runs a program](02-how-a-computer-runs-a-program.md) | Registers and caches | L3 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Rust, guarantees and limits | L3 |

The programs were run with Python 3.15.2, in its standard and in its free-threaded build, and with Rust 1.100.1, on Linux 6.18 and a virtual machine with two cores. Times are ranges over four runs. None of the programs needs a package from outside, only the tests use pytest.

## [L2] The big idea

A cook makes rice, soup and tea. The rice needs thirty minutes, the soup twenty, and the tea ten. If he cooks one after another, the meal is ready after an hour. A good cook puts everything on the stove and walks between the three pots, and the meal is ready after thirty minutes. He has not become faster, and he still has only two hands. He only uses the time in which a pot works without him.

This is **concurrency**: several tasks are under way in the same period. **Parallelism** is something else: several tasks are worked on in the same instant, because there are several cooks. As long as pots only need time, one cook is enough. If a mountain of onions must be chopped, walking around does not help. Then you need more cooks.

Programs have the same two reasons for doing several things at once.

1. **Waiting.** Most programs wait most of the time: for a database, for another server, for a person. Whoever uses this time can look after thousands of visitors with a single core.
2. **Calculating.** Your computer has several cores, but an ordinary program uses only one of them.

There are three ways to do it. They differ in what they share, and in who decides when it is the turn of the next one:

| For each job | What the jobs share | Who decides when to change | One that only waits needs |
| --- | --- | --- | --- |
| A process | Nothing | The kernel, at any moment | About 750 KiB (a server in Python) |
| A thread | The whole memory | The kernel, at any moment | 36 to 37 KiB |
| A task | The whole memory, and even the thread | The task itself, when it has to wait | 0.3 KiB |

This sounds as if tasks were always the best choice, but nothing is free. Look into the kitchen again. Two cooks share one pot of soup. The first one tastes it: some salt is missing. The second one tastes it as well: some salt is missing. The first one puts salt in. The second one puts salt in. Now the soup is too salty, and both of them have done everything right. They have looked, and then they have acted. Between looking and acting, the world has changed.

Nearly every mistake in this chapter is the one with the salt.

## [L2] Formal setup

| Term | Meaning |
| --- | --- |
| Concurrency | Several tasks are under way in the same period |
| Parallelism | Several tasks are worked on in the same instant, on several cores |
| Thread | A place in the program that moves forward. The threads of a process share its memory (chapter [4.3](03-operating-systems.md)). |
| Task | A function that can step back while it waits, so that others can use its thread. Python and Rust write it with `async`. |
| Shared data | Data that several threads or tasks use, while at least one of them changes it |
| Race condition | The result depends on who comes first, and some orders give a wrong result |
| Critical section | Lines that only one thread at a time may run |
| Lock, or mutex | The door of a critical section. Whoever goes in closes it, and all others wait. |
| Atomic | In one step. Nobody can interrupt it, and nobody can see a half-finished state. |
| Deadlock | Threads wait for each other in a circle, and none of them can ever go on |
| Blocking call | A call that keeps its thread until the result is there |
| Event loop | A loop that always lets the next task go on that has finished waiting |
| Pool | A fixed number of threads that take their jobs from a queue |

Two patterns cause most of the mistakes. If you can recognise them, you have learned half of this chapter:

- **Read, change, write.** `count = count + 1` reads an old value, and writes a new one later.
- **Look, then act.** `if driver.is_free: driver.take(rider)` looks first, and acts later.

In both of them, there is a moment between the two halves. In this moment, the world goes on.

## [L2] Worked example by hand

The server of chapter [4.1](01-what-an-application-is.md) counts its answers with the line `answered += 1`. This looks like one step. For the computer, there are three: read the number, add one, and write it back. Two visitors come at the same time, and each of them has a thread, A and B. The number is 41. Each thread adds in a register that belongs to it alone (chapter [4.2](02-how-a-computer-runs-a-program.md)), so only reading and writing matter. In how many orders can these four steps happen?

| Order | What happens | At the end | Counted |
| --- | --- | --- | --- |
| A A B B | A reads 41 and writes 42. B reads 42 and writes 43. | 43 | Both |
| A B A B | Both read 41. A writes 42, and then B writes 42. | 42 | One is lost |
| A B B A | Both read 41. B writes 42, and then A writes 42. | 42 | One is lost |
| B A A B | Both read 41. A writes 42, and then B writes 42. | 42 | One is lost |
| B A B A | Both read 41. B writes 42, and then A writes 42. | 42 | One is lost |
| B B A A | B reads 41 and writes 42. A reads 42 and writes 43. | 43 | Both |

![Both have read 41, so one of the two visitors gets lost. The same four steps in two orders · time runs from top to bottom](images/05-1-both-have-read-41-so-one.png)

*The same four steps in two orders · time runs from top to bottom*

Four of the six orders are wrong. Then why does the program nearly always work? Because the orders are not equally likely. Between reading and writing lie a few nanoseconds, and the rest of a request takes a hundred thousand times longer. B must hit exactly this gap, and most of the time it does not.

This makes such mistakes so dangerous. A test can pass a thousand times. But a service with 100 requests per second answers more than eight million of them on a single day. Whatever happens once in a million times happens there eight times a day, and never while the developer is watching.

It can be worse than a wrong number. On August 14, 2003, the alarm system of a power company in Ohio fell silent. It took about eight weeks to find the reason, [a race condition](https://www.theregister.com/2004/04/08/blackout_bug_report/). Without alarms, nobody in the control room noticed how one power line after another failed, and on this day an area with about [50 million people](https://www.energy.gov/sites/prod/files/oeprod/DocumentsandMedia/BlackoutFinal-Web.pdf) lost its electricity.

## [L2] Code: the lost count

### Four threads, one number

Can you watch this mistake happen? The program `lost.py` lets four threads count one million times each, in three ways:

```python
def plus() -> None:
    Door.answered += 1  # the line from rides.py


def get() -> None:
    numbers["answered"] = numbers.get("answered", 0) + 1


def locked() -> None:
    with lock:
        Door.answered += 1
```

Python 3.15 exists in two builds (chapter [2.2](../part-02-programming-and-tools/02-python-for-ml.md)), and they give different answers:

```text
Python 3.15.2, standard
plus    4,000,000 counted   0% lost   63 ns each
get     2,625,592 counted  34% lost   52 ns each
locked  4,000,000 counted   0% lost  100 ns each
```

```text
Python 3.15.2, free-threaded
plus    1,084,860 counted  73% lost  101 ns each
get     1,681,795 counted  58% lost   85 ns each
locked  4,000,000 counted   0% lost  201 ns each
```

- **The free-threaded build** lets the threads really run at the same time. Both careless ways lose more than half of all counts.
- **The standard build** lets only one thread at a time run Python code, the one that holds the lock of the interpreter, the GIL. Every five milliseconds, another thread may take over, but only at certain places in the program, for example after the call of a function. In `get`, such a place lies exactly between reading and writing. One unlucky change is enough. The thread comes back with an old number in its hand, and writes over everything that the three others have counted in the meantime.
- **In `plus`**, there is no such place. So this line is not right, it is only lucky. The [documentation of Python](https://docs.python.org/3.15/builtins/threadsafety.html) says clearly that reading, changing and writing are never one step.

### The server of chapter 4.1

The program `visits.py` does the same with the real server. Eight visitors open its page 5,000 times each, and afterwards we look at its counter:

```text
standard: 40000 answers, 40000 counted
```

```text
free-threaded: 40000 answers, 25464 counted
```

Over four runs, the free-threaded build counted between 15,405 and 29,999 of the 40,000 answers. The same program, the same requests, and every time another result: this is how you recognise a race. Nothing crashes, and no message appears.

### One at a time

The repair is the third way. A **lock** is a door behind which there is room for one. The line `with lock:` closes it, and everybody else who arrives has to wait. At the end of the block, the door opens again, even if an exception has ended the block early. Nobody can come in between reading and writing any more, so no count is lost, in both builds.

Three things are good to know:

- **A lock is only an agreement.** It does not know which data belongs to it. If a single function changes the number without taking the lock, everything is as before.
- **A lock is cheap as long as nobody waits for it.** Here it costs 30 to 40 nanoseconds in the standard build. What is expensive is the waiting.
- **Two safe steps are not one safe step.** Every single operation of a dictionary is safe in Python. But `get` consists of two of them.

## [L2] Code: look and act

### Twenty riders, twenty drivers

A wrong count is annoying. This is worse. Twenty riders order at the same moment, and twenty drivers are free. The program looks for a free driver, asks another service for the price, and then enters the ride:

```python
    def careless(self, rider: str) -> str | None:
        for driver in self.drivers:
            if driver not in self.rides:  # look
                self.ask()
                self.rides[driver] = rider  # act
                return driver
        return None
```

All twenty riders look at almost the same time, and for nearly all of them the first driver is still free. They wait two milliseconds for the price. Then one after another enters the same driver, and nobody notices that he is taken. Here are two ways to repair it:

```python
    def patient(self, rider: str) -> str | None:
        with self.lock:
            return self.careless(rider)

    def quick(self, rider: str) -> str | None:
        self.ask()  # everything slow comes first
        with self.lock:
            for driver in self.drivers:
                if driver not in self.rides:
                    self.rides[driver] = rider
                    return driver
        return None
```

```text
careless   2 different drivers,  4.6 ms
patient   20 different drivers, 44.3 ms
quick     20 different drivers,  3.8 ms
```

The careless way puts twenty riders into two cars, and eighteen drivers wait for nothing. Both repairs are right, but they are not equally good. `patient` keeps the door closed while it waits for the price, so all riders stand in a queue, and it takes ten times as long. `quick` does everything slow before, and closes the door only for a moment. Take two rules with you:

1. Look and act belong under the same lock. If only the second half is protected, the look is already old.
2. **Never wait for something slow while you hold a lock.**

### A test that does not wait for bad luck

How do you test something that goes wrong only sometimes? Do not run it a million times. Force the bad order. This test puts a meeting point in the place of the question for the price. There, both riders wait for each other, exactly between look and act:

```python
def two_riders_one_driver(way: Way) -> list[str | None]:
    """Both riders ask for the only driver, and meet while they wait for the price."""
    barrier = Barrier(2)

    def meet() -> None:
        with suppress(BrokenBarrierError):  # the other one cannot come? Then go on
            barrier.wait(timeout=0.2)

    fleet = Fleet(["Rui"], ask=meet)
    answers: list[str | None] = []
    riders = [
        Thread(target=lambda name=name: answers.append(way(fleet, name)))
        for name in ("Maya", "Tom")
    ]
    for rider in riders:
        rider.start()
    for rider in riders:
        rider.join()
    return answers
```

Now the careless way gives Rui away twice in 100 of 100 attempts. With the two others, only one rider gets him. This works because the fleet receives its function `ask` from outside, so the test can replace it. Chapter [5.5](../part-05-software-design-and-construction/05-testing-software.md) has more about this trick.

## [L2] Code: waiting together

Not every program shares something. Often you only want to save time. The first page of the app needs three answers: the prices, the drivers nearby, and the weather. The program `together.py` asks for them in three ways. A pause stands for the way to another server and back.

With threads, every question gets a thread of its own:

```python
def three_threads() -> None:
    with ThreadPoolExecutor(max_workers=3) as threads:
        list(threads.map(ask, SERVICES))
```

With tasks, all of them share a single thread:

```python
async def ask_politely(name: str) -> None:
    start = time.perf_counter()
    await asyncio.sleep(SERVICES[name])  # meanwhile, others may use the thread
    show(name, start)


async def three_tasks() -> None:
    async with asyncio.TaskGroup() as group:
        for name in SERVICES:
            group.create_task(ask_politely(name))
```

![Whoever waits for all three at once is ready after 201 instead of 401 ms. Three ways to wait for the same three services · measured by together.py](images/05-2-whoever-waits-for-all-three-at.png)

*Three ways to wait for the same three services · measured by together.py*

No service has become faster. Only the waiting happens at the same time, so the page is ready when the slowest answer is there. Four words are new:

- **`async def`** makes a function that can step back and go on later. When you call it, nothing happens yet. It must be awaited, or become a task.
- **`await`** marks the place where it steps back. Until the answer is there, the thread belongs to the other tasks.
- **`asyncio.run`** starts the event loop, which decides who comes next.
- **A task group** starts tasks, and waits at the end of its block until all of them have finished.

For three questions, threads and tasks are equally good. For three thousand, they are not, as the next layers will show.

## [L3] How it works inside: every possible order

### A program that has bad luck on purpose

Six orders are easy to check by hand. If both visitors come three times, there are 924. But a program can try them all. In `orders.py`, a thread is a function in which every `yield` means “here I wait for my turn”:

```python
def visitor(world: World, times: int = 1) -> Thread:
    for _ in range(times):
        yield None
        old = world.answered
        yield None
        world.answered = old + 1
```

The heart of the program lets the threads take their turns until all have finished. Then it starts again from the beginning, and changes the last decision that can still be changed:

```python
def every_order(program: Program) -> Iterator[tuple[World, str, bool]]:
    """Plays a program again and again, each time in another order.
    Yields the world at the end, the order, and whether the threads are stuck."""
    plan: list[int] = []  # whose turn it is
    while True:
        world = World()
        threads = dict(enumerate(program(world)))
        waits = {number: next(thread) for number, thread in threads.items()}
        order: list[int] = []
        others: list[list[int]] = []  # who else could have taken each step?
        while able := [n for n in threads if (may := waits[n]) is None or may()]:
            turn = plan[len(order)] if len(order) < len(plan) else able[0]
            order.append(turn)
            others.append([n for n in able if n > turn])
            try:
                waits[turn] = next(threads[turn])  # one step, up to the next yield
            except StopIteration:
                del threads[turn]  # this thread has finished
        yield world, "".join("ABC"[n] for n in order), bool(threads)
        while others and not others[-1]:
            others.pop()
        if not others:
            return
        plan = [*order[: len(others) - 1], others[-1][0]]
```

```text
two_visitors: 6 orders
    answered 1    4 times, for example ABAB
    answered 2    2 times, for example AABB
three_visits_each: 924 orders
    answered 2    8 times, for example ABAAABABBBBA
    answered 3  300 times, for example AAAAABBBBBBA
    answered 4  416 times, for example AAAAABBBBABB
    answered 5  180 times, for example AAAAABABBBBB
    answered 6   20 times, for example AAAAAABBBBBB
```

The first lines confirm our table. The others hold a surprise: six visits can end with the number 2. In the example, A reads 1 for its third visit. Before A can write, B makes two whole visits and brings the number to 3. Then A writes 2 over it. A thread that comes back late can destroy the work of all others, no matter how much it was. This is how a server can lose thousands of visitors within a few seconds.

### What a lock must be able to do

Can you build a lock from an ordinary variable? It would work like a sign on a door that says “free” or “occupied”. In `orders.py`, a `yield` with a condition waits until the condition is true:

```python
def with_a_sign(world: World) -> Thread:
    """Tries to build a lock from an ordinary variable."""
    yield lambda: not world.busy  # wait until the sign says "free"
    yield None
    world.busy = True  # turn the sign around
    yield from visitor(world)
    yield None
    world.busy = False


def with_a_lock(world: World) -> Thread:
    """A real lock looks and closes in one single step."""
    yield lambda: not world.busy
    world.busy = True
    yield from visitor(world)
    yield None
    world.busy = False
```

```text
signs: 142 orders
    answered 1   72 times, for example ABAABBAABB
    answered 2   70 times, for example AAAAABBBBB
locks: 2 orders
    answered 2    2 times, for example AAAABBBB
```

The sign fails in half of all orders. Both visitors look at it, both read “free”, and both go in. It suffers from the very mistake that it should prevent: look, then act. A real lock must look and close in one single step, and then only two orders are left. First A and then B, or the other way round.

There are clever ways to build a lock from ordinary reading and writing alone, but they are slow, and a modern processor breaks them, as the layer about guarantees will show. So every processor has special instructions for this step. They exchange a number in the memory for another one, and nobody can come in between. The layer about Rust builds a lock from one of them.

### Why nobody does this with whole programs

Trying every order is called **model checking**. It is the only kind of test that can show that a race is not there. But the number of orders explodes. Two threads with 20 steps each have 137,846,528,820 of them. So people check a small model of the dangerous part only. The library `loom` does this for Rust, and the language TLA+ for designs that nobody has programmed yet.

## [L3] How it works inside: when nothing moves any more

### Two drivers swap their rides

Ana has the ride to the airport, and Rui the one to the station. They want to swap. During the swap, nobody else may touch the two drivers, so the program takes the locks of both:

```python
def crosswise(one: Driver, other: Driver) -> None:
    with one.lock:
        ride = one.ride
        with other.lock:
            one.ride, other.ride = other.ride, ride
```

One thread calls this function for Ana and Rui, and another one for Rui and Ana, again and again. The program counts how many swaps they make:

```text
second 1:   162,986 swaps
second 2:         0 swaps
second 3:         0 swaps
```

After a fraction of a second, everything stands still, for ever. There is no error and no message, and the processor has nothing to do. This is a **deadlock**.

![Each thread holds what the other one needs, so both wait for ever. A deadlock · two threads, two locks, and four arrows that form a circle](images/05-3-each-thread-holds-what-the-other.png)

*A deadlock · two threads, two locks, and four arrows that form a circle*

### Look before you start it again

Since version 3.15, Python can tell you where every thread of a running program stands, and the program needs no preparation for it. All you need is its number, and on many systems `sudo`:

```bash
python3.15 -m profiling.sampling dump --all-threads 1143
```

Without the lines from the library of Python, this is the answer:

```text
Stack dump for PID 1143, thread 1146 (idle; most recent call last):
  File "swap.py", line 37, in work
    swap(one, other)
  File "swap.py", line 19, in crosswise
    with other.lock:
Stack dump, thread 1145 (idle; most recent call last):
  File "swap.py", line 37, in work
    swap(one, other)
  File "swap.py", line 19, in crosswise
    with other.lock:
```

Both threads stand in line 19, in front of the second lock. Such a picture is worth more than a day of guessing. So never restart a program that hangs before you have taken one. For programs in Rust or C, the debugger does it: `gdb -p PID -batch -ex 'thread apply all bt'`.

### Four conditions

A deadlock needs four things at the same time. If you take away one of them, it cannot happen:

| Condition | Here | How to take it away |
| --- | --- | --- |
| Only one at a time may hold it | A lock | Do without the lock: with one atomic step, or with one owner for the data (L5) |
| Whoever holds one waits for another one | Ana is closed, and Rui is still missing | One lock for both, or take all locks at once |
| Nobody can take it away | A lock opens only from inside | Give up after some time, and open everything again (exercise 7) |
| They wait in a circle | Ana, Rui, Ana | **Give all locks an order, and always take them in this order** |

The last way is the usual one. Every driver has a number, and the smaller number comes first:

```python
def in_one_order(one: Driver, other: Driver) -> None:
    """The driver with the smaller number always comes first."""
    first, second = (one, other) if one.number < other.number else (other, one)
    with first.lock, second.lock:
        one.ride, other.ride = other.ride, one.ride
```

Now the two threads make more than six million swaps in every second, and they never stop. The program that tries every order agrees:

```text
crosswise: 4 orders
    stuck         2 times, for example AB
    swaps 2       2 times, for example AAABBB
in_one_order: 2 orders
    swaps 2       2 times, for example AAABBB
```

### Deadlocks without a lock

Everything that can be used up can lead to a deadlock:

- **Pipes.** Two programs send each other long texts. Both pipes are full, both programs write, and nobody reads (chapter [4.3](03-operating-systems.md)).
- **Pools.** A pool with four threads gets four jobs. Each of them puts another job into the same pool, and waits for it. No thread is left that could do these new jobs.
- **Databases.** Two transactions change the same two rows, but in different orders. A good database notices the circle, and ends one of them with an error (chapter [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md)).

## [L3] How it works inside: the event loop

### Two functions instead of magic

How can a single thread look after thousands of tasks? The secret is a request to the kernel: “Here are 4,000 connections. Wake me when something arrives on one of them, or at a quarter past nine at the latest.” An event loop consists of this request and three lists.

![One task runs until it has to wait, and only then the next one. The cycle of an event loop · one thread, and three lists of tasks](images/05-4-one-task-runs-until-it-has.png)

*The cycle of an event loop · one thread, and three lists of tasks*

The program `loop.py` is a complete event loop. When a task has to wait, it tells the loop its wish, which is a moment or a connection:

```python
@coroutine
def wait_for(wish: Wish) -> Generator[Wish]:
    """Here a task steps back, and tells the loop when it wants to go on."""
    yield wish


async def pause(seconds: float) -> None:
    await wait_for(time.perf_counter() + seconds)


async def read(connection: socket) -> bytes:
    await wait_for(connection)
    return connection.recv(1000)
```

The loop lets each task run up to its next wish, and writes this wish down. When no task can go on, the thread sleeps:

```python
def go_on(task: Task) -> None:
    """Lets a task run up to its next wish."""
    try:
        wish = task.send(None)
    except StopIteration:
        return  # the task has finished
    if isinstance(wish, float):
        heapq.heappush(asleep, (wish, next(tickets), task))
    else:
        doors.register(wish, EVENT_READ, task)


def run(*tasks: Task) -> None:
    ready.extend(tasks)
    while True:
        while ready:
            go_on(ready.popleft())
        if not asleep and not doors.get_map():
            return  # nobody waits for anything any more
        rest = max(0, asleep[0][0] - time.perf_counter()) if asleep else None
        for key, _ in doors.select(rest):  # the only place where the thread sleeps
            doors.unregister(key.fileobj)
            ready.append(key.data)
        while asleep and asleep[0][0] <= time.perf_counter():
            ready.append(heapq.heappop(asleep)[2])
```

With it, the cook from the beginning of this chapter puts his three pots on the stove. One minute lasts 10 milliseconds here:

```text
rice: minute 1
soup: minute 1
tea: minute 1
rice: minute 2
soup: minute 2
tea: ready
rice: minute 3
soup: ready
rice: ready
31 ms instead of 60
```

The loop in `asyncio` works in the same way. It adds results, errors, time limits and much more.

### Whoever does not step back stops everybody

This design has a price. The kernel takes the core away from a thread after some milliseconds, whether it likes it or not (chapter [4.3](03-operating-systems.md)). But nobody takes the thread away from a task. In `heartbeat.py`, one task should beat like a heart, every 10 ms. Meanwhile, another one makes a report, which takes half a second:

| How the report is made | The longest pause of the heart |
| --- | --- |
| It only waits, with `await asyncio.sleep` | 10 to 12 ms |
| It calls `time.sleep` | 508 to 510 ms |
| It calculates | 508 to 510 ms |
| It calculates in a thread, with `await asyncio.to_thread` | 16 to 21 ms |
| It calculates in a process of its own | 10 to 11 ms |

In a server, the heart is all of your visitors. A single report, a large file or an old library without `async` is enough, and everybody waits. Two tools find such places. The linter ruff knows many blocking calls (the rules with the name `ASYNC`). And `asyncio.run(main(), debug=True)` reports every step that keeps the thread for more than 0.1 seconds.

### At every await, the world goes on

In a single thread, only one thing can happen at a time. So is an event loop safe from races? No. This is the careless way of the twenty riders again, this time as a task:

```python
async def careless_task(fleet: Fleet, rider: str) -> str | None:
    """The careless way once more, this time as a task in an event loop."""
    for driver in fleet.drivers:
        if driver not in fleet.rides:
            await asyncio.sleep(0.002)
            fleet.rides[driver] = rider
            return driver
    return None
```

```text
careless tasks: 1 different driver
```

All twenty riders get the same driver. But there is also good news. Others can step in only at an `await`, and you can see every one of them in the text of the program (`async with` and `async for` contain one, too). Between two of them, a task is alone. So if there is no `await` between look and act, you do not even need a lock.

## [L3] One server, built in three ways

Chapter [4.3](03-operating-systems.md) has asked what should stand behind each visitor of a server: a process, a thread, or something lighter? The program `servers.py` builds all three. A visitor sends a city and a distance. The server asks its database, for which a pause of 10 ms stands, and answers with the price. The first two designs share the same function. It belongs to one visitor, and waits whenever the visitor waits:

```python
def serve(connection: socket.socket) -> None:
    """Belongs to one visitor, and waits whenever the visitor waits."""
    with connection:
        while question := connection.recv(1000):
            time.sleep(DATABASE)
            connection.sendall(answer(question))
```

They differ only in who runs it:

```python
def with_processes(door: socket.socket) -> None:
    signal.signal(signal.SIGCHLD, signal.SIG_IGN)  # no zombies (chapter 4.3)
    while True:
        connection, _ = door.accept()
        if os.fork() == 0:
            door.close()  # only the parent opens the door
            serve(connection)
            os._exit(0)
        connection.close()  # the child has its own


def with_threads(door: socket.socket) -> None:
    while True:
        connection, _ = door.accept()
        Thread(target=serve, args=(connection,)).start()
```

Why does the child close the door? It has inherited a copy of it, and without this line the port would stay occupied until the last child has gone. The third design runs on our own event loop:

```python
async def serve_politely(connection: socket.socket) -> None:
    """The same work, but at every await, the thread belongs to the others."""
    with connection:
        while question := await loop.read(connection):
            await loop.pause(DATABASE)
            connection.sendall(answer(question))


async def open_door(door: socket.socket) -> None:
    while True:
        await loop.wait_for(door)
        connection, _ = door.accept()
        loop.ready.append(serve_politely(connection))
```

A client in Rust opens the connections. Then all visitors ask at the same time, round after round. With ten visitors, you see no difference: every design gives 951 to 969 answers per second, because all of them only wait. With more visitors, it looks like this:

| For each visitor | 1,000 visitors have their first answer after | Answers per second, 1,000 visitors | Answers per second, 4,000 visitors | Memory for each |
| --- | --- | --- | --- | --- |
| A process | 382 to 411 ms | 29,400 to 36,200 | 29,100 to 31,100 | 748 to 787 KiB |
| A thread | 175 to 229 ms | 20,500 to 25,700 | 3,600 to 9,100 | 45 to 51 KiB |
| A task | 29 to 35 ms | 34,800 to 37,400 | 46,300 to 54,600 | 1.2 to 1.5 KiB |

- **Processes** use both cores, and their memory is kept apart. But 4,000 of them need 3 GB of memory.
- **Threads** need far less. But in the standard build, 4,000 of them fight for one GIL, and the server loses most of its speed. In the free-threaded build, the same program gives 45,500 to 49,100 answers. The price is memory, 250 KiB for each thread.
- **The event loop** wins with a single thread, although it is written in Python. For it, a visitor who waits is only a small object in a list.

Is the event loop always the best design, then? No. In this test, nobody calculates for long. As soon as one visitor needs half a second of real work, all others wait. Every design has its place, and the last layer of this chapter compares them.

## [L3] In practice

### Which tool for which work?

The three servers only wait. What about work that calculates? The program `jobs.py` gives the same 24 calculations to five tools, on two cores:

| Tool | Standard build | Free-threaded build |
| --- | --- | --- |
| One after another | 2.6 to 3.1 s | 2.8 to 2.9 s |
| Tasks | 2.6 to 4.2 s | 2.7 to 3.0 s |
| Two threads | 2.6 to 2.7 s | 1.5 to 2.1 s |
| Two interpreters | 1.4 to 2.5 s | 1.5 to 1.9 s |
| Two processes | 1.4 to 2.5 s | 1.5 to 2.7 s |

When Python calculates, tasks never help, and threads help only in the free-threaded build. Interpreters came with Python 3.14: several independent Pythons live in one process, and each of them has a GIL of its own. The ranges are wide because of our virtual machine, whose two cores are sometimes only the two halves of one (L4). All of this leads to a simple choice:

| The work | Take this |
| --- | --- |
| Waits, and there are at most some hundred things | Threads, with `ThreadPoolExecutor`. The code stays ordinary code. |
| Waits, and there are thousands of things | Tasks, with `asyncio` |
| Calculates in Python | Processes or interpreters, with `ProcessPoolExecutor` or `InterpreterPoolExecutor` |
| Calculates in NumPy, PyTorch or your own Rust code | Threads, because these libraries give the GIL back (chapter [2.10](../part-02-programming-and-tools/10-python-and-rust-together.md)) |

### The toolbox

A lock is not the only tool. Each of these answers another question:

| Tool | The question | In Rides |
| --- | --- | --- |
| `Lock` | Who may come in, one at a time? | Changing the list of free drivers |
| `Semaphore(10)` | How many may be inside at the same time? | At most ten questions at once to the map service |
| `Event` | Has it happened yet? | Everybody waits until the prices are loaded |
| `Queue(maxsize=100)` | Who takes the next job, and how many may wait? | Receipts that must be printed |
| `Barrier(2)` | Is everybody here? | Tests that force a meeting |
| `Condition` | Has the thing changed for which I wait? | Inside of a queue |

The modules `threading` and `queue` have them for threads, and `asyncio` has them for tasks. Rust has most of them in `std::sync`, and also an `RwLock`, which lets in many readers or one writer. Do not mix up the two kinds in Python. A lock from `threading` that is closed stops not only the task that waits for it, but the whole event loop.

### Every waiting needs an end

An answer can get lost on its way. Without a limit, a thread or a task waits for it for ever, and with it everybody who waits for this task. The program `limits.py` asks our three services once more, but today the weather needs two seconds:

```python
async def or_nothing(answer: Awaitable[str], limit: float) -> str | None:
    """For things that are nice to have: wait for them, but not for ever."""
    try:
        async with asyncio.timeout(limit):
            return await answer
    except TimeoutError:
        return None


async def page(price_fails: bool = False) -> None:
    async with asyncio.TaskGroup() as group:
        price = group.create_task(ask("prices", 0.08, price_fails))
        drivers = group.create_task(ask("drivers", 0.12))
        weather = group.create_task(or_nothing(ask("weather", 2), limit=0.15))
    tell(f"page with: {price.result()}, {drivers.result()}, {weather.result()}")
```

```text
   81 ms  prices has answered
  121 ms  drivers has answered
  151 ms  weather was called off
  151 ms  page with: prices of today, drivers of today, None
```

The page comes in time, without the weather. If the prices fail, there is no point in a page at all, so the group calls the others off at once:

```text
   81 ms  drivers was called off
   81 ms  weather was called off
   82 ms  no page: prices cannot be reached
```

This is a great strength of tasks: at every `await`, they can be called off. A thread in Python cannot be stopped from outside. There, every single request needs its own limit.

### Who waits for whom?

When a program with tasks hangs, a picture of its threads says little, because its only thread sleeps in the event loop. Ask for the tasks instead:

```bash
python3.15 -m asyncio pstree 4711
```

```text
└── (T) Task-1
    └──  main hang.py:18
        └── (T) page
            └──  page hang.py:12
                └──  TaskGroup.__aexit__ taskgroups.py:75
                    └──  TaskGroup._aexit taskgroups.py:125
                        └── (T) weather
                            └──  ask hang.py:7
                                └──  sleep tasks.py:725
```

Read it from the bottom. The task `weather` sleeps, the task `page` waits for it, and `main` waits for the page. (We have cut off the folders of the files.) Such a tree is easy to read only if the tasks have names, so give them some: `create_task(…, name="weather")`.

### What you see, and what it may mean

| What you see | What it may mean | What you can do |
| --- | --- | --- |
| A number is sometimes too small | Read, change, write without a lock | A lock, or let the database count |
| Something was given away twice | Look, then act | One step, under one lock or in the database |
| Everything stands still, the processor is idle | A deadlock, or a waiting without a limit | Take a picture of all threads and tasks. Then order the locks, and add limits |
| Everything stands still, the processor is busy | Somebody asks again and again, or a loop never ends | Take several pictures, one after the other |
| All visitors wait at the same moment | Something blocks the event loop | `debug=True`, and the `ASYNC` rules of ruff |
| More threads make it slower | They wait for the same lock, or there are more than the cores can feed | Measure, and share less (L4) |
| The mistake disappears when you search for it | A race. Every `print` changes the order | Force the bad order in a test |
| A task disappears without a trace | Nobody has kept it. The event loop holds it only loosely | Start it in a task group |

### Five habits

1. Share as little as possible.
2. What you must share, make unchangeable if you can.
3. Keep locks short, and never wait inside of one.
4. Give all locks an order, and write it down.
5. Give every waiting a limit.

## [L3–L4] Rust

### What the compiler refuses, and what it lets pass

In Rust, the mistake from the beginning of this chapter is not even a program:

```rust
use std::thread;

fn main() {
    let mut answered = 0;
    thread::scope(|all| {
        all.spawn(|| answered += 1);
        all.spawn(|| answered += 1);
    });
    println!("{answered}");
}
```

```text
error[E0499]: cannot borrow `answered` as mutable more than once at a time
 --> refused.rs:7:19
```

Two threads want to change the same number, and nothing puts them in order. This is called a **data race**, and safe Rust does not allow it. You have to choose an atomic number, a lock or a channel (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)). But a race condition is more than a data race. These two functions both pass without a warning:

```rust
/// Closes the lock twice. In between, the world goes on.
fn two_locks(free: &Free) -> bool {
    if free.lock().unwrap().contains("Rui") {
        free.lock().unwrap().remove("Rui");
        return true;
    }
    false
}

/// Looks and acts under the same lock.
fn one_lock(free: &Free) -> bool {
    free.lock().unwrap().remove("Rui") // says whether he was still there
}
```

```text
two locks: both got Rui 14 times
one lock:  both got Rui 0 times
```

That is 14 times in 100,000 rounds. Every single access was protected, and still two riders got the same driver. The compiler protects the memory, but it does not know what a driver is. A deadlock compiles without a complaint, too.

### A lock made by hand

A lock in Rust owns its value. There is no way to the value that does not go through the lock, so nobody can forget it. How does it work inside? The one in `lock.rs` consists of a single number with three states:

```rust
const OPEN: u32 = 0;
const CLOSED: u32 = 1;
const WANTED: u32 = 2; // closed, and somebody sleeps in front of it
```

```rust
    pub fn lock(&self) -> Guard<'_, T> {
        let first = self.state.compare_exchange(OPEN, CLOSED, Acquire, Relaxed);
        if first.is_err() {
            // Somebody is inside. Say that we are waiting, and sleep until it opens.
            while self.state.swap(WANTED, Acquire) != OPEN {
                sleep_while(&self.state, WANTED);
            }
        }
        Guard { lock: self, like: PhantomData }
    }
}

impl<T> Drop for Guard<'_, T> {
    fn drop(&mut self) {
        if self.lock.state.swap(OPEN, Release) == WANTED {
            wake_one(&self.lock.state);
        }
    }
}
```

The call `compare_exchange` is the step that the sign on the door did not have: it looks and closes at once. If the lock was open, this is all, and the kernel never hears about it. If it was closed, the thread asks the kernel to let it sleep as long as the number is `WANTED`. This request is called a **futex**. Whoever opens the lock wakes one of the sleepers. And because the lock opens when the guard disappears, nobody can forget that either.

Why sleep at all? The simplest lock asks again and again until the door is open. It is called a **spin lock**. The program `locks.rs` gives three locks the same work:

| The lock | 2 threads | 16 threads |
| --- | --- | --- |
| Asks again and again | 79 to 102 ms | 303 to 430 ms |
| Sleeps, made by hand | 129 to 200 ms | 107 to 125 ms |
| `std::sync::Mutex` | 78 to 100 ms | 83 to 92 ms |

With two threads on two cores, asking is quicker. The other one will be ready soon, and falling asleep and waking up take longer than the wait itself. With 16 threads, asking is a disaster. The thread that holds the lock loses its core, and the others spend milliseconds asking for a lock whose owner is not even running. The lock of the standard library does both. It asks up to a hundred times, and only then it sleeps (exercise 10). So take that one, and build your own only to understand it.

### A pool with a short queue

A new thread for every job costs time, and nobody limits how many there are. A **pool** starts a few threads once, and they take one job after the other out of a queue. This is the heart of `pool.rs`:

```rust
    /// Starts the threads. The queue in front of them has room for `places` jobs.
    pub fn new(threads: usize, places: usize) -> Self {
        let (door, queue) = sync_channel::<Job>(places);
        let queue = Arc::new(Mutex::new(queue));
        let threads = (0..threads)
            .map(|_| {
                let queue = Arc::clone(&queue);
                thread::spawn(move || {
                    loop {
                        let job = queue.lock().unwrap().recv(); // the lock opens here
                        match job {
                            Ok(job) => job(),
                            Err(_) => return, // the door is closed, and nothing is left
                        }
                    }
                })
            })
            .collect();
        Self { door: Some(door), threads }
    }
```

```rust
    /// Hands over a job, or says at once that there is no place.
    pub fn offer(&self, job: impl FnOnce() + Send + 'static) -> bool {
        match self.door.as_ref().unwrap().try_send(Box::new(job)) {
            Ok(()) => true,
            Err(TrySendError::Full(_)) => false,
            Err(TrySendError::Disconnected(_)) => unreachable!("the threads outlive the door"),
        }
    }
}

/// No new jobs, finish the old ones, and then go home.
impl Drop for Pool {
    fn drop(&mut self) {
        drop(self.door.take());
        for thread in self.threads.drain(..) {
            let _ = thread.join();
        }
    }
}
```

- **A job** is a function that may move to another thread. The word `Send` promises this, and the compiler checks it.
- **The queue has a limit.** When it is full, `offer` says no. The next layer shows why this is the most important number of a pool.
- **The end is polite**, as in chapter [4.3](03-operating-systems.md). When the pool disappears, it takes no new jobs, but it finishes all those that are still in the queue.
- **One thing is missing.** If a job panics, its thread ends, and the pool has one thread less for ever. A pool for real work must catch this.

### A million tasks

What is a task in Rust? The compiler turns an async function into a value that holds everything that it must remember between two `await`s. For a visitor who only waits, this value has 56 bytes. Whoever runs it calls `poll`, which means “go on as far as you can”. The answer is `Ready` or `Pending`. A task that answers `Pending` has left a **waker** with somebody, who calls it when it is worth asking again.

The standard library has only these parts. The loop that runs the tasks is called an **executor**. In real projects it comes from the library Tokio (chapter [6.2](../part-06-backend-engineering-with-rust/02-async-rust.md)). But a small one fits on half a page. This is the one from `tasks.rs`:

```rust
/// Waking a task means: put it back into the queue.
impl Wake for Task {
    fn wake(self: Arc<Self>) {
        let ready = self.ready.clone();
        let _ = ready.send(self);
    }
}

/// Runs all tasks to their ends, in this thread.
pub fn run(tasks: impl IntoIterator<Item = impl Future<Output = ()> + Send + 'static>) {
    let (ready, queue) = channel();
    for task in tasks {
        let work = Mutex::new(Box::pin(task) as Work);
        ready.send(Arc::new(Task { work, ready: ready.clone() })).unwrap();
    }
    drop(ready); // now only the tasks can put something into the queue
    while let Ok(task) = queue.recv() {
        let waker = Waker::from(Arc::clone(&task));
        let mut context = Context::from_waker(&waker);
        // One step, up to the next await. A finished task disappears here.
        let _ = task.work.lock().unwrap().as_mut().poll(&mut context);
    }
}
```

The program `crowd.rs` lets many visitors wait for half a second. How much longer does the whole crowd need, and how much memory?

| Visitors | Additional time | Memory for each |
| --- | --- | --- |
| 10,000 threads | 211 to 219 ms | 36 to 37 KiB |
| 10,000 tasks | 6 ms | 0.1 to 0.2 KiB |
| 100,000 tasks | 62 to 104 ms | 0.2 to 0.4 KiB |
| 1,000,000 tasks | 627 to 1,029 ms | 0.3 KiB |

A million tasks need less memory than ten thousand threads. This is why servers for very many visitors are built with tasks.

## [L4] Guarantees and limits

### What is promised, and what is not

| You can rely on this | Do not rely on this |
| --- | --- |
| One step of a Python list or dictionary, such as `append` or `pop`, cannot be torn apart | Two such steps in a row |
| The GIL protects the interpreter | The GIL protects your data |
| Whoever takes a lock sees everything that its last owner has written | Whoever takes no lock sees the newest value |
| A lock lets in only one at a time | Whoever has waited longest comes next |
| Between two `await`s, a task is alone in its thread | After an `await`, the world is the same as before |
| Safe Rust has no data races | Safe Rust has no race conditions and no deadlocks |

### Two hands that nobody sees

Ana and Rui each raise a hand, and then look at the hand of the other one. Can it happen that neither of them sees a hand? Think about it. Whoever is the last to raise a hand looks after both hands are up, so this one must see something. The program `orders.py` agrees. In all six orders, at least one of them sees a hand:

```text
hands: 6 orders
    seen 1        2 times, for example AABB
    seen 2        4 times, for example ABAB
```

The program `reorder.rs` plays the same game on a real processor, a million times:

```rust
            hands[me].0.store(true, raise);
            let seen = hands[1 - me].0.load(look);
```

```text
Neither saw the other, in 1000000 rounds:
Relaxed             265131
Release, Acquire    239483
SeqCst                   0
```

In about one of four rounds, the impossible happens. The processor is not broken. Writing into the memory is slow. So a core first puts whatever it writes into a small notebook of its own, the **store buffer**, and goes on with the next line. The other core cannot see this notebook. For Rui, it looks as if Ana had looked first, and raised her hand later.

This means that the picture of threads that take their steps one after the other is only true if you ask for it. In Rust, you do this with a word behind every atomic operation:

| The word | What it promises | What it is for |
| --- | --- | --- |
| `Relaxed` | This number itself is right. It says nothing about other data. | Counting |
| `Release` and `Acquire` | Whoever reads the new value with `Acquire` also sees everything that was written before the `Release` | Handing data over, and locks |
| `SeqCst` | In addition, there is one order of all these steps on which all threads agree | Each thread writes one thing and then reads another one, as with the two hands |

As long as you use locks, channels and queues, you do not have to think about this, because they contain the right promises. Whoever builds with bare atomic numbers must think about every single line. This is the best reason to take the finished tools.

### A lock ends at the wall of the process

Rides becomes popular, so a second copy of the server starts. Both copies use the same database, and each of them has a careful lock. The program `two_servers.py` lets them give away 500 drivers, in two ways:

```python
def look_and_act(database: sqlite3.Connection, driver: int, rider: str) -> bool:
    with lock:
        question = "SELECT rider FROM drivers WHERE driver = ?"
        (taken,) = database.execute(question, (driver,)).fetchone()
        if taken is not None:
            return False
        order = "UPDATE drivers SET rider = ? WHERE driver = ?"
        database.execute(order, (rider, driver))
        return True


def in_one_step(database: sqlite3.Connection, driver: int, rider: str) -> bool:
    order = "UPDATE drivers SET rider = ? WHERE driver = ? AND rider IS NULL"
    return database.execute(order, (rider, driver)).rowcount == 1
```

```text
look_and_act  479 of 500 drivers given away twice
in_one_step     0 of 500 drivers given away twice
```

The lock works perfectly inside each process, and it is useless, because the other process has a lock of its own. Look and act must happen in one step, at the one place that all copies share. This is the database. The words `rider IS NULL` are the look, and the database promises that nobody comes in between. The number of changed rows tells you who has won. Chapter 6.5 shows how databases do this, and chapter 8.8 how several machines come to an agreement.

### A check can become too old

In the night of October 19, 2025, many well-known apps and websites stopped working, and it took more than fourteen hours until everything was repaired. The [report of Amazon](https://aws.amazon.com/message/101925/) reads like a story from this chapter. Its database service DynamoDB can be reached under a name, and several programs keep the list of addresses behind this name up to date. Each of them checks at the beginning that its new list is younger than the one in use. That night, one of them was unusually slow. When it finally wrote its list, the check was long out of date, and it replaced a fresh list by a very old one. Shortly afterwards, another program tidied up, and deleted this list, because it was so old. Now the service had no address at all.

Look, then act, with a long pause in between. A simple lock would not be a good answer here, because a slow or dead program could hold it for ever. It helps to check at the last moment, exactly where the writing happens: “write this list, but only if it is younger than the one that is there now”. This is the same idea as the words `AND rider IS NULL`.

### What a test can prove

When a test passes, you know that one order was right. There are billions of others. But you can do better than hope:

- **Keep the dangerous part small**, so small that you can understand all of it, or try every order.
- **Force the bad orders** that you know, with a meeting point as in the test of the twenty riders.
- **Let the threads change more often.** The program `provoke.py` runs a short test for the first mistake of this chapter 200 times. Python changes between threads every 5 milliseconds, and then no test finds the mistake. With `sys.setswitchinterval(0.000001)`, nearly all of them do:

```text
a change every 0.005000 s:   0 of 200 tests find it
a change every 0.000001 s: 199 of 200 tests find it
```

- **Run your tests in the free-threaded build, too.** It finds mistakes that the standard build hides.

## [L4] At scale and in production

### How many threads should a pool have?

Each request waits 9 ms for the database, and calculates for 1 ms. The machine has two cores. The program `pool_size.rs` tries ten sizes:

![More than 20 threads bring little, but make every answer slower. Ten sizes of a pool on two cores · middle values of four runs of pool_size.rs](images/05-5-more-than-20-threads-bring-little.png)

*Ten sizes of a pool on two cores · middle values of four runs of pool\_size.rs*

With few threads, every new one brings another 100 requests per second, because the cores have too little to do. With 20 threads, the two cores are busy most of the time. Ten times as many threads bring only 13 percent more, but now a typical request needs 71 ms instead of 11. The waiting has not disappeared. It has moved from the queue into the program, and there every waiting request holds memory, a connection to the database, and perhaps a lock.

The bend of the curve lies where an old formula puts it:

```math
\text{threads} = \text{cores} \times \left( 1 + \frac{\text{waiting}}{\text{calculating}} \right) = 2 \times \left( 1 + \frac{9\ \text{ms}}{1\ \text{ms}} \right) = 20
```

It comes from the book *Java Concurrency in Practice* by Brian Goetz, and [this article](https://engineering.zalando.com/posts/2019/04/how-to-set-an-ideal-thread-pool-size.html) explains it with more examples. Take it as a first guess, and then measure with your own requests. And look at what stands behind the pool. If the database allows only 100 connections for all copies of your service, more threads do nothing but queue in another place (exercise 6).

### More work than you can do

Four threads can answer 400 requests per second. On Friday evening, 500 arrive, for ten seconds. What happens?

![Without a limit, people still wait when the rush is long over. How long a request waits for its turn · four threads that can answer 400 requests per second, measured by rush.rs](images/05-6-without-a-limit-people-still-wait.png)

*How long a request waits for its turn · four threads that can answer 400 requests per second, measured by rush.rs*

Without a limit, nobody is sent away, and everybody suffers. After ten seconds, a request waits for two and a half seconds. Then it takes another ten seconds until the queue is empty again. In reality, it is even worse, because people who wait press the button again. With room for only 20 requests, nobody waits longer than a blink. One in five hears at once: “Not now, please try again.” In HTTP, the status 503 says this (chapter [4.8](08-http-and-the-web.md)).

A queue does not make a system faster. It only smooths small waves. So give every queue a limit, and decide what happens when it is full: send somebody away, let the sender wait, or throw away the oldest. This is called **backpressure**, and chapter 8.11 builds on it. Be careful, because many queues have no limit unless you ask for one. Among them are the one inside of `ThreadPoolExecutor` in Python, and `mpsc::channel` in Rust.

### What sharing costs

Two threads count together. The program `counters.rs` measures how long one step takes, for eight ways to do it:

| Threads | What they change | On two real cores | On two halves of one core |
| --- | --- | --- | --- |
| 1 | A number of its own | 0.26 ns | 0.26 to 0.28 ns |
| 1 | An atomic number | 4.7 to 4.8 ns | 4.8 ns |
| 1 | A number behind a lock | 11.4 to 11.5 ns | 11.4 to 11.5 ns |
| 2 | The same number behind a lock | 103 to 114 ns | 23 to 24 ns |
| 2 | The same atomic number | 18 to 22 ns | 6.6 to 6.7 ns |
| 2 | Two atomic numbers side by side | 19 to 21 ns | 6.6 ns |
| 2 | Two atomic numbers far apart | 2.4 to 2.8 ns | 6.5 to 6.6 ns |
| 2 | Each its own number, added up at the end | 0.13 to 0.14 ns | 0.20 ns |

- **Two threads that share are slower than one.** Only one core at a time may change a place in the memory, and it needs the whole line of the cache for itself (chapter [4.2](02-how-a-computer-runs-a-program.md)). If two threads change the same number, this line travels back and forth between the cores. One thread alone counts four times as fast, and with a lock nine times.
- **Neighbours disturb each other, too.** Two different numbers in the same line cost as much as a single shared one. This is called **false sharing**. When the numbers lie far apart, each step costs only an eighth.
- **The best way to share is not to share.** Each thread counts for itself, and at the end somebody adds the results. This is more than a hundred times as fast as the shared atomic number.

The last column shows a surprise of the cloud. Many processors can run two threads on one core, and a cloud [sells each half as a processor](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instance-optimize-cpu). Our virtual machine sometimes has two real cores, and sometimes the two halves of a single one, and this changes within a second. The halves share their caches, so sharing is cheaper. But they also share the part that calculates, so two threads are far from twice as fast. Think of this when your measurements in the cloud jump up and down.

### What to watch

- **The age of the oldest job in every queue.** It says what a visitor feels, and the length of the queue does not.
- **How many threads of a pool are busy.** If it is all of them for minutes, find out what they wait for.
- **How often somebody was sent away.** A few are fine. Many mean that you need more machines, or better answers from a cache.
- **The longest pause of the event loop**, measured with a small heart as in `heartbeat.py`.
- **The number of threads and tasks.** If it only ever grows, somebody forgets to wait for them.

## [L5] Architecture: who may change the data?

Most discussions about concurrency begin with the question “threads or async?”. Another question is more important: **who may change which data?** A design with a clear answer needs few locks, and it survives a change of the language or the library.

### Five rules, from easy to hard

| Rule | Where Rides uses it | What it costs |
| --- | --- | --- |
| Nobody shares anything | Every report is made by a process of its own | Copying the data |
| Everybody reads, and nobody changes | The prices of today. A new list replaces the old one as a whole. | The old list stays in memory until its last reader has finished |
| One owner, and all others send messages | The free drivers of one city | The owner is the limit, because it has only one core |
| One lock | A cache, a pool of connections | Waiting, and the danger of a deadlock |
| Atomic numbers, and structures without locks | Only inside of libraries | Very hard to get right, as the two hands have shown |

Begin at the top, and go down only if you must.

### One owner

The third rule is the least known, and it solves the most. The free drivers of Lisbon belong to a single thread or task, and nobody else touches them. Whoever needs a driver sends a message and waits for the answer. The owner takes one message after the other, so looking and acting cannot be torn apart. There is no lock that somebody could forget. The database Redis works like this. All commands run in one thread, one after the other, and even commands that read and write at once need no lock.

One owner has only one core. If this is not enough, divide the data and not the work. Lisbon and Porto have no driver in common, so every city can have an owner of its own. This is called **sharding**, and chapter 8.5 carries it over to many machines. The languages Erlang and Elixir build whole systems from such owners. The idea behind it is the **actor model**.

### Four designs for a service

| Design | Known examples | Strong | Weak |
| --- | --- | --- | --- |
| A process for each connection | PostgreSQL | The connections cannot touch each other’s memory | Expensive from some hundred connections on |
| A thread for each connection | Many servers in Java and Python | The code is easy to read, and every library works | Memory and changes between threads, from some thousands of connections on |
| An event loop for each core | Nginx, Node.js | Very many connections that mostly wait | One calculation stops all visitors of this core |
| Light threads on a few real ones | Go, [Java since version 21](https://openjdk.org/jeps/444), Tokio for Rust | Many connections, and all cores | A world of its own, with its own libraries and tools |

### The colour of a function

Async functions have a price that no measurement shows. Apart from the very first one, you can wait for an async function only inside of another async function. So the decision for a single function at the bottom spreads to all functions above it, and many libraries exist twice, once for each world. Bob Nystrom has described this as functions with [two colours](https://journal.stuffwithstuff.com/2015/02/01/what-color-is-your-function/).

Go and Java avoid it. Their runtime changes to another light thread wherever one has to wait, and the code looks like ordinary code. Python, Rust, C# and JavaScript show every such place with the word `await`. Both sides have a good reason. Without colours, the code is simpler. With colours, you can see where the world goes on. Decide this once for a whole service, and not for every function.

### Five questions before the first line

1. Does the work wait, or does it calculate?
2. How many things happen at the same time: ten, a thousand, or a hundred thousand?
3. Which data is shared, and who may change it?
4. What happens when more work arrives than you can do?
5. Is everything still right when two copies of the service are running?

For Rides, the answers lead to this:

| Part | Design | Reason |
| --- | --- | --- |
| The door for the phones | Tasks on a few threads | A hundred thousand connections that mostly wait |
| Matching riders and drivers | One owner for each city | No driver is given away twice, and no lock is needed |
| Prices | Shared, and never changed | Everybody reads them, and a new list comes in one step |
| Payments | The database decides, in one step | There are many copies of the service, and nobody may pay twice (chapter 6.12) |
| Reports and models | Processes, on machines of their own | They calculate for minutes |

The last of the five questions is the one that is forgotten most often. Nearly every service runs in several copies today, if only for the minute of an update, when the old version and the new one work side by side. In this minute at the latest, a lock in the memory is worth nothing.

## Summary

- Concurrency means that several tasks are under way, and parallelism that they are worked on in the same instant. Waiting needs the first, and calculating needs the second.
- Two patterns cause most races: read, change, write; and look, then act. Between the two halves, the world goes on.
- A lock turns several steps into one. Keep it short, never wait while you hold it, and always take several locks in the same order.
- An event loop lets a single thread look after thousands of visitors. Whoever does not step back stops everybody, and at every `await`, the world goes on.
- Every waiting needs a limit, and every queue needs one, too.
- Two threads that change the same data are slower than one. The best way to share is not to share.
- A processor changes the order of your steps. Locks, channels and queues hide this from you, and bare atomic numbers do not.
- A lock in the memory ends at the wall of the process. If several copies of a service run, the decision must be made in one step, at the place that all of them share.
- The most important question of every design is: who may change which data?

### The words of this chapter

| Word | Meaning |
| --- | --- |
| Concurrency, parallelism | Several tasks in the same period; several tasks in the same instant |
| Thread, task | A place in the program that the kernel moves forward; a function that steps back while it waits |
| Race condition, data race | Some orders give a wrong result; two threads touch the same memory without any order, and at least one of them writes |
| Critical section, lock | Lines for one thread at a time; the door in front of them |
| Atomic | In one step that nobody can interrupt or see from inside |
| Deadlock, livelock | All wait in a circle; all move, but nobody gets anywhere |
| Semaphore, barrier | A door with room for several; a meeting point |
| Event loop, `await` | Lets the next task go on; the place where a task steps back |
| Blocking call | Keeps its thread until the result is there |
| Executor, waker | Runs the tasks in Rust; says that a task can go on |
| Spin lock, futex | A lock that asks again and again; the request to the kernel to sleep until a number changes |
| Pool, backpressure | Some threads that share the work; a full queue slows the sender down or says no |
| Store buffer | The notebook in which a core first writes down what it stores |
| `Release`, `Acquire`, `SeqCst` | Hand data over; one order on which all threads agree |
| False sharing | Two numbers that have nothing in common live in the same line of the cache |
| vCPU | A processor in the cloud, often only half a core |
| Actor, sharding | One owner for the data; the data divided among several owners |
| Model checking | Trying every possible order |

## Exercises

1. **L2.** Where do you see only concurrency, and where also parallelism? (a) One waiter looks after ten tables. (b) Two cashiers each serve a customer. (c) An old phone with one core plays music while you type. (d) Eight cores sort one long list together.
2. **L2.** The number `x` is 1. One thread runs `x = x * 2`, and another one runs `x = x + 10`. Which values can `x` have at the end?
3. **L2.** Two threads have three steps each. In how many orders can they run? And three threads with two steps each?
4. **L2.** This function should ask the price service only once for each city. Eight threads ask for Lisbon at the same moment. What happens? Is the result wrong? How do you repair it?

```python
def careless(city: str) -> str:
    if city not in prices:
        prices[city] = load(city)
    return prices[city]
```

5. **L3.** Three drivers pass their rides on in a circle: Ana to Rui, Rui to Eva, and Eva to Ana. Each thread first takes the lock of its own driver, and then the lock of the next one. Can they get stuck? What prevents it?
6. **L3.** Every request waits 45 ms for the database and calculates for 5 ms. The machine has 8 cores. How many threads should the pool have, and how many requests per second can it answer? Now four copies of the service run, and the database allows 100 connections for all of them together. What changes?
7. **L3.** A colleague repairs the deadlock of the two drivers in another way. Whoever does not get the second lock within 10 ms opens the first one again and starts from the beginning. Does this work? What is the price?
8. **L3.** Find three mistakes in this function:

```python
async def confirm(fleet: Fleet, driver: str, rider: str) -> None:
    price = urllib.request.urlopen(PRICES).read()
    if driver not in fleet.rides:
        await tell(driver, rider, price)
        fleet.rides[driver] = rider
    asyncio.create_task(write_to_log(rider))
```

9. **L3.** You have 200 questions for a partner, and each answer takes 50 ms. The partner allows at most ten questions at the same time. How do you write this with tasks, and how long does it take?
10. **L4.** The lock in `lock.rs` goes to sleep at once when it is closed. Let it ask up to a hundred times before that, as the standard library does. What do you gain?
11. **L4.** For the lock, `Acquire` and `Release` are enough. For the two hands, they are not. What is the difference?
12. **L5.** A server with 64 cores answers two million requests per second, and a screen should show the total number, renewed every second. Which design do you choose for the counter?

### Answer sketches

1. (a) and (c) are only concurrent: one waiter and one core take turns. (b) and (d) are parallel as well, because several people or cores work in the same instant.
2. 2, 11, 12 and 22. If one thread runs completely before the other one, you get 12 or 22. If both read the 1 first, whoever writes last wins, and you get 2 or 11.
3. 20 and 90. For two threads, choose which three of the six places belong to the first one. For three threads, it is 6! / (2! · 2! · 2!).
4. All eight look at the same time, nobody finds a price, and the service is asked eight times. The result is right, but on a busy morning, thousands of requests can hit the service at once (chapter [6.8](../part-06-backend-engineering-with-rust/08-caching.md)). The decorator `functools.cache` does not help, as its documentation admits: here it loads eight times as well. A lock around all three lines loads once. But then all other cities wait for Lisbon, so a lock for each city is better.
5. Yes, if each of them holds its own lock. This happens in 6 of 48 possible orders. If everybody takes the smaller number first, one of the three begins with another lock, and no order gets stuck.
6. 8 × (1 + 45 / 5) = 80 threads, and 8 / 0.005 s = 1,600 requests per second. With 100 connections, each copy gets only 25. A request holds its connection for 45 ms, so one copy answers at most 25 / 0.045 s ≈ 556 requests per second, and its cores are busy for only a third of the time. More threads do not help. Quicker queries do.
7. It works, because now somebody can take the lock away: the third condition is gone. But our program, which provokes the bad moment, makes only 83 swaps in a second and gives up 117 times. In the right order, there are more than six million. And it can happen that both give up and try again in the same rhythm, like two people who meet in a corridor and always step to the same side. This is a **livelock**. A random pause helps.
8. First, `urlopen` keeps the thread, and with it all other tasks. Use a library with `async`, or `asyncio.to_thread`. Second, there is an `await` between look and act. Enter the ride first, and then tell the driver. Third, nobody keeps the new task, so it can disappear, and nobody hears about its errors. Use a task group. The linter finds the first and the third: `ruff check --select ASYNC,RUF006 confirm_bad.py`.
9. With a semaphore: `places = asyncio.Semaphore(10)`, and in every task `async with places:` around the question. 200 / 10 × 50 ms = 1 second. We measured 1.01 seconds.
10. The solution is in `exercise_10.patch`. With two threads, the time falls from 129 to 200 ms to 82 to 102 ms, because most waits are shorter than falling asleep. With 16 threads, it is as quick as the lock of the standard library.
11. With the lock, one thread writes something and then opens, and the other one closes and then reads it. `Release` and `Acquire` are made for exactly this handover. With the two hands, each thread writes one place and then reads **another** one. `Release` and `Acquire` allow that the later reading overtakes the earlier writing. Only `SeqCst` forbids it.
12. Every core counts in a number of its own, and these numbers lie far apart. Once per second, one thread adds up the 64 numbers. So counting costs next to nothing, and no line of the cache travels. The sum does not belong to one exact instant, but on a screen nobody can notice this.

## Interview questions

**L2. What is the difference between concurrency and parallelism?** Concurrency means that several tasks are under way in the same period, and one core is enough for it. Parallelism means that they are worked on in the same instant, and this needs several cores. A server that waits for its database needs the first, and a large calculation needs the second.

**L2. What is a race condition? Give an example and a repair.** The result depends on the order in which threads take their steps, and some orders are wrong. Two threads read 41, and both write 42, so one count is lost. A lock around reading and writing repairs it, or an atomic operation, or a design in which only one thread changes the number.

**L2. When do you take processes, threads or tasks?** Tasks for thousands of things that wait. Threads for some hundred things that wait, or if a library blocks. Processes for calculations in ordinary Python, and if the parts must not touch the memory of each other.

**L3. Python has the GIL. Do you still need locks?** Yes. The GIL protects the interpreter, not my data. It can change hands between two steps of my code, so read, change, write can go wrong, and look, then act as well. A line such as `d[k] = d.get(k, 0) + 1` lost 26 to 42 percent of its counts in our measurement. And in the free-threaded build, there is no GIL at all.

**L3. What is a deadlock, and how do you prevent it?** Several threads wait for each other in a circle. It needs four conditions: only one may hold a thing, whoever holds one waits for another, nobody can take it away, and the waiting forms a circle. I usually break the circle: all locks have an order, and everybody takes them in this order.

**L3. A service does not answer any more, and its processor is idle. What do you do?** I take a picture of all threads and tasks before I start it again, with `python -m profiling.sampling dump -a PID`, `python -m asyncio pstree PID` or a debugger. If threads wait for each other at locks, it is a deadlock. If the whole pool waits for the same other service, a time limit is missing there.

**L3. What happens when a function in an event loop calculates for one second?** All other tasks stand still for this second, even those whose answers have arrived long ago. The work belongs into a thread or a process, or it must step back again and again.

**L3–L4. How does a lock work inside?** It is a number that is changed with an atomic instruction, which looks and closes in one step. If the lock is open, the kernel is not involved. If it is closed, the thread asks some more times and then sleeps in the kernel with a futex. Whoever opens the lock wakes one of the sleepers.

**L4. How large should a pool of threads be?** The number of cores times one plus waiting divided by calculating is a good first guess. Then I measure. The connections to the database are often a smaller limit. And the queue in front of the pool needs a limit, or the waiting time grows for ever during a rush.

**L4. What is false sharing?** Two threads change two different numbers that live in the same line of the cache. The line travels between the cores as if they shared one number. In our measurement, this cost 19 to 21 nanoseconds instead of 2.4 to 2.8. I keep such numbers apart, or let each thread count in a variable of its own.

**L4. Which mistakes does Rust prevent, and which does it not?** Safe Rust has no data races, because the compiler refuses unprotected access from two threads. It does not prevent race conditions, for example two locks in a row for look and act. And it does not prevent deadlocks.

**L5. Two copies of a service must not send the same invoice twice. How do you do it?** A lock in the memory is useless, because each copy has its own. The decision must fall in one step in the database, for example `UPDATE invoices SET sender = ? WHERE id = ? AND sender IS NULL`. Whoever has changed a row may send. A copy can still die between the decision and the sending, so I also need a state such as “is being sent”, a second attempt, and a receiver that recognises an invoice that it already has (chapter 6.12).

**L5. You design a service with 100,000 open connections. What do you think about?** Most of them only wait, so I take tasks and not threads. 100,000 threads would need almost 4 GB for doing nothing. I look at the limit for open files, at the memory for each connection, and at every call that could block the loop. And I ask what happens after a failure, when all of them come back in the same second. A random pause before the new attempt helps, and so does more than one machine.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | Rob Pike, [*Concurrency is not parallelism*](https://go.dev/blog/waza-talk) (talk, 2012) | The difference between the two words, in half an hour |
| L2–L3 | Allen Downey, [*The Little Book of Semaphores*](https://greenteapress.com/wp/semaphores/), 2nd edition (Green Tea Press, 2016), free on the web | Puzzles about threads, from easy to very hard, with solutions close to Python |
| L2–L3 | Remzi and Andrea Arpaci-Dusseau, [*Operating Systems: Three Easy Pieces*](https://pages.cs.wisc.edu/~remzi/OSTEP/), version 1.10 (2023), the part about concurrency, free on the web | Locks, conditions and typical mistakes, step by step |
| L3 | Python, [*Thread Safety Guarantees*](https://docs.python.org/3.15/builtins/threadsafety.html) | What lists, dictionaries and sets promise when several threads use them, and what they do not |
| L3 | Bob Nystrom, [*What Color is Your Function?*](https://journal.stuffwithstuff.com/2015/02/01/what-color-is-your-function/) (2015) | The hidden price of async functions, told with an invented language |
| L3–L4 | Mara Bos, [*Rust Atomics and Locks*](https://mara.nl/atomics/) (O’Reilly, 2023), free on the web | The best explanation of atomics and memory order, with locks and channels that you build yourself |
| L4 | Maurice Herlihy, Nir Shavit, Victor Luchangco and Michael Spear, *The Art of Multiprocessor Programming*, 2nd edition (Morgan Kaufmann, 2020) | The theory, and data structures that need no locks |
| L4–L5 | Amazon Web Services, [*Summary of the Amazon DynamoDB Service Disruption*](https://aws.amazon.com/message/101925/) (2025) | How a check that had become too old stopped many well-known apps and websites |

All programs of this chapter have lived on a single machine. The next chapter follows a message to another one (4.6).

---

[Contents](../README.md) · [Part IV](README.md) · [← 4.4 Linux and the shell](04-linux-and-the-shell.md) · [4.6 Networks →](06-networks.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
