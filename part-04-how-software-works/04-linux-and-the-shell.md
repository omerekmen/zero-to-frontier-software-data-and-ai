# 4.4 Linux and the shell

[Contents](../README.md) · [Part IV](README.md) · [← 4.3 Operating systems](03-operating-systems.md) · [4.5 Concurrency →](05-concurrency.md) · [Code](code/)

It is Wednesday evening, and something is wrong with Rides. Customers write that they cannot pay. The server stands in a data centre, two thousand kilometres away. It has no screen, no mouse and no windows. What it has is a line on which you can type. Almost everything that runs the internet stands behind such a line, and this chapter teaches you to use it. You will find your way through a strange machine, put questions to a log of 20,000 lines, and catch somebody who has tried 812 passwords. You will give files the right owners, end programs politely, and watch a backup script destroy what it should protect. You will build a package and attack it, open the door to a second machine, and write a small tool in Rust that works together with programs whose names are fifty years old.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea, finding your way | Move around on a Linux machine, read, copy and delete files, and get help |
| L2 | + Formal setup, the worked example, code | Answer questions with pipes, set rights, control programs, and write a first script |
| L3 | + How it works inside, in practice, Rust, guarantees and limits | Write scripts that fail safely, judge packages, work on other machines over SSH, and build tools that fit into a pipe |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [0.9 Your Workstation](../part-00-orientation/09-your-workstation.md) | A terminal, and Docker for the practice machine | L1 |
| [4.3 Operating systems](03-operating-systems.md) | Processes, signals, exit statuses, pipes | L2 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |

### A machine to practise on

This chapter is learned with the fingers, and mistakes are part of it. So take a Linux on which nothing can go wrong. The folder `ch4_4` of the code describes one, an Ubuntu 26.04 in a container (chapter [0.9](../part-00-orientation/09-your-workstation.md)). Build it once, and start it as often as you like:

```bash
docker build --tag linux-box .
docker run --rm -it --hostname rides linux-box
```

All sessions of this chapter were typed there. When you leave the machine with `exit`, it disappears, and every mistake disappears with it. The Linux of WSL and the terminal of a Mac work as well. There, `python3 make_log.py > rides.log` writes the log of this chapter, and the layer “In practice” says where a Mac differs. In the listings, lines with `$` are typed, and all others are answers. Times are ranges over four runs, on a virtual machine with two cores.

## [L1] The big idea

Chapter [4.3](03-operating-systems.md) was about the **kernel**, the program that shares the machine among all others. A kernel alone is of no use to anybody. **Linux**, as you will meet it, is this kernel together with thousands of other programs, which a team collects, tests and keeps up to date. Such a collection is called a **distribution**. Ubuntu, Debian, Fedora and Alpine are well-known ones. Most servers on the internet run one of them, and so does nearly every container. The kernel alone also runs in every Android phone.

You talk to such a machine through two programs. The **terminal** is a window that shows text. The **shell** works inside it. It prints a few characters, the **prompt**, and reads a line from you. Then it starts the program that you have named, waits for its end, and prints the prompt again. On Linux, the shell is usually **bash**, and on a Mac it is **zsh**. For this chapter, the two are almost the same.

A line has three parts:

```text
head        -n 3        /srv/rides/rides.log
program     option      argument
```

The first word names the program. A word that begins with a minus is an **option**: it changes how the program works. All other words are **arguments**: they say what it works on. So this line means: show the first three lines of this file. Many options have a short form with one letter, such as `-n 3`, and a long form with a word, such as `--lines 3`. The short one is quicker to type, and the long one is easier to read a year later.

Why do people still type, when everybody else clicks?

- **A line can be repeated.** You can save it, send it to a colleague, keep it in Git, and let a computer run it every night. Nobody can do this with twelve clicks.
- **Lines can be combined.** Small programs hand their results to each other. Together they answer questions that no designer of a window has foreseen.
- **A line travels well.** A few letters reach a server on another continent as easily as the computer on your desk.
- **Others can type, too.** Scripts, build systems, and AI agents such as Claude Code work by writing such lines and reading the answers (chapter [5.13](../part-05-software-design-and-construction/13-ai-assisted-software-development.md)).

A window shows you what is possible. A command line expects that you know it, and this is its price. The next section pays the first part.

## [L1] Finding your way

Windows gives every disk a letter of its own. Linux has only one tree. Every disk, every folder and every file hangs on a single root, and its name is `/`.

![The path /srv/rides/rides.log leads through one single tree. The tree of the practice machine · some of its folders, and what belongs into them](images/04-1-the-path-srv-rides-rides-log.png)

*The tree of the practice machine · some of its folders, and what belongs into them*

A **path** is the way to a file. An absolute path begins at the root, such as `/srv/rides/rides.log`, and means the same file wherever you are. A relative path begins where you are standing, such as `rides.log`. Three signs make the ways shorter: `.` is here, `..` is one level up, and `~` is your home. Now look around:

```text
$ pwd
/home/ada
$ ls -l /srv/rides
total 988
-rw-r----- 1 ada rides      28 Dec 23  2026 keys.env
-rw-r--r-- 1 ada rides      42 Dec 23  2026 prices.csv
-rw-r--r-- 1 ada rides 1002896 Dec 23  2026 rides.log
$ cd /srv/rides
$ head -n 3 rides.log
2026-12-23T17:00:59 192.0.2.165 GET /price 200 13
2026-12-23T17:01:46 198.51.100.15 GET /price 200 8
2026-12-23T17:01:57 203.0.113.166 GET /price 200 6
```

`pwd` says where you are, `ls -l` lists what is there, and `cd` goes somewhere else. `head` shows the first lines of a file. Now change something:

```text
$ cd
$ mkdir evening
$ cp /srv/rides/prices.csv evening/
$ cd evening
$ ls
prices.csv
$ mv prices.csv old-prices.csv
$ cat old-prices.csv
Lisbon,325,95
Madrid,350,110
Porto,300,90
$ rm old-prices.csv
$ ls
$ cd ..
$ rmdir evening
```

Without a path, `cd` brings you home. Most commands say nothing when all is well. You will be glad about this habit as soon as you connect programs with each other. But notice what else nobody has said. `cp` and `mv` replace an existing file without a question. `rm` deletes at once, and there is no bin from which you could take the file back. So look before you delete: write the line with `ls` in the place of `rm`, read the names, and only then run it with `rm`.

### The first twenty commands

| You want to | You type | Good to know |
| --- | --- | --- |
| Know where you are | `pwd` |  |
| See what is there | `ls`, `ls -l`, `ls -a` | `-l` shows details, `-a` also the hidden names that begin with a dot |
| Go somewhere | `cd /srv/rides`, `cd ..`, `cd -` | `cd -` goes back to where you were before |
| Read a file | `less rides.log` | The space bar turns the page, `/` searches, `q` leaves |
| Print a short file | `cat prices.csv` |  |
| See the beginning or the end | `head -n 3 rides.log`, `tail -f rides.log` | `-f` waits, and shows every new line as it comes |
| Learn what a file holds | `file photo` | It looks at the content, not at the name |
| Make a folder, or an empty file | `mkdir evening`, `touch notes.txt` | `mkdir -p a/b/c` makes all three folders |
| Write a text | `nano notes.txt` | Ctrl-O saves, Ctrl-X leaves |
| Copy | `cp old new`, `cp -r folder other` | `-r` takes along what is inside, `-i` asks before it replaces |
| Move or rename | `mv old new` | One command for both (chapter [4.3](03-operating-systems.md) shows why) |
| Delete | `rm file`, `rm -r folder`, `rmdir folder` | `rmdir` accepts only an empty folder, so it is the safe one |
| Find a file by its name | `find . -name '*.csv'` |  |
| Find a word in many files | `grep -r 'payment' .` |  |
| See what you have typed | `history` |  |
| Get help | `ls --help`, `man ls` | `man` has a page for almost every command |
| Leave | `exit` |  |

### Keys that save your day

| Key | What it does |
| --- | --- |
| Tab | Completes a name. Twice, it shows everything that fits |
| Arrow up, Ctrl-R | Brings back the last line; searches all earlier lines |
| Ctrl-C | Ends the program that is running |
| Ctrl-D | Says “nothing more comes”. In an empty line, it leaves the shell |
| `q` | Leaves `less` and `man` |
| Esc, then `:q!` and Enter | Leaves vim, an editor in which everybody lands one day |

The most useful of them is Tab. It saves typing, and it saves mistakes, because the shell completes only names that exist.

## [L2] Formal setup

| Term | Meaning |
| --- | --- |
| Standard input, output and error | The three files that every program finds open. From 0 it reads, to 1 it writes its results, and to 2 its messages |
| Redirection | The shell puts another file in the place of one of these three |
| Pipe | Connects the output of one program with the input of the next (chapter [4.3](03-operating-systems.md)) |
| Exit status | The last word of a program. 0 means success, and every other number a problem (chapter [4.2](02-how-a-computer-runs-a-program.md)) |
| Variable | A name for a piece of text. After `city=Lisbon`, the shell replaces `$city` by the text |
| Environment | The variables that a program inherits from its parent |
| `PATH` | The variable with the folders in which the shell looks for programs |
| User, group | Every process runs for one user. Every file belongs to one user and one group |
| root | The administrator, who is user number 0. The rights of a file do not stop root |
| Mode | The nine rights of a file: three for its user, three for its group, three for all others |
| Signal | A short message to a process, such as “please end” (chapter [4.3](03-operating-systems.md)) |
| Script | A text file with lines for the shell |
| Package | A program with its files, a description, and a list of what it needs |
| Key pair | Two halves of a key. The private one stays secret, and everybody may know the public one |

