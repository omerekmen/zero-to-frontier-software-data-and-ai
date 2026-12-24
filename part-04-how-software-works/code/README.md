# Part IV — How software works: the code

The programs of the chapters 4.1 to 4.12, one folder for each chapter. Every program stands next to its
saved output (`.out`), and every measured number in the text comes from one of these outputs.

## 4.1 What an application is: `ch4_1/`

| File | What it is |
| --- | --- |
| `rides.py` | The smallest Rides: a server with an API and a database in one file |
| `page.html` | Its front end, which `rides.py` sends to the browser |
| `between.py` | Stands between the browser and the server, and prints every message; `between.out` is one visit with one tap, `database.out` the ride in the database afterwards |
| `trust.sh` | Four orders that do not come from the page, sent with `curl` |
| `far.py` | How long the phone waits when the server is far away; writes `far.csv`, the data of the chart. The four runs are in `runs/`, and `far.out` is the last one |
| `stop.py` | What is left after a crash |
| `test_rides.py` | Ten tests |
| `exercises.py` | The answers of the exercises 6 to 8 |

Start the server with `uv run --no-project --python 3.15 python rides.py`, and open http://localhost:8000.
With the word `wifi` at the end, it also answers the other devices in your network. `between.py`, `trust.sh`,
`stop.py` and `exercises.py` use the port 8000 as well: the first two need the running server, the other two
start their own. `far.py` builds two virtual computers with a wire between them. It needs Linux and the rights
of the administrator, and one run takes a minute: `sudo python3.15 far.py`. The tests run with
`uv run --no-project --python 3.15 --with pytest pytest`.

## 4.2 How a computer runs a program: `ch4_2/`

| File | What it is |
| --- | --- |
| `tiny.py` | A computer with 24 boxes of memory and six instructions; `tiny.out` shows all of its 22 steps |
| `bytecode.py` | What Python makes of the line that computes a price |
| `fare.rs`, `listing.sh` | What Rust makes of the same line, for x86-64 and for ARM64 |
| `machine/` | A compiler in miniature (`src/lib.rs`, four tests), and seven programs that use it or measure the computer |
| `speeds.py` | The same price in Python, with and without its JIT compiler |
| `count.sh` | Counts the machine instructions for one price with Valgrind |
| `slow.py` | A small program for the profiler of Python; `slow.out` is what it found |
| `wide.rs`, `wide.sh` | One program for every x86-64 processor, and for those since about 2013 |
| `hello.rs`, `builds.sh`, `start.py` | How large a program is, and how long it needs to start |
| `statuses.sh` | Eight ways to end, and the number that a program leaves behind |
| `exercises.py`, `exercise_6.patch`, `exercise_9.rs`, `exercise_11.rs` | The answers of the exercises 3, 4, 6, 8, 9 and 11 |
| `run_all.sh`, `runs/` | Runs everything, and keeps the four rounds of every program with times; `runs/ranges.txt` holds the ranges of the text |

The programs of `machine/`:

| Program | What it shows |
| --- | --- |
| `formula` | The four steps of the compiler |
| `speeds` | Three ways to compute the same price |
| `latency` | How far away the memory is; writes `latency.csv`, the data of the chart |
| `branches` | What a wrong guess at an `if` costs |
| `places` | Where the stack, the heap and the program lie; with the word `deep`, it fills its stack until it crashes |
| `layout` | How large structs are, and four ways to add the same prices |
| `overflow` | A number that is too large |

Start one of them in the folder `machine/` with `cargo run --release --bin formula`. For the solution of
exercise 6, run `patch -p0 < ../exercise_6.patch` there, and then `cargo test`. `sh run_all.sh python3.15 /tmp/out`
repeats everything in a few minutes. It needs a Python with NumPy, Valgrind, `llvm-objdump`, 2 GB of free memory,
and the second processor family for Rust: `rustup target add aarch64-unknown-linux-gnu`. Your times will be
different, because they depend on the machine.

## 4.3 Operating systems: `ch4_3/`

| File | What it is |
| --- | --- |
| `bare.rs`, `hello.rs`, `calls.sh` | A program without any library, and how often programs ask the kernel before they have printed one line |
| `shell.py`, `test_shell.py` | The smallest shell, with pipes, and its seven tests; `shell.txt` are the commands for `shell.out` |
| `share.py` | A second process has a copy of everything, a second thread shares it |
| `schedule.py` | The worked example: three jobs, three rules |
| `fair.py` | A fair scheduler in a few lines |
| `turns.sh`, `late.sh` | Who runs when on one core, and how late a sleeping program wakes up; `runs/slices_*.csv` is the data of the chart |
| `address.py` | One virtual address, two processes, two places in the real memory |
| `fork.py` | How long it takes to copy a process |
| `hungry.py`, `killed.sh` | A greedy program, and how Linux ends it |
| `files.py` | What happens to a file when its names are deleted |
| `replace.py` | Two ways to write a new version of a file while others read it |
| `cold.sh`, `sick.sh`, `quota.sh`, `walls.py` | The page cache, four slow machines, a limit for the processor, and the price of a wall |
| `system/` | A Rust crate with ten programs and three tests |
| `exercises.py` | The answers of the exercises 2, 3, 4, 7, 8 and 9 |
| `run_all.sh`, `runs/` | Runs everything, and keeps the four rounds of every program with times; `runs/ranges.txt` holds the ranges of the text |

