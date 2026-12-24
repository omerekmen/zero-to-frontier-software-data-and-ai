# 4.7 DNS, domains and hosting

[Contents](../README.md) · [Part IV](README.md) · [← 4.6 Networks](06-networks.md) · [4.8 HTTP and the web →](08-http-and-the-web.md) · [Code](code/)

Maya opens a browser and types `rides.example`. She does not type `198.51.100.10`, and nobody could remember such a number for every page. But the network of chapter [4.6](06-networks.md) understands only numbers. So something must find the number that belongs to the name, before the first packet can leave. At the end of September 2026, [more than 411 million names](https://circleid.com/posts/dnib-reports-411.6-million-domain-name-registrations-in-q3-2026) were registered. No computer has a complete list of them, and nobody could keep such a list up to date. And still, the answer is usually there after a few hundredths of a second. How is this possible?

In this chapter, you build this great phone book yourself: its root, two registries, and the name servers of Rides and of a hosting company. You write a question byte by byte, follow it from the root to the answer, and give your program a memory. Then you look at the other half of an address on the internet: who sells names, in whose house a page lives, how a company moves to another house without losing a visitor, and what happens on the day when all names are suddenly gone.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea, names and houses, see for yourself | Explain what happens between a name and a page, tell a domain from its hosting, and find out why a name does not work |
| L2 | + Formal setup, the worked example, code | Read and write the records of a domain, follow a question from the root to the answer, and run several sites on one computer |
| L3 | + How it works inside, in practice, Rust, guarantees and limits, at scale and in production | Move a service to a new address without a gap, choose where a program should live, and prepare for the day when the names fail |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.1 What an application is](01-what-an-application-is.md) | The request that needs a name | L1 |
| [4.6 Networks](06-networks.md) | Addresses and packets; for the code also UDP and TCP | L1 |
| [2.1 Programming from zero](../part-02-programming-and-tools/01-programming-from-zero.md) and [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Code | L2 |
| [4.4 Linux and the shell](04-linux-and-the-shell.md) | The command line | L3 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |

The programs were run with Python 3.15.2 and Rust 1.100.1 on Linux 6.18. They build a small world of names inside of one computer, on addresses that never leave it. Most of them need nothing but Linux and Python. The commands that begin with `sudo` borrow a second, invisible computer that knows only our small world. All names in this chapter end with `example` or `test`. Both endings are [reserved for examples](https://www.rfc-editor.org/rfc/rfc2606), so nobody can own them. Times are ranges over four runs.

## [L1] The big idea

### A phone book that nobody could print

A phone number is hard to remember, so people once had thick phone books. You looked for the name, and next to it stood the number. The internet needs such a book, too. It is called **DNS**, the Domain Name System.

One book for the whole world would be a bad idea. It would have hundreds of millions of lines. Somebody would have to write every change into it, day and night. And whoever owned this book would own the internet.

So the book was cut into pages, and everybody looks after their own page. Rides writes the page for `rides.example`, and a museum writes its own. How do you find the right page among so many? You read the name from right to left:

1. The first page is very short. It is called the **root**, and it only knows who looks after the endings, such as `com`, `org`, `de` or `example`.
2. The page of an ending does not know the numbers either. It only knows who looks after each name with this ending.
3. The page of Rides, at last, knows the number.

![Nobody knows the whole book, every page only names the next one. The way of a question · the resolver walks, and the phone only waits](images/07-1-nobody-knows-the-whole-book-every.png)

*The way of a question · the resolver walks, and the phone only waits*

Every page says: I do not know it, but ask them. You have met this idea before. In chapter [4.6](06-networks.md), no router knew the whole way to Paris, and still every packet arrived. Things that are built in this way can grow without a centre.

### Ask once, and remember it for a while

Your phone does not walk through the book itself. It asks a helper, the **resolver**. This is a computer of your provider, of your employer, or of a company such as Cloudflare or Google. It walks from page to page for all its customers.

And it has a good memory. On every answer stands how long one may remember it, for example one hour. If somebody else asks for the same name during this time, the resolver answers at once. So the root is asked only now and then, although everything begins there.

The memory has a price, and one day you will notice it. When Rides moves to another number, some people see the new page at once, and others still land at the old place an hour later. Nothing is broken. Their resolvers remember the old answer, and they are allowed to do so.

### A name can stay when everything else changes

Names are not only easier to remember. Rides can move to a larger computer, to another company or to another country, and Maya notices nothing, because she only knows the name. This is one of the oldest tricks in computing: put a name between two things, and you can exchange one of them without telling the other. You will meet it again in almost every chapter.

## [L1] Names and houses

### Who sells names?

You cannot buy a name. You can only rent it, for one to ten years, and then you have to pay again. Four parties take part:

- **ICANN**, an organisation in California, looks after the top of the book, the list of all endings.
- A **registry** runs one ending. For `com` this is the company Verisign, and for `de` the cooperative DENIC. It keeps the list of all names with this ending.
- A **registrar** is the shop. It rents out names with many endings to everybody, and reports them to the registries.
- The **registrant** is you. Make sure that the contract is really in your name, and not in the name of the friend or the agency who made the clicks for you.

A name with the ending `com` costs the shop [10.97 dollars a year](https://investor.verisign.com/node/26316/pdf) since November 2026, and you pay a little more. An ending of your own is another matter. In 2026, companies could apply for new ones, for the first time since 2012. [1,616 applications](https://www.icann.org/en/announcements/details/icann-confirms-number-of-applications-proceeding-in-the-2026-round-22-09-2026-en) came in, at [227,000 dollars each](https://domainnamewire.com/2026/09/23/icann-confirms-1616-new-top-level-domain-applications/).

### What is hosting?

A name alone shows nothing. Behind it, there must be a computer that is always switched on, always connected, and always has the same address. To rent such a computer, or a part of it, is called **hosting**.

These computers stand in **data centres**. Such a building has two lines for electricity, and batteries and engines for the case that both fail. It has strong cooling, and cables to several networks. All this costs energy. For every 100 watts that reach the computers, an average data centre takes [152 watts](https://intelligence.uptimeinstitute.com/resource/growing-pue-advantage-larger-data-centers) from the grid.

Could the computer stand in your living room? For a hobby, yes. But at home, many devices share one address (chapter [4.6](06-networks.md)), this address changes now and then, and when the power fails, your page is gone.

You can rent much or little:

| You rent | It is like | You look after |
| --- | --- | --- |
| A place for files (static hosting) | A shop window | Only your pages |
| A place for a program (a platform) | A furnished flat | Your program |
| A computer that exists only in software (a virtual machine) | An empty flat | Everything from the operating system upwards |
| A whole computer, or only the space for your own | A house, or a piece of land | Almost everything, down to the disks |

The **cloud** is the same business with other contracts. You rent by the second instead of by the year, and you order with a program instead of a letter.

### Three parts make a page

![A page needs a name, a signpost and a house. Three contracts, and the way of a visitor from top to bottom](images/07-2-a-page-needs-a-name-a.png)

*Three contracts, and the way of a visitor from top to bottom*

This picture explains many confused evenings. You can pay for a name and still have no page, because the house is missing. You can have a house, and nobody finds it, because the signpost is missing. And you can move to another house and keep your name, if you change the signpost. Many companies sell all three parts together. This is convenient, but it is good to know that they are three different things, and that you may separate them.

Two more words are often mixed up with these. A **website** is the pages themselves, wherever they live. And **e-mail** has its own signpost: `maya@rides.example` can work even if there is no page at `rides.example` at all.

### Whose name is this?

Because names are read from right to left, the part directly before the ending decides who the owner is. Everything further left is written by this owner, and it can be anything:

| What you see | Whose is it? |
| --- | --- |
| `www.rides.example` | Rides |
| `rides.example/houses.test` | Rides. After the first slash, the name is over |
| `rides.example.houses.test` | Whoever has rented `houses.test` |
| `rides-example.test` | Whoever has rented `rides-example.test` |

Fraudsters live from the third and the fourth line. So before you type a password, read the name from right to left. (In some countries, an ending has two parts, such as `co.uk`. Then the owner stands before both.)

## [L1] See for yourself

### Ask for a name

Every computer has a program that can ask for names. On Windows, macOS and Linux, open the terminal (chapter [0.9](../part-00-orientation/09-your-workstation.md)) and type `nslookup` and a name. On a computer in our small world, it looks like this:

```text
$ nslookup rides.example
Server:		127.0.0.53
Address:	127.0.0.53#53

Non-authoritative answer:
Name:	rides.example
Address: 198.51.100.10
```

The first two lines say who has answered: the resolver of this computer. *Non-authoritative* sounds like a warning, but it only means that the answer comes from the resolver, and not from the owner of the name. The last line is the number that we wanted.

Now try it with `example.com`, or with the name of your school or your company. Then ask for a name that does not exist:

```text
** server can't find nobody.rides.example: NXDOMAIN
```

`NXDOMAIN` is short for *non-existent domain*. This is not a failure. It is a clear answer from the owner of the page: there is no such name.

And who has rented a name? For many endings, [lookup.icann.org](https://lookup.icann.org/en) shows when a name was rented, in which shop, and until when. The name of the owner is usually hidden, to protect private persons.

### When a name does not work

The browser says that it cannot find the page. Four questions lead you to the reason:

1. **Do other names work?** If not a single one works, the names are not the problem, but your resolver. This happens to the largest companies, too. On July 14, 2025, the resolver `1.1.1.1` of Cloudflare was gone [for 62 minutes](https://blog.cloudflare.com/cloudflare-1-1-1-1-incident-on-july-14-2025). For its users, almost the whole internet seemed to be broken, although all pages were still there. In such a case, choose another resolver in the settings of your network, for example `9.9.9.9` or `8.8.8.8`.
2. **Is the name written correctly?** After `NXDOMAIN`, look for a typing error first. If there is none, the name was never created, or its owner has forgotten to pay.
3. **Does it work somewhere else?** Try it on the phone without Wi-Fi. If the page appears there, some memory between you and the page still holds an old answer. Wait, or restart the computer.
4. **Is there an address, but no page?** Then the names have done their work. The problem lies on the way or in the house, and chapter [4.6](06-networks.md) helps you further.

## [L2] Formal setup

### Names

A name consists of parts, called **labels**, with dots between them. A label has at most 63 characters, and the whole name at most 255 bytes. Letters from a to z, digits and hyphens are allowed, and capital letters make no difference.

The label at the right end is the **top-level domain**, for example `com` or `example`. A name below another one is its **subdomain**: `api.rides.example` is a subdomain of `rides.example`.

A complete name ends with a dot: `rides.example.` This last dot stands for the root. In a browser, you may leave it out. In the files of this chapter, you may not, as you will see soon.

### Zones

A **zone** is what we have called a page: the part of the tree that one owner looks after. It begins at one name and contains everything below it, except for the parts that have been given away. The registry has given `rides.example` away, so this name and everything below it belong to another zone. To give a part away is called a **delegation**.

A zone lives on a **name server**, and in real life on two or more of them, so that one may fail.

### Records

One line of a zone is a **record**. It has five parts:

```text
rides.example.   3600   IN   A   198.51.100.10
```

These are the name, the time to live, the group (`IN` for internet, and nobody uses the others), the kind, and the value. The **time to live**, or TTL, says for how many seconds everybody may remember this record.

| Kind | What it says | Example of a value |
| --- | --- | --- |
| `A` | The address of a computer | `198.51.100.10` |
| `AAAA` | The same with the longer addresses of IPv6 | `2001:db8:51::10` |
| `CNAME` | This is only another name for something | `rides.example.` |
| `NS` | Ask this name server about the zone | `ns1.rides.example.` |
| `MX` | Mail for this name goes to this computer | `10 mail.houses.test.` |
| `TXT` | Any text, often a proof for somebody | `"v=spf1 -all"` |
| `SOA` | The start of a zone: its version, and some times | See below |
| `CAA` | Who may issue certificates for this name | `0 issue "letsencrypt.org"` |

### Three roles

| Who | What it does |
| --- | --- |
| Your own computer | Sends one question to its resolver, and waits |
| The resolver | Walks from the root to the answer, and remembers everything on the way |
| The name server | Knows its own zones, and nothing else. For them, it is **authoritative**: its word counts |

### How a question can end

| Answer | What it means |
| --- | --- |
| `NOERROR`, with records | Here is what you want |
| `NOERROR`, without records | The name exists, but not with this kind |
| `NOERROR`, with a sign | I do not know it, but ask those servers (only from name servers) |
| `NXDOMAIN` | This name does not exist |
| `SERVFAIL` | I could not find it out |
| `REFUSED` | I do not answer this question for you |

Keep the fourth and the fifth line apart. `NXDOMAIN` is a clear no. `SERVFAIL` says nothing about the name, but it says that something on the way to it is broken.

## [L2] Worked example by hand

### A question that you could type

A question to a name server is a single packet of UDP (chapter [4.6](06-networks.md)). It is so short that we can write it by hand, as hexadecimal numbers. This is the beginning of `by_hand.py`:

```python
QUESTION = bytes.fromhex(
    "1a2b"  # a number, so that I recognise the answer
    "0100"  # this is a question, and please find out the whole way for me
    "0001 0000 0000 0000"  # one question, no answers, nothing else
    "05 72 69 64 65 73"  # 5 letters: rides
    "07 65 78 61 6d 70 6c 65"  # 7 letters: example
    "00"  # the name ends here
    "0001 0001"  # kind A, in the internet
)
```

The dots do not travel. Instead, in front of every label stands its length: 5, then five letters, 7, then seven letters. The label with the length 0 is the root, and there the name ends.

We send these 31 bytes to the name server of Rides, and 47 bytes come back:

```text
The question has 31 bytes, and the answer 47:
   0  1a 2b                                         the same number
   2  85 00                                         an answer, from the owner of the zone, without an error
   4  00 01 00 01 00 00 00 00                       one question, one answer, nothing else
  12  05 72 69 64 65 73 07 65 78 61 6d 70 6c 65 00  rides, example, end
  27  00 01 00 01                                   kind A, in the internet
  31  c0 0c                                         a name: go to byte 12 and read there
  33  00 01 00 01                                   kind A, in the internet
  37  00 00 0e 10                                   you may remember this for 3600 seconds
  41  00 04                                         four bytes follow
  43  c6 33 64 0a                                   198.51.100.10
The last four as numbers: 198 51 100 10
```

### Two bytes instead of fifteen

The record in the answer should begin with its name. But where the name should stand, there are only the two bytes `c0 0c`. A label has at most 63 letters, so a length above 63 makes no sense. The inventors of DNS used this gap. If the first two bits are set, the byte is not a length, but the beginning of a **pointer**: go to the place with this number, and read on there. The pointer `c0 0c` leads to byte 12, and there stands `rides.example`.

![The answer does not repeat the name, two bytes point back to it. The bytes of by_hand.py · blue: the name and the address, orange: the pointer](images/07-3-the-answer-does-not-repeat-the.png)

*The bytes of by\_hand.py · blue: the name and the address, orange: the pointer*

In an answer with many records, this saves most of the space. It is also a small invitation to trouble. What happens if a pointer points to itself? The part about Rust comes back to this question.

## [L2] Code: a small world of names

Our world has five name servers. They live at the addresses `127.0.0.2` to `127.0.0.6`, which exist on every computer with Linux and never leave it. One of them holds the root, two are the registries of `example` and `test`, one belongs to Rides, and one to a hosting company. The program `world.py` starts them all.

### A page is a text file

This is the page of Rides, the file `rides.example.zone`. The form is almost forty years old, and most name servers still read it:

```text
; The names of Rides. We look after this page ourselves.
$ORIGIN rides.example.
$TTL 3600
@        IN SOA    ns1 hostmaster 2026122401 7200 3600 1209600 300
@        IN NS     ns1
ns1      IN A      127.0.0.5

@        IN A      198.51.100.10
www      IN CNAME  @
api  300 IN A      198.51.100.10
api  300 IN A      198.51.100.11
blog     IN CNAME  rides.houses.test.
@        IN MX     10 mail.houses.test.
```

- `$ORIGIN` is added to every name that does not end with a dot. So `ns1` means `ns1.rides.example.`, and `@` is the zone itself.
- In the record of the kind `SOA`, `2026122401` is the version of the page, here a date and a counter. Whoever changes the page must make it larger, because copies on other servers look at it. The last number is also important: for 300 seconds, others may remember that a name does *not* exist.
- `www` is only another name for the zone itself.
- `api` has two addresses, because two computers share the work. This may be remembered for only 300 seconds.
- `blog` lives in the house of another company, and the mail goes there, too.

### The missing dot

What happens if you write `rides.example` behind a `CNAME`, and forget the dot at the end? Then the `$ORIGIN` is added, and the alias leads to `rides.example.rides.example.`, a name that nobody has.

This happens not only to beginners. On the evening of October 12, 2009, the registry of Sweden sent out its page for `se`, written by a new version of its own program. The program had [forgotten the dot](https://internetstiftelsen.se/docs/26875-Svar-till-PTSv2-eng.pdf) behind `se`. So every name in the country suddenly ended with `se.se`. A correct page followed within an hour, but many resolvers remembered the wrong answers for much longer.

So let a program read your page before the whole world reads it. Here is a page that looks harmless:

```text
@      IN A      198.51.100.10
www    IN CNAME  rides.example
shop   IN CNAME  store
api    IN CNAME  @
api    IN A      198.51.100.11
@      IN MX     10 www
```

Our `check_zone.py` has five complaints:

```text
zones/broken.zone, complaints: 5
    only one name server: if it fails, all your names are gone
    rides.example. MX www.rides.example.: this is an alias, and not a computer
    www.rides.example. CNAME rides.example.rides.example.: is there a dot missing at the end?
    shop.rides.example. CNAME store.rides.example.: this name does not exist
    api.rides.example. is an alias, so it must not have other records
```

The last rule surprises many people. An alias says: everything about this name stands over there. Then nothing else may stand here.

### A name server

A name server reads such pages and answers questions. This is the heart of `name_server.py`:

```python
def answer(zones: list[Zone], question: Message) -> Message:
    """What a server says that holds these zones."""
    name, kind = question.name, question.kind
    reply = Message(question.number, name, kind, ANSWER | question.flags & DESIRED)
    reply.room = question.room
    mine = [zone for zone in zones if is_under(name, zone.name)]
    if not mine:
        reply.flags |= Code.REFUSED
        return reply
    zone = max(mine, key=lambda zone: len(zone.name))

    # Has a part of the zone been given to somebody else? Then say whom to ask.
    parts = name.split(".")
    for cut in range(len(parts) - 1, -1, -1):
        below = ".".join(parts[cut:])
        servers = zone.get(below, Kind.NS)
        if servers and len(below) > len(zone.name) and is_under(below, zone.name):
            reply.authority = [*servers]
            for server in servers:
                reply.additional += zone.get(server.value, Kind.A)
            return reply

    reply.flags |= AUTHORITATIVE
    here = zone.records.get(name, {})
    if kind in here:
        reply.answers = [*here[kind]]
    elif Kind.CNAME in here:
        reply.answers = [*here[Kind.CNAME]]
    else:
        start = zone.get(zone.name, Kind.SOA)[0]
        # The last number says how long you may remember that there is nothing.
        patience = int(start.value.split()[-1])
        reply.authority = [replace(start, ttl=min(start.ttl, patience))]
        if not any(is_under(other, name) for other in zone.records):
            reply.flags |= Code.NXDOMAIN
    return reply
```

Read it from top to bottom. Is the name in one of my zones? If not, I refuse. Have I given this part away? Then I name the servers of the new owner. Otherwise the name is mine, and I say what I have: the record, or an alias, or a clear no.

### The same question to three servers

The program `ask.py` sends one question and shows what comes back. We ask three servers for the same name:

```text
$ python ask.py rides.example A 127.0.0.2
NOERROR
  authority   example. 172800 NS a.nic.example.
  additional  a.nic.example. 172800 A 127.0.0.3
$ python ask.py rides.example A 127.0.0.3
NOERROR
  authority   rides.example. 86400 NS ns1.rides.example.
  additional  ns1.rides.example. 86400 A 127.0.0.5
$ python ask.py rides.example A 127.0.0.5
NOERROR, from the owner
  answers     rides.example. 3600 A 198.51.100.10
```

The root only knows who looks after `example`. The registry only knows who looks after `rides.example`. The third server is the owner, and it knows the number.

Look at the lines with `additional`. The registry says: ask `ns1.rides.example`. But where is this computer? Its name stands on the page of Rides, and to read this page, you would have to ask `ns1.rides.example`. This is a circle. So the registry adds the address of the server, although it lies on a foreign page. This helpful copy is called **glue**. When you give your name server a new address, you must tell your registrar as well, and this is easily forgotten.

## [L2] Code: a resolver with a memory

A resolver begins with a single piece of knowledge, the address of the root. Everything else it learns on the way. This is the main part of `resolver.py`:

```python
    def look_up(self, name: str, kind: int) -> Found:
        """The records with this name, or its alias."""
        for wanted in (kind, Kind.CNAME):
            if note := self.memory.get((name, wanted)):
                return note
        zone, servers = self.nearest(name)
        for _ in range(20):
            reply = self.question(zone, servers, name, kind)
            if reply is None:
                break
            own = [r for r in reply.answers if r.name == name]
            for wanted in (kind, Kind.CNAME):
                if records := [r for r in own if r.kind == wanted]:
                    self.learn(records)
                    return reply.code, records
            signs = [r for r in reply.authority if r.kind == Kind.NS]
            if not signs:
                return self.nothing(reply, name, kind)
            below = signs[0].name
            closer = below != zone and is_under(below, zone) and is_under(name, below)
            if not closer:
                break
            self.learn(signs)
            for server in signs:
                self.learn([r for r in reply.additional if r.name == server.value])
            zone, servers = below, signs
        return Code.SERVFAIL, []
```

First it looks into its memory. If there is nothing, it asks the nearest servers that it knows, and in the worst case this is the root. An answer ends the search, and so does a no. A sign leads one step further down, but only if it really comes closer to the name. Otherwise two servers could send the resolver to and fro for ever.

The memory is a dictionary with a time in every entry:

```python
    def keep(self, key: Key, records: list[Record], ttl: int, code: int = 0) -> None:
        self.notes[key] = (self.clock() + ttl, code, records)

    def get(self, key: Key) -> Found | None:
        until, code, records = self.notes.get(key, (0.0, 0, []))
        left = until - self.clock()
        if left <= 0:
            return None
        return code, [replace(record, ttl=int(left)) for record in records]
```

### Follow it

In our small world, there are no distances. So every server waits as long as a real packet would travel: 10 ms for the root, 20 ms for the registries, 30 ms for the server of Rides. The program `walk.py` shows every step:

```text
rides.example. A
    127.0.0.2, for .              ask the servers of example.
    127.0.0.3, for example.       ask the servers of rides.example.
    127.0.0.5, for rides.example. A 198.51.100.10
    198.51.100.10 (questions: 3, 62.6 ms)
rides.example. A
    198.51.100.10 (questions: 0, 0.0 ms)
api.rides.example. A
    127.0.0.5, for rides.example. A 198.51.100.10, A 198.51.100.11
    198.51.100.10, 198.51.100.11 (questions: 1, 31.0 ms)
blog.rides.example. A
    127.0.0.5, for rides.example. CNAME rides.houses.test.
    127.0.0.2, for .              ask the servers of test.
    127.0.0.4, for test.          ask the servers of houses.test.
    127.0.0.6, for houses.test.   A 127.0.0.7
    127.0.0.7 (questions: 4, 103.6 ms)
```

- The first visitor waits for three questions, 62 to 63 ms. The second one waits for nothing.
- For `api`, one question is enough, because the resolver still knows where the page of Rides lies.
- `blog` is an alias with another ending. So the resolver begins again at the root.

It remembers a no as well:

```text
nobody.rides.example. A
    127.0.0.5, for rides.example. this name does not exist
    NXDOMAIN (questions: 1, 31.0 ms)
nobody.rides.example. A
    NXDOMAIN (questions: 0, 0.0 ms)
```

### The tool of the professionals

Our servers speak the real language, so the real tools understand them. `dig` is the tool that every administrator uses, and with `+trace` it walks from the root to the answer itself. With `sudo python world.py` and a command, this command runs on the second, invisible computer, which knows only our world:

```text
$ sudo python world.py dig +trace +nodnssec rides.example
.			172800	IN	NS	ns.root.
;; Received 48 bytes from 127.0.0.53#53(127.0.0.53) in 12 ms

example.		172800	IN	NS	a.nic.example.
;; Received 78 bytes from 127.0.0.2#53(ns.root) in 12 ms

rides.example.		86400	IN	NS	ns1.rides.example.
;; Received 76 bytes from 127.0.0.3#53(a.nic.example) in 24 ms

rides.example.		3600	IN	A	198.51.100.10
;; Received 58 bytes from 127.0.0.5#53(ns1.rides.example) in 36 ms
```

This is the same way, step by step. (The clock of `dig` is a little coarse, and moves only every 4 ms.) For a test, we have also let Unbound walk through our world, a resolver that many providers use. It found the same answers.

Try `dig +trace` with a real name. You will see the thirteen servers of the root, the registry, and at the end the name servers of the company.

## [L2] Code: three sites on one computer

A hosting company has thousands of customers, but it does not have thousands of computers, and addresses are rare (chapter [4.6](06-networks.md)). How can many sites live behind one address?

The trick is simple. The browser says the name once more, inside of the request, in a line that begins with `Host`. The server looks at this line and chooses the page. This is the heart of `sites.py`:

```python
PAGES = {
    "blog.rides.example": "News from Rides: we now drive to the airport.",
    "museum.test": "The museum is open from 10 to 18 o'clock.",
    "houses.test": "We have a house for every page.",
}


class House(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        # Whom do you want to see?
        name = self.headers.get("Host", "").partition(":")[0].lower()
        page = PAGES.get(name)
        self.send_response(HTTPStatus.OK if page else HTTPStatus.NOT_FOUND)
        self.end_headers()
        self.wfile.write((page or f"Nobody with the name {name} lives here.").encode())
```

Our resolver finds the address for each name, and then a visitor knocks at this address and says the name:

```text
blog.rides.example  127.0.0.7  200 News from Rides: we now drive to the airport.
museum.test         127.0.0.7  200 The museum is open from 10 to 18 o'clock.
houses.test         127.0.0.7  200 We have a house for every page.
(only the address)  127.0.0.7  404 Nobody with the name 127.0.0.7 lives here.
```

So a name does its work twice. First it leads to the house, and then it opens the right door inside. The last line shows why the address alone is not enough, and why you cannot visit most sites by typing their number.

This kind of rent, where many customers share one program on one computer, is called **shared hosting**. It is cheap, because a page that nobody visits costs almost nothing. Chapter [4.8](08-http-and-the-web.md) looks at the line with `Host` more closely, and in chapter [4.10](10-what-a-server-is.md) you build a server that passes each name on to another program.

## [L3] How it works inside: what your computer does first

### Files before questions

Most programs do not speak the language of the name servers. They call a function of the operating system, `getaddrinfo`, and it works through a fixed list. `getent` is a small program that does nothing but call it. With `strace` (chapter [4.3](03-operating-systems.md)), we can watch:

```text
$ getent ahostsv4 rides.example
    reads /etc/nsswitch.conf
    reads /etc/host.conf
    reads /etc/resolv.conf
    reads /etc/hosts
    asks 127.0.0.53
    knows 198.51.100.10
```

- `/etc/nsswitch.conf` says in which order to search. The words `files dns` mean: first the files, then the name servers.
- `/etc/resolv.conf` contains the address of the resolver. Usually the router at home or the network of the company has told it to your computer.
- `/etc/hosts` is your own little phone book. It is older than DNS. In the early years, all computers of the network stood in one such file.

Only when the files know nothing does a question leave the computer.

### Your own line wins

We write one line for `rides.example` into `/etc/hosts` and ask again:

```text
With an own line in /etc/hosts:
    $ getent ahostsv4 rides.example
    127.0.0.1
    questions to the resolver: 0
dig does not read this file:
    $ dig +short rides.example
    198.51.100.10
    questions to the resolver: 1
        rides.example. A
```

This is practical. With such a line, a developer can visit a new server under its real name before anybody else sees it. But do not forget the line, or you will wonder for hours next year. And remember that `dig` always asks the resolver. If `dig` and the browser disagree, look into this file first.

### Four questions instead of one

People are lazy, and `api` is shorter than `api.rides.example`. With the line `search rides.example` in `/etc/resolv.conf`, the short name is enough:

```text
With the line 'search rides.example':
    $ getent ahostsv4 api
    198.51.100.10
    questions to the resolver: 1
        api.rides.example. A
```

The same comfort can become expensive. In a cluster with Kubernetes (chapter 9.5), the usual settings contain three endings, and the line `options ndots:5`. It means: a name with fewer than five dots is probably a short one, so try all endings first. Now look what happens to a complete name:

```text
With the settings of a cluster:
    $ getent ahostsv4 rides.houses.test
    127.0.0.7
    questions to the resolver: 4
        rides.houses.test.shop.svc.cluster.local. A
        rides.houses.test.svc.cluster.local. A
        rides.houses.test.cluster.local. A
        rides.houses.test. A
With a dot at the end:
    $ getent ahostsv4 rides.houses.test.
    127.0.0.7
    questions to the resolver: 1
        rides.houses.test. A
```

Three of four questions are useless, and usually each of them is asked twice, once for `A` and once for `AAAA`. A single dot at the end says that the name is complete, and the useless questions disappear. This dot has made many slow services quick.

### One memory behind the other

Between you and the owner of a name, there is a whole chain of memories: in the browser, in the operating system, sometimes in the router, and in the resolver. Most of them respect the time to live. But some programs ask only once, when they start, and then keep the address for as long as they run. Keep this in mind when you move a service. The last visitors at the old address are often not people, but programs that nobody has restarted.

### Who can listen?

Everybody on the way could read the bytes of `by_hand.py`. A classic question is not encrypted. The people who run the Wi-Fi of the café, and your provider, can see which names you ask for.

Today, a computer can hide its questions on the way to the resolver, with **DNS over TLS** or **DNS over HTTPS**. Then only the resolver sees them. But the resolver still sees all of them, so you only choose whom you trust. Many browsers encrypt their questions, and some send them to a resolver of their own choice. This is another reason why a browser and `dig` may give you two different answers.

## [L3] How it works inside: the top of the tree

### Thirteen names, two thousand computers

Where does a resolver begin, if it knows nothing yet? The addresses of the root are part of its program. There are thirteen of them, from `a.root-servers.net` to `m.root-servers.net`. This strange number has a simple reason. In the early years, an answer had to fit into 512 bytes, together with all names and addresses:

```text
13 servers with their addresses: 436 bytes
15 servers with their addresses: 498 bytes
16 servers with their addresses: 529 bytes
13 servers with old and new addresses: 811 bytes
```

With thirteen names, there was still a little room for later. But thirteen is only the number of names. In August 2026, [about two thousand computers](https://maketecheasier.com/thirteen-dns-root-server-clusters/) all over the world stood behind them, run by twelve organisations. The computers behind one name share one address, and your question goes to one that is near. This is anycast from chapter [4.6](06-networks.md).

And if the root were gone for an hour? Most people would not notice it. In the output of `dig`, you can see the number 172800 next to the sign for `example`. For so many seconds, two days, every resolver may remember who looks after an ending.

### When an answer is too long

Today, a computer says in its question how long an answer may be. The usual number is [1,232 bytes](https://www.dnsflagday.net/2020/), because so much fits into a single packet on almost every way. What happens if the answer is longer? A company with many `TXT` records shows it:

```text
UDP: 40 bytes, too long and therefore empty: True
TCP: 2110 bytes with 40 records
dig: ;; Truncated, retrying in TCP mode.
dig: ;; SERVER: 127.0.0.6#5300(127.0.0.6) (TCP)
dig: ;; MSG SIZE  rcvd: 2110
```

The server sends an empty answer with the mark *truncated*. Then the question is asked once more with TCP, which has no such limit.

This leads to a mistake that can sleep for years. Somebody believes that DNS uses only UDP, and closes port 53 for TCP in the firewall. Everything works, until one day an answer grows beyond the limit. Then this one name stops working, and only for some people.

## [L3] How it works inside: whom can you believe?

### An answer from a stranger

UDP knows no connections. Everybody can send a packet to a resolver and claim to be the name server of Rides. If the resolver believed it, it would send all its customers to the wrong house, until the time to live is over. Four checks make this difficult:

1. **The number.** An answer must carry the same number as the question. There are 65,536 of them.
2. **The port.** Every question leaves from another, random port, and the stranger must guess this one as well. With the 28,232 ports of chapter [4.6](06-networks.md), there are 1.85 billion possibilities. Resolvers have done this since 2008, when Dan Kaminsky showed how quickly one can guess the number alone.
3. **The question.** The answer must repeat the name and the kind that were asked for.
4. **The zone.** A name server may only speak about its own zone.

The first and the third check are a few lines in `ask.py`:

```python
def fits(question: Message, reply: Message) -> bool:
    """Is this really the answer to my question?"""
    mine = (question.number, question.name, question.kind)
    same = (reply.number, reply.name, reply.kind) == mine
    return same and bool(reply.flags & messages.ANSWER)
```

The fourth one is easy to forget. Remember the helpful addresses, the glue. What if the server of a small shop is asked for the shop, and adds: by the way, `rides.example` is `203.0.113.66`? A careless resolver would remember it. This test makes sure that ours does not:

```python
def test_a_server_may_only_speak_about_its_own_zone() -> None:
    def liar(server: str, name: str, kind: int) -> Message:
        reply = on_paper(server, name, kind)
        if server == "127.0.0.6":
            foreign = Record("rides.example.", Kind.A, 86400, "203.0.113.66")
            reply.answers.append(foreign)
            reply.additional.append(foreign)
        return reply

    resolver = Resolver(liar)
    resolver.find("houses.test.", Kind.A)
    assert resolver.find("rides.example.", Kind.A)[1][0].value == "198.51.100.10"
```

### Signed answers

These checks make a lie unlikely, but not impossible. **DNSSEC** goes further. The owner of a zone signs every record with a secret key, and the zone above confirms this key. So a chain of signatures leads from the root down to the record, and a resolver can check each link. How a signature works is a topic of chapter [4.9](09-cryptography-and-https.md).

The price is that more can go wrong. A missing signature is as bad as a wrong one. On May 5, 2026, the registry of `de` changed one of its keys, as it does regularly. A mistake in its own program had created three different keys instead of one, and [only about a third of the signatures](https://blog.denic.de/en/final-report-dns-outage-of-5-may-2026/) were right. For about three hours, all resolvers that check signatures had to throw many answers away, and German names seemed to be gone. Even names that had never been signed were hit. For them, the registry must prove that there is no signature, and this proof is signed as well.

Why had no test found the mistake? The mistake appeared only when several signing devices were connected. The real system had three of them, and the test system had one. A test tells you something about the world only if it has the same shape as the world.

And even a perfect signature has its limits. DNSSEC proves that a record comes from its owner. It hides nothing, and it does not prove that the right computer waits behind the address.

## [L3] In practice: the records of a company

### A complete page

This is how the page of a real company may look, the file `company.zone`:

```text
$ORIGIN rides.example.
$TTL 3600
@            IN SOA    ns1 hostmaster 2026122402 7200 3600 1209600 300
@            IN NS     ns1                       ; two companies, so that one may fail
@            IN NS     ns.other-house.test.
ns1          IN A      127.0.0.5

@            IN A      198.51.100.10
@            IN AAAA   2001:db8:51::10
www          IN CNAME  @
api     300  IN A      198.51.100.10
api     300  IN A      198.51.100.11
blog         IN CNAME  rides.houses.test.

@            IN MX     10 mail1.post-house.test.
@            IN MX     20 mail2.post-house.test.
@            IN TXT    "v=spf1 include:post-house.test -all"
k2026._domainkey IN TXT "v=DKIM1; k=ed25519; p=11qYAYKxCrfVS/7TyWQHOg7hcvPapiMlrwIaaPcHURo="
_dmarc       IN TXT    "v=DMARC1; p=reject; rua=mailto:reports@rides.example"

@            IN CAA    0 issue "letsencrypt.org"
@            IN TXT    "search-engine-verification=4f1d2c7a90b3"
```

The name servers belong to two different companies. If one of them has a bad day, the other one still answers. There are also two computers for the mail. The number in front is a rank: senders try 10 first, and 20 only if 10 does not answer.

The last line is a typical proof. A service asks: are you really the owner of this name? Then please write this text into your page, because only the owner can do that.

### Three records against forged mail

Everybody can write `maya@rides.example` as the sender of a mail, just as on an envelope. Three text records help the receiver to notice it:

- **SPF** says which computers may send mail in our name. Here, these are the computers of our mail company, and `-all` means: refuse everybody else.
- **DKIM** holds a public key. Our mail company signs every mail, and the receiver checks the signature with this key (chapter [4.9](09-cryptography-and-https.md)).
- **DMARC** says what the receiver should do if both checks fail, here `reject`, and where to send a report.

Without these records, your mail often lands in the spam folder. A name that never sends mail needs them as well: `"v=spf1 -all"`, together with a DMARC record that says reject, tells everybody to refuse such mail.

The underscore in front of `_dmarc` is there on purpose. The name of a computer cannot contain one, so these records never stand in the way of a real name.

### The name without www

Many hosting companies give you only a name, and not an address, so that they can move your page whenever they like. For `www`, this is easy: you write a `CNAME`. But for `rides.example` itself, it is forbidden. The records `SOA` and `NS` must stand there, and an alias tolerates no neighbours.

Many DNS providers help with a trick, under names such as *ALIAS* or *ANAME*. Their server looks the address up itself, and answers with an ordinary `A`. A newer kind of record, `HTTPS`, can do the same in a standard way. Modern browsers already ask for it, but many other programs do not, so nobody can rely on it alone yet.

### What you see, and what it may mean

| What you see | What it often means | What you do |
| --- | --- | --- |
| `NXDOMAIN` for a new name | You have asked too early, or a dot is missing | Ask the owner directly: `dig @ns1.rides.example app.rides.example` |
| `SERVFAIL` | The name servers are silent, or a signature is wrong | `dig +trace` shows how far you get, and `dig +cd` ignores signatures |
| It works for you, but not for a colleague | Two memories of different age | Compare several resolvers: `dig @9.9.9.9` and `dig @1.1.1.1` |
| `dig` shows the new address, and the browser goes to the old one | A line in `/etc/hosts`, or the memory of the browser | Look into the file, then restart the browser |
| The page works, but mail does not arrive | The record `MX` is missing, or leads to an alias | `dig rides.example MX` |
| Everything is slow for the first visitor of the day only | The time to live is very short, or a name server is far away | Look at the TTL, and measure with `dig +trace` |

### Three habits

1. **Keep the page in Git**, and let a program check every change, such as our `check_zone.py` or the common `named-checkzone`.
2. **Look at the TTL before you change something.** It tells you how long a mistake will live.
3. **Write down why a record exists**, and who may delete it. In a few years, nobody will dare to touch the unknown ones.

## [L3] In practice: moving house

Rides has outgrown its computer, and gets a new one with a new address. On the page of names, this is a change of one line. But who tells all the resolvers that still remember the old address? Nobody. They keep it until its time is over:

![With a TTL of one day, half of the visits still go to the old address after 12 hours. Calculated by ttl.py · a thousand resolvers, some with many visitors and most with few, send a million visits a day](images/07-4-with-a-ttl-of-one-day.png)

*Calculated by ttl.py · a thousand resolvers, some with many visitors and most with few, send a million visits a day*

So a good move begins days before the van arrives:

1. **Shorten the time to live**, for example from one day to 300 seconds. Then wait for one *old* TTL, one whole day. Only now has everybody forgotten the long time.
2. **Prepare the new house**, and visit it under its real name, with a line in `/etc/hosts` or with `curl --resolve`.
3. **Change the record.** From now on, both houses must be open.
4. **Watch the old house.** Its log shows who still comes. After five minutes, only the stubborn programs are left that never ask again. Let the old server pass them on to the new one (chapter [4.10](10-what-a-server-is.md)).
5. **Make the TTL long again**, and close the old house when it has been silent for some days.

One trap has nothing to do with names. While both houses are open, both of them may take orders. If each one writes into its own database, some orders will be missing after the move. Both must use the same database, or the old house must only pass its visitors on.

### Asked too early

An impatient colleague visits `app.rides.example` before the record exists. One minute later, you write it. A patient colleague sees the name at once, and the impatient one does not:

```text
minute 0, impatient  nothing
minute 1, the record is written
minute 2, impatient  nothing
minute 2, patient    198.51.100.12
minute 4, impatient  nothing
minute 4, patient    198.51.100.12
minute 6, impatient  198.51.100.12
minute 6, patient    198.51.100.12
```

The resolver has remembered the no, for the 300 seconds from the record of the kind `SOA`. So write the record first, and visit the name afterwards.

### Nothing spreads through the world

People like to say that a change must *propagate*, and that this takes up to 48 hours. It sounds as if the new record travelled slowly around the globe. But nothing travels. The name servers know the new address after a few seconds. Old memories end, one after the other, and each of them at the time that you have written into the record yourself.

The 48 hours have a true core, however. The registry of `com` lets everybody remember the way to your name servers for two days. So if you exchange the name servers themselves, keep the old ones open for at least as long.

## [L3] In practice: where should your program live?

### Who does which work?

Every service needs a building with power, a computer, an operating system, the program itself, and somebody who looks after the data. The kinds of hosting differ only in who does which part:

![The more you rent, the less you look after, but the data is always your job. Five kinds of hosting, and who does which work](images/07-5-the-more-you-rent-the-less.png)

*Five kinds of hosting, and who does which work*

In the column on the left, you own the computer and rent only its place in a **rack**, a tall frame in a data centre. A **virtual machine** is a part of a large computer that behaves like a whole one. On a **platform**, you hand over your program, and the company runs it. A **function** is a program that starts only when a request arrives, and disappears again when nobody needs it; this is often called *serverless*, although there are servers, of course.

The first row never changes. No company in this picture will notice that your program has just deleted the wrong orders. Copies of your data, kept in another place, are always your own job.

### What fits when?

| You have | Take | Because |
| --- | --- | --- |
| Pages that are the same for everybody, such as opening hours | Files only | It is quick and cheap, and there is no program that can break |
| Something that is needed now and then, such as a contact form | Functions | You pay almost nothing while nobody comes |
| An ordinary service and a small team | A platform | You have better things to do than to repair Linux at night |
| Special software, or a wish for full control | A virtual machine | You may change everything, but you also must |
| Heavy work, day and night, or data that must not leave your hands | Your own computers | At this size, the rent costs more than your own people, and only you hold the keys |

### By the month, or by the request?

Prices grow old more quickly than chapters. In March 2026, a small virtual machine with two cores and 4 GB of memory cost [2.99 euros a month](https://www.tomshardware.com/tech-industry/hetzner-to-raise-prices-by-up-to-37-percent-from-april-1) at a large German company. From the middle of June, the price for a new one was [5.49 euros](https://northflank.com/blog/hetzner-cloud-server-price-increases) a month, because memory had become expensive all over the world. But the way to compare stays the same.

The program `rent.py` compares a small machine for 6 dollars a month with functions. For these, Amazon asks [0.20 dollars for a million requests](https://aws.amazon.com/lambda/pricing/?nc2=type_a), and a second price for the time and the memory that they use. The first million requests and a part of the time are free every month. One request needs a tenth of a second here, with 256 MB of memory:

```text
       1,000 requests a day:    0.00 dollars a month
     100,000 requests a day:    0.40 dollars a month
   1,000,000 requests a day:   11.63 dollars a month
  10,000,000 requests a day:  178.13 dollars a month
the same price as the server: 695,483 a day, or 8 a second
```

So for a small service, functions cost almost nothing. When requests arrive all the time, more than 8 in every second, the rented machine is cheaper. But this machine stands alone. If it breaks at night, somebody must get up. The work of people is not in this table, and usually it is the largest number of all.

### Where on the map?

- **Near your visitors.** Every 1,000 kilometres cost at least 10 ms there and back (chapter [4.6](06-networks.md)), and a page needs several trips.
- **Under the right law.** The data of your customers may not go everywhere. For people in Europe, the rules of the GDPR apply, and they ask where the data lies and who can reach it (chapter [3.9](../part-03-data/09-data-responsibility.md)).
- **Not in one building.** Large companies divide the world into **regions**, and a region into several **zones**. Each zone has its own power and its own network. With two zones, your service survives a fire, and with two regions, a flood.

### Five questions before you sign

1. How do I get out again, with all my data?
2. How do I get yesterday’s data back, and have I ever tried it?
3. What does a busy month cost? Many companies charge for every gigabyte that leaves the house.
4. Who answers at three in the morning?
5. Are the contract and the name really mine?

And begin small. Moving is easier than most people believe, as long as you own the name.

## [L3] Rust: bytes from strangers

### A mistake that slept for seventeen years

Every name server and every resolver reads bytes that strangers have written. This is dangerous work. In July 2020, researchers described a mistake in the DNS server of Windows that had been there [for seventeen years](https://research.checkpoint.com/2020/resolving-your-way-into-domain-admin-exploiting-a-17-year-old-bug-in-windows-dns-servers/). A very long answer, made even longer by pointers, led to a size that did not fit into its 16 bits any more. So the program reserved too little memory, and then wrote beyond its end. One answer from a stranger was enough to take over the server.

### Check once, at the door

The crate `names` reads messages in a way that makes this kind of mistake impossible. At its bottom stands one small function. It hands out the next bytes, and it can never look beyond the end of the message:

```rust
    fn take(&mut self, length: usize) -> Result<&'a [u8], Broken> {
        let rest = self.message.get(self.place..).ok_or(Broken::TooShort)?;
        let part = rest.get(..length).ok_or(Broken::TooShort)?;
        self.place += length;
        Ok(part)
    }
```

Everything else is built from this function. The hardest part is a name with its pointers:

```rust
    fn name(&mut self) -> Result<Name<'a>, Broken> {
        let name = Name { message: self.message, place: self.place };
        let mut lowest = self.place;
        let mut behind = None;
        let mut size = 1;
        loop {
            match self.byte()? {
                0 => break,
                length @ 1..=63 => {
                    self.take(length.into())?;
                    size += 1 + usize::from(length);
                    if size > 255 {
                        return Err(Broken::NameTooLong);
                    }
                }
                64..=191 => return Err(Broken::BadLength),
                high @ 192.. => {
                    let place = pointer(high, self.byte()?);
                    if place >= lowest {
                        return Err(Broken::BadPointer);
                    }
                    behind.get_or_insert(self.place);
                    lowest = place;
                    self.place = place;
                }
            }
        }
        self.place = behind.unwrap_or(self.place);
        Ok(name)
    }
```

Look at `lowest`. Every pointer must lead to an earlier place than the last one. So the places become smaller with every jump, and the reading must end. Without this check, a message of 18 bytes could keep a server busy for ever: a name whose pointer leads to itself.

`Message::read` goes through the whole message in this way, once, when it arrives. If anything is wrong, there is no `Message`, only an error. So whoever holds a `Message` knows that its form is right, and never has to check it again.

### Nothing is copied

A name in this crate does not contain any letters. It only remembers where to look:

```rust
/// A name in a message. It copies nothing: it only knows where to look.
#[derive(Clone, Copy)]
pub struct Name<'a> {
    message: &'a [u8],
    place: usize,
}
```

This is quick, and in many languages it would be dangerous. What if the next packet is written over the old one, while somebody still holds a name from it? The program `refused.rs` tries it. It collects the names of all questions, and uses the same memory for every packet:

```rust
    let mut seen: Vec<Name> = Vec::new();
    let mut packet = [0; 1232];
    loop {
        let (length, _) = door.recv_from(&mut packet)?;
        if let Ok(message) = Message::read(&packet[..length]) {
            seen.push(message.name);
        }
    }
```

```text
error[E0502]: cannot borrow `packet` as mutable because it is also borrowed as immutable
  --> refused.rs:11:42
   |
11 |         let (length, _) = door.recv_from(&mut packet)?;
   |                                          ^^^^^^^^^^^ mutable borrow occurs here
12 |         if let Ok(message) = Message::read(&packet[..length]) {
   |                                             ------ immutable borrow occurs here
13 |             seen.push(message.name);
   |             ---- immutable borrow later used here
```

The compiler has understood that the names live inside of the packet. In another language, `seen` would slowly fill with nonsense, and you would find out much later. The repair is small. With `message.name.to_string()`, and with a `Vec<String>` as the list, the letters are copied, and the packet is free again.

### Ten million broken messages

We take four good messages, cut some of them short, change up to four of their bytes by chance, and give them to the reader:

```text
10000000 damaged messages:
   3585582  can still be read
   3710797  TooShort
   1044839  BadLength
    787333  BadPointer
    871449  BadQuestion
71646100 letters in the names that we have read
```

No message stops the program, and none keeps it busy. More than a third can still be read, because a changed byte often hits an address or a time, and a wrong address is still an address. A reader can only check the form. Whether the content is true, nobody can see in the bytes.

### How quick is it?

|  | Time for one message |
| --- | --- |
| Python, `messages.py` | 6.1 to 8.8 µs |
| Rust, all names as text | 0.48 to 0.77 µs |
| Rust, only the check | 0.04 to 0.05 µs |

The crate also contains a small name server, which holds a million names in its memory. We compare it with our server in Python. The program that asks runs on the same two cores:

|  | Names | Memory | Answers per second |
| --- | --- | --- | --- |
| Python, `name_server.py` | 100,000 | 94 MB | 9,200 to 9,700 |
| Rust, `serve` | 1,000,000 | 85 MB | 242,000 to 267,000 |

Most of the time, the server in Rust waits for the kernel, which brings every packet and takes it away again. A single small computer could do the work of a large company. If such companies have hundreds of name servers, they need them because of the distances and because of attacks, and not because of the work.

## [L3] Guarantees and limits

### What you can rely on

| Promised | Not promised |
| --- | --- |
| An answer is not older than its time to live, if everybody on the way plays by the rules | That it is the newest answer |
| All name servers of a zone will agree at some time | That they agree right now |
| A name belongs to one owner at a time | That it is the same owner as last year |
| `NXDOMAIN` is the word of the owner | That the computer behind an address is alive |

### Two people, two answers

Two people can ask for the same name in the same second and get different addresses. Often, their memories are just of different age. Sometimes it is on purpose: a large service gives everybody the address of a house that is near. And in many companies, a name leads to other computers inside of the building than outside. So when a colleague says “it works for me”, first ask which address she sees.

### Two addresses are not a safety net

`api` has two addresses, and the visitors spread over both computers. This is the simplest way to share work. But a name server does not notice when one of the computers dies. It goes on giving out both addresses, and every second visitor first knocks at a dead door. Good programs then try the other address, and simple ones give up. A load balancer (chapter 8.2) asks every few seconds who is still alive.

### A name is not an identity

In the name of a site, only the letters from a to z, digits and hyphens can travel through the network. All other letters are translated:

```text
münchen.example   xn--mnchen-3ya.example    LATIN SMALL LETTER U WITH DIAERESIS
rides.example     rides.example             only the letters a to z
ridеs.example     xn--rids-x4d.example      CYRILLIC SMALL LETTER IE
Do the last two look the same? Are they? False
```

The last two names look the same on the screen. But the last one contains a letter of the Cyrillic alphabet, and it can belong to anybody. Good browsers show the translated form when a name mixes alphabets like this. And even the right name does not prove that the right computer answers. This is the task of certificates (chapter [4.9](09-cryptography-and-https.md)).

### A name is only rented

On December 24, 1999, some users of Hotmail, a service of Microsoft, could not read their mail any more. All servers were healthy. But the login needed the name `passport.com`, and Microsoft had not paid the bill for it. A programmer from Nashville, Michael Chaney, found the reason. On Christmas Day, he [paid the 35 dollars](https://www.linuxtoday.com/developer/linuxpr-merry-christmas-microsoft/) with his own credit card.

Today, most shops leave a forgetful owner some weeks to pay. After that, anybody can rent the name. The new owner gets all the visitors and all the mail that still arrive. So pay for important names years ahead, and let more than one person know the date.

### Names are not secret

Everybody may ask for every name, and there are long lists of names that somebody has once seen. Every name with a certificate even stands in a public list (chapter [4.9](09-cryptography-and-https.md)). So a test server called `secret-new-product.rides.example` is not a secret. Never write a password or a key into a `TXT` record.

## [L3] At scale and in production

### Remember for a long time, or for a short time?

A short TTL makes you quick, because every change arrives soon. What does a long one bring? The program `ttl.py` calculates it for a million visits a day from a thousand resolvers. Each resolver lives in a circle. It asks, remembers the answer for one TTL, and then waits for its next visitor:

```text
remember   questions   at the old address after a move   lost in an outage
for            a day       after 1 minute      1 hour         of 152 minutes
1 minute     328,824                  0%          0%                   100%
5 minutes    153,432                 68%          0%                    99%
1 hour        22,070                 96%          0%                    81%
1 day            996                100%         96%                     5%
```

The last column is the interesting one. All your name servers are gone for two and a half hours, and nobody can ask them. With a TTL of five minutes, almost all visitors stand in the dark. With one day, only 5 percent do, because all others still remember.

So there is no perfect number. Many teams take one hour or more for names that hardly ever change, such as `NS` and `MX`, and a few minutes for the addresses that they may have to change at night.

### Everything hangs on the names

The 152 minutes are not invented. On February 10, 2026, the DNS provider of Clerk, a company that runs the login for many other companies, was gone [for 2 hours and 32 minutes](https://clerk.com/blog/2026-02-10-dns-outage-postmortem). One might expect that nobody could log in any more. But more than 95 percent of the usual requests still arrived, thanks to a long TTL, just as in the last line of our table.

The rest of the story is less pleasant. Clerk wanted to switch to other name servers. But one of its important names was rented at the same company that had just failed, so nobody could change the sign at the registry. And the alarm came late, because the programs that watch the service had the addresses in their memory, too.

Three rules follow from this evening:

1. **Two providers.** Let two companies hold your zone, so that one may fail.
2. **Another shop.** Rent the name somewhere else than at the company that runs your name servers.
3. **Watch past the memory.** Ask every name server directly, and not your resolver.

The third rule is a program of a few lines. `watch.py` asks every server of a zone for the version of its page:

```text
  127.0.0.5   version 2026122401
  127.0.0.15  version 2026122401
  all is well
  127.0.0.5   version 2026122401
  127.0.0.25  version 2026122301
  SOMETHING IS WRONG
  127.0.0.5   version 2026122401
  127.0.0.35  REFUSED: it does not know this zone
  SOMETHING IS WRONG
  127.0.0.5   version 2026122401
  127.0.0.45  no answer
  SOMETHING IS WRONG
```

The second case is the sneaky one. One server has an old page, so half of the visitors get old answers, and nobody understands why.

### Whoever holds the page holds the company

Imagine that a stranger gets into your account at the registrar. With one change, all your visitors and all your mail go to another house. The stranger can even get real certificates for your name. So protect this account better than any other: with a second proof at every login, with very few people, and for important names with a **registry lock**, which allows changes only after a phone call.

### Forgotten signposts

Rides once had a shop at a hosting company, under `shop.rides.example`. The contract has ended, but the alias still stands on the page and leads to the empty house. Whoever rents this house next decides what your customers see under your name. This is called a [subdomain takeover](https://learn.microsoft.com/azure/security/fundamentals/subdomain-takeover). The remedy is the right order. When you build, first the house and then the signpost. When you leave, first the signpost and then the house.

### A house near every visitor

Large services have houses on every continent. There are two ways to lead visitors to the nearest one. With anycast, all houses share one address, and the routers choose (chapter [4.6](06-networks.md)). Or the name server looks at where the question comes from, and gives different answers. Chapter 8.3 builds on this.

### What to watch

- **The end of every contract**, for names as well as for houses, and not only in the calendar of one person.
- **Every name server on its own**, from outside, and whether all of them have the same version.
- **Answers with `SERVFAIL`.** They should be rare, and a sudden rise is an alarm.
- **The records themselves.** If `NS` or `MX` change and nobody in the team has done it, wake somebody up.
- **The copy of your page.** Could you build it up again at another provider today? Try it once a year.

## Summary

- DNS is a phone book that was cut into pages: the root, the endings, and one page for every owner. Each page only knows its own names, and whom to ask for the rest.
- A resolver walks from the root to the answer. It remembers everything on the way, but only for as long as the time to live allows.
- A page on the web needs a name, a signpost and a house. These are three contracts, and they can be with three companies.
- Names are read from right to left, and they are only rented.
- In a zone file, a missing dot turns a complete name into the beginning of a name.
- A name does its work twice. It leads to the computer, and there it chooses the right site.
- Your computer reads its own files before it asks anybody. One dot at the end of a name can save many questions.
- Nothing spreads through the world. Old memories end. So make the TTL short *before* you move.
- A short TTL makes you quick, and a long one carries you through an outage.
- Use two DNS providers, rent the name somewhere else, and watch every name server directly.
- Check bytes from strangers once, completely, at the door.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| DNS | The system that finds the address that belongs to a name |
| Label, top-level domain, subdomain | A part of a name; the part at the right end; a name below another one |
| Root | The first page, which knows all endings |
| Zone, delegation | The part of the tree that one owner looks after; giving a part of it away |
| Record | One line of a zone: name, TTL, group, kind and value; a record that says: this is only another name (`CNAME`) |
| TTL, time to live | How many seconds one may remember a record |
| Resolver | Walks through the tree for others, and remembers |
| Name server, authoritative | Holds zones; its word counts for them |
| `NXDOMAIN`, `SERVFAIL` | The name does not exist; I could not find it out |
| Glue | The address of a name server on the page above it |
| Registry, registrar, registrant | Runs an ending; rents out names; has rented one |
| Hosting, data centre, cloud | Renting computers; the building in which they stand; renting them by the second |
| Shared hosting | Many sites on one computer |
| Virtual machine, platform, function | Three kinds of hosting, and with each one you look after less |
| Region, zone | An area with data centres; a part of it with its own power and network |
| DNS over TLS, DNS over HTTPS | Encrypted questions to the resolver |
| DNSSEC | Signatures that prove who has written a record |
| SPF, DKIM, DMARC | Three records against forged mail |
| Subdomain takeover | A stranger moves into a house to which your signpost still leads |

## Exercises

1. **L1.** Whose site do you visit with each of these? `api.rides.example/museum.test`, `museum.test.rides.example`, `rides.example.museum.test`, `rides.museum.test`.
2. **L1.** A friend has rented the name `anas-cakes.example` and paid for it. But the browser finds no page. Which two things may still be missing?
3. **L1.** The page of Rides does not load. All other pages work, and `nslookup rides.example` shows `198.51.100.10`. Are the names the problem?
4. **L2.** Write down the bytes of the name `api.rides.example` in a message. How long is the whole question?
5. **L2.** The memory of our resolver is empty. One after the other, it is asked for `houses.test`, `museum.test`, `www.rides.example` and `rides.example`. How many questions does it send each time? Think first, and then change `walk.py`.
6. **L2.** The record of `rides.example` has a TTL of 3600. At 12:00, you write a new address. One resolver has asked for the last time at 11:50. When do its customers see the new address? And would it help to change the TTL to 60 at 11:55?
7. **L2.** Write the zone of a museum, `museum.test`. Its page lives at `127.0.0.7`, also with `www`. Its shop runs at another company under the name `museum.shops.test`. The mail goes to `mail.houses.test`, and both name servers belong to the hosting company.
8. **L3.** In a cluster with three endings and `ndots:5`, a service opens 200 connections per second to `api.houses.test`. Every name is asked for `A` and for `AAAA`, and nobody remembers anything. How many questions arrive at the resolver every second? And how many with a dot at the end of the name?
9. **L3.** Delete the line with the address of `ns1.rides` from `example.zone`. What does the resolver say about `rides.example`? And why could `museum.test` live without such a line?
10. **L3.** Teach our resolver to be kind. If all name servers are silent, it should give an answer from its memory that is up to one day too old, with a TTL of 30 seconds. `exercise_10.py` shows whether it works.
11. **L3.** Which kind of hosting would you try first? A page with prices and opening hours. A program that makes a report for ten minutes every night. A price service that answers 50 requests per second, day and night, built by a team of four.
12. **L3.** Import `questions` and `lost` from `ttl.py`. How many questions a day do you get with a TTL of ten minutes? What do you win and what do you lose with six hours?

### Answer sketches

1. The first two belong to Rides. After the slash, the name is over, and `museum.test.rides.example` ends with `rides.example`. The last two belong to whoever has rented `museum.test`.
2. The signpost and the house: a record that leads to an address, and a computer at this address with a page on it.
3. No. The name has led to an address, so its work is done. The problem lies on the way to `198.51.100.10`, or in this house.
4. `03 61 70 69 05 72 69 64 65 73 07 65 78 61 6d 70 6c 65 00`, which is 19 bytes. With 12 bytes in front and 4 behind, the question has 35 bytes.
5. 3, 2, 4 and 0. For `museum.test`, the servers of `test` are already known. `www.rides.example` costs three questions down to the page of Rides, and one more for the name behind the alias. After that, `rides.example` is known.
6. At 12:50, one hour after the last question. The new TTL does not help, because the resolver remembers the old record with its old time. You have to change the TTL one hour before the move.
7. For example like this. The dots at the ends are the point of the exercise:

```text
$ORIGIN museum.test.
$TTL 3600
@     IN SOA    ns1.houses.test. hostmaster.houses.test. 2026122401 7200 3600 1209600 300
@     IN NS     ns1.houses.test.
@     IN NS     ns2.houses.test.
@     IN A      127.0.0.7
www   IN CNAME  @
shop  IN CNAME  museum.shops.test.
@     IN MX     10 mail.houses.test.
```

8. 200 × 4 × 2 = 1,600 every second. With the dot, there are 200 × 2 = 400.
9. After two questions, it gives up with `SERVFAIL`. It knows that it must ask `ns1.rides.example`, but the address of this server stands only on the page that it cannot reach. The name server of `museum.test` is `ns1.houses.test`. It lives in another zone, so the resolver can find its address by beginning at the root once more.
10. `exercise_10.patch` holds a solution with a few lines. After 30 minutes, the name servers become silent. Before the change, the answer is gone after 90 minutes. Now it stays: `after   90 minutes: 198.51.100.10, for 30 s`. Large resolvers do the same, and [RFC 8767](https://www.rfc-editor.org/rfc/rfc8767) describes how.
11. The first one needs only a place for files. The second one is a function, or a small job on a platform that you already have. The third one is far beyond the 8 requests per second from which functions become expensive. A platform fits a team of four, and a virtual machine is cheaper if somebody likes to look after it.
12. With ten minutes, 97,667 questions arrive every day. With six hours, there are only 3,941, and in an outage of 152 minutes, 21 percent of the visits are lost instead of almost all. The price: after a move, it takes six hours until the last visitor comes to the new house.

## Interview questions

**L1. What happens between typing a name and the first packet to the server?** The computer looks into its own memory and files, and then asks its resolver. If the resolver does not remember the answer, it asks the root, the registry of the ending, and the name server of the owner. The address comes back together with a time for which everybody may remember it.

**L1. What is the difference between a domain and hosting?** A domain is a rented name. Hosting is a rented place on a computer. A record in the DNS connects them, so you can change one and keep the other.

**L2. What is the difference between a resolver and a name server?** A name server holds zones and speaks only about them. A resolver holds nothing of its own. It finds answers for others and remembers them for a while.

**L2. When do you use `A`, and when `CNAME`?** `A` gives an address. `CNAME` says that a name is only another name for something, which is useful if a hosting company may change the address. No other record may stand next to a `CNAME`, so it is impossible at the top of a zone, where `SOA` and `NS` must stand.

**L2. What do `NXDOMAIN` and `SERVFAIL` tell you?** `NXDOMAIN` is a clear no from the owner: this name does not exist. `SERVFAIL` means that the resolver could not find out, because the name servers are silent or a signature is wrong.

**L2. How can thousands of sites share one address?** The browser repeats the name inside of the request, in the line `Host`. The server chooses the site by this name.

**L3. You must move a service to a new address without a gap. How do you do it?** Shorten the TTL, and wait until the old TTL is over. Test the new server under its real name. Change the record, keep both servers open with the same data, and watch the old one until it is silent. Then make the TTL long again.

**L3. A colleague says that the change has not propagated yet. What do you think?** Nothing propagates. Some resolver still remembers the old record, and I can say for how long at most. I would ask the name server directly, to see whether the change has really been made.

**L3. Why does DNS need TCP as well?** An answer that is too long for one packet comes back empty, with the mark *truncated*, and the question is repeated with TCP. If a firewall blocks TCP at port 53, a few names fail, and nobody understands why.

**L3. In your cluster, calls to other companies are slow. What do you look at?** At the settings of the names. With `ndots:5` and three endings, one complete name causes four questions, and with two kinds of addresses eight. A dot at the end of the name, or a smaller number, removes the useless ones. A small resolver on every machine helps as well.

**L3. How do the names of a company survive the failure of a provider?** Two providers hold the same zone. The name is rented at a third company, so that the servers can be exchanged at any time. Important records have a long TTL. And the watching programs ask every name server directly, because memories hide an outage.

**L3. What does DNSSEC protect against, and what not?** It proves that a record comes from the owner of the zone and was not changed on the way. It does not encrypt anything, and it does not prove that the right computer answers at the address. And a mistake with the keys makes all names of the zone disappear for resolvers that check.

**L3. Functions or a virtual machine?** Functions if requests are rare or come in short rushes, because you pay only for them. A machine if there is work all the time, or if you need something special. I would also count the working hours of the people, and ask how we would leave again.

## Further reading

- Julia Evans, [Implement DNS in a weekend](https://implement-dns.wizardzines.com): a friendly and free guide to your own resolver in Python. It is the best next step after this chapter. **L2**
- Julia Evans, [Mess with DNS](https://jvns.ca/blog/2021/12/15/mess-with-dns/): a place on the real internet where you can create records, break them, and see who asks. **L2**
- James Kurose and Keith Ross, *Computer Networking: A Top-Down Approach*, 9th edition: chapter 2 explains DNS next to the web and e-mail. **L2**
- Paul Mockapetris, [RFC 1034](https://www.rfc-editor.org/rfc/rfc1034) and [RFC 1035](https://www.rfc-editor.org/rfc/rfc1035), 1987: the two documents that describe DNS. The first one is easy to read, even today. **L3**
- Paul Hoffman and Kazunori Fujiwara, [RFC 9499](https://www.rfc-editor.org/rfc/rfc9499), 2024: all words of DNS, explained carefully. **L3**
- DENIC, [Final report on the outage of May 5, 2026](https://blog.denic.de/en/final-report-dns-outage-of-5-may-2026/): how one of the largest registries explains its own mistake. **L3**
- Sebastiaan Neuteboom and others, [When DNSSEC goes wrong](https://blog.cloudflare.com/de-tld-outage-dnssec/), Cloudflare, 2026: the same evening, seen from a large resolver. **L3**
- Clerk, [Postmortem of February 10, 2026](https://clerk.com/blog/2026-02-10-dns-outage-postmortem): an honest look at a service whose names were gone. **L3**
- Uptime Institute, [Global Data Center Survey 2026](https://intelligence.uptimeinstitute.com/resource/uptime-institute-global-data-center-survey-2026): how the buildings behind the cloud are doing. **L3**

Now Maya’s browser knows the address, and the first packet can leave. But what does it say when it arrives? The next chapter is about the language of the web (4.8).

---

[Contents](../README.md) · [Part IV](README.md) · [← 4.6 Networks](06-networks.md) · [4.8 HTTP and the web →](08-http-and-the-web.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