These signs connect programs with files and with each other:

| You write | What happens |
| --- | --- |
| `a > file` | The results of `a` go into the file. What was in it before is gone |
| `a >> file` | The results are added at the end of the file |
| `a < file` | `a` reads from the file |
| `a 2> file` | The messages of `a` go into the file |
| `a > file 2>&1` | Results and messages go into the same file |
| `a \| b` | A pipe: `b` reads what `a` writes |
| `a && b` | `b` runs only if `a` had success |
| `a \|\| b` | `b` runs only if `a` had none |
| `a &` | `a` runs in the background, and the prompt comes back at once |
| `$(a)` | The results of `a` become a part of the line |

Why are there two ways out, one for results and one for messages? Because you often want to store the first and still see the second:

```text
$ ls prices.csv not-there > found.txt 2> messages.txt
$ cat messages.txt
ls: cannot access 'not-there': No such file or directory
$ ls prices.csv not-there 2>&1 > found.txt
ls: cannot access 'not-there': No such file or directory
```

The last line shows that the order matters. The shell reads the signs from left to right. `2>&1` means “send the messages to where the results go now”, and at that moment this was still the screen.

## [L2] Worked example by hand

From which address do most of the failed logins come? Here are eight lines like those in the log, a little shorter:

```text
18:20:01 203.0.113.9   GET  /price 200
18:20:02 198.51.100.23 POST /login 401
18:20:04 192.0.2.140   POST /login 401
18:20:05 198.51.100.23 POST /login 401
18:20:06 203.0.113.9   POST /rides 201
18:20:07 198.51.100.23 POST /login 401
18:20:09 192.0.2.77    POST /login 200
18:20:10 192.0.2.140   POST /login 401
```

The number at the end is the status of the answer, and 401 means that the password was wrong (chapter [4.8](08-http-and-the-web.md)). No program knows our question. But small programs can find the answer together. Follow the lines from one to the next:

| `grep 401` keeps some lines | `cut` keeps the address | `sort` puts them in order | `uniq -c` counts equal neighbours | `sort -rn` puts the largest number first |
| --- | --- | --- | --- | --- |
| 18:20:02 … | 198.51.100.23 | 192.0.2.140 | 2 192.0.2.140 | 3 198.51.100.23 |
| 18:20:04 … | 192.0.2.140 | 192.0.2.140 | 3 198.51.100.23 | 2 192.0.2.140 |
| 18:20:05 … | 198.51.100.23 | 198.51.100.23 |  |  |
| 18:20:07 … | 198.51.100.23 | 198.51.100.23 |  |  |
| 18:20:10 … | 192.0.2.140 | 198.51.100.23 |  |  |

At the end, `head -n 1` takes the first line: three failed logins came from 198.51.100.23.

The first `sort` looks superfluous, but it is not. `uniq` compares every line only with its neighbour. Without `sort`, it would count 1, 1, 2 and 1, and the answer would be wrong. Forgetting it is the most common mistake in such a line.

Now the same question goes to the whole evening:

![Six small programs turn 20,000 lines into an answer. The way of one question through the log · what comes out of every program, and one line of it](images/04-2-six-small-programs-turn-20-000.png)

*The way of one question through the log · what comes out of every program, and one line of it*

Every program does one small thing, and knows nothing about the others. They all run at the same moment, and each of them takes its lines from the one before. In 1973, Doug McIlroy convinced his colleagues to build this into Unix. His advice has not aged: write programs that do one thing well, that work together, and that read and write plain text.

## [L2] Code: questions to a log

### What has happened?

Back to Wednesday evening. The server has written down every request: time, address, method, page, status and milliseconds. The file `rides.log` holds 20,000 of them. (A program, `make_log.py`, has invented this evening, so you can play it again.) Three questions give a first picture:

```text
$ wc -l rides.log
20000 rides.log

$ # Which answers did the server give, and how often?
$ cut -d ' ' -f 5 rides.log | sort | uniq -c
  16987 200
   1904 201
    888 401
    174 404
     47 500

$ # In which minutes did it answer with an error?
$ grep ' 500 ' rides.log | cut -c 12-16 | uniq -c
     14 19:31
     13 19:32
     20 19:33
```

`cut -d ' ' -f 5` cuts at every space and keeps the fifth field. `cut -c 12-16` keeps the letters 12 to 16 of every line, and there stands the minute. A status of 500 means that the server itself has failed. So this is why customers could not pay: something was broken for three minutes. The last question needs no `sort`, because a log is already in the order of time.

But 888 wrong passwords in one evening are another matter:

```text
$ # Who fails to log in?
$ grep ' /login 401 ' rides.log | cut -d ' ' -f 2 | sort | uniq -c | sort -rn | head -n 3
    812 198.51.100.23
      3 192.0.2.140
      2 203.0.113.53

$ # Did the first one find a password in the end, and what came next?
$ grep -F ' 198.51.100.23 ' rides.log | tail -n 5
2026-12-23T18:47:08 198.51.100.23 POST /login 401 65
2026-12-23T18:47:11 198.51.100.23 POST /login 200 63
2026-12-23T18:47:18 198.51.100.23 GET /rides 200 20
2026-12-23T18:47:25 198.51.100.23 GET /rides 200 20
2026-12-23T18:47:32 198.51.100.23 GET /pay 200 20
```

Somebody at 198.51.100.23 has tried one password after the other, 812 times. At 18:47:11, the status changes from 401 to 200. The door is open, and the visitor looks at the rides and at the payments. Now this is no longer a question about computers. Ada locks the account, and tells the person to whom it belongs. And the server needs a rule that ends such a visit after ten attempts, not after 812 (chapter 6.10).

### Patterns

`grep` looks for a pattern, and in a pattern some letters have a special meaning. This little language is called **regular expressions**, and you will meet it in every programming language:

| Sign | It stands for |
| --- | --- |
| `.` | Any letter |
| `[0-9]` | One digit |
| `*` | What stands before it, as often as you like, or not at all |
| `^` and `$` | The beginning and the end of the line |

So `grep '198.51.100.23'` finds more than you want: also 198.51.100.230, and in theory even 198x51x100x23. The option `-F` switches the special meanings off, and the spaces on both sides make sure that the address ends there. Look at some of the lines that you have found before you trust their number.

### Calculate with awk

Which page is slow? This question needs arithmetic, and `awk` can do it:

```text
$ # Which page is slow?
$ awk '{ sum[$4] += $6; n[$4]++ } END { for (p in n) print sum[p] / n[p], n[p], p }' rides.log | sort -rn
172.653 3847 /drivers
98.2755 392 /pay
62.0981 1580 /login
30.7961 2531 /rides
9.63063 5791 /price
4.35866 5685 /
1.18391 174 /robots.txt
```

`awk` reads one line after the other, and cuts each of them into fields. `$4` is the page, and `$6` holds the milliseconds. For every line, it does what stands in the first braces. What stands behind `END` is done once, after the last line. `sum` and `n` are tables, like the dictionaries of Python. The answer: the page with the drivers takes 173 ms on average, eighteen times as long as a price. Chapter [4.11](11-data-structures-and-algorithms.md) finds a better way to look for a driver.

### Twelve small programs

| Program | What it does | For example |
| --- | --- | --- |
| `grep` | Keeps the lines that fit | `grep -c 'POST /rides 201' rides.log` counts them: 1519 |
| `cut` | Keeps some fields | `cut -d , -f 1 prices.csv` |
| `sort` | Puts lines in order | `sort -k 6,6 -rn rides.log`: the slowest answers first |
| `uniq` | Joins equal neighbours | `uniq -c` |
| `awk` | Calculates with fields | See above |
| `sed` | Replaces text | `sed 's/Porto/Faro/' prices.csv` |
| `tr` | Exchanges letters | `tr ',' ' ' < prices.csv` |
| `tee` | Writes a copy into a file, in the middle of a pipe | `cut -d , -f 2 prices.csv \| tee fares.txt \| sort -n` |
| `find` | Finds files by name, size or age, and can do something with them | `find . -name '*.csv' -exec wc -l {} +` |
| `xargs` | Makes arguments out of lines | `cut -d , -f 1 prices.csv \| xargs mkdir`: a folder for every city |
| `diff` | Shows what differs between two files | `diff old.csv new.csv` |
| `jq` | Reads JSON, the format of most APIs | `jq '.cents / 100' ride.json` |

Some of them have younger relatives, written in Rust: `rg` (ripgrep) for `grep`, and `fd` for `find`. They are quicker and easier to use. But learn the old ones first, because only they are waiting for you on every server.

## [L2] Code: files and rights

The file `keys.env` holds the key with which the server of Rides takes money from credit cards. Who may read it? `ls -l` answers in ten letters:

![Ten letters say who may do what with a file. One line of ls -l, taken apart · the file that holds the payment key of Rides](images/04-3-ten-letters-say-who-may-do.png)