The programs of `system/`:

| Program | What it shows |
| --- | --- |
| `slices`, `late` | Who has the core; how long a sleep of one millisecond really is |
| `costs` | What it costs to ask the kernel, from a function call to a new process |
| `pages`, `crowd` | When memory is really there; how much 10,000 waiting threads need |
| `buffer`, `durable`, `cold` | Writing with and without a buffer; waiting for the disk; reading a file |
| `lend` | How Rust gives back what the kernel has lent |
| `requests` | Answers 200 requests, for `quota.sh` |

All of this needs Linux. The programs `address.py`, `killed.sh`, `cold.sh`, `quota.sh`, `late.sh`, `walls.py` and
`run_all.sh` also need the rights of the administrator (`sudo`), because they look at the real memory, set limits and
priorities, or empty the page cache. Run them on a machine for experiments, such as a virtual machine or the Linux of
WSL (chapter 0.9), and not on a server that others use. `bare.rs` is for processors of the family x86-64. `run_all.sh`
takes three minutes and needs strace, lsof, vmstat, 6 GB of memory and 1 GB on the disk. The shell reads commands from its input:
`python3.15 shell.py < shell.txt`.

## 4.4 Linux and the shell: `ch4_4/`

Everything here was typed on a practice machine, an Ubuntu 26.04 in a container. Build it once in this folder, and
start it as often as you like:

```bash
docker build --tag linux-box .
docker run --rm -it --hostname rides linux-box
```

You are now the user `ada`. The folder `/course` holds the files of this folder, and `/srv/rides` holds the log, the
prices and the key of Rides. `exit` leaves the machine, and it disappears with everything that you have done in it.

| File | What it is |
| --- | --- |
| `Dockerfile`, `compose.yaml`, `start_server.sh` | The practice machine, and two of them in a network of their own |
| `make_log.py` | Invents the log of one evening, the same every time: `python3 make_log.py > rides.log` |
| `play.py` | Types a session into a real shell. The `.txt` files are the sessions, and the `.out` files are what appeared on the screen |
| `first`, `questions`, `tools` | Finding your way; questions to the log; one example for every small program |
| `rights`, `folders` | Who may read, write and delete what |
| `signals`, `worker.sh`, `closed.py` | How programs end, and what is left when a window closes |
| `script`, `evening.sh` | The first script |
| `words`, `args.py`, `child`, `traps` | What the shell does with a line before a program sees it |
| `disaster`, `backup_bad.sh`, `shellcheck.out`, `strict.sh` | A backup that destroys, what ShellCheck says about it, and what strict mode changes |
| `rescue`, `backup.sh`, `test_backup.py` | The same backup, safely, with six tests |
| `packages`, `make_package.sh`, `make_index.sh` | A package, a signed repository, and three attacks |
| `doors`, `remote`, `visits`, `ssh_config` | SSH between two machines |
| `tally/`, `manners`, `count.py`, `speeds.py` | A tool in Rust with seven tests, its manners, and five ways to count three million lines |
| `mixed.py` | Two programs write into one pipe |
| `exercises`, `compress_bad.sh`, `compress.sh`, `exercise_12.patch` | The answers of the exercises 1, 3, 4, 7, 8, 9 and 12 |
| `run_all.sh`, `runs/` | Plays everything, and keeps the four rounds of the measurements; `runs/ranges.txt` holds the ranges of the text |

Inside the machine, `python3 /course/play.py /course/first.txt` plays a session. The three sessions about SSH need two
machines, and `doors` comes first, because it makes the key:

```bash
docker compose up --detach
docker compose exec laptop python3 /course/play.py /course/doors.txt
docker compose exec laptop bash
docker compose down
```

The two machines can reach only each other: no port is open to your computer or to the internet. The password in
`start_server.sh` and the sentence that protects the key in `doors.txt` are for practice, so never use them elsewhere.

`tally` is built outside of the machine, with `cargo build --release` in its folder. For exercise 12, run
`patch -p0 < ../exercise_12.patch` there, and then `cargo test`. `bash run_all.sh python3.15 /tmp/out` takes one minute.
It needs Docker, Rust, pytest, and Linux on a processor of the family x86-64.

