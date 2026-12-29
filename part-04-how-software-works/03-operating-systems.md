# 4.3 Operating systems

[Contents](../README.md) · [Part IV](README.md) · [← 4.2 How a computer runs a program](02-how-a-computer-runs-a-program.md) · [4.4 Linux and the shell →](04-linux-and-the-shell.md) · [Code](code/)

In chapter [4.2](02-how-a-computer-runs-a-program.md), one program had the whole computer for itself. In reality, hundreds of programs share it. The server of Rides runs next to its database, a backup copies files, somebody is logged in, and each of them behaves as if the processor, the memory and the disk belonged to it alone. Who shares the machine between them? Who makes sure that a mistake in one program does not destroy the data of another? And when is something that you have written really on the disk? The answer to all of this is the operating system. In this chapter you write the smallest shell, watch three programs take turns on one core, see one address lead to two places, let Linux end a program that is too greedy, and learn to replace a file so that nobody ever sees a broken one.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, formal setup, the worked example, code | Explain what an operating system does, what a process is, and how a shell starts programs |
| L3 | + How it works inside, in practice | Explain scheduling, virtual memory and files, and find out why a machine is slow or full |
| L4 | + Rust, guarantees and limits, at scale and in production | Write files that survive a crash, set limits that help, and know what the kernel does not promise |
| L5 | + Architecture | Choose between processes, containers and virtual machines for a given risk |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.2 How a computer runs a program](02-how-a-computer-runs-a-program.md) | Registers, memory, the stack, exit statuses | L2 |
| [2.1 Programming from zero](../part-02-programming-and-tools/01-programming-from-zero.md) and [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Code | L2 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | How it works inside, Rust | L3 |

The programs were run with Python 3.15.2 and Rust 1.100.1 on Linux 6.18, on a virtual machine with two cores. Times are ranges over four runs. Most of the programs need Linux, and some need the rights of the administrator; the `README` next to them says which. Windows and macOS solve the same problems in very similar ways, but with other names.

## [L2] The big idea

An **operating system** is the software between your programs and the machine. Linux, Windows, macOS, Android and iOS are operating systems. The heart of each of them is the **kernel**: a program that is loaded first, stays until the end, and may do everything.

All other programs may do very little on their own. They may calculate, and they may use the memory that was given to them. They cannot read the disk, they cannot send a message, and they cannot even print a letter. For all of this, they must ask the kernel. Such a request is called a **system call**.

![Programs must ask the kernel for everything outside of their own memory. The kernel stands between the programs and the machine · every arrow through the gate is a request](images/03-1-programs-must-ask-the-kernel-for.png)

*The kernel stands between the programs and the machine · every arrow through the gate is a request*

The kernel has three jobs.

1. **It shares.** There are two cores and a hundred programs. The kernel lets one of them run for a few milliseconds, and then the next one. This goes so quickly that everything seems to happen at the same time.
2. **It protects.** Every program gets a memory of its own, and it cannot even name a place in the memory of another. If one program crashes, the others do not notice.
3. **It hides.** There are thousands of different disks, network cards and screens. Programs do not have to know them. They see files, windows and connections, and the kernel talks to the devices.

Think of a hotel. The guests do not know each other. Everybody has a room, and a key that opens no other door. Nobody goes down to the kitchen or to the heating. If you need something, you call the reception, and the reception decides. Sometimes this takes longer than doing it yourself. But imagine a hotel in which every guest repairs the heating.

How does the processor know who may do what? It has two **modes**. In **kernel mode**, every instruction is allowed. In **user mode**, the dangerous ones are not, for example those that give orders to the disk. Programs run in user mode. A system call is a special instruction that switches to kernel mode and jumps to a fixed place inside the kernel in the same moment. So a program can ask, but it can never choose which code runs with all rights. When the kernel has finished, it switches back.

A program that is running is called a **process**. For the kernel, a process has a number, an owner, a memory of its own, a list of open files, and at least one thread. A **thread** is a place in the program that moves forward, line by line. A process can have several of them. They share its memory and its files, and only the registers and the stack belong to each thread alone.

## [L2] Formal setup

| Term | Meaning |
| --- | --- |
| Kernel | The part of the operating system that runs with all rights |
| System call | A request to the kernel, such as “read from this file”. Linux knows more than 370 kinds of them. |
| Process | A running program with its own memory, its open files, and its number, the **PID** |
| Thread | A place in the program that moves forward. The threads of a process share its memory. |
| Scheduler | The part of the kernel that decides which thread runs next, and on which core |
| Context switch | The change from one thread to another. The registers of the first one are saved, those of the second one are loaded. |
| Virtual address | An address as the program sees it. The processor translates it into a real one. |
| Page, frame | A piece of 4,096 bytes of the virtual memory; a place of the same size in the real memory |
| Page table | The list that says in which frame every page lies. Each process has its own. |
| Page fault | The processor finds no frame for a page, and calls the kernel for help |
| File descriptor | The number under which a process knows an open file. 0 is its input, 1 its output, and 2 is for messages about mistakes. |
| Page cache | The part of the memory in which the kernel keeps pieces of files |
| Signal | A short message to a process, for example “please end” |

At any moment, a process is in one of a few **states**. Tools such as `ps` show them as letters:

| Letter | State | Meaning |
| --- | --- | --- |
| R | Running | It has a core, or it is ready and waits for one |
| S | Sleeping | It waits for something, for example for a key or an answer. It needs no core. |
| D | Waiting for the disk | It sleeps so deeply that nothing can wake it before the disk has answered |
| T | Stopped | Somebody has paused it with a signal |
| Z | Zombie | It has ended, but its parent has not yet asked how |

Most processes are asleep most of the time. That is why a hundred of them fit on two cores.

## [L2] Worked example by hand

Three jobs arrive at the same moment, and there is only one core. A report (R) needs it for 8 units of time, an order (O) for 2, and a question for a price (P) for 1. In which order should they run? Try three simple rules. In every unit of time, one of the three has the core:

| Rule | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| In order of arrival | R | R | R | R | R | R | R | R | O | O | P |
| Shortest first | P | O | O | R | R | R | R | R | R | R | R |
| In turns, one unit each | R | O | P | R | O | R | R | R | R | R | R |

Now write down when each job is finished:

| Rule | Report | Order | Price | On average |
| --- | --- | --- | --- | --- |
| In order of arrival | 8 | 10 | 11 | 9.67 |
| Shortest first | 11 | 3 | 1 | 5.00 |
| In turns, one unit each | 11 | 5 | 3 | 6.33 |

The core works for 11 units each time. Only the waiting is different.

- **In order of arrival** is how a shop works, and it is bad for everybody who stands behind a large job. The price needs one unit and gets its answer after eleven.
- **Shortest first** has the best average of all possible orders. If a long job runs directly before a short one, exchange the two. The long one ends a little later, the short one ends much earlier, and the average becomes better. Repeat this until no such pair is left. But the rule has two problems. Nobody knows in advance how long a program will run. And if short jobs keep coming, a long one may wait for ever, which is called **starvation**.
- **In turns** needs no knowledge of the future. Everybody starts soon, short jobs end early, and nobody starves.

This is why the computers of today work in turns. One question is left: how long should a turn be? Every change costs a little time. If the turns are too short, the core is busy with changing. If they are too long, everybody waits. Most systems choose a few milliseconds, and the L3 layer measures them. The program `schedule.py` computes the tables, so you can try other jobs.

## [L2] Code

### Two requests are enough

What does a program need to print one line? This one has no library at all, not even the one of Rust:

```rust
#[unsafe(no_mangle)]
extern "C" fn _start() -> ! {
    let text = "610 cents\n";
    unsafe {
        // Request number 1 is "write": to file 1, the screen, from this address, so many bytes.
        asm!("syscall", inlateout("rax") 1_usize => _, in("rdi") 1, in("rsi") text.as_ptr(),
            in("rdx") text.len(), out("rcx") _, out("r11") _);
        // Request number 60 is "exit", with the status 0. The kernel never comes back from it.
        asm!("syscall", in("rax") 60, in("rdi") 0, options(noreturn));
    }
}
```

The macro `asm!` puts machine instructions directly into the program. The number of the request goes into the register `rax`, and its details into other registers: which file, which bytes, how many. Then the instruction `syscall` opens the gate. The finished program has 1,616 bytes. The tool `strace` writes down every request that a program makes:

```text
execve("./bare", ["./bare"], 0x7ffeff922220 /* 0 vars */) = 0
write(1, "610 cents\n", 10)             = 10
exit(0)                                 = ?
+++ exited with 0 +++
```

The first line is the request with which `strace` has started the program. The other two are ours, and nothing shorter is possible. Ordinary programs ask much more often before they have printed the same line:

```text
bare.rs                   3 requests, 610 cents
Rust                     62 requests, 610 cents
Python                  407 requests, 610 cents
Python with NumPy      1820 requests, 610 cents
```

Python has to find and read many files of its own before it can begin. This is one of the reasons for its slow start in chapter [4.2](02-how-a-computer-runs-a-program.md).

### The smallest shell

Whenever you type a command, a **shell** starts a program for you. How does one program start another? Unix, the ancestor of Linux and macOS, does it in two steps that look strange at first.

1. `fork` makes a copy of the running process. Afterwards there are two of them, with the same program at the same line. They only get different answers from `fork`: the new one gets 0, and the old one gets the number of the new one.
2. `execvp` puts another program into the process that calls it. The number and the open files stay, and everything else is replaced.

Between the two steps, the copy can prepare things for the new program, for example where its output goes. That is all you need for a shell with pipes:

```python
def start(words: list[str], source: int, target: int) -> int:
    """Starts a program that reads from `source` and writes to `target`. Returns its number."""
    child = os.fork()  # from here on, there are two processes with the same program
    if child == 0:  # this is the new one
        os.dup2(source, 0)  # what it reads comes from here
        os.dup2(target, 1)  # what it prints goes there
        try:
            os.execvp(words[0], words)  # it becomes the other program, for good
        except OSError as error:
            print(f"{words[0]}: {error.strerror}", file=sys.stderr)
            os._exit(127)
    return child


def run(line: str, target: int = 1) -> int:
    """Runs a line such as `cat rides.csv | sort | head -3`. Returns the last exit status."""
    *first, last = [shlex.split(part) for part in line.split("|")]
    source, children = 0, []
    for words in first:
        end, begin = os.pipe()  # what goes in at the beginning comes out at the end
        children.append(start(words, source, begin))
        os.close(begin)
        source = end
    children.append(start(last, source, target))
    if source != 0:
        os.close(source)
    statuses = [os.waitpid(child, 0)[1] for child in children]
    return os.waitstatus_to_exitcode(statuses[-1])
```

The rest of the program reads lines and prints each exit status in brackets. Here are six commands for it, and what comes out:

```bash
echo Hello
cat rides.csv | grep Lisbon | sort | head -2
cut -d , -f 1 rides.csv | sort | uniq -c
ls no-such-file
drive Lisbon
sh -c 'kill -9 $$'
```

```text
Hello
[0]
Lisbon,420
Lisbon,610
[0]
      1 Izmir
      3 Lisbon
      2 Paris
[0]
ls: cannot access 'no-such-file': No such file or directory
[2]
drive: No such file or directory
[127]
[-9]
```

- **A pipe** is a small store in the kernel with two ends. What one program writes into it, the next one reads. All programs of a line run at the same time. When the pipe is full, the writer sleeps, and when it is empty, the reader sleeps. No program has to know about the others.
- **Waiting is a duty.** With `waitpid`, the parent asks how its child has ended. Until then, the kernel keeps the number and the exit status of the child, which is now a zombie.
- **The last command** ends itself with signal 9. Python reports this as −9. Other shells show it as 137, which is 128 + 9 (chapter [4.2](02-how-a-computer-runs-a-program.md)).

### A second process or a second thread?

Both do two things at once, but they are very different. The program `share.py` lets a second process add 1 to a list, and then a second thread:

```python
show("at the start")
child = os.fork()
if child == 0:
    drive("a second process")
    os._exit(0)
os.waitpid(child, 0)
show("afterwards")
thread = threading.Thread(target=drive, args=("a second thread",))
thread.start()
thread.join()
show("afterwards")
```

```text
at the start       process 9419, address 0x7f7a4d10ab80, rides [0]
a second process   process 9420, address 0x7f7a4d10ab80, rides [1]
afterwards         process 9419, address 0x7f7a4d10ab80, rides [0]
a second thread    process 9419, address 0x7f7a4d10ab80, rides [1]
afterwards         process 9419, address 0x7f7a4d10ab80, rides [1]
```

The second process has a copy of everything. It counts to 1, but only for itself, and the first process still sees 0. The second thread works on the same list, so its change stays. This makes threads practical, and dangerous (chapter [4.5](05-concurrency.md)).

One thing in this output should worry you. Both processes print the same address, and yet they find different values there. How can this be? The layer about virtual memory gives the answer.

## [L3] How it works inside: who runs when

### Watching the scheduler

Can a program notice that it is not running? Yes, if it looks at the clock all the time. When the clock suddenly jumps, somebody else had the core. The program `slices` starts copies of itself on one core, and each of them does this:

```rust
/// Prints from when to when this copy was running, in microseconds after `start`.
fn one(start: u64) {
    let mut turns = Vec::with_capacity(10_000);
    while clock() < start {}
    let mut begin = clock();
    let mut last = begin;
    while last < start + LENGTH {
        let now = clock();
        if now - last > 200 {
            turns.push((begin, last));
            begin = now;
        }
        last = now;
    }
    turns.push((begin, last));
    turns.iter().for_each(|(from, to)| println!("{},{}", from - start, to - start));
}
```

![One core: a program runs for 4 ms, then it is the turn of the next one. Who had the core, measured by the programs themselves · the first 60 of 3,000 milliseconds](images/03-2-one-core-a-program-runs-for.png)

*Who had the core, measured by the programs themselves · the first 60 of 3,000 milliseconds*

Each program runs for 4 milliseconds, and then the next one does. But a program that calculates never asks the kernel for anything. How does the kernel get the core back? With an alarm clock. A timer interrupts the core 250 times per second on this machine, and every interruption jumps into the kernel, which can then choose somebody else. This is called **preemption**. Old systems without it waited until a program gave the core back by itself, and one endless loop stopped the whole computer.

### A fair scheduler in a few lines

The lower part of the picture shows a program that is **nice** to others. This is the real name: every process has a nice value from −20 to 19, and a higher one means that it steps back. How does Linux decide who is next? The idea fits into a few lines:

```python
TICK = 4  # milliseconds


def shares(nices: list[int]) -> list[float]:
    """The share of the core that each program gets, in percent."""
    weights = [1024 / 1.25**nice for nice in nices]
    clocks = [0.0 for _ in nices]  # each program has a clock of its own
    ran = [0 for _ in nices]
    for _ in range(100_000):
        lucky = clocks.index(min(clocks))  # whoever has had the least comes next
        ran[lucky] += TICK
        # The clock of a program with a small weight runs fast.
        clocks[lucky] += TICK * 1024 / weights[lucky]
    return [100 * time / sum(ran) for time in ran]
```

Each program has a clock that counts the time that it has had. The scheduler always takes the program whose clock shows the least. With every step on the nice scale, the clock runs 1.25 times faster, so the program seems to have had more than it really got. Our few lines predict very well what Linux does:

| Nice values | Share of the core, measured | Our scheduler |
| --- | --- | --- |
| 0, 0, 0 | 33.1 to 33.3 % each | 33.3 % each |
| 0 and 5 | 75.2 to 75.3 % and 24.4 to 24.6 % | 75.3 % and 24.7 % |
| 0 and 10 | 90.1 to 90.3 % and 9.6 to 9.7 % | 90.3 % and 9.7 % |
| 0 and 19 | 98.4 to 98.5 % and 1.5 % | 98.6 % and 1.4 % |

The real scheduler keeps such a queue for every core, moves programs between the cores, and since Linux 6.6 it also looks at how soon each program needs its next turn. This version is called [EEVDF](https://kernel.org/doc/html/latest/scheduler/sched-eevdf.html).

### Whoever sleeps comes first

A server does not calculate all the time. It sleeps until a request arrives, works for a moment, and sleeps again. Does it have to queue behind the busy programs? The program `late` sleeps for one millisecond, 2,000 times, and measures how long each sleep really was. The two busy programs on the same core never pause:

| On the same core | Typical sleep | The longest of 2,000 |
| --- | --- | --- |
| Nobody else | 1.07 to 1.11 ms | 1.9 to 3.0 ms |
| Two busy programs | 1.06 ms | 7.4 to 9.2 ms |
| Two busy programs with nice 19 | 1.06 ms | 1.1 to 1.5 ms |
| Two busy programs, and the sleeper has real-time priority | 1.01 ms | 1.1 to 1.7 ms |

The typical sleep does not become longer at all. While a program sleeps, its clock stands still, so it is behind all others when it wakes up, and it gets the core almost at once. This is how a machine can be busy and still answer quickly. But look at the last column. Sometimes the sleeper has to wait for two full turns of the others. If a backup or a report runs next to your server, start it with `nice -n 19`.

### What it costs to ask, and to change

The program `costs` measures the way from a function call to a new process. The last column slows the machine down again, as in chapter [4.2](02-how-a-computer-runs-a-program.md), until one tick of the clock takes a second:

| What | Time | If one tick took a second |
| --- | --- | --- |
| Call a function | 0.5 to 0.6 ns | 2 seconds |
| Look at the clock | 22 ns | 1.4 minutes |
| Ask the kernel something simple | 69 to 70 ns | 4.4 minutes |
| Touch a page of memory for the first time | 434 to 692 ns | 28 to 44 minutes |
| Hand over to another thread | 0.80 to 0.83 µs | 51 to 53 minutes |
| Hand over to another process | 0.87 to 0.88 µs | 55 to 56 minutes |
| Start a thread, and wait for its end | 10 to 11 µs | 11 to 12 hours |
| Start a program, and wait for its end | 721 to 740 µs | 32 to 33 days |

- **A system call costs about as much as a hundred function calls.** This is not much, unless you do it for every single byte.
- **The clock is a trick.** Programs ask for the time so often that the kernel puts it into a page of memory which every process may read. So nobody has to go through the gate for it.
- **A context switch costs a little under a microsecond, and more than that.** Afterwards, the caches are full of the data of the other program, and your own has to be fetched again (chapter [4.2](02-how-a-computer-runs-a-program.md)).
- **Threads and processes are cheap to keep and expensive to start.** This is why servers start them in advance and use them again and again. Such a store is called a **pool**.

## [L3] How it works inside: virtual memory

### Two processes, one address

The program `share.py` has left a riddle: two processes use the same address and find different values. The solution is that no program ever sees a real address. What it sees is a **virtual address**, and the processor translates it on the way to the memory. Linux shows this translation to the administrator, in the file `/proc/self/pagemap`:

```python
def frame(address: int) -> int:
    """The page table of this process says in which frame of the real memory a page lies."""
    with open("/proc/self/pagemap", "rb", buffering=0) as table:
        table.seek(address // PAGE * 8)  # one entry of 8 bytes for every page
        entry = int.from_bytes(table.read(8), "little")
    return entry % 2**55 if entry >> 63 else 0
```

The program `address.py` writes the number 61 into its memory, makes a copy of itself with `fork`, and lets the copy write 95 into the same place:

```text
page 0x7f53aca23, position 0x5e0
the first process            address 0x7f53aca235e0 -> 0x1436635e0, there: 61
a copy of it                 address 0x7f53aca235e0 -> 0x1436635e0, there: 61
the copy, after writing      address 0x7f53aca235e0 -> 0x16cdc05e0, there: 95
the first process afterwards address 0x7f53aca235e0 -> 0x1436635e0, there: 61
```

![The same address leads two processes to two different places. From an address to a place · the numbers come from the output of address.py](images/03-3-the-same-address-leads-two-processes.png)

*From an address to a place · the numbers come from the output of address.py*

### Translate an address by hand

The memory is divided into pages of 4,096 bytes. This is 16 × 16 × 16, so the last three hexadecimal digits of an address are the position inside its page. The digits before them are the number of the page:

1. Split the address `0x7f53aca235e0` into the page `0x7f53aca23` and the position `0x5e0`.
2. Look the page up in the page table of the process. It lies in the frame `0x143663`.
3. Put the position behind the frame: `0x1436635e0`. This is what the program has printed.

The processor does this for every single access to the memory. To be quick, it keeps the latest translations in a small cache of their own, the **TLB**. The page table itself is a tree with four levels, so parts of the memory that nobody uses take no room in it.

What happens if a page is not in the table? Then the processor stops the program and calls the kernel. This is a **page fault**. Often the kernel can help, as you will see in a moment. If the address does not belong to the process at all, the kernel ends it with the message “Segmentation fault”. So one process cannot touch the memory of another, not even by mistake: it has no address for it.

### Copies that are not made

Look at the second and the third line of the output again. After `fork`, both processes use the same frame. Linux has copied only the page table, and has marked every page as “reading only”. As long as both only read, nothing else happens. When one of them writes, the processor reports a page fault, and now the kernel copies this one page. This is called **copy on write**.

It makes `fork` cheap. A small process is copied in 0.13 to 0.17 ms. One with a gigabyte of memory takes 6 ms, although nothing of its content is copied: the page table alone has 262,144 entries.

### A promise, and what is behind it

The program `pages` asks for one gibibyte of memory and then writes into it:

```text
                               promised        there          time
at the start                      3 MiB        2 MiB       0.00 ms
asked for 1 GiB                1027 MiB        2 MiB       0.01 ms
wrote into the first half      1027 MiB      514 MiB      84.53 ms
and into the second            1027 MiB     1026 MiB      84.99 ms
wrote everywhere again         1027 MiB     1026 MiB       5.42 ms
gave it back                      3 MiB        2 MiB      11.62 ms
```

The request takes no time, because the kernel only writes down a promise. The real memory comes later, page by page. The first time that the program touches a page, there is a page fault. The kernel looks for a free frame, fills it with zeros, so that nobody sees the old data of another program, and enters it into the page table. This takes about 0.7 µs for each page. The second time, everything is there.

So a process has two sizes. Tools call the promised one VSZ or VIRT, and the real one RSS or RES. If you want to know how much memory a program needs, look at the second one.

### When the promise is too large

Most programs ask for more than they ever use. Therefore Linux promises more memory than the machine has. This is called **overcommit**, and airlines do the same with their seats. But sometimes all passengers come. First, the kernel throws away pieces of files, because it can read them again from the disk. Some machines then move pages of programs to the disk, which is called **swapping**. This keeps the programs alive, but makes them extremely slow. If nothing else helps, the **OOM killer** chooses a process and ends it. OOM stands for out of memory.

The script `killed.sh` gives the same greedy program two different limits:

```text
At most 200 MiB of addresses (the kernel refuses to promise more):
10 20 30 40 50 60 70 80 90 100 110 120 130 140 150 160 MiB, and then: MemoryError

exit status 1

At most 100 MiB of real memory (the kernel has promised too much):
10 20 30 40 50 60 70 80 90 Killed

exit status 137
Memory cgroup out of memory: Killed process 4242 (python) total-vm:140840kB, anon-rss:102056kB, file-rss:8768kB, shmem-rss:0kB
```

In the first case, the program gets the answer “no”, and it can react. In the second case, it was already promised everything, and there is no polite way back. It ends in the middle of its work, with the status 137, and without a word in its own log. The only witness is the log of the kernel, which `dmesg` shows. Remember this when a service disappears for no reason.

## [L3] How it works inside: files and disks

### A name is not the file

What happens when you delete a file that a program is still using? The program `files.py` writes 200 MiB, gives the file a second name, deletes both names, and looks at the disk after every step:

```text
written           file 2360287, 1 names,  200 MiB more in use
a second name     file 2360287, 2 names,  200 MiB more in use
one name deleted  file 2360287, 1 names,  200 MiB more in use
both deleted      file 2360287, 0 names,  200 MiB more in use
  still open:     trips.log (deleted)
closed            file 2360287, 0 names,    0 MiB more in use
```

![A file lives as long as a name or a program holds on to it. Names, open files and the file itself · the state after the second line of the output](images/03-4-a-file-lives-as-long-as.png)

*Names, open files and the file itself · the state after the second line of the output*

The file itself has only a number. Everything that Linux knows about it is stored under this number, in the **inode**: its size, its owner, the rights, and where its content lies. A folder is a list of names with such numbers. So a file can have several names, and to delete means to remove a name. The content goes only when no name is left and no process has the file open any more.

This explains a riddle that every operator meets one day. The disk is full, somebody deletes the largest log file, and the disk is still full. The program that writes the log has it open. It must close the file, or be started again.

### Everything is a file

A process does not use names for its open files, but small numbers, the file descriptors. Behind such a number there can be a file, but also a pipe, a keyboard, a printer, or a connection to another computer. The requests `read` and `write` are the same for all of them. This is why `sort` in our small shell never had to know whether its lines came from a file or from another program. It is one of the best ideas of Unix, and it is more than fifty years old.

### Ask once instead of a million times

Every `write` is a system call. The program `buffer` writes a million short lines into a file, in three ways:

| Way | Time |
| --- | --- |
| Every line directly: `write_lines(file)` | 610 to 616 ms |
| Through a buffer: `write_lines(BufWriter::new(file))` | 27 to 28 ms |
| Through a buffer of one mebibyte | 24 to 25 ms |

A **buffer** collects the lines in the memory of the program, and hands over 8 KiB at once. The program becomes more than twenty times as fast, with one word more. A larger buffer brings hardly anything, because the system calls are no longer the problem. In Python, files have a buffer from the beginning. In Rust, you must ask for it, and forgetting it is one of the most common reasons for slow programs.

### When is it really on the disk?

When `write` returns, your data is not on the disk. The kernel has taken it into the page cache, and writes it later, often only after many seconds. If your program crashes in the meantime, nothing is lost, because the kernel has the data. If the power fails, it is gone. To be sure, a program must ask: `sync_data` in Rust and `os.fsync` in Python return only when the disk has confirmed that it has everything.

The program `durable` writes 1,000 orders of 100 bytes and asks more or less often:

| Wait for the disk | Time for each order |
| --- | --- |
| Never | 0.2 µs |
| After each order | 99 to 112 µs |
| After every 10 orders | 11 to 13 µs |
| After every 100 orders | 1.5 to 1.7 µs |
| Once, at the end | 0.4 to 0.6 µs |

Safety makes a single order 500 times slower, and the virtual disk of our test machine is a quick one. A hard disk with rotating plates needs several milliseconds, because the right place must first come by. The table also shows the way out: let many orders wait for the same confirmation. Databases do this under the name **group commit** (chapter [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md)).

### Free memory is wasted memory

The page cache also helps with reading. The script `cold.sh` reads a file of 256 MiB twice:

|  | Speed |
| --- | --- |
| The first time, from the disk | 2.3 to 2.7 GB/s |
| The second time, from the page cache | 8.5 to 10.7 GB/s |

The kernel uses every bit of memory that no program needs for this cache, and gives it back at once when somebody asks. So a healthy machine that has run for a while shows almost no free memory. With `free -m`, look at the column `available`, and not at `free`.

## [L3] In practice

### Four slow machines

“The server is slow” is the beginning of many bad days. The first question is always the same: what is it waiting for? The tool `vmstat 1` prints one line per second, and its columns answer this question. The script `sick.sh` makes our machine with its two cores ill in four different ways:

```text
                                     r   b       bi       cs   us   sy   id   wa
A: six programs calculate            6   0        0      566  100    0    0    0
B: two programs copy byte by byte    2   0        0      110   35   65    0    0
C: three programs read the disk      1   2   227272    94765    1   20    0   79
D: three programs wait for others    0   0        0       56    0    0  100    0
```

| Column | Meaning |
| --- | --- |
| `r`, `b` | Threads that have a core or wait for one; threads that wait for the disk |
| `bi`, `cs` | KiB read from the disk per second; context switches per second |
| `us`, `sy` | How much of the time the cores work in programs; in the kernel. In percent |
| `id`, `wa` | How much of the time they have nothing to do; nothing to do because of the disk |

- **A: not enough cores.** Six threads want two cores, and all time goes into the programs. Find the expensive function with a profiler (chapter [4.2](02-how-a-computer-runs-a-program.md)), or add cores.
- **B: too many requests.** The kernel works more than the programs do. Count the system calls with `strace -c`, and ask for larger pieces.
- **C: the disk is too slow.** The cores have time, but they wait for data. Read less, keep more in memory, or buy a faster disk.
- **D: the machine is healthy, and still nobody gets an answer.** The programs wait for somebody else: for a database, a network, or a lock. More cores or a faster disk will not help. Look at the logs and at the other side (chapters [4.5](05-concurrency.md) and 6.14).

A cure for one illness is useless for the other three. Many teams have bought larger machines for illness D.

### A method for the first five minutes

Brendan Gregg, an expert for slow systems, suggests three questions for every resource. How busy is it? Is somebody waiting for it? Does it report errors? He calls this the [USE method](https://brendangregg.com/usemethod.html), for utilization, saturation and errors.

| Resource | How busy? | Who waits? | Errors |
| --- | --- | --- | --- |
| Cores | `top`; `us` and `sy` in `vmstat 1` | `r` is larger than the number of cores |  |
| Memory | `available` in `free -m` | `si` and `so` in `vmstat 1`: swapping | “Killed process” in `dmesg` |
| Disk | `df -h` for the room, `iostat -x 1` for the time | `b` and `wa` in `vmstat 1` | `dmesg` |
| Open files of a process | `ls /proc/PID/fd`, with its number instead of PID |  | “Too many open files” in its log |

### What you see, and what it may mean

| What you see | A likely cause | What helps |
| --- | --- | --- |
| “Killed”, or the exit status 137 | The OOM killer, or a limit for the memory | Look into `dmesg`. Give it more memory, or find out what takes so much |
| The disk is full, but `du` finds much less | A deleted file is still open | `lsof +L1` shows who has it. Start this program again |
| “No space left on device”, but `df -h` shows room | Millions of small files have used up all inodes | `df -i`; delete or combine them |
| “Too many open files” | The program does not close its files or connections | Repair it first. Then raise the limit, `ulimit -n`, if you must |
| Almost no free memory | The page cache does its work | Nothing. Look at `available` |
| More and more zombies | A parent does not wait for its children | Repair the parent, or start it again |
| A high load, but the cores have nothing to do | The load also counts threads that wait for the disk | Illness C |
| “Address already in use” | Another process has the port, perhaps the old version of your own | `ss -ltnp` shows which one |

### Looking into a process

Linux shows every process as a folder in `/proc`, and most tools only read from there. With the number of a process, you can ask a program that you did not write: `/proc/PID/status` for its state and its memory, `/proc/PID/fd` for its open files, and `/proc/PID/cwd` for its folder. If it seems to do nothing, `strace -p PID` shows the request in which it is waiting. On a busy server, use `strace` only for a moment, because it slows the program down.

## [L3–L4] Rust: what the kernel lends

### Borrowed things that come back by themselves

Open files, memory and connections belong to the kernel. It only lends them, and a program that forgets to give them back will meet “Too many open files” one day. In Rust, ownership does this work (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)). When the owner of a file disappears, the file is closed. The program `lend` counts its open files:

```rust
fn main() {
    println!("open files at the start:   {}", open_files());
    {
        let _three: Vec<File> = (0..3).map(|_| File::open("/etc/hostname").unwrap()).collect();
        println!("with three more:           {}", open_files());
    } // here the three files are closed
    println!("after the brackets:        {}", open_files());

    let mut child = Command::new("true").spawn().unwrap();
    sleep(Duration::from_millis(100));
    println!("a child that has ended:    {}", state(child.id()));
    child.wait().unwrap();
    println!("after asking for its end:  {}", state(child.id()));
}
```

```text
open files at the start:   3
with three more:           6
after the brackets:        3
a child that has ended:    Z
after asking for its end:  gone
```

Nobody has written `close`, and it even works when a function ends early because of an error. There are two exceptions, and you should know them.

- **Children.** Rust does not wait for a child process by itself, because that could take for ever. If you never call `wait`, it stays a zombie until your program ends.
- **Errors at the end.** When a file is closed automatically, nobody can tell you that something went wrong. A `BufWriter` also writes its last lines at this moment, and is silent if this fails. So call `flush` yourself, and `sync_data` if the data is important, and look at both answers.

### Handing a message over

The times for a change between threads come from two pipes, which the standard library offers since Rust 1.87. One side sends a byte and waits, and the other side sends it back:

```rust
/// Sends one byte away, and waits until it comes back.
fn there_and_back(to: &mut impl Write, from: &mut impl Read) {
    to.write_all(&[1]).unwrap();
    from.read_exact(&mut [0]).unwrap();
}

/// The other side: sends every byte back, until nothing comes any more.
fn echo(mut from: impl Read, mut to: impl Write) {
    let mut byte = [0];
    while from.read(&mut byte).unwrap() == 1 {
        to.write_all(&byte).unwrap();
        to.flush().unwrap();
    }
}
```

The types say only “something to write to” and “something to read from”. So the same two functions work for a pipe between threads and for a pipe between processes. It is the idea of Unix again, this time in a type system.

### Ten thousand threads

Can a server have one thread for each user? The program `crowd` starts 10,000 threads that only wait:

```text
10000 threads started in 282 ms
addresses:            2167 KiB for each
memory:                9.6 KiB for each
kernel, its stack:    16.0 KiB for each
```

Each thread is promised a stack of 2 MiB, together more than 20 GiB on a machine with 8. This is no problem, because it is only a promise. In reality, a waiting thread needs about 26 KiB, and all of them 250 MiB. So one thread for each connection is a good and simple design for some thousands of users. For hundreds of thousands, you need something lighter: tasks that share a few threads (chapters [4.5](05-concurrency.md) and 6.2).

## [L4] Guarantees and limits

### What the kernel promises, and what it does not

| You can rely on this | Do not rely on this |
| --- | --- |
| No process can touch the memory of another, unless both have agreed to share it | Secrets cannot leak at all: time still tells something (chapter [4.2](02-how-a-computer-runs-a-program.md)) |
| When a process ends, for whatever reason, the kernel takes back its memory, its files and its connections | A child that is still running ends together with its parent |
| `rename` changes a name in one step: others see the old file or the new one | A file that is written over has either its old or its new content |
| After a successful `fsync`, the data survives a power cut, if the disk is honest | After a successful `write`, the data is on the disk |
| Everybody gets a fair share of the cores over time | You run at the moment when you need it |
| Memory that you have written to is there | Memory that you were promised is there |

### Replace a file safely

The prices of Rides stand in a file, and another program reads it all the time. How do you write a new version? The simple way empties the file and fills it again. Whoever reads in between gets nothing, or only a part. The safe way needs four steps:

```python
def write_over(data: bytes) -> None:
    PATH.write_bytes(data)  # empties the file first, and then fills it


def replace(data: bytes) -> None:
    """The new version gets a name of its own. The last step changes the names, all at once."""
    new = PATH.with_suffix(".new")
    with open(new, "wb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())  # the content is on the disk
    os.replace(new, PATH)  # everybody sees either the old file or the new one
    folder = os.open(PATH.parent, os.O_RDONLY)
    os.fsync(folder)  # and now the new name is on the disk, too
    os.close(folder)
```

The rest of `replace.py` writes a new version every 10 milliseconds in one process, and reads the file 20,000 times in another:

```text
write_over     819 of 20000 readers saw a broken file
replace          0 of 20000 readers saw a broken file
```

The order of the steps matters. If you rename before the first `fsync`, a power cut may leave you with the new name and an empty file. Editors, package managers and databases all use this pattern.

### Between two requests, the world goes on

This looks harmless:

```python
if not path.exists():  # nobody has this name yet
    path.write_text(text)  # but now, somebody else may have it
```

Between the two lines, another process can run and create the file. Then you destroy its work, and hardly any test will show it, because it happens so rarely. Never check first and act later. Ask for both in one request: `open(path, "x")` creates the file, and fails if it already exists. The mistake is so common that it has a name, **time of check to time of use**, and many attacks are built on it.

### When `fsync` fails

What should a program do if `fsync` reports an error? For about twenty years, PostgreSQL simply tried again. In 2018, its developers learned that this is wrong. After a failed `fsync`, Linux marks the pages as written, although they are not. The second attempt reports success, and the data is lost. Since then, PostgreSQL [stops itself](https://wiki.postgresql.org/wiki/Fsync_Errors) in this case, and repairs its files from its log. A [study from 2020](https://www.usenix.org/conference/atc20/presentation/rebello) looked at five well-known storage programs, and none of them handled such errors well enough in every case.

### The most important one waits for the least important one

In July 1997, a few days after its landing, the computer of the spacecraft Mars Pathfinder began to restart again and again. A task with low priority held a lock that the most important task needed. This would not have been bad, but tasks with medium priority kept the low one from running. So the most important task waited for the least important one, until a watchdog lost its patience and restarted everything. This is called **priority inversion**. The engineers found it on a copy on Earth, and [switched on a setting](https://www.cs.cornell.edu/courses/cs614/1999sp/papers/pathfinder2.html) of the lock on Mars: whoever holds it inherits the priority of the one who waits for it.

### `fork` and threads

`fork` copies the memory, but only one thread, the one that has called it. If another thread held a lock at this moment, the lock stays closed in the copy for ever, because nobody is left who could open it. This is why Python 3.14 has changed how the module [multiprocessing](https://docs.python.org/3.15/library/multiprocessing.html) starts processes on Linux: a small helper process without threads makes the copies now. In your own programs, let `fork` be followed by `exec` at once, or use `subprocess`.

## [L4] At scale and in production

### Limits, and what they really do

In production, a program rarely gets a whole machine. **Control groups** set limits for a group of processes, and every container is built on them (chapter 9.4). The script `quota.sh` lets a program answer 200 requests, one after the other. Each of them needs 10 ms of a core. First there is no limit, and then a limit of half a core:

|  | Typical | 9 of 10 below | The longest |
| --- | --- | --- | --- |
| Without a limit | 9.6 to 10.0 ms | 9.7 to 10.4 ms | 10.4 to 11.2 ms |
| Half a core | 10.0 to 10.1 ms | 58.7 to 61.0 ms | 61.1 to 69.7 ms |

Half a core does not mean half the speed. It means 50 ms in every 100 ms. The program runs at full speed, uses up its 50 ms, and then stands still for the other 50. One request in five falls into this gap and takes six times as long. The average use of the processor is 50 percent and looks harmless. Only the slowest requests show the problem.

With many threads it becomes worse. Eight threads use up a limit of one core within 12.5 ms and then all stand still for 87.5 ms. So start as many threads as the limit allows, and watch how often a group was stopped (`nr_throttled` in the file `cpu.stat`). For services that must answer quickly, many teams set only a guaranteed share and no hard limit.

A limit for the memory is different. A program can wait for a core, but not for memory, so the OOM killer comes almost at once. Set the limit well above the normal need, and let an alarm ring long before.

### Ending politely

To stop a service, the operating system sends the signal TERM, which means “please end”. The service should take no new requests, finish the open ones, and exit. If it is still there after some time, KILL follows, which nobody can refuse. Without other settings, Kubernetes waits for 30 seconds, and Docker for 10. A program that ignores TERM loses its open requests with every new version.

In a container, your program often has the number 1. This process has two special duties. It must wait for all children whose parents have ended, or zombies collect. And signals that it does not handle itself are ignored, so TERM does nothing. Handle it, or let a small helper have the number 1, for example with `docker run --init`.

### Large processes

- **Copying them takes time.** `fork` needs 6 ms for each gigabyte. A cache with 50 GB of data that copies itself to write a backup stands still for 0.3 seconds.
- **Copies can grow.** After the `fork`, every page that is written exists twice. During a long backup with many changes, such a process can need almost twice its memory.
- **Their page tables are large.** The TLB holds only a few thousand translations. Databases therefore ask for **huge pages** of 2 MiB, so that one entry covers 512 times as much memory.

### Watch the waiting, not only the work

A processor that is 90 percent busy may be fine, and one that is 50 percent busy may be a disaster, as the limit has shown. Newer versions of Linux measure the waiting directly. The files `cpu`, `memory` and `io` in the folder `/proc/pressure` say for which share of the time somebody had to wait for a core, for memory or for the disk. These numbers make better alarms than the use of the processor.

If you must look deeper, **eBPF** lets you run small programs inside the kernel. The kernel checks them before they start, so they cannot crash it. Ready-made tools of this kind show, for example, every process that is started or how long each answer of the disk took, on a server in full operation (chapter 9.9).

## [L5] Architecture: how strong must the wall be?

Every system runs programs that should not trust each other completely: your services and those of another team, the data of two customers, or code that a stranger has uploaded. The question is always how strong the wall between them must be, and what you pay for it.

| Wall | What both sides still share | What an attacker must break | Time to start |
| --- | --- | --- | --- |
| Thread | Everything | Nothing | 10 to 11 µs |
| Process | The kernel, the files, the network | The rights of a user, or the kernel | 0.86 to 0.90 ms |
| Container | The kernel | The kernel | 0.6 to 0.7 ms more than a process, and the time to load its files |
| Virtual machine | The hardware | A much smaller program, the **hypervisor** | From 125 ms on |
| Machine of its own | The network | The network | Minutes, or a delivery |

The first three times come from our own programs `costs` and `walls.py`. The fourth one is what [Amazon states](https://aws.amazon.com/blogs/aws/firecracker-lightweight-virtualization-for-serverless-computing) for Firecracker, a program for small virtual machines, written in Rust, on which its service Lambda runs.

### A container is a process with a limited view

Many people think of a container as a small virtual machine. It is an ordinary process, for which the kernel does three things. **Namespaces** limit what it can see: its own list of processes, its own network, its own files. Control groups limit how much it can use. And filters limit which system calls it may make. In `walls.py`, a view of its own costs 0.6 to 0.7 ms at the start, and nothing afterwards, because the program runs directly on the processor.

This is also the weakness. All containers of a machine use the same kernel, with its more than 370 kinds of requests and tens of millions of lines of code. One mistake in it can open every wall at once. A virtual machine has a kernel of its own, and an attacker who takes it over still stands in front of the hypervisor.

### Four questions

1. **Who wrote the code?** Your own team, a supplier, or a stranger?
2. **What is the worst that can happen?** A crash, a leak of all customers, or stolen keys?
3. **How many of them run on one machine?** Ten walls may be expensive. Ten thousand must be cheap.
4. **How quickly must one start?** Once a day, or for every request?

For Rides, the answers could look like this:

| Part | Wall | Reason |
| --- | --- | --- |
| Prices, orders, drivers | Containers | Code of our own teams. The wall protects against mistakes, not against enemies |
| Reading the photos of driving licences | A process of its own, with almost no rights | Libraries for pictures often have dangerous mistakes, and the pictures come from strangers |
| Reports in Python that partners upload | A small virtual machine for each run | Foreign code is an attack until the opposite is proved |
| Keys for payments | A machine of its own | Nobody else has a reason to be there |

### Processes inside a service

The same question returns inside a single service: what stands behind each connection? PostgreSQL starts a process for each one. This keeps their memory apart, but a thousand processes are expensive, and so there are connection pools in front of it (chapter [6.6](../part-06-backend-engineering-with-rust/06-data-access-in-rust.md)). Many servers use a thread for each connection, which is simpler and lighter. Nginx serves thousands of connections with a single thread for each core, which never waits and always asks the kernel who is ready. This is the lightest way, and one mistake in the program stops all of them. Chapters [4.5](05-concurrency.md) and [4.10](10-what-a-server-is.md) build all three.

### When the kernel itself is too slow

At some hundred thousand requests per second and machine, the way through the gate becomes a real part of the costs. There are three ways out, and each makes the system harder to understand. Hand over many requests at once, as the interface **io\_uring** does. Move a small part of your program into the kernel, with eBPF. Or take the network card away from the kernel and drive it yourself. Consider this only after a profile has shown that the time is really lost at the gate. For nearly every company, it is lost somewhere else.

## Summary

- The kernel is the only program that may do everything. All others ask it with system calls. It shares the machine, protects the programs from each other, and hides the details of the devices.
- A process has a memory of its own, and threads share one. `fork` copies a process, `exec` puts another program into it, and `wait` asks how it has ended.
- The scheduler gives each program a few milliseconds, and always takes the one that has had the least. Whoever sleeps most of the time gets the core quickly.
- Programs see virtual addresses. The page table of each process leads them to real places, and memory is only a promise until it is used.
- A file lives as long as a name or a program holds on to it. Written data is safe only after `fsync`, and a file is replaced safely only with a new file and `rename`.
- When a machine is slow, first ask what it waits for: cores, the kernel, the disk, or somebody else.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| Kernel, user mode | The program with all rights; the state in which all other programs run |
| System call | A request to the kernel |
| Process, thread | A running program with its own memory; a place in it that moves forward |
| Scheduler, preemption | Decides who runs next; takes the core away from a program that does not give it back |
| Nice | How far a program steps back for others, from −20 to 19 |
| Context switch | The change from one thread to another |
| Virtual address, page table | What a program sees; the list that leads from there to the real memory |
| Page fault | A page is not in the table, and the kernel must help |
| Copy on write | Two processes share a page until one of them writes |
| Overcommit, OOM killer | More memory is promised than exists; ends a process when the promise cannot be kept |
| File descriptor, inode | The number of an open file in a process; what the disk knows about a file |
| Page cache | Pieces of files in the memory |
| Pipe, signal | A flow of bytes from one program to another; a short message to a process |
| Zombie | A process that has ended, and whose parent has not asked how |
| Namespace, control group | Limits what a process can see; limits how much it can use |

## Exercises

1. **L2.** For which of these must a program ask the kernel? (a) Add two numbers. (b) Read a file. (c) Sort a list in memory. (d) Put one more element into a list. (e) End itself.
2. **L2.** Three jobs arrive together: `a` needs 4 units of time, `b` needs 1, and `c` needs 3. Fill in the table of the worked example for all three rules, and compute the averages.
3. **L2.** In our small shell, the line `cd /tmp` prints an error. Add `cd`. Why can it never be a program of its own?
4. **L2.** Teach the shell to write into a file, as in `sort rides.csv > sorted.csv`.
5. **L3.** Use the drawing of the two page tables. Where does the address `0x7f53aca23abc` lie for the first process, and where for its copy? What about `0x7f53aca24000`?
6. **L3.** Early web servers started a new program for every request. Use the table of costs: how many requests per second can one core serve at most in this way, even if the program does nothing? And with a new thread for each request?
7. **L3.** Three programs ask for 6 GiB each, on a machine with 8 GiB. A fourth one asks for 100 GiB. Who gets a yes, and what happens later?
8. **L3.** The disk of a server is full. You delete a log file of 40 GB, and `df` shows no change. What has happened, and how do you find the program?
9. **L3.** Write a program that starts three children and never waits for them. What does `ps` show? Who cleans up when your program ends?
10. **L4.** Every order must be safe on the disk before the customer gets an answer. How many orders per second are possible on our test machine, if each one waits for its own `fsync`? A competitor confirms 100,000 per second on the same disk. How?
11. **L4.** A service in a container may use one core. The machine has eight, and the service starts eight threads. What happens when all of them are busy? Name two ways to repair it.
12. **L5.** Which wall do you choose, and why? (a) A small service that converts currencies, written by your own team. (b) A program that extracts archives which customers upload. (c) A website on which anybody can run Python programs.

### Answer sketches

The answers to 2, 3, 4, 7, 8 and 9 were tried out. Their program is `exercises.py`, and the output is in `exercises.out`.

1. (b) and (e) always. (a) and (c) never. (d) sometimes: usually there is room in the memory that the program already has, and only when it is used up does the program ask the kernel for more.
2. In order of arrival: 4, 5 and 8, on average 5.67. Shortest first: `b` at 1, `c` at 4, `a` at 8, on average 4.33. In turns: `a b c a c a c a`, so 8, 2 and 7, on average 5.67.
3. A program of its own would run in a new process, change the folder of this process, and end. The shell would stand where it was before. So the shell must do it itself: `if words[0] == "cd": os.chdir(words[1])`.
4. Open the file with `os.open(name, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o666)`, and give its number to `run` as `target`. The programs do not notice that they no longer print on the screen.
5. `0x143663abc` for the first process, and `0x16cdc0abc` for the copy. The address `0x7f53aca24000` belongs to the next page. It can lie anywhere, or nowhere. The number of its frame has nothing to do with that of its neighbour.
6. With a new program: one second divided by 0.72 to 0.74 ms, so about 1,370. With a new thread: about 90,000 to 98,000. This is why servers no longer start a program for every request, and why even threads are kept in a pool.
7. The first three get a yes, because Linux looks at each request alone, and 6 GiB would be possible. 100 GiB can never be there, so the answer is no. If the three programs really use their memory, the OOM killer will end one of them.
8. The program that writes the log still has the file open. `lsof +L1` lists open files without a name, with the program and its number. Start this program again, or let it open its log anew. Next time, empty the file instead of deleting it: `truncate -s 0 trips.log`.
9. Three processes in the state Z, without memory, but with a number. When your program ends, the process with the number 1 becomes their parent, and it waits for them.
10. One second divided by 99 to 112 µs: about 9,000 to 10,000. The competitor lets many orders wait for the same `fsync`. With 100 orders in a group, the disk is needed only 1,000 times per second for 100,000 orders. Each customer waits a little longer, and all of them together are served much faster.
11. The eight threads use up the 100 ms of one period in 12.5 ms, and stand still for 87.5 ms. So answers sometimes need almost a tenth of a second longer. Start only one or two threads, or replace the hard limit by a guaranteed share.
12. (a) A container, or simply a process: your own code, and little can be lost. (b) A process of its own with almost no rights, a limit for memory and time, and no network: archives are a classic way to attack. (c) A small virtual machine for each run. The code is hostile until the opposite is proved, and with a container a single mistake in the kernel would be enough.

## Interview questions

**L2. What is the difference between a process and a thread?** A process has a memory of its own, its own open files and its own number. Threads live inside a process and share its memory and files. Each of them has only its own registers and stack. So threads can exchange data without effort, but a mistake in one can destroy the data of all. A process that crashes does not harm the others.

**L2. What is a system call, and why does it exist?** It is a request from a program to the kernel, for example to read a file. Programs run without the right to use the devices, because otherwise any mistake or attack could read every file. The request goes through one controlled gate, where the kernel can check it.

**L2. What happens when you type `ls` and press Enter?** The shell reads the line and finds the program `ls`. It makes a copy of itself with `fork`. The copy replaces itself by `ls` with `exec`. The new program asks the kernel for the names in the folder, and writes them to its output, which it has inherited from the shell. Then it ends. The shell has waited for it, takes its exit status, and asks for the next command.

**L3. What is virtual memory good for?** Every process gets addresses of its own, so it cannot touch the memory of others. Memory can be promised first and delivered when it is used. Processes can share pages, for example those of common libraries, or after a `fork` until one of them writes. And pages can lie on the disk for a while when the memory becomes scarce.

**L3. What does a context switch cost?** Directly a little under a microsecond: the kernel saves the registers of one thread and loads those of another, and between two processes it also changes the page table. Then comes the indirect part. The caches and the TLB are filled with the data of the other program, and the first accesses are slow.

**L3. What is a zombie, and how do you get rid of it?** A process that has ended, but whose parent has not yet asked for its exit status. It needs no memory, only a number. You cannot kill it, because it is already dead. Its parent must wait for it. If the parent ends, the process with the number 1 does it.

**L3. A server is slow. What do you look at in the first five minutes?** I want to know what it waits for. `vmstat 1` shows whether threads queue for the cores, whether the kernel has too much to do, or whether the disk is too slow. `free -m` and `dmesg` show whether memory is short. If the machine has nothing to do, it waits for somebody else, and I look at the database, the network and the logs. Only then do I look into a single program.

**L4. Your program has written a file and closed it. Then the power fails. Is the data there?** Perhaps not. `write` and `close` only put it into the page cache. I need `fsync` before I tell anybody that it is safe. If I replace a file, I write a new one, call `fsync`, rename it, and call `fsync` for the folder.

**L4. A container ends with the status 137, although the machine has plenty of free memory. Why?** 137 is 128 + 9, so it was killed. The limit counts, and not the machine: the group of the container has reached its own limit for memory, and the OOM killer has ended it. The log of the kernel shows it. I compare the limit with the real need over time, and look for a leak.

**L4. The processor is used only to 50 percent, but some requests need six times as long. What do you suspect?** A hard limit for the processor. The group uses up its share at the beginning of each period and is then stopped until the next one. The counter for stopped periods proves it. I reduce the number of threads, raise the limit, or use a guaranteed share instead.

**L5. Customers want to run their own code on your platform. Is a container enough?** Not by itself. All containers share the kernel of the machine, so one mistake there opens the way to all customers. For foreign code I want a second wall: a small virtual machine for each customer or each run, or at least a sandbox that keeps the code away from the real kernel. Then come limits for processor, memory, time and network, and no secrets inside. The price is a start of about a tenth of a second and some memory, and it is worth it.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2–L4 | Remzi and Andrea Arpaci-Dusseau, [*Operating Systems: Three Easy Pieces*](https://pages.cs.wisc.edu/~remzi/OSTEP/), version 1.10 (2023), free on the web | The friendliest complete book about this subject, with many small programs |
| L2 | Dennis Ritchie and Ken Thompson, [*The UNIX Time-Sharing System*](https://dsf.berkeley.edu/cs262/2005/unix.pdf) (Communications of the ACM, 1974) | Files, pipes, `fork` and the shell in eleven pages, by the people who invented them |
| L3–L4 | Michael Kerrisk, [*The Linux Programming Interface*](https://man7.org/tlpi/) (No Starch Press, 2010) | Every important system call, explained and tried out |
| L3–L4 | Brendan Gregg, [*The USE Method*](https://brendangregg.com/usemethod.html), and his book *Systems Performance*, 2nd edition (Pearson, 2020) | How to find out why a machine is slow, without guessing |
| L4 | Anthony Rebello and others, [*Can Applications Recover from fsync Failures?*](https://www.usenix.org/conference/atc20/presentation/rebello) (USENIX ATC, 2020) | How difficult it is to keep data safe, even for famous databases |
| L5 | Andrew Baumann and others, [*A fork() in the road*](https://www.microsoft.com/en-us/research/publication/a-fork-in-the-road) (HotOS, 2019) | Why `fork` was a clever idea in the 1970s, and should be retired today |
| L5 | Alexandru Agache and others, [*Firecracker*](https://www.usenix.org/conference/nsdi20/presentation/brooker-firecracker) (USENIX NSDI, 2020) | How to put thousands of strangers on one machine |

You have now seen the machine from inside. The next chapter is about using it well: files and rights, processes and signals, and small programs that work together, all from the command line of Linux (4.4).

---

[Contents](../README.md) · [Part IV](README.md) · [← 4.2 How a computer runs a program](02-how-a-computer-runs-a-program.md) · [4.4 Linux and the shell →](04-linux-and-the-shell.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