*One line of ls -l, taken apart · the file that holds the payment key of Rides*

Linux asks three questions, one after the other. Does the process run for the user to whom the file belongs? Then the first three letters count. If not, does it run for a member of the group? Then the next three count. For everybody else, the last three. Three digits say the same in a shorter way. `r` counts 4, `w` counts 2 and `x` counts 1, so `rw-` is 6, and this file has the mode 640.

Ada belongs to the group `rides`. Ben is new, and does not:

```text
$ id
uid=1001(ada) gid=1002(ada) groups=1002(ada),27(sudo),1001(rides)
$ sudo -u ben id
uid=1002(ben) gid=1003(ben) groups=1003(ben)
$ sudo -u ben cat prices.csv
Lisbon,325,95
Madrid,350,110
Porto,300,90
$ sudo -u ben cat keys.env
cat: keys.env: Permission denied

$ # Ben belongs to the team now.
$ sudo usermod --append --groups rides ben
$ sudo -u ben cat keys.env
PAYMENT_KEY=only-an-example
$ echo 'nothing' | sudo -u ben tee keys.env
keys.env: Permission denied (os error 13)
nothing
```

With `sudo -u ben`, Ada runs a program for Ben, and so we see the machine with his eyes. As a member of the group, he can read the key, but he cannot change it. (When Ben works himself, he must log in again before a new group counts.) The program `tee` writes what it reads into a file. The L3 layer explains why a simple `>` would not do here.

### Never 777

“Permission denied” is an annoying message, and there is a quick way to make it disappear:

```text
$ # He leaves the team again, and somebody chooses the fast way.
$ sudo gpasswd --delete ben rides
Removing user ben from group rides
$ chmod 777 keys.env
$ ls -l keys.env
-rwxrwxrwx 1 ada rides 28 Dec 23  2026 keys.env
$ echo 'nothing' | sudo -u ben tee keys.env
nothing
$ cat keys.env
nothing
$ chmod 640 keys.env
```

`chmod` changes the mode, and 777 allows everything to everybody. Now every program of every user can read the key, and can also destroy it, as Ben has just done. So do not ask how the message goes away. Ask who has to do what, and allow exactly this. The idea is called **least privilege**, and it returns in every part of this series.

| Mode | Letters | Typical for |
| --- | --- | --- |
| 644 | `rw-r--r--` | An ordinary file: one writes, everybody reads |
| 640 | `rw-r-----` | Settings and logs that only the team may read |
| 600 | `rw-------` | Passwords and private keys |
| 755 | `rwxr-xr-x` | Programs, scripts and ordinary folders |
| 750 | `rwxr-x---` | A folder for the team |
| 700 | `rwx------` | A folder only for you |

`chown` changes the owner: `sudo chown ada:rides keys.env` gives the file to the user `ada` and the group `rides`.

### Folders are different

For a folder, the three letters mean something else. With `r`, you may list the names in it. With `w`, you may create and delete names. With `x`, you may pass through it to the files inside. This leads to surprises:

```text
$ # The administrator puts a file into Ada's own folder. Only root may read it.
$ sudo install --mode 600 /srv/rides/keys.env /home/ada/of-root
$ ls -l of-root
-rw------- 1 root root 28 Dec 23 16:50 of-root
$ cat of-root
cat: of-root: Permission denied
$ rm --force of-root
$ ls
```

Ada may not read the file, and yet she can delete it. The reason is in chapter [4.3](03-operating-systems.md): to delete means to remove a name from a folder, and this folder is hers. In `/tmp`, where everybody may write, this would be dangerous:

```text
$ ls -ld /home/ada /srv/rides /tmp
drwxr-x--- 1 ada  ada   4096 Dec 23 16:50 /home/ada
drwxr-xr-x 2 ada  rides 4096 Dec 23 16:50 /srv/rides
drwxrwxrwt 1 root root  4096 Dec 23 16:50 /tmp
$ sudo -u ben touch /tmp/of-ben
$ rm --force /tmp/of-ben
rm: cannot remove '/tmp/of-ben': Operation not permitted
```

The letter `t` at the end is the **sticky bit**. It makes sure that people in a shared folder can delete only their own files.

### The one who may do everything

For root, none of these rights count. This is necessary, because somebody must install programs and create users. And it is dangerous, because a mistake of root hits the whole machine. So nobody works as root all day. Ada works as Ada, and writes `sudo` in front of the one line that needs more. `sudo` asks for her password, runs this line as root, and writes down who has done it. (On the practice machine it does not ask.)

Programs follow the same rule. Every service gets a user of its own, who can read the files of this service and no others. If somebody breaks into it, the damage ends there.

## [L2] Code: programs and signals

### In front and behind

A program that you start runs in the foreground. The shell waits for its end, and your keys belong to the program. But you can always take the shell back. The program `sleep` does nothing for a number of seconds, so it is a good patient:

```text
$ sleep 300
^C
$ echo $?
130

$ sleep 300
^Z
[1]+  Stopped                    sleep 300
$ jobs
[1]+  Stopped                    sleep 300
$ bg
[1]+ sleep 300 &
$ ps -o pid,stat,args
    PID STAT COMMAND
      8 Ss   bash --noprofile --norc --noediting -i
     10 S    sleep 300
     11 R+   ps -o pid,stat,args
$ kill %1
$ wait %1
[1]+  Terminated                 sleep 300
$ echo $?
143
```

- **Ctrl-C** ends the program.
- **Ctrl-Z** only stops it. `bg` lets it go on in the background, and `fg` brings it back to the front. If you know that a program takes long, write `&` at the end of the line.
- **`ps`** shows processes with their numbers and states (chapter [4.3](03-operating-systems.md)). `ps aux` shows all of them, and `top` shows the busiest ones, again and again.
- **`kill`** sends a message to a process: to `%1`, the first job of this shell, or to a number that `ps` has shown.

The keys and `kill` do the same thing: they send a **signal**. The variable `$?` holds the exit status of the last program. When a signal has ended it, the status is 128 plus the number of the signal, so 130 after Ctrl-C and 143 after `kill`.

| Signal | Number | Who sends it | What it says |
| --- | --- | --- | --- |
| INT | 2 | Ctrl-C | Stop what you are doing |
| TERM | 15 | `kill`, and the system before it shuts down | Please end |
| KILL | 9 | `kill -KILL`, and the kernel when the memory is used up | Nothing. The program is ended at once, and cannot refuse |
| HUP | 1 | The terminal, when its window closes | Your window is gone. Many services take it as “read your settings again” |
| PIPE | 13 | The kernel | Nobody reads any more what you write |
| TSTP, CONT | 20, 18 | Ctrl-Z; `bg` and `fg` | Make a pause; go on |

### First ask, then force

Why not always take the strongest signal? The script `worker.sh` works with a file of its own, and promises to take it away at the end:

```bash
notes=$(mktemp work/notes-XXXX)
trap 'rm "$notes"; echo "worker: cleaned up"' EXIT
```

`mktemp` creates a file with a new name, and `trap` says what must be done before the script ends. Now end it in two ways:

```text
$ # A program that cleans up when somebody asks it to end.
$ /course/worker.sh &
[1] 12
$ sleep 0.5
$ ls work
notes-p6IS
$ kill %1
$ sleep 0.5
worker: cleaned up
[1]+  Terminated                 /course/worker.sh
$ ls work

$ # The same program, killed without a warning.
$ /course/worker.sh &
[1] 21
$ sleep 0.5
$ kill -KILL %1
$ sleep 0.5
[1]+  Killed                     /course/worker.sh
$ ls work
notes-Ht3X
```

After TERM, the worker has cleaned up. After KILL, its file is still there. A real server would leave more behind: half a file, a lock that nobody opens, and customers without an answer. So the order is always the same. First TERM, then a few seconds of patience, and KILL only when nothing else helps.

### When the window closes

You have started a long backup on a server, and your laptop loses the connection. What happens to the backup? The program `closed.py` opens a window, starts three programs in it, and closes the window again:

```text
The window is open
   sleep 1001
   sleep 1002
   sleep 1003
The window is closed
   sleep 1002
   sleep 1003
```

When a window closes, its shell gets the signal HUP and passes it on to its programs. The first one was started with `&`, and it is gone: the background does not protect it. The second one was started with `nohup`, which makes it deaf for this signal. The third one runs in **tmux**, a terminal that lives on the server itself. This is the best way for long work. Start `tmux`, start your program in it, and leave with Ctrl-B and then D. Tomorrow, `tmux attach` brings the same window back, with everything that was printed in the meantime.

For a program that must always run, such as the server of Rides, neither way is right. It belongs to **systemd**, which starts it together with the machine, and again after a crash (chapter 9.2).

## [L2] Code: your first script

Every evening, Ada puts the same questions to the log. So she writes them into a file, and calls it `evening.sh`:

```bash
#!/usr/bin/env bash
# Tells how the evening went. Usage: evening.sh LOG
log=$1
if [[ ! -r $log ]]; then
    echo "evening.sh: cannot read '$log'" >&2
    exit 1
fi

echo "requests: $(wc -l < "$log")"
echo "errors:   $(grep -c ' 500 ' "$log")"
for hour in 17 18 19 20; do
    echo "$hour:00     $(grep -c "T$hour:" "$log")"
done
```