## 4.5 Concurrency: `ch4_5/`

| File | What it is |
| --- | --- |
| `lost.py`, `visits.py` | Four threads that count together, and the server of 4.1 with eight visitors. The files with `free` in their names are from the free-threaded Python |
| `dispatch.py`, `test_dispatch.py` | Twenty riders, twenty drivers and three ways to bring them together; a test that forces the bad order |
| `together.py` | One page that waits for three services, in three ways |
| `orders.py` | Tries every order in which several threads can take their steps |
| `swap.py`, `stuck.sh` | A deadlock, and a look into the program that stands still. With the word `careful`, the program never stops |
| `loop.py`, `heartbeat.py` | An event loop made by hand; what happens when a task does not step back |
| `servers.py`, `compare.py` | One server with processes, with threads and with a loop, and the comparison of the three |
| `jobs.py` | The same calculations for tasks, threads, interpreters and processes |
| `limits.py` | A slow service, and one that fails |
| `hang.py`, `tree.sh` | Which task waits for which |
| `provoke.py` | How a short test finds a race |
| `two_servers.py` | Two processes, each with a lock of its own, and one database |
| `refused.rs`, `refused.out` | A program that Rust does not accept, and what the compiler says |
| `threads/` | A Rust crate with a lock, a pool and tasks made by hand (`src/`, five tests), and eight programs |
| `exercises.py`, `confirm_bad.py`, `exercise_10.patch` | The answers of the exercises 2, 3, 4, 5, 7 and 9; the function with the mistakes of exercise 8; the answer of exercise 10 |
| `run_all.sh`, `runs/` | Runs everything, and keeps the four rounds of every program with times; `runs/ranges.txt` holds the ranges of the text |

The programs of `threads/`:

| Program | What it shows |
| --- | --- |
| `allowed` | A race condition that the compiler lets pass |
| `locks` | Three locks with the same work |
| `crowd` | A million tasks, and ten thousand threads |
| `reorder` | A processor that changes the order of two steps |
| `counters` | What it costs when two threads share a number, on two cores and on two halves of one |
| `pool_size`, `rush` | How many threads a pool needs; a queue with a limit and one without. They write the data of the two charts |
| `visitors` | The client for `compare.py` |

Start one of them in the folder `threads/` with `cargo run --release --bin reorder`. For exercise 10, run
`patch -p0 < ../exercise_10.patch` there, and then `cargo run --release --bin locks`. The lock made by hand and the
comparison of the servers need Linux. The free-threaded Python comes with `uv python install 3.15t`.
`sh run_all.sh python3.15 python3.15t /tmp/out` repeats everything in 15 minutes. It needs pytest for the first of the
two Pythons. To look into another program, as `stuck.sh` and `tree.sh` do, many systems want the rights of the
administrator (`sudo`).

## 4.6 Networks: `ch4_6/`

Most programs run in a small internet inside of one computer. Its phone, laptop and servers are network namespaces of
Linux, and its wires and routers are made by hand in `internet.py`. These programs are marked with (r): they need Linux
and the rights of the administrator (`sudo`). They clean up after themselves. `python3.15 internet.py` alone keeps the
small internet running, so that you can sit down at the phone in another terminal: `sudo ip netns exec phone bash`.

| File | What it is |
| --- | --- |
| `internet.py` (r) | Wires with a length, a width and a queue; routers; the router at home with its NAT; the gossip that fills their tables |
| `look.py` (r) | `ping` and `traceroute` on the phone, before and after a cable breaks |
| `subnets.py` | Which addresses are neighbours, and which entry of a table wins |
| `order.py`, `positions.py` | Two programs that talk, with TCP and with UDP |
| `ten.py` (r) | Ten messages, of which the fourth one gets lost; `ten.csv` holds the data of the picture |
| `glued.py` | Messages that stick together, and how the length in front keeps them apart |
| `doors.py` (r) | Seven doors, and what happens when somebody knocks |
| `packet.py` | A packet, byte by byte |
| `trace.py`, `trace_all.py` (r) | Our own `traceroute` (needs only Linux), and the program that runs it on the phone |
| `neighbours.py` (r) | Three computers and a switch made by hand |
| `home.py` (r) | Two devices behind one address |
| `visit.py` (r) | Every packet of a visit, and what happens when one gets lost |
| `stairs.py` (r) | How the time of a download grows with its size; `stairs.csv` |
| `tools.py` (r) | `ss`, `nc` and `tcpdump` at work |
| `stall.py` | 40 milliseconds out of nowhere |
| `postcards/` | A Rust crate: a reliable protocol made by hand, an artificial world for its tests, and a routing table with a million entries (five tests) |
| `by_post.py` (r) | The same protocol on the small internet, next to TCP |
| `unread.py` | What it means that `sendall` has returned |
| `cut.py` (r) | Who notices that a cable is cut? Takes 18 minutes |
| `too_large.py` (r) | Small things work, and large ones hang |
| `lossy.py` (r) | The speed of a wide wire that loses a packet now and then; `lossy.csv` |
| `ports.py` (r) | How a computer runs out of ports |
| `stolen.py` (r) | A router in Porto claims a part of our network |
| `test_internet.py` | Six tests of the routers, the home router and the messages, without special rights |
| `exercises.py`, `exercise_10.patch` | The answers of the exercises 2, 3, 4, 8, 11 and 12; the answer of exercise 10 |
| `run_all.sh`, `runs/` | Runs everything, and keeps the four rounds of every program with times; `runs/ranges.txt` holds the ranges of the text |

