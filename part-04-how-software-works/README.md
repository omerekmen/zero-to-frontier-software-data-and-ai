# Part IV: How software works

[Contents](../README.md) · [Roadmap](../ROADMAP.md)

Every program in this series runs on a computer, and most of them talk to other computers. This part opens both boxes. It starts with the question of what an application is and ends with a server written by hand, and on the way it teaches what every software, data and AI engineer should know about the machine and the network. It is the fourth foundation, next to Parts I, II and III, and every later part builds on it.

## Chapters

| Ch | Chapter | What it covers | Levels | Status |
| --- | --- | --- | --- | --- |
| 4.1 | [What an application is](01-what-an-application-is.md) | Programs and apps, clients and servers, front end and back end; one tap followed from the phone to the database and back | L1–L2 | In review |
| 4.2 | [How a computer runs a program](02-how-a-computer-runs-a-program.md) | The processor and its instructions, the memory hierarchy, compilers and interpreters, the stack and the heap | L1–L4 | In review |
| 4.3 | [Operating systems](03-operating-systems.md) | Processes and threads, scheduling, virtual memory, system calls, file systems, input and output | L2–L5 | In review |
| 4.4 | [Linux and the shell](04-linux-and-the-shell.md) | Files and permissions, processes and signals, pipes, package managers, shell scripts, SSH | L1–L3 | In review |
| 4.5 | [Concurrency](05-concurrency.md) | Threads, locks and atomics, race conditions and deadlocks, event loops and async I/O, in Python and Rust | L2–L5 | In review |
| 4.6 | [Networks](06-networks.md) | Packets, IP addresses and subnets, TCP and UDP, ports and sockets, the OSI and TCP/IP models | L1–L4 | In review |
| 4.7 | [DNS, domains and hosting](07-dns-domains-and-hosting.md) | Domain names, resolution and records, registrars, data centres, what hosting means | L1–L3 | In review |
| 4.8 | [HTTP and the web](08-http-and-the-web.md) | Requests and responses, methods, status codes, headers, cookies, HTTP/1.1 to HTTP/3, how a browser loads a page | L1–L4 | In review |
| 4.9 | [Cryptography and HTTPS](09-cryptography-and-https.md) | Hashing, symmetric and public-key encryption, signatures, certificates, the TLS handshake | L2–L5 | In review |
| 4.10 | [What a server is](10-what-a-server-is.md) | Web and application servers, reverse proxies such as Nginx, many users at once; a TCP and an HTTP server in Rust | L1–L4 | In review |
| 4.11 | [Data structures and algorithms](11-data-structures-and-algorithms.md) | Big-O, arrays, hash maps, trees, heaps, graphs, sorting and searching, in Python and Rust | L1–L5 | In review |
| 4.12 | [Algorithmic problem solving](12-algorithmic-problem-solving.md) | Recursion, divide and conquer, dynamic programming, graph algorithms, the coding interview | L2–L5 | In review |

## One request, twelve chapters

One tap on a phone is enough to meet almost everything in this part. Chapter [4.1](01-what-an-application-is.md) follows the whole request once. The other chapters then stop at one place of its way and open it.

![One request passes through almost every chapter of this part. The map of Part IV · where each chapter belongs](images/overview-1-one-request-passes-through-almost-every.png)

*The map of Part IV · where each chapter belongs*

## How to read this part

Every chapter is written in layers, from L1 (no background) to L5 (architect). The level map at its beginning says which layers to read, so you can stop when you have what you need.

- **All of this is new to you.** Read the L1 layers of 4.1, 4.2, 4.6, 4.7, 4.8 and 4.10, in this order. Afterwards you can explain what happens between a tap and an answer.
- **You want to build software.** Read the whole part up to L3, and take 4.4 early, because every later part uses the command line.
- **You come from data or machine learning.** Start with 4.2, 4.3 and 4.5. They explain why one program needs a second and another one an hour.
- **You prepare for an interview.** Take 4.11 and 4.12, and the interview questions at the end of every chapter.

The chapters form three groups: the machine (4.2 to 4.5), the network (4.6 to 4.10) and the craft of algorithms (4.11 and 4.12). Within a group, they build on each other. The L2 layers assume a little Python (chapters [2.1](../part-02-programming-and-tools/01-programming-from-zero.md) and [2.2](../part-02-programming-and-tools/02-python-for-ml.md)), and the deeper layers also Rust (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)).

## Code and versions

The programs are in the folder [`code`](code/), with one folder for each chapter. Every program stands next to its saved output, and every measured number in the text comes from one of these outputs.

The programs were run with Python 3.15.2 and Rust 1.100.1 on Linux (Ubuntu 24.04), on a virtual machine with two cores. Some of them use abilities that only Linux has, and their chapters say so. On Windows, these programs run in the Linux command line that chapter [0.9](../part-00-orientation/09-your-workstation.md) sets up. On macOS, they run in Docker or in a virtual machine.

---

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