- **The first line** tells the kernel which program can read this file: here, the bash that `env` finds in the `PATH`.
- **`$1`** is the first argument, `$2` the second one, and `"$@"` stands for all of them.
- **`[[ … ]]`** asks a question. `-r` means “is there a file that I may read?”, and the `!` turns the answer round. In the same way, `-f` asks for a file, `-d` for a folder, and `=` compares two texts.
- **`$(…)`** puts the results of a command into the text.
- **`for`** repeats the lines up to `done`, once for every word of the list.

Before a text can run like a program, it needs the right `x`. And because the shell looks for programs only in the folders of `PATH`, you have to say where this one is: `./` means here.

```text
$ ./evening.sh
bash: ./evening.sh: Permission denied
$ echo $?
126
$ chmod u+x evening.sh
$ ./evening.sh /srv/rides/rides.log
requests: 20000
errors:   47
17:00     2626
18:00     8659
19:00     6453
20:00     2262
$ echo $?
0
$ ./evening.sh morning.log
evening.sh: cannot read 'morning.log'
$ echo $?
1
```

Look at the last lines. The script notices that something is missing. It says so in the stream for messages, which is the meaning of `>&2`. And it ends with a status that is not 0. With these three habits, others can build on your script, because their `&&`, their tests and their alarms understand it. A script that prints an error and then ends with 0 is a liar.

Who starts it every evening? Not Ada. In the table of the program **cron**, one line such as `5 21 * * * /usr/local/bin/evening.sh /srv/rides/rides.log` is enough. The numbers mean minute 5 and hour 21, and the three stars mean every day. Newer systems also offer the timers of systemd (chapter 9.2).

## [L3] How it works inside: what the shell does with a line

It looks as if a program would read the line that you type. It does not. First the shell works on the line, in seven steps, and the program gets only the result:

![The program never sees the line that you have typed. The seven steps of the shell · the third one breaks more scripts than all others together](images/04-4-the-program-never-sees-the-line.png)

*The seven steps of the shell · the third one breaks more scripts than all others together*

The little program `args.py` prints what has arrived, with a pair of brackets around every word:

```text
$ file='my dog.jpg'
$ args old   photos
2 [old] [photos]
$ args 'old   photos'
1 [old   photos]
$ args *.jpg
3 [lisbon.jpg] [my dog.jpg] [porto.jpg]
$ args '*.jpg'
1 [*.jpg]
$ args *.png
1 [*.png]
$ args $file
2 [my] [dog.jpg]
$ args "$file"
1 [my dog.jpg]
$ args '$file'
1 [$file]
$ args $HOME ~ $(date +%Y)
3 [/home/ada] [/home/ada] [2026]
$ args {1..3}.txt
3 [1.txt] [2.txt] [3.txt]
```

So `ls`, `cp` and `rm` know nothing about the star. The shell writes the names into the line, and the programs find a list. This is why patterns work with every program, also with the one that you write tomorrow. If no name fits, the pattern stays as it is.

### Put every variable into quotes

The third step is the dangerous one. When the text in a variable contains a space, the shell makes two words of it:

```text
$ cp $file copy.jpg
cp: target 'copy.jpg': No such file or directory
$ cp "$file" copy.jpg
```

Double quotes keep a text together, and variables in it still work. Single quotes keep it together and leave everything as it is, also a `$`. So there is a simple rule: always write `"$file"`, even if you are sure that there is no space. One day, there will be one.

### A name that looks like an option

A file may have almost any name, for example `-l`:

```text
$ touch -- -l
$ ls *
-rw-r--r-- 1 ada ada 0 Dec 23 16:50  copy.jpg
-rw-r--r-- 1 ada ada 0 Dec 23 16:50  lisbon.jpg
-rw-r--r-- 1 ada ada 0 Dec 23 16:50 'my dog.jpg'
-rw-r--r-- 1 ada ada 0 Dec 23 16:50  porto.jpg
$ ls -- *
 -l   copy.jpg   lisbon.jpg  'my dog.jpg'   porto.jpg
```

The shell has put the name `-l` into the line, and `ls` has taken it for an option. Now imagine a file called `-rf` in a folder in which you type `rm *`. The sign `--` protects you: it says that no more options follow. So does `./*`, because then every name begins with `./`.

### What a child inherits

The shell starts every program as a child of its own process (chapter [4.3](03-operating-systems.md)). The child gets a copy of the variables that were exported, and nothing ever comes back:

```text
$ city=Lisbon
$ bash -c 'echo "The child sees: $city"'
The child sees:
$ export city
$ bash -c 'echo "The child sees: $city"; city=Porto'
The child sees: Lisbon
$ echo "$city"
Lisbon
```

This solves three riddles:

- **`cd` is a part of the shell.** If it were a program, it would change its own folder, end, and leave you where you were.
- **A script cannot change your shell.** If you want this, for example for a file with settings, write `source settings.sh`. Then your shell reads the lines itself.
- **The parts of a pipe are children, too.** In the first loop below, a child counts to 3, and its parent still sees 0. With `<`, the loop stays in the shell.

```text
$ count=0
$ cat /srv/rides/prices.csv | while read -r line; do count=$((count + 1)); done
$ echo "$count"
0
$ while read -r line; do count=$((count + 1)); done < /srv/rides/prices.csv
$ echo "$count"
3
```

### Who opens the file?

The shell does, in step five, before the program starts. This has two consequences that surprise almost everybody once:

```text
$ printf 'Porto\nLisbon\nMadrid\n' > cities.txt
$ sort cities.txt > cities.txt
$ wc -l cities.txt
0 cities.txt

$ # Who opens the file?
$ sudo echo 'blocked' > /etc/rides.conf
bash: /etc/rides.conf: Permission denied
$ echo 'blocked' | sudo tee /etc/rides.conf
blocked
```

In the first case, the shell has emptied the file before `sort` could read it. `sort --output cities.txt cities.txt` is the right way, because then `sort` opens the file itself, at the end. In the second case, `sudo` gives the rights of root to `echo`. But the file is opened by your own shell, which has no such rights. `tee` opens the file itself, and here it runs as root.

### Where does the program come from?

In step six, the shell first looks among its own commands. Then it goes through the folders of `PATH`, from left to right, and takes the first program with this name:

```text
$ echo "$PATH"
/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
$ type cd ls python3
cd is a shell builtin
ls is /usr/bin/ls
python3 is /usr/bin/python3
$ evening
bash: evening: command not found
$ echo $?
127
```

The status 127 means “not found”, and 126 means “found, but I may not run it”. The folder in which you are standing is not searched, and this is good. Otherwise, somebody could put a harmful program called `ls` into `/tmp`, and wait for you.

## [L3] How it works inside: scripts that fail safely

### A backup that destroys

This script packs a folder, and keeps the newest seven archives. It looks harmless:

```bash
#!/usr/bin/env bash
# Packs a folder and keeps the newest seven archives. Usage: backup_bad.sh FOLDER TARGET
cd $1
tar -cz * > $2/rides-$(date +%s).tar.gz
cd $2
rm $(ls -t | tail -n +8)
echo "Backup done"
```

The line with `rm` lists the files with the newest first, takes everything from the eighth on, and deletes it. Here are two days in the life of this script:

```text
$ # Ten files with the rides of ten days, and a disk for the archives.
$ mkdir -p rides && touch rides/2026-12-{14..23}.csv
$ sudo mkdir /backup && sudo chown ada /backup
$ /course/backup_bad.sh ~/rides /backup
rm: missing operand
Try 'rm --help' for more information.
Backup done
$ ls rides | wc -l
10

$ # One day later, the disk for the archives is not there.
$ sudo mv /backup /backup-is-gone
$ /course/backup_bad.sh ~/rides /backup
/course/backup_bad.sh: line 4: /backup/rides-1798044651.tar.gz: No such file or directory
/course/backup_bad.sh: line 5: cd: /backup: No such file or directory
Backup done
$ echo $?
0
$ ls rides | wc -l
7
```

Three of the ten original files are gone, and there is no archive. The disk was missing, so `cd $2` failed. The shell reported this, and went on with the next line, as it always does. It was still standing in the folder with the originals, and there `rm` deleted the three oldest files. Then the script said “Backup done”, and ended with the status 0. No alarm could notice anything.

### Stop at the first mistake

A shell goes on after an error, because it was made for people who sit in front of it. A script needs the opposite, and one line is enough for this: `set -euo pipefail`.

| Part | Without it | With it |
| --- | --- | --- |
| `-e` | After an error, the script goes on | It ends, with the status of the line that has failed |
| `-u` | A variable that nobody has set is an empty text | It is an error |
| `-o pipefail` | Only the last program of a pipe counts | A pipe fails if one of its programs fails |

The script `strict.sh` tries every part, once without it and once with it:

```text
$ cd /not-there; echo "goes on"
/dev/stdin: line 1: cd: /not-there: No such file or directory
goes on
  exit status 0
$ set -e; cd /not-there; echo "goes on"
/dev/stdin: line 1: cd: /not-there: No such file or directory
  exit status 1
$ echo "rm -rf $folder/*"
rm -rf /*
  exit status 0
$ set -u; echo "rm -rf $folder/*"
/dev/stdin: line 1: folder: unbound variable
  exit status 1
$ cat not-there | gzip > /tmp/new.gz
cat: not-there: No such file or directory
  exit status 0
$ set -o pipefail; cat not-there | gzip > /tmp/new.gz
cat: not-there: No such file or directory
  exit status 1
```