The programs of `postcards/`:

| Program | What it shows |
| --- | --- |
| `windows` | How long 10 MB need with different windows. The time is computed, so nobody has to wait |
| `patience` | How often a card is sent when nothing gets lost (exercise 10) |
| `post` | The two ends with real sockets: `post receive`, and on another computer `post send ADDRESS` |
| `routes` | Three ways to find the longest entry that fits |

Start one of them in the folder `postcards/` with `cargo run --release --bin windows`. For exercise 10, run
`patch -p0 < ../exercise_10.patch` there, and then `cargo run --release --bin patience`.
`sudo sh run_all.sh python3.15 /tmp/out` repeats everything in 20 minutes. It needs pytest, `ping`, `traceroute`,
`nc` and `tcpdump`. The comparison with BBR in `lossy.py` needs this method in the kernel (`sudo modprobe tcp_bbr`).

## 4.7 DNS, domains and hosting: `ch4_7/`

A small world of names inside of one computer: a root, two registries, the name servers of Rides and of a hosting
company, and a resolver. Everything stands on addresses that begin with 127 and never leave the computer, so these
programs need Linux, but no special rights. `python3.15 world.py` keeps the world running, and then you can ask it from
another terminal: `python3.15 ask.py rides.example`, or `dig -p 5300 @127.0.0.1 rides.example`.

With a command behind it, `sudo python3.15 world.py nslookup rides.example` runs this command on a second, invisible
computer (a network namespace) that knows only our small world. Your own settings stay as they are.

| File | What it is |
| --- | --- |
| `messages.py` | The language of the name servers: messages of bytes, written and read by hand |
| `zones.py`, `zones/` | A reader for zone files, and the files of our world; `company.zone` is the page of a real company, and `broken.zone` is wrong on purpose |
| `name_server.py` | A name server: it knows its own zones, and nothing else |
| `resolver.py` | A resolver: it begins at the root, follows the signs, and remembers what it has seen |
| `world.py` | Starts everything |
| `ask.py`, `ask.sh` | A small `dig`, and the four questions of the chapter |
| `walk.py` | Follows the resolver step by step |
| `by_hand.py` | One question and one answer, byte by byte |
| `sites.py` | Three sites on one computer with one address |
| `check_zone.py` | Reads zone files and complains, before the whole world reads them |
| `tools.sh`, `inside.py` (sudo) | What `nslookup`, `dig` and `ping` say, and what a computer does before it asks |
| `thirteen.py`, `large.py` | How many root servers fit into one packet, and what happens when an answer does not |
| `ttl.py`, `ttl.csv` | What a long and a short memory cost |
| `too_early.py` | A resolver also remembers that there was nothing |
| `rent.py` | Pay by the month, or by the request? |
| `watch.py` | Asks every name server of a zone directly |
| `lookalike.py` | Names with foreign letters |
| `names/` | A Rust crate: a reader for messages from strangers (four tests) |
| `refused.rs` | A program that the compiler refuses, and `refused.out` says why |
| `samples.py`, `speed.py`, `crowd.py`, `load.sh` | The messages for the Rust programs, and the comparisons with Python |
| `test_names.py` | Sixteen tests of the messages, the zones, the name server and the resolver |
| `exercises.py`, `exercise_10.py`, `exercise_10.patch` | The answers of the exercises 4, 5, 9 and 12; the program and the answer of exercise 10 |
| `run_all.sh`, `runs/` | Runs everything, and keeps the four rounds of every program with times; `runs/ranges.txt` holds the ranges of the text |

The programs of `names/`:

| Program | What it shows |
| --- | --- |
| `damage` | Ten million broken messages, and none of them stops the reader |
| `speed` | How long it takes to read one message |
| `serve`, `load` | A name server with a million names, and a program that asks it as quickly as it can |

For exercise 10, run `python3.15 exercise_10.py`, then `patch -p0 < exercise_10.patch`, and run it again.
`sudo sh run_all.sh python3.15 /tmp/out` repeats everything in two minutes. It needs pytest, `dig` and `nslookup`
(the package `bind9-dnsutils`), and `strace`.

## 4.8 HTTP and the web: `ch4_8/`

A web server from the socket upwards, first for HTTP/1.1 and then for HTTP/2, and a real Chrome that comes to visit it.
Begin with `python3.15 rides_page.py`, open `http://localhost:8000` in your own browser, and press F12.
Both servers are for learning, and not for the open internet.

No program needs a package. The first table needs nothing but Python, Rust and `curl`. The programs of the second table
start a Chrome without a window. They look for `google-chrome` and `chromium`, or take the path in the variable
`CHROME`, and most of them make their own certificates with `openssl`. Those with a wire also need Linux and the rights
of the administrator, for example `sudo CHROME=/usr/bin/chromium python3.15 waterfall.py`. An administrator can start
Chrome only without its sandbox. This is acceptable here, because it gets to see nothing but our own pages: every other
name is unknown to it.

| File | What it is |
| --- | --- |
| `web.py` | A web server for HTTP/1.1, from the socket upwards |
| `rides_page.py`, `site/`, `city.py` | The page of Rides with fingerprints, and the map that it shows |
| `hpack.py`, `two.py` | The headers and the frames of HTTP/2, and a server for them |
| `client.py`, `memory.py` | A small visitor, and the memory of a browser by hand |
| `by_hand.py` | Two questions, and the two ways to say where an answer ends |
| `ticket.py` | The cloakroom: a server that remembers its visitors |
| `shared.py` | One memory for many people, and what happens without the word `private` |
| `ranges.py`, `once.py`, `exercises.py` | The answers of the exercises 7 and 12, and of 4, 5, 8, 9, 10 and 13 |
| `patience.py` | A visitor who sends one letter every half second |
| `smaller.py` | How much smaller files become |
| `tools.sh` | What `curl` says |
| `letters/` | A Rust crate: requests from strangers, and answers that cannot be written in the wrong order (five tests) |
| `too_late.rs`, `after_the_end.rs`, `wrong_name.rs` | Three programs that the compiler refuses, and the `.out` files say why |
| `test_web.py` | 33 tests of the server, the visitor, the memory and HTTP/2 |

| With Chrome | What it shows |
| --- | --- |
| `browser.py`, `keys.py`, `wire.py`, `stage.py` | Chrome through two pipes, home-made certificates, two computers with a wire between them, and all of it together |
| `first_question.py`, `conversation.py` | What Chrome says to a server, in HTTP/1.1 and in HTTP/2 |
| `waterfall.py`, `waterfall.csv` (wire) | When Chrome asks for which file, with both versions |
| `again.py` (wire) | What it still asks for when it comes back |
| `blocking.py` (wire) | When the first picture appears, if one file is slow |
| `foreign.py`, `travel.py` | What a foreign page may read, and which tickets travel along |
| `guard.py` | A server that refuses orders from foreign pages |
| `moved.py` | What becomes of an order that goes to an old address |
| `twice.py` | An order that arrives twice |
| `versions.py` (wire) | Three versions of HTTP, two real servers, a good and a bad line |

`speed.py` and the program `speed` of the crate read the first question of Chrome from `first_question.out`.