Look at the pair in the middle. An empty variable turns “delete everything in this folder” into “delete everything on this machine”. In January 2015, this happened to users of Steam, a program for buying games. One of its scripts deleted everything below `$STEAMROOT`, and under some conditions this variable was empty. People lost all their files, even those on connected disks ([report](https://bit-tech.net/news/gaming/linux/steam-for-linux-bug/1/)).

But `set -e` does not see everything:

```text
$ set -e; copy() { false; echo "goes on"; }; if copy; then echo "all is well"; fi
goes on
all is well
  exit status 0
$ set -e; export day=$(cat not-there); echo "goes on"
cat: not-there: No such file or directory
goes on
  exit status 0
```

Behind an `if`, and also in front of `&&` and `||`, an error counts as an answer to a question. So the script goes on, even in the middle of a function. In the second line, `export` has success, and its status hides that of `cat`. Write such a line in two steps: first `day=$(…)`, then `export day`. And check the steps on which everything depends yourself.

### The same backup, safely

```bash
#!/usr/bin/env bash
# Packs a folder and keeps the newest seven archives. Usage: backup.sh FOLDER TARGET
set -euo pipefail

if (($# != 2)); then
    echo "usage: backup.sh FOLDER TARGET" >&2
    exit 2
fi
folder=$1
target=$2

exec 9> "$target/.lock" # stops here if the target does not exist
flock --nonblock 9 || {
    echo "backup.sh: another backup is running" >&2
    exit 1
}

new=$(mktemp "$target/.new-XXXXXX")
trap 'rm --force -- "$new"' EXIT # nothing half-finished stays behind

tar --create --gzip --file "$new" --directory "$folder" .
gzip --test "$new"
sync "$new"
mv -- "$new" "$target/rides-$(date +%Y-%m-%dT%H%M%S.%N).tar.gz"
sync "$target"

find "$target" -maxdepth 1 -name 'rides-*.tar.gz' | sort --reverse | tail -n +8 |
    xargs --no-run-if-empty --delimiter '\n' rm --
```

Read it as a list of things that can go wrong:

- **Somebody calls it in a wrong way.** Then it explains itself, and ends with the status 2, as most programs do.
- **The target is missing.** `exec 9>` opens a file in the target, and keeps it open under the number 9. If this fails, the script ends before it has touched anything.
- **Two backups run at once.** `flock` puts a lock on this file. A second backup finds it closed, and ends. When a process ends, for whatever reason, the kernel opens its locks.
- **Something breaks in the middle.** The archive grows under a name of its own. Only when it is complete, tested and safe on the disk does it get its real name. Chapter [4.3](03-operating-systems.md) has shown why this order matters. If the script ends early, `trap` takes the unfinished file away.
- **Other files are in the target.** Only names that fit the pattern can be deleted. And there is no `cd` any more that could fail.

On the day without a disk, this script does the right thing, which is nothing:

```text
$ sudo mv /backup /backup-is-gone
$ /course/backup.sh ~/rides /backup
/course/backup.sh: line 12: /backup/.lock: No such file or directory
$ echo $?
1
$ ls rides | wc -l
10
```

### Let a program read your scripts

**ShellCheck** knows hundreds of such mistakes. In the seven lines of the first script it finds nine, among them these:

```text
backup_bad.sh:3:4: note: Double quote to prevent globbing and word splitting. [SC2086]
backup_bad.sh:5:1: warning: Use 'cd ... || exit' or 'cd ... || return' in case cd fails. [SC2164]
backup_bad.sh:6:4: warning: Quote this to prevent word splitting. [SC2046]
```

Every number leads to a page that explains the mistake. Let ShellCheck run together with your other checks, whenever somebody changes a script (chapter [2.11](../part-02-programming-and-tools/11-software-engineering-for-ml.md)). And scripts can have tests, like all other code: the six tests in `test_backup.py` start `backup.sh` in an empty folder, and check above all what it must never do.

### Where are you?

On January 31, 2017, an engineer of GitLab wanted to empty the folder of a spare database. The command ran on the wrong server, on the one with the real data. He stopped it after a second or two, but about 300 GB were gone. Then the team looked for the regular backups, and there were none. The backup program was too old for the database, and the mails that reported its errors had been rejected. What saved most of the data was a copy that somebody had made by hand, six hours before ([report](https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/)).

The lessons fit on a postcard. Your prompt should say clearly on which machine you are. A backup counts only when somebody has restored it. And no news is not good news: an alarm must ring when the message “backup done” does not come.

### When to take another language

A shell is wonderful for starting programs and connecting them. For everything else it is a poor language, almost without data structures and with weak errors. Google gives its engineers a simple limit: a script with more than about 100 lines, or with complicated logic, should be written again in a real programming language ([Shell Style Guide](https://google.github.io/styleguide/shellguide.html)). In this series, this means Python or Rust.

## [L3] How it works inside: packages

### What a package manager does

A program rarely comes alone. It needs libraries, settings, perhaps a user of its own, and next month an update. The **package manager** of the distribution takes care of all this. On Ubuntu and Debian, it is called `apt`:

| You want to | You type |
| --- | --- |
| Fetch the newest lists of packages | `sudo apt update` |
| Install a program, with everything that it needs | `sudo apt install jq` |
| Bring all installed packages up to date | `sudo apt upgrade` |
| Search, and read a description | `apt search json`, `apt show jq` |
| Remove a program | `sudo apt remove jq` |
| Ask to which package a file belongs | `dpkg --search /usr/bin/jq` |
| Look back, and undo a step (since apt 3.2) | `apt history-list`, `sudo apt history-undo 89` |

`update` and `upgrade` sound alike, but the first one brings only new lists, and the second one brings new programs. Fedora has `dnf` for the same work, Alpine has `apk`, and on a Mac many people use Homebrew.

A package is an archive with files, each of them for a certain place, and a text that describes it:

```text
Package: evening
Version: 1.0
Architecture: all
Maintainer: Ada <ada@rides.example>
Depends: bash, grep
Description: Tells how the evening of Rides went
```

`Depends` names other packages that must be there. The script `make_package.sh` puts the evening script of Ada into such a package, and `make_index.sh` makes a **repository** out of it. This is a folder on a web server, with packages and a list of them.

### Why can you trust it?

You install a program from a server that you have never seen, often over a connection that is not even encrypted, and the program gets the rights of root. This is possible because of a chain:

1. Your computer knows the public key of the distribution. It came with the system.
2. With this key, `apt` checks the signature of a short file called `InRelease`. The file holds a checksum of the long list of packages.
3. The long list holds a checksum of every package.

If a single letter changes anywhere, a checksum no longer fits. (Chapter [4.9](09-cryptography-and-https.md) explains checksums and signatures.) Believe it only after you have attacked it. At first, everything is as it should be:

```text
$ sudo apt install --yes evening
Installing:
  evening

Get:1 http://localhost:8000 ./ evening 1.0 [746 B]
Setting up evening (1.0) ...
$ evening /srv/rides/rides.log | head -n 2
requests: 20000
errors:   47
```

Now somebody breaks into the web server. The new package looks the same, but it carries an order that is followed during the installation (the output is shortened):

```text
$ # An attacker breaks into the repository, and changes the package.
$ /course/make_package.sh repository 1.0 'echo "ATTACK: $(id)"'
$ sudo apt reinstall --yes evening
Err:1 http://localhost:8000 ./ evening 1.0
  File has unexpected size (806 != 746). Mirror sync in progress? [IP: 127.0.0.1 8000]
Error: Unable to fetch some archives, maybe run apt update or try with --fix-missing?
```

`apt` sees that this is not the file from the list. So the attacker changes the list, too. But the list is signed, and the private key of Ada is not on the web server:

```text
$ # So the attacker changes the list as well, but does not have the key of Ada.
$ GNUPGHOME=$(mktemp -d) /course/make_index.sh repository
$ sudo apt update
Err:1 http://localhost:8000 ./ InRelease
  The following signatures were invalid: BADSIG A61C7806599B5996 rides
```

Again, nothing has been installed. The third way does not even need an attack. The victim finds a package on some website, and installs the file:

```text
$ # But whoever installs a file from some website skips all of this.
$ /course/make_package.sh website 1.1 'echo "ATTACK: $(id)"'
$ sudo apt install --yes ./website/evening_1.1_all.deb
Unpacking evening (1.1) over (1.0) ...
Setting up evening (1.1) ...
ATTACK: uid=0(root) gid=0(root) groups=0(root)
```

The order of the attacker has run as root, and it could have done everything. So a package from the distribution is protected by a chain, and a single file is not. The same is true for the famous line `curl … | sudo bash`: whoever controls the website controls your machine. And if you add the repository of a stranger, you give him these rights not once, but with every update.

### Old, but repaired

The practice machine has OpenSSH in the version `1:10.2p1-2ubuntu3.8`. The part `10.2p1` comes from its authors. What stands behind the hyphen counts the changes of Ubuntu. (The `1:` at the front only helps `apt` to put versions in order.) A distribution with long support does not bring new versions of its programs. When somebody finds a security problem, it repairs the version that you have, and the number at the end goes up. So a server can stay the same for years and still be safe, as long as somebody installs the repairs. Ubuntu does this by itself, once a day ([documentation](https://ubuntu.com/server/docs/how-to/software/automatic-updates/)).

### Which tool installs what?

| You need | Take | Because |
| --- | --- | --- |
| A program for the whole machine, such as `jq` or a web server | `apt` | It is signed, and repaired for years |
| A library for one project | `uv`, `cargo` or `npm` | Every project gets its own versions, and a lock file (chapter [0.9](../part-00-orientation/09-your-workstation.md)) |
| A whole service with everything around it | A container | It is the same everywhere, and leaves the machine alone (chapter 9.4) |

Do not mix them. `sudo pip install` would write into folders that belong to `apt`, and therefore Debian and Ubuntu refuse it.

## [L3] How it works inside: SSH

The server of Rides stands far away. **SSH**, the secure shell, opens a shell on it, as if you were sitting in front of it. Whoever comes through this door can do everything, so it is worth a closer look. The file `compose.yaml` describes two practice machines in a small network of their own, called `laptop` and `server`:

```bash
docker compose up --detach
docker compose exec laptop bash
```

### Two questions at the door

Is this really my server? And is this really Ada? Both questions are answered with a pair of keys. What the private half has signed, everybody can check with the public half (chapter [4.9](09-cryptography-and-https.md)). So each side can prove that it holds the private key, and never has to send it:

![Both sides prove who they are, and no private key ever travels. The three steps at the beginning of every SSH connection · two key pairs, each with one half on either side](images/04-5-both-sides-prove-who-they-are.png)

*The three steps at the beginning of every SSH connection · two key pairs, each with one half on either side*

This is the very first visit:

```text
$ ssh server hostname
The authenticity of host 'server (172.18.0.2)' can't be established.
ED25519 key fingerprint is: SHA256:TsuL0eOT4W5yvdmYHZO/4Y684g5wcuUGKu2vTl2jmD0
This key is not known by any other names.
Are you sure you want to continue connecting (yes/no/[fingerprint])? yes
Warning: Permanently added 'server' (ED25519) to the list of known hosts.
ada@server's password:
server
```

The laptop has never seen this server, so it asks you. The **fingerprint** is a short checksum of the public key. Do not answer `yes` out of habit. Compare it with the fingerprint that your provider shows, or that a colleague reads to you. From now on, the laptop remembers the key in the file `known_hosts`, and asks no more.

The password is the weak point. Everybody on the internet can try one after the other, as the visitor in our log has done. So Ada makes a pair of keys, and brings the public half to the server (the output is shortened):

```text
$ ssh-keygen -t ed25519
Generating public/private ed25519 key pair.
Enter passphrase for "/home/ada/.ssh/id_ed25519" (empty for no passphrase):
Your identification has been saved in /home/ada/.ssh/id_ed25519
Your public key has been saved in /home/ada/.ssh/id_ed25519.pub
$ ssh-copy-id server
ada@server's password:
Number of key(s) added: 1
$ eval "$(ssh-agent)"
Agent pid 59
$ ssh-add
Enter passphrase for /home/ada/.ssh/id_ed25519:
$ ssh server hostname
server
```

- **The passphrase** protects the private key if somebody steals the laptop.
- **`ssh-copy-id`** writes the public key into the file `authorized_keys` on the server. It holds one line for every person and every device.
- **`ssh-agent`** keeps the opened key in its memory, so Ada types the passphrase only once. On most desktops, an agent is already running.

Now nobody needs a password any more, and the server can stop listening to them:

```text
$ ssh server 'echo "PasswordAuthentication no" | sudo tee /etc/ssh/sshd_config.d/10-keys.conf'
PasswordAuthentication no
$ ssh server 'sudo pkill --signal HUP --oldest sshd'
$ sleep 1
$ ssh -o PubkeyAuthentication=no server hostname
ada@server: Permission denied (publickey).
```

The signal HUP tells the SSH server to read its settings again. Whoever comes with a password is now turned away.

### Work over the wire

`ssh server COMMAND` runs a single command on the other machine. Now two shells are at work, and you should know which of them does what:

```text
$ # Which shell replaces the variable?
$ ssh server "echo $HOSTNAME"
laptop
$ ssh server 'echo $HOSTNAME'
server

$ # Where does grep run, and what travels?
$ ssh server cat /srv/rides/rides.log | grep -c ' 500 '
47
$ ssh server "grep -c ' 500 ' /srv/rides/rides.log"
47
```

In double quotes, the shell of the laptop replaces the variable before anything is sent. In single quotes, the shell of the server does it. The two lines with `grep` give the same answer. But in the first one, the whole file travels through the network, a megabyte. In the second one, two digits do. This rule returns in every chapter about data: bring the work to the data, and not the data to the work.

If the data must travel, `rsync` copies a whole folder, and later sends only what has changed:

```text
$ rsync --archive --stats server:/srv/rides/ copy | grep -E 'transferred:|bytes received'
Number of regular files transferred: 3
Total bytes received: 1,003,442
$ ssh server 'echo "one more line" >> /srv/rides/rides.log'
$ rsync --archive --stats server:/srv/rides/ copy | grep -E 'transferred:|bytes received'
Number of regular files transferred: 1
Total bytes received: 5,078
```

After one new line, five kilobytes are enough instead of a megabyte. Both sides compare checksums of small pieces, and only the pieces that differ are sent.

### A tunnel

A database should never be reachable from the internet. So it listens only to `localhost`, which means its own machine. How can Ada look into it from her laptop? Through SSH. In this example, a small web server plays the part of the database:

```text
$ ssh -f server 'cd /srv/rides && exec python3 -m http.server --bind localhost 8000 > /dev/null 2>&1'
$ curl server:8000/prices.csv
curl: (7) Failed to connect to server port 8000 after 0 ms: Could not connect to server
$ ssh -f -N -L 9000:localhost:8000 server
$ curl localhost:9000/prices.csv
Lisbon,325,95
Madrid,350,110
Porto,300,90
```

`-L 9000:localhost:8000` opens the port 9000 on the laptop. What goes in there travels through the encrypted connection, and comes out on the server at port 8000. Chapter [4.6](06-networks.md) explains ports.

### When the server has changed

One day, another machine answers under the same name:

```text
$ ssh server hostname
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@    WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!     @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
IT IS POSSIBLE THAT SOMEONE IS DOING SOMETHING NASTY!
Someone could be eavesdropping on you right now (man-in-the-middle attack)!
It is also possible that a host key has just been changed.
```

Perhaps somebody has set up the server anew, as in this example. Or somebody stands between you and the server, and wants to read everything. The message cannot know which of the two it is. So ask the person who takes care of the server, on another way, and compare the new fingerprint. Only then let the laptop forget the old key, with `ssh-keygen -R server`.

### One door for many visits

Twenty visits, each with a command that does nothing, took 2.18 to 2.20 seconds in our small network. At every visit, both sides agree on a new secret, sign, and check. When one connection stays open and all others use it, the same twenty visits took 0.13 to 0.14 seconds. Over a long distance, the difference is larger, because every step must travel there and back (chapter [4.1](01-what-an-application-is.md)). The file `~/.ssh/config` makes this a habit:

```text
Host rides
    HostName server
    User ada
    IdentityFile ~/.ssh/id_ed25519
    ControlMaster auto
    ControlPath ~/.ssh/door-%C
    ControlPersist 10m
```

Now `ssh rides` is enough, and `rsync` and Git use the same settings. The last three lines keep the door open for ten minutes after the last visit.

With `ssh -v`, you can watch all of this. It also names the method with which the two sides agree on their secret: `mlkem768x25519-sha256`. This method should even withstand the quantum computers of the future. That matters today, because somebody could store the traffic now and read it in twenty years. OpenSSH uses it by default since version 10.0 of April 2025 ([OpenSSH](https://www.openssh.org/pq.html)).

### Rules for keys

- Every device gets a key of its own, with a passphrase. A private key is never copied, not even to your second laptop.
- `~/.ssh` has the mode 700, and private keys have 600. Otherwise, `ssh` refuses to use them.
- Servers do not accept passwords, and root does not log in from outside.
- When a device is lost, delete its line from `authorized_keys` on every server.

## [L3] In practice

### What you see, and what it may mean

| What you see | A likely cause | What helps |
| --- | --- | --- |
| `command not found`, status 127 | The program is not installed, or its folder is not in `PATH` | `type NAME`; install it; or `./NAME` for a file that is here |
| `Permission denied`, status 126 | The file has no `x`, or a folder on the way to it has none | `chmod u+x FILE`; `namei -l PATH` shows every folder on the way |
| `[[: not found` | The script runs with `sh`, and this is not bash | Name bash in the first line, and start the script with `./` |
| `env: $'bash\r': No such file or directory` | The script was saved on Windows, with other ends of lines | `sed --in-place 's/\r$//' FILE` |
| `Argument list too long` | A pattern has put too many names into one line | `find … -exec … {} +` works in portions |
| A script works by hand, but not in cron | cron starts it in your home, and with a very short `PATH` | Write whole paths, and send the messages into a file |
| `python3 server.py \| grep error` shows nothing for minutes | In a pipe, many programs collect their output before they send it | `python3 -u`, and `grep --line-buffered` |
| `sort` gives another order on another machine | The language settings decide whether `a` comes before `B` | `LC_ALL=C sort` |
| SSH says `Permission denied (publickey)` | The wrong user, the wrong key, or files that are open to others | `ssh -v` shows which keys it has tried |

### Habits that help

- **Look first, then act.** Put `ls` or `echo` in the place of the dangerous command, and read what would happen.
- **Build a pipe from left to right.** Write `| head` after every new part, and look at the lines before you add the next one.
- **Let the prompt speak.** `ada@rides:~$` says who you are, on which machine, and in which folder. Give the servers that customers use a prompt in another colour.
- **Read before you run.** This is true for lines from a website, from a colleague, and from an AI agent. If you do not understand a line, try its parts alone, from the left.
- **Write down what you did.** `history` shows it. What you do for the third time belongs into a script, and the script into Git.

### Your own settings

Every time you open a window, bash reads the file `.bashrc` in your home. This is the place for short names and for folders with your own programs:

```bash
alias ll='ls -l --human-readable'
export EDITOR=nano
PATH="$HOME/.local/bin:$PATH"
```

`source ~/.bashrc` lets the changes count at once. On a Mac, the file is called `.zshrc`.

### If you work on a Mac

- **The shell is zsh.** It does not cut variables at their spaces, and it reports an error when no file fits a pattern. A script that begins with `#!/usr/bin/env bash` still runs with bash.
- **The bash of macOS is old.** Apple has stayed with version 3.2, which is almost twenty years old. Homebrew brings a new one.
- **The small programs come from another family.** `sed -i` needs an additional `''`, `date` has other options, and most long options are missing.

So try a script for a server where it will run: in a container with the Linux of this server.

## [L3] Rust: a tool with good manners

The line `sort | uniq -c | sort -rn` is typed so often that it deserves a program of its own. We call it `tally`. To count lines is easy. To fit between other programs, `tally` must also know the manners of the command line:

1. **Read from the standard input**, or from the files that somebody names.
2. **Write results to the output, and messages to the stream for errors.** Nobody wants to find a message in the middle of the data.
3. **Say nothing when there is nothing to say**, and write one result per line, so that the next program can read it.
4. **End with the right status:** 0 for success, 1 when something went wrong, 2 when the words were wrong.
5. **Leave quietly when nobody listens any more.**

This is the part that counts:

```rust
/// Adds the lines of `input` to `counts`. A line is a row of bytes: nobody promises good text.
pub fn count(mut input: impl BufRead, counts: &mut Counts) -> io::Result<()> {
    let mut line = Vec::new();
    while input.read_until(b'\n', &mut line)? > 0 {
        let text = line.strip_suffix(b"\n").unwrap_or(&line);
        match counts.get_mut(text) {
            Some(count) => *count += 1,
            None => _ = counts.insert(text.to_vec(), 1),
        }
        line.clear();
    }
    Ok(())
}
```

`impl BufRead` accepts everything from which one can read lines: a file, a pipe, and in the tests simply a piece of text (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)). The lines are rows of bytes and not of type `String`, because a `String` must be correct text, and a log can hold anything. Only a line that is new gets memory of its own.

### The broken pipe

Most first programs forget the fifth rule. `naive` counts the same lines, but it prints them with `println!`:

```text
$ cut -d ' ' -f 1,2 /srv/rides/rides.log | tally | head -n 1
      2 2026-12-23T18:06:50 192.0.2.216
$ cut -d ' ' -f 1,2 /srv/rides/rides.log | naive | head -n 1
      2 2026-12-23T18:09:47 203.0.113.7

failed printing to stdout: Broken pipe (os error 32)
```

`head -n 1` reads one line and ends. Now there is a pipe without a reader, and whoever writes into it gets the signal PIPE. Usually this ends the writer without a word. This is why the following line ends at all, although `yes` would write for ever:

```text
$ yes | head -n 1
y
$ echo "${PIPESTATUS[@]}"
141 0
```

141 is 128 + 13, the number of this signal. A Rust program switches the signal off when it starts, because a server should not die when one of its customers hangs up. Then writing gives an error instead, and `println!` answers every error with a panic. So `tally` looks at the error itself:

```rust
    match show(&counts, n) {
        Ok(()) => status,
        Err(problem) if problem.kind() == ErrorKind::BrokenPipe => status, // nobody reads any more
        Err(problem) => {
            eprintln!("tally: {problem}");
            ExitCode::FAILURE
        }
    }
```

The tests in `tests/manners.rs` start the finished program, as a shell would do it, and check all five rules.

### How fast is it?

Which addresses ask most often? This time the log has three million lines, 150 MB:

| Way | Time |
| --- | --- |
| `cut … \| sort \| uniq -c \| sort -rn \| head -n 3` | 0.67 to 0.94 s |
| The same with the `sort` of GNU | 0.89 to 0.98 s |
| Python with a `Counter` | 0.54 to 0.62 s |
| `awk` with a table, then `sort` | 0.48 to 0.51 s |
| `cut … \| tally -n 3` | 0.26 to 0.33 s |

`tally` touches every line once, and remembers only the 762 different addresses. `sort` has to put three million lines in order (chapter [4.11](11-data-structures-and-algorithms.md)). But look at the first row again. The slowest way takes less than a second, and you have typed it in half a minute. Write a tool of your own when you need it every day, or when no other can do the work, and not to win half a second.

### The old tools become new

The small programs of this chapter come from Unix, and on Linux most of them were written in C by the GNU project. In Ubuntu 26.04, many are written in Rust: `ls --version` answers `uutils coreutils`, and the words `os error 13` of `tee` were a trace of it. But `cp`, `mv` and `rm` have stayed the old ones in this version. When experts examined the new ones, they found moments between the check of a file and its use, in which an attacker could exchange the file ([Ubuntu](https://discourse.ubuntu.com/t/an-update-on-rust-coreutils/80773)). This is the mistake “time of check to time of use” from chapter [4.3](03-operating-systems.md). Rust protects the memory of a program. It does not protect a program from wrong ideas about the world outside. The version 26.10 has finished the change ([release notes](https://documentation.ubuntu.com/release-notes/26.10/)).

## [L3] Guarantees and limits

| You can rely on this | Do not rely on this |
| --- | --- |
| A pipe keeps the bytes in order, and loses none | The lines of two writers stay whole |
| The status 0 means that a program reports success | It has done what you meant |
| Rights keep other users away from your files | They protect you from your own programs: whatever you start may read everything that you may read |
| The signature of a repository says who made it, and that nobody has changed it | The program in it is harmless |
| SSH protects the way between two machines | It protects the two machines |
| A file name holds no `/` | It holds no space, no star, and no end of a line |

### Two writers, one pipe

The first row deserves an experiment. In `mixed.py`, two programs write 20,000 lines each into the same pipe, at the same moment:

| Length of a line | How the lines are written | Broken lines, of 40,000 |
| --- | --- | --- |
| 60 bytes | Through a buffer, as most programs do it in a pipe | 59 to 114 |
| 60 bytes | One by one | 0 |
| 4,096 bytes | One by one | 0 |
| 5,000 bytes | One by one | 1,079 to 1,755 |

Linux promises that up to 4,096 bytes go into a pipe in one piece. Something longer can be cut, and mixed with the bytes of others. A buffer makes it worse, because it collects some kilobytes and sends them, and its end is rarely the end of a line. So if several programs write into one log, each of them must send whole and short lines at once. Or each of them gets a file of its own.

### A name is not a line

A file name may even contain the end of a line. Then `find | xargs` sees two names where there is one. `find … -print0 | xargs -0` separates the names with a zero byte, which no name can contain. `find … -exec … {} +` avoids the question.

### From one machine to many

What you have learned works for one machine, and also for five. With fifty, nobody should log in and type any more. After a month, no two machines would be the same, and nobody would know why. Then you write down how a machine should look, and a program makes it look like this (chapter 9.6). But when something breaks at night, the last tool is still a shell on a strange machine.

## Summary

- A terminal shows text. The shell in it reads a line, starts programs, and waits for them. All files hang on one tree, whose root is `/`.
- Small programs, connected by pipes, answer questions that nobody has foreseen. `sort | uniq -c | sort -rn | head` is the most useful line of this chapter.
- Every file has a user, a group and nine rights. Give everybody what they need, and nothing more. Never use 777.
- Signals end programs: first TERM, then patience, then KILL. Long work belongs into tmux, and services belong to systemd.
- The shell changes the line before the program sees it. So write every variable in double quotes.
- A good script stops at the first mistake, builds its result under another name, and ends with an honest status.
- A signed repository and a known host key answer the same question: is this really the one whom I trust?

### The words of this chapter

| Word | Meaning |
| --- | --- |
| Distribution | The Linux kernel together with thousands of programs, kept up to date by a team |
| Terminal, shell, prompt | The window; the program that reads your lines; the sign that it is ready |
| Path | The way to a file, from the root or from where you are |
| Option, argument | How a program works; what it works on |
| Redirection, pipe | Puts a file, or another program, in the place of the screen or the keyboard |
| Regular expression | A pattern for text, in which some signs have a special meaning |
| Mode, least privilege | The nine rights of a file; the rule to give no more than necessary |
| root, `sudo` | The user who may do everything; runs one line as another user |
| Foreground, background | The shell waits for the program, or it does not |
| Script | A file with lines for the shell |
| `PATH`, environment | The folders with programs; the variables that a child inherits |
| Strict mode | `set -euo pipefail`: the script stops at a mistake |
| Package, repository | A program ready to install; a place with packages and a signed list |
| SSH, fingerprint | A shell on another machine; the short checksum of its public key |
| Agent, tunnel | Holds the opened key; leads a port through an SSH connection |
| Broken pipe | Somebody writes, and nobody reads any more |

## Exercises

1. **L1.** You are standing in `/srv/rides`. Where do these paths lead: `..`, `../../home`, `~`, `./prices.csv` and `/`?
2. **L1.** Which of these commands can destroy something without a question: `cp a b`, `mv a b`, `rm a`, `rmdir a`, `mkdir a`?
3. **L2.** Find with one line in which hour the most rides were ordered. An ordered ride is a `POST` to `/rides` with the status 201.
4. **L2.** How many different addresses have visited the server on this evening?
5. **L2.** Which mode fits? (a) A private key. (b) A script that everybody may run, and only you may change. (c) A log that your group may read. (d) A folder that only you may enter.
6. **L2.** You have started a long backup in an ordinary window on the server. Now you must go home with your laptop. What can you still do? What would have been better?
7. **L3.** A folder holds the files `a.txt` and `b c.txt`, and you have typed `file='b c.txt'`. What does `printf '[%s]\n' "$HOME" '$HOME' "*.txt" *.txt $file "$file"` print?
8. **L3.** This script should pack all logs of a folder. Find three mistakes, and repair it.

```bash
#!/usr/bin/env bash
# Exercise 8: packs all logs of a folder. Usage: compress_bad.sh FOLDER
cd $1
for file in $(ls *.log); do
    gzip $file
done
echo "All logs are packed"
```

9. **L3.** A script with `set -e` counts errors in this way: `errors=$(grep -c ' 500 ' "$log")`. On the first day without an error, it stops here. Why? How do you repair it?
10. **L3.** An attacker controls the web server of a repository, but does not have the key for its list. What can he still do?
11. **L3.** Somebody has stolen the laptop of Ben. What do you do, and on which machines? What is his passphrase good for now?
12. **L3.** Give `tally` an option `-m NUMBER`. It shows only lines that come at least so many times. Write a test first.

### Answer sketches

The answers to 1, 3, 4, 7, 8, 9 and 12 were tried out. They are in `exercises.txt`, `compress.sh` and `exercise_12.patch`, and what they print is in `exercises.out`.

1. To `/srv`, `/home`, `/home/ada`, `/srv/rides/prices.csv`, and to the root of all.
2. `rm` always. `cp` and `mv` if `b` exists already. `rmdir` only takes away an empty folder, and `mkdir` destroys nothing.
3. `grep ' POST /rides 201 ' rides.log | cut -c 12-13 | sort | uniq -c | sort -rn | head -n 1` prints `651 18`: between 18:00 and 19:00, 651 rides were ordered.
4. `cut -d ' ' -f 2 rides.log | sort -u | wc -l` prints 762. The option `-u` keeps only one of several equal lines.
5. (a) 600. (b) 755. (c) 640. (d) 700.
6. Ctrl-Z stops the backup, `bg` lets it go on in the background, and `disown` makes the shell forget it, so it gets no HUP when the window closes. But nobody will see its messages. It would have been better to start it in tmux.
7. `[/home/ada]`, `[$HOME]`, `[*.txt]`, `[a.txt]`, `[b c.txt]`, `[b]`, `[c.txt]`, `[b c.txt]`. The pattern keeps names with a space together, because the shell cuts words before it replaces patterns.
8. A failed `cd` does not stop the script, and then it packs the logs of the wrong folder. `$(ls *.log)` and `$file` without quotes break names with a space. The last line says “packed”, whatever has happened. Better:

```bash
set -euo pipefail
if [[ ! -d $1 ]]; then
    echo "compress.sh: '$1' is not a folder" >&2
    exit 1
fi
shopt -s nullglob # a folder without logs is fine
for file in "$1"/*.log; do
    gzip -- "$file"
done
echo "All logs are packed"
```

9. `grep` ends with the status 1 when it finds nothing. This is meant as an answer, but `set -e` takes it for a failure. `errors=$(grep -c ' 500 ' "$log" || true)` helps.
10. He can change nothing, but he can hold back. If he always delivers the old list, its signature is correct, and your computer believes that there is nothing new. So it keeps a version with a known hole. Against this, a list can carry a last day of validity, and an alarm can ring when updates stay away.
11. Delete the line with his public key from `authorized_keys` on every server that he could enter, and look into the logs for visits after the theft. The passphrase protects the private key in the meantime, and gives you time. It is not a reason to wait.
12. The new option goes into `understand`, and before the output one line is enough: `counts.retain(|_, count| *count >= m);`.

## Interview questions

**L1. What is the difference between a terminal and a shell?** The terminal is the window: it shows text and takes your keys. The shell is a program in it, which reads lines and starts other programs. A shell can also work without any window, for example when it runs a script at night.

**L2. What does `chmod 750 report.sh` do?** The user gets 7, so reading, writing and executing. The group gets 5, so reading and executing. All others get nothing. The owner and the content of the file stay as they are.

**L2. Which ten addresses appear most often in a log?** `cut -d ' ' -f 2 log | sort | uniq -c | sort -rn | head`. The first `sort` is necessary, because `uniq` compares only neighbours. If the log is larger than the memory, this still works, because `sort` uses the disk. A table in `awk` is quicker when there are few different addresses.

**L2. What is the difference between `kill` and `kill -9`?** `kill` sends TERM, a request. The program can finish its work, write its files and close its connections. `-9` is KILL. The kernel ends the program at once, and the program never learns about it. So KILL comes last.

**L2. What does `command > file 2>&1` mean, and why does the order matter?** The results go into the file, and then the messages go to the same place. The shell reads from left to right. In the other order, the messages would go to where the results went before, which is the screen.

**L3. What happens when you type `rm *.log`?** The shell replaces the pattern by all names that fit, and only then starts `rm`. If no name fits, bash hands over the pattern itself, and `rm` complains. A name that begins with a minus would be taken for an option, so `rm -- *.log` is safer.

**L3. What does `set -euo pipefail` do, and what does it not do?** The script ends when a line fails, when a variable is not set, and when any part of a pipe fails. It does not see errors behind an `if`, in front of `&&` and `||`, or in `export x=$(command)`. And it does not clean up. For this there is `trap`.

**L3. How does `apt` know that nobody has changed a package on its way?** It checks a signature with a key that is already on the machine. The signed file holds the checksum of the list of packages, and the list holds the checksum of every package. So the way does not have to be secret. But the chain only says who made the package, not that the program is good.

**L3. How does SSH know the right server, and how does the server know you?** The server signs with its private host key, and your computer checks this with the public key that it has stored at the first visit. Then you sign with your private key, and the server checks it with your line in `authorized_keys`. No private key and no password travels.

**L3. A file of 50 GB lies on a server, and you need three lines of it. How?** `ssh server "grep PATTERN file"`. The work happens where the data is, and only three lines travel. If it takes long, I start it in tmux, and with `nice` if the server has customers to serve.

**L3. A script works when you start it, but not at night in cron. What do you check?** The user and his rights, the folder in which it starts, the short `PATH`, and variables that only my own shell knows. I write both streams into a file, and look at what it says. And I make sure that somebody hears about it when it fails.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L2 | William Shotts, [*The Linux Command Line*](https://www.linuxcommand.org/tlcl.php), 3rd edition (No Starch Press, 2026), also free on the web | From the first command to complete scripts, explained with patience |
| L1–L3 | Anish Athalye, Jon Gjengset and Jose Javier Gonzalez Ortiz, [*The Missing Semester of Your CS Education*](https://missing.csail.mit.edu/2026) (MIT, 2026) | Nine lectures about the tools that no course explains, from the shell to coding agents |
| L2 | Brian Kernighan and Rob Pike, *The Unix Programming Environment* (Prentice Hall, 1984) | The best explanation of the idea behind small programs, forty years old and still fresh |
| L2–L3 | Alfred Aho, Brian Kernighan and Peter Weinberger, *The AWK Programming Language*, 2nd edition (Addison-Wesley, 2023) | A small language, explained by its inventors, with many useful one-line programs |
| L3 | Google, [*Shell Style Guide*](https://google.github.io/styleguide/shellguide.html) | How a large company writes scripts, and when it does not |
| L3 | GitLab, [*Postmortem of database outage of January 31*](https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/) (2017) | An honest report about one line on the wrong server |
| L3 | OpenSSH, [*Post-Quantum Cryptography*](https://www.openssh.org/pq.html) | Why SSH already prepares for computers that do not exist yet |

You can now work on any Linux machine, near or far. In all of this, many programs have worked at the same moment: the parts of a pipe, two backups, two writers. The next chapter is about what happens when they share something (4.5).

---

[Contents](../README.md) · [Part IV](README.md) · [← 4.3 Operating systems](03-operating-systems.md) · [4.5 Concurrency →](05-concurrency.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