Only `versions.py` needs the servers of other people. It takes two folders with unpacked images of
[nginx](https://hub.docker.com/_/nginx) and [Caddy](https://hub.docker.com/_/caddy), and starts them there with
`chroot`. The fingerprint behind the version makes sure that you get exactly the images that we have used:

```sh
nginx=nginx:1.30.9-alpine-slim@sha256:2192246648c6f5e77d39051cc572201eca0eb006a4bad0347eeab4768415b682
caddy=caddy:2.11.9-alpine@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0
for name in $nginx $caddy; do
    folder=/tmp/servers/${name%%:*}
    mkdir -p "$folder"
    box=$(docker create "$name")
    docker export "$box" | sudo tar -x -C "$folder"
    docker rm "$box"
done
sudo CHROME=/usr/bin/chromium python3.15 versions.py /tmp/servers/nginx /tmp/servers/caddy
```

`sudo CHROME=/usr/bin/chromium sh run_all.sh python3.15 /tmp/out /tmp/servers/nginx /tmp/servers/caddy` repeats
everything in 35 minutes, and most of this time belongs to `versions.py`. The folder `runs/` holds the four rounds of
every program with times, and `runs/ranges.txt` the ranges.

## 4.9 Cryptography and HTTPS: `ch4_9/`

Every tool of HTTPS by hand, from the fingerprint of a text up to TLS 1.3, and a real Chrome that accepts the result.
Begin with `python3.15 cafe.py`. It shows what the router of a café can read and change, with a lock and without one.

**This code is for learning, and never for real data.** It gives the right answers, and its tests compare it with the
standards, with OpenSSL and with Chrome. But it needs a different time for different secrets, its secrets stay in the
memory, and nobody else has examined it.

| File | What it is |
| --- | --- |
| `sha256.py` | Fingerprints, HMAC and HKDF |
| `chacha.py` | ChaCha20 and Poly1305: letters that nobody can read or change |
| `curve.py` | Points on curves: a small one for the pencil, P-256 and X25519 |
| `sign.py` | Signatures with ECDSA |
| `certificate.py` | Certificates: write them, read them, and check a chain |
| `tls.py` | TLS 1.3 for both sides of a connection |
| `offices.py` | The passports for all other programs. `python3.15 offices.py FOLDER` writes them into a folder |
| `cafe.py` | Ana, a café in the middle, and Rides |
| `bits.py`, `agree.py` | How long it takes to try all keys, and a secret in front of all ears |
| `careless.py`, `twice.png` | The same number twice, and a letter without a seal |
| `check.py` | Seven passports, and only one of them is good |
| `handshake.py` | Who says what in a handshake |
| `equal.py`, `cost.py`, `speed.py` | What the time of a comparison gives away, what the lock costs, and our code next to OpenSSL |
| `noise.py` | The idea of ML-KEM with very small numbers |
| `vault.py`, `vault.py.lock` | Ten thousand receipts, and a safe for their keys: `uv run --locked vault.py` |
| `watch.py` | How long are certificates still good? `python3.15 watch.py example.org` asks a real server |
| `settings/`, `servers.py` | The files for Caddy and nginx, and a program that tests them with both servers (administrator) |
| `exercises.py` | The answers of the exercises 2, 6, 8, 9, 12 and 13 |
| `seal/` | A Rust crate: closed letters that nobody can misuse (seven tests), and the answer of exercise 11 in `window.rs` |
| `print_key.rs`, `same_key_twice.rs`, `unchecked.rs` | Three programs that the compiler refuses, and the `.out` files say why |
| `test_lock.py` | 31 tests: the examples of the standards, OpenSSL on the other side, and many changed bytes |

The next programs also use the server, the browser and the wire of chapter 4.8. Tell Python where to find them, for
example with `PYTHONPATH=../ch4_8 python3.15 visit.py`:

| With chapter 4.8 | What it shows |
| --- | --- |
| `visit.py` (Chrome) | A real Chrome visits the page of Rides through our own TLS. `visit.py FOLDER` keeps the server open at `https://localhost:8443` |
| `hello.py` (Chrome) | What Chrome offers in its first message |
| `wrong.py` (Chrome, `certutil`) | Seven servers with something wrong, and what Chrome says |
| `trips.py` (wire, administrator) | How many trips every version of TLS needs |
| `tools.sh` | What `openssl` and `curl` say about our server |

Only `vault.py` needs a package, [cryptography](https://pypi.org/project/cryptography/). Its lock file contains the
fingerprint of every file, and no version may be younger than 14 days.

`sudo CHROME=/usr/bin/chromium sh run_all.sh python3.15 /tmp/out /tmp/servers/nginx /tmp/servers/caddy` repeats
everything in about four minutes. The two folders with nginx and Caddy are those of chapter 4.8. The folder `runs/`
holds the four rounds of every program with times, and `runs/ranges.txt` the ranges.

## 4.10 What a server is: `ch4_10/`

A server in Rust that grows from 27 lines to an event loop, a reverse proxy in Python, and tests with the real nginx and
the real Caddy. Begin in the folder `server/` with `cargo run --release --bin rides threads 127.0.0.1:8000`, and open
http://localhost:8000.

**This code is for learning.** It survives difficult visitors, and its tests show this. But it does not speak HTTPS, it
has no polite end, and nobody else has examined it. For real visitors, take nginx, Caddy, Hyper or axum.

The crate `server/` (nine tests) uses two crates of earlier chapters, `letters` of 4.8 and `threads` of 4.5:

| File | What it is |
| --- | --- |
| `src/talk.rs` | One conversation with a visitor, without sockets and clocks |
| `src/blocking.rs` | A thread for each visitor, or a pool |
| `src/kernel.rs`, `src/events.rs`, `src/evented.rs` | `epoll`, an event loop, and the server that runs on it |
| `src/rides.rs` | The application |
| `src/visitor.rs`, `src/load.rs`, `src/tests.rs` | Visitors, many of them, and difficult ones |
| `first`, `second` | The first server for one visitor, and the same for several |
| `rides` | The web server in four designs: `threads`, `pool`, `loop` or `both` |
| `crowd` | Many silent visitors, and a few who ask without a break |
| `curve`, `honest` | How waiting grows with the load, and what a polite test does not see |
| `drip` | A visitor who sends one byte after the other |

| File | What it is |
| --- | --- |
| `in_front.py` | The queue in front of the door |
| `watch.py` | `poll` against `epoll` |
| `contract.py` | One app under two servers: the contract WSGI |
| `front.py`, `houses.py`, `test_front.py` | A reverse proxy, a stage for it, and seven tests |
| `whom.py` | Whose address is it? |
| `app.py`, `restart.py` | An app that ends politely, and four ways to replace it |
| `exercises.py`, `exercise_11.rs`, `exercise_12.patch` | The answers of the exercises 2, 3, 4, 13 and 14, of 11, and of 12 |

All programs that use the server or the client of chapter 4.8 need its folder, for example `PYTHONPATH=../ch4_8
python3.15 houses.py`. These also need the compiled programs of the crate, or the servers of other people:

| Program | What it shows |
| --- | --- |
| `waiting.py FOLDER` | Ana, Ben and somebody without manners visit the first two servers |
| `designs.py FOLDER` | Four designs with ten thousand silent visitors |
| `busy.py FOLDER` | One long calculation, with and without a pool |
| `slow.py FOLDER NGINX` (wire, administrator) | What slow visitors cost, without and with nginx in front |
| `settings/`, `fronts.py NGINX CADDY` (administrator) | The files for nginx and Caddy, and a program that tests them |
| `one_slow.py NGINX` (administrator) | What one slow question does to all others |
| `strict.py FOLDER NGINX CADDY` (administrator) | Six strange letters, and three servers |
| `ask.sh FOLDER` | What `curl` says about our server |

`FOLDER` is the one with the compiled programs, for example `server/target/release`, and `NGINX` and `CADDY` are the two
folders of chapter 4.8. For the solution of exercise 12, run `patch -p0 < ../exercise_12.patch` in the folder `server/`,
and then `cargo test`.

`sudo sh run_all.sh python3.15 /tmp/out /tmp/servers/nginx /tmp/servers/caddy` repeats everything in about half an hour,
and most of this time belongs to `curve`. The folder `runs/` holds the four rounds of every program with times,
`runs/ranges.txt` the ranges, and `runs/ranges_later.txt` those of four more rounds, one hour later.

## 4.11 Data structures and algorithms: `ch4_11/`

A hash table, a tree, a heap, several sorts and a wave through a city, first in Python and then in Rust. Begin with
`python3.15 guess.py`, and think of a number. No program needs a package, and only the tests need pytest.

**This code is for learning.** Its tests compare every structure with a simple one that is slow, but certainly right. In
your own programs, take the structures of the standard library.

| File | What it is |
| --- | --- |
| `game.py` | The scene from the beginning of the chapter: 63,000 things, with a list and with a set |
| `guess.py` | The game with 20 questions. `guess.py 271828` plays it alone |
| `look.py` | How long the word `in` takes, for a list and for a set |
| `hooks.py` | Our hash table, and its ten hooks |
| `search.py` | Finding a place in a sorted shelf |
| `grow.py` | The rooms of a real list, and four rules for growing |
| `inside.py` | Reads hooks and entries from the memory of a real dictionary. It only fits CPython 3.15 |
| `tree.py` | A simple search tree, and how deep it becomes |
| `sorting.py` | Merge sort, and how often Python compares two numbers |
| `soon.py` | A heap |
| `city.py` | A small city as a graph, and the shortest way from Ben to Ana |
| `near.py` | The nearest one of up to 100,000 cars |
| `traps.py` | Six lines that look harmless |
| `surprises.py` | Six broken promises |
| `unlucky.py`, `seeds.py` | Numbers with a pattern, and the secret in a hash |
| `pieces.py` | Sorts a file in pieces |
| `bloom.py` | A list of lost numbers that is very small, and sometimes wrong |
| `full.py` | How many looks a nearly full table needs. The argument is a number for the dice |
| `lru.py`, `count.py`, `exercises.py` | The answers of the exercises 9 and 15, and of 1, 3, 5 and 11 to 14 |
| `changes.rs` | A program that the compiler refuses, and `changes.out` says why |
| `test_structures.py` | 21 tests of all these structures |

The crate `structures/` (seven tests) needs no other crate, and contains no `unsafe`:

| File | What it is |
| --- | --- |
| `src/table.rs` | A small Swiss table, with groups of eight hooks |
| `src/tree.rs` | A B-tree. A number in its type says how many keys a node may hold |
| `src/sort.rs` | Four ways to sort: insertion, merge, quick and counting |
| `src/graph.rs` | A city with numbers instead of pointers, and the wave |
| `src/dice.rs` | Random numbers that are the same in every run |
| `find` | How long it takes to find one thing among up to ten million |
| `small` | How many things must there be, until a hash table is quicker than a look at everything? |
| `costs` | Four wishes, and five structures |
| `sorts` | Our sorts, and those of the standard library |
| `wide` | B-trees with narrow and with wide nodes |
| `streets` | The same city twice, with other numbers for its crossings |
| `pause` | The slowest one of twenty million steps |

`sh run_all.sh python3.15 /tmp/out` repeats everything in about ten minutes. The folder `runs/` holds the four rounds of
every program with times, and `runs/ranges.txt` the ranges.

## 4.12 Algorithmic problem solving: `ch4_12/`

Which rides should a driver accept to earn the most? Which way is the quickest? And what do you do if nobody knows a
quick method? The five ideas of the chapter, first in Python and then in Rust. Choose three of the seven rides yourself,
and then begin with `python3.15 evening.py`. No program needs a package, and only the tests need pytest.

**This code is for learning.** Its tests let every quick program play against a slow one that is certainly right. For
real maps and real tours, take the libraries and solvers that the chapter names.

| File | What it is |
| --- | --- |
| `evening.py` | The seven rides of Friday evening: brute force, three rules, a memory and a table |
| `rules.py` | How good the three rules are on 10,000 evenings, and coins for which the largest one first is wrong |
| `limits.py` | How large may n be, if we want to wait for one second? |
| `folders.py` | How much a folder weighs, with calls and with a pile |
| `multiply.py` | Large numbers with three multiplications instead of four |
| `typo.py` | Did you mean "Rua Augusta"? |
| `way.py` | The city of 4.11 with slow and quick streets, and the quickest way |
| `tasks.py` | What must be done before what, and who waits in a circle? |
| `patterns.py` | A window that slides, sums in advance, a search for the answer, and times that overlap |
| `cars.py` | The question of the interview: how many cars were on the road at the same time? |
| `match.py` | Names and patterns, and why one pattern can need hours |
| `tour.py` | The shortest tour to nine people, and a good one |
| `hills.py` | An electric car that gains energy when it goes downhill |
| `deep.py` | A million calls in each other, and a letter with 20,000 brackets |
| `together.py` | Ten people and ten cars: one by one, or all together? |
| `exercises.py` | The answers of the exercises 1, 3 to 10 and 15 |
| `memory.rs` | A program that the compiler refuses, and `memory.out` says why |
| `test_solving.py` | 78 tests |

The crate `ways/` (five tests) needs no other crate, and contains no `unsafe`:

| File | What it is |
| --- | --- |
| `src/city.rs` | A large city, in which every crossing is a number |
| `src/search.rs` | Four searches for the quickest way: Dijkstra, from both sides, and A\* with two kinds of estimates |
| `src/evening.rs` | The evening with a memory and with a table |
| `src/typo.rs` | The distance between two words, with a single row |
| `src/tour.rs` | Tours: every order, turning back early, a memory, always the nearest, and improving |
| `src/dice.rs` | Random numbers that are the same in every run |
| `roads` | A hundred ways through a city with a million crossings |
| `maps` | Draws at which crossings the four searches have looked |
| `hasty` | An estimate that is a little too large |
| `tours` | How long the best tour takes, and what a good one loses |
| `typos` | One word against up to a million streets |
| `deep` | A million boxes in each other, and a call that nobody has written |

`sh run_all.sh python3.15 /tmp/out` repeats everything in about five minutes. The folder `runs/` holds the four rounds of
every program with times, and `runs/ranges.txt` the ranges.

## Versions

Python 3.15.2 and Rust 1.100.1 on Linux (Ubuntu 24.04), on a virtual machine with two cores (Intel Xeon, 2.30 GHz). The
practice machine of 4.4 has Ubuntu 26.04.1 with bash 5.3, OpenSSH 10.2, apt 3.2 and Python 3.14. The outputs of 4.6 come
from Linux 6.18 with ping (iputils 20240117), traceroute 2.1.5, tcpdump 4.99.4, netcat-openbsd 1.226 and `ss` of
iproute2 6.1, those of 4.7 also from dig 9.18.39 and strace 6.8, and those of 4.8 to 4.10 from Chrome 153, nginx 1.30.9,
Caddy 2.11.9, curl 8.5.0, OpenSSL 3.0.13 on the command line and OpenSSL 3.5.10 in Python. Only `vault.py` of 4.9 needs
a package, `cryptography` 51.0.1. The tests need pytest, and two measurements need NumPy. The Python files pass `ruff
format`, `ruff check` and `mypy --strict`, the Rust files pass `cargo fmt` and `cargo clippy`, and the scripts of 4.4
pass ShellCheck 0.11. Only `backup_bad.sh`, `compress_bad.sh` and `confirm_bad.py` do not, and this is their purpose.
