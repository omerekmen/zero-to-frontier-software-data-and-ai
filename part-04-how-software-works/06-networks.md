# 4.6 Networks

[Contents](../README.md) · [Part IV](README.md) · [← 4.5 Concurrency](05-concurrency.md) · [4.7 DNS, domains and hosting →](07-dns-domains-and-hosting.md) · [Code](code/)

Maya stands in front of the station in Lisbon and asks for a ride. The server of Rides is in a building near Paris, almost 1,500 kilometres away. Her request passes half a dozen machines on its way, and they belong to different companies. None of them knows the whole way. None of them promises that the message will arrive, and now and then one of them throws a message away. And still, the price is on her screen after less than a tenth of a second, complete and correct. How can something so reliable be made of parts that promise nothing? In this chapter, you will build such a network inside of your own computer, with wires that lose things and routers of a few lines. You will follow a packet from door to door, hide a whole home behind one address, watch how a loss is repaired, write such a repair yourself, and cut a cable to see who notices.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea, wide and near, see for yourself | Explain how a message finds its way, why it can be slow, and where to look when the internet is gone |
| L2 | + Formal setup, the worked example, code | Read addresses and networks, let two programs talk with TCP or UDP, and understand what an error message means |
| L3 | + How it works inside, in practice | Read packets and the tables of routers, explain what a switch, a router and NAT do, and find the layer on which something is broken |
| L4 | + Rust, guarantees and limits, at scale and in production | Say what TCP promises and what it does not, calculate why a line is slow, and explain how networks tell each other the way |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.1 What an application is](01-what-an-application-is.md) | The request that this chapter follows | L1 |
| [2.1 Programming from zero](../part-02-programming-and-tools/01-programming-from-zero.md) and [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Code | L2 |
| [4.3 Operating systems](03-operating-systems.md) and [4.4 Linux and the shell](04-linux-and-the-shell.md) | In practice: the kernel and the command line | L3 |
| [4.5 Concurrency](05-concurrency.md) | Event loops, and waiting with a limit | L3 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |

The programs were run with Python 3.15.2 and Rust 1.100.1 on Linux 6.18. Many of them build a small internet inside of one computer. The phone and the servers in it are real computers of Linux with addresses of their own, and the wires and routers between them are made by hand. These programs need Linux and the rights of the administrator, but you can read the chapter without running them. Times are ranges over four runs.

## [L1] The big idea

### Three tricks against a careless post

Imagine a post office with strange rules. It carries only postcards. A long letter must be cut into many cards, and on every card stand the address of the receiver and the address of the sender. The post promises nothing. A card can get lost, arrive twice, or overtake an older one, and usually nobody tells you.

Would you send a contract with such a post? You can, if you and your friend agree on three tricks:

1. You write a number on every card, so that your friend can put them in order.
2. Your friend confirms every card that has arrived.
3. Whatever is not confirmed after a while, you send again.

Now the contract arrives complete, although the post is as careless as before.

This is how the internet works. The cards are called **packets**. The careless post is **IP**, the Internet Protocol, and the three tricks of the two friends are **TCP**. A **protocol** is nothing more than such rules on which both sides have agreed. Most of what you see on a screen has travelled in this way.

Why would anybody build a careless post? Because it is simple. A machine that promises nothing has nothing to remember, so it can be quick and cheap, and a network of such machines can grow without end. Everything difficult happens at the two ends, in the computers that talk to each other.

### Nobody knows the whole way

How does a card find its receiver? Your phone is connected to a small box at home, the **router**. The router is connected to your provider, the provider to other companies, and so on. Each of them has such routers, only larger ones. Every router has a table with lines like “whoever wants to go there must go to Madrid”. It looks at the address, hands the packet to the next one, and forgets it at once.

![Nobody knows the whole way, each router knows only the next step. The way of a packet through the small internet of this chapter · the numbers above are times for one direction](images/06-1-nobody-knows-the-whole-way-each.png)

*The way of a packet through the small internet of this chapter · the numbers above are times for one direction*

A network belongs to somebody: to a provider, a university, a company. The **internet** is all of these networks together, [almost 78,000](https://blog.apnic.net/2026/01/08/bgp-in-2025/) of them at the beginning of 2026. It has no centre and no owner. The name says what it is: something between networks.

This has a great advantage. On September 6, 2025, cables on the ground of the Red Sea were cut, and a large part of the traffic between Asia and Europe passes there. Microsoft [sent its traffic on other, longer ways](https://www.networkworld.com/article/4052813/red-sea-cable-cuts-trigger-latency-for-azure-cloud-services-across-asia-and-the-middle-east.html). It became slower, but it was not interrupted. No phone had to be told.

### Three words that are often mixed up

- **Wi-Fi** is only the first few metres: radio instead of a cable, between your phone and your router.
- **The internet** is all networks together. It carries packets, and it does not care what is in them.
- **The web** is one of many things that use the internet: pages, and the programs that show them. E-mail, video calls and games are others.

## [L1] Wide and near

People say that their internet is fast, and mean that it is wide. There are two kinds of speed, and they have little to do with each other.

- **Bandwidth** says how much fits through a line in one second. It is like the number of lanes of a motorway, and it is measured in bits per second. One byte has 8 bits.
- **Latency** says how long a packet is on its way. It is like the length of the road, and it is measured in milliseconds.

| What travels | To push it into a line for 100 Mbit per second | To Paris and back |
| --- | --- | --- |
| The request for a ride, 500 bytes | 0.04 ms | 40 ms |
| A photo, 3 MB | 240 ms | 40 ms |
| A film, 4 GB | 320,000 ms, more than five minutes | 40 ms |

For the film, only the width matters. For the ride, only the distance matters. With a line that is ten times as wide, Maya would save less than a twentieth of a millisecond. So an app that feels slow seldom needs a wider line. It needs fewer trips, or a server that is nearer (chapter [4.1](01-what-an-application-is.md)).

The best example for the difference is a truck. Load it with 1,000 disks of 20 TB, and let it drive from Lisbon to Paris in 24 hours. It carries 231 GB per second, as much as 1,850 lines for 1 Gbit per second. But whoever asks a question by truck waits two days for the answer.

The width of a line can be bought. The distance cannot: in a glass fibre, light needs 5 ms for 1,000 kilometres, and nothing is quicker.

## [L1] See for yourself

### Three questions to the network

Your computer can show you the post office at work. Open a terminal, which is called PowerShell on Windows, and ask:

| The question | On Windows | On a Mac | On Linux |
| --- | --- | --- | --- |
| Which address do I have? | `ipconfig` | `ipconfig getifaddr en0` | `ip address` |
| Is somebody there, and how far away? | `ping example.com` | `ping -c 3 example.com` | `ping -c 3 example.com` |
| Which way do my packets take? | `tracert example.com` | `traceroute example.com` | `traceroute example.com` |

An address has four numbers from 0 to 255, such as `192.168.1.20`. Newer ones are longer, with letters and colons in between.

In our small internet, the phone of Maya asks for the server of Rides:

```text
$ ping -c 3 server
PING server (198.51.100.10) 56(84) bytes of data.
64 bytes from server (198.51.100.10): icmp_seq=1 ttl=59 time=40.6 ms
64 bytes from server (198.51.100.10): icmp_seq=2 ttl=59 time=40.8 ms
64 bytes from server (198.51.100.10): icmp_seq=3 ttl=59 time=40.8 ms
```

`ping` sends a small packet and asks for an answer, and `time` says how long both ways took together. This number tells you the best that you can hope for: no question to this server is answered in less than 40 ms.

`traceroute` shows the way, one step after the other:

```text
$ traceroute -q 1 server
traceroute to server (198.51.100.10), 30 hops max, 60 byte packets
 1  home (192.168.1.1)  2.233 ms
 2  lisbon (203.0.113.1)  6.128 ms
 3  madrid (192.0.2.1)  18.167 ms
 4  paris (192.0.2.2)  38.147 ms
 5  centre (198.51.100.1)  40.118 ms
 6  server (198.51.100.10)  40.380 ms
```

Every line is a router, with the time to it and back. The largest jump is between Madrid and Paris, because this is the longest cable. In the real internet, you will see the names of companies, and often a short name of a city in them. A star means that a router has not answered. It is allowed to be silent.

Then a digger cuts the cable in the Pyrenees. The routers tell each other, and a moment later the same command shows another way:

```text
 1  home (192.168.1.1)  2.225 ms
 2  lisbon (203.0.113.1)  6.281 ms
 3  porto (192.0.2.3)  12.184 ms
 4  london (192.0.2.4)  36.177 ms
 5  paris (192.0.2.2)  44.240 ms
 6  centre (198.51.100.1)  46.182 ms
 7  server (198.51.100.10)  46.604 ms
```

The packets now travel over Porto and London. This takes 6 ms longer, and Maya notices nothing.

### When the internet is gone

“The internet does not work” can mean four different things. Ask these questions in this order, and stop at the first “no”:

1. **Do I have an address?** If there is none, or if it begins with 169.254, you are not really connected to the Wi-Fi. Connect again.
2. **Does my router answer?** Its address is called the gateway in the settings, and often it is `192.168.1.1`. Try `ping 192.168.1.1`. If nothing comes back, the Wi-Fi is the problem. Go nearer, or restart the router.
3. **Does a machine far away answer to its number?** Try `ping 1.1.1.1`. If not, the problem lies behind your router. Now it is time to call the provider.
4. **Does a name work?** Try `ping example.com`. If only this fails, the network is fine, and the phone book of the internet is the problem (chapter [4.7](07-dns-domains-and-hosting.md)).

If you can answer all four with yes, your internet works. Then the website that you want has a problem of its own, and you can drink a cup of tea.

## [L2] Formal setup

| Term | Meaning |
| --- | --- |
| Packet | A piece of a message with a header in front of it. The header says from where it comes and where it wants to go. Most packets have at most 1,500 bytes. |
| IP address | The number of a computer in a network. An IPv4 address has 32 bits, written as four bytes: `192.168.1.20`. An IPv6 address has 128 bits: `2001:db8::14`. |
| Network, or prefix | All addresses that begin with the same bits. `192.168.1.0/24` means: the first 24 bits decide. |
| Router | A machine that belongs to several networks, and hands packets from one to the other |
| Gateway | The router to which a computer gives everything that is not for its own network |
| Port | A number from 0 to 65535 that says which program on a computer is meant |
| Socket | The end of a line inside of a program. For the program, it is a file (chapter [4.3](03-operating-systems.md)). |
| Connection | Two programs that know each other. Four numbers name it: address and port of the one, address and port of the other. |
| Round-trip time | How long a small packet needs to the other computer and back |
| Loss | The share of packets that never arrive |
| MTU | The largest packet that a line takes, usually 1,500 bytes |
| Firewall | A router or a kernel that lets some packets through, and drops the others |

### Four layers

A web page, a cable and a price have nothing to do with each other. So the work is divided into layers, and each of them answers one question:

| Layer | Its question | Who does it | Address |
| --- | --- | --- | --- |
| Application | What does the message mean? | Your program, with HTTP, DNS or SSH | A name or a link |
| Transport | Which program is meant, and is everything there? | The kernels at both ends, with TCP or UDP | A port |
| Internet | Which computer is meant, and where is the next step? | Every router, with IP | An IP address |
| Link | How does it reach the next machine? | The network card, with Ethernet or Wi-Fi | The number of the card |

Each layer puts the message of the layer above into an envelope of its own, and does not look inside:

![Every layer puts the message into one more envelope. The order of Maya on its way down through the layers · blue is new, and grey is closed for this layer](images/06-2-every-layer-puts-the-message-into.png)

*The order of Maya on its way down through the layers · blue is new, and grey is closed for this layer*

This is why you can change one layer without touching the others. A web page does not know whether Wi-Fi or a cable has carried it. And a router carries applications that nobody had thought of when it was built.

In job interviews and in the manuals of routers, you will meet another model, the **OSI model** with seven layers. Nobody builds networks with it, but its numbers have survived. “Layer 2” means the link, “layer 3” is IP, “layer 4” is TCP and UDP, and “layer 7” is the application. Layer 1 is the cable itself, and the layers 5 and 6 have no home of their own in practice.

### TCP or UDP?

|  | TCP | UDP |
| --- | --- | --- |
| You get | A line on which bytes flow, in both directions | Single messages |
| Lost packets | Are sent again | Are lost |
| Order | As they were sent | As they come |
| Before the first byte | One trip there and back | Nothing |
| Rides uses it for | Orders, payments, web pages | The position of every car, once per second |

UDP is little more than IP with ports. This sounds like a bad deal, but sometimes it is the right one. If the position of a car gets lost, nobody wants the old one again, because the next one comes in a second.

## [L2] Worked example by hand

### Is this a neighbour?

Before a computer sends a packet, it asks itself one question: does the receiver live in my own network? If so, it sends the packet directly. If not, it gives it to the router. The phone has the address `192.168.1.20/24`. The 24 means that the first 24 bits belong to the network, and the remaining 8 to the computer. So the phone compares the first 24 bits:

```text
11000000.10101000.00000001.00010100  192.168.1.20 asks
11111111.11111111.11111111.00000000  the first 24 bits decide
11000000.10101000.00000001.00011110  192.168.1.30 is a neighbour
11000110.00110011.01100100.00001010  198.51.100.10 is far away
```

The line with the ones is called the **mask**. You will also see it written as four numbers: `255.255.255.0`.

With /24, /16 and /8, the border lies between two bytes, and you can see at once what belongs together. In other cases, you have to calculate. Take `10.20.5.70/26`, one of the databases of Rides:

1. 26 bits belong to the network. The first three bytes are 24 of them, so 2 bits are left for the last byte.
2. The last byte is 70, which is `01000110`. Its first two bits are `01`.
3. The smallest number that begins with `01` is `01000000`, which is 64. The largest one is `01111111`, which is 127.
4. So the network goes from `10.20.5.64` to `10.20.5.127`. It has 64 addresses, because 6 bits are free, and 2 to the power of 6 is 64.

Two of them are not for computers. The first one is the name of the network, and the last one means “everybody here”. A cloud keeps a few more for itself.

| Prefix | Addresses | Example |
| --- | --- | --- |
| /32 | 1 | A single computer |
| /26 | 64 | A few databases |
| /24 | 256 | A home, or an office |
| /16 | 65,536 | A company in the cloud |
| /8 | 16,777,216 | `10.0.0.0/8`, for private networks |
| /0 | 4,294,967,296 | All addresses |

### The longest entry wins

A router has a table of networks, and for each of them the next step. Networks can lie inside of others, so several entries can fit. The rule is simple: the longest prefix wins, because it says the most. This is the table of a router in our company:

| Network | Next step |
| --- | --- |
| `0.0.0.0/0` | Out into the internet |
| `10.0.0.0/8` | To the office |
| `10.20.0.0/16` | To the data centre |
| `10.20.5.64/26` | To the databases |

Try it for `10.20.5.130`. The first entry fits every address, because no bit has to agree. The second one fits, and the third one, too. The fourth one ends at 127, so it does not fit. The longest of the three is /16, and the packet goes to the data centre. The program `subnets.py` checks this and three other addresses:

```text
10.20.5.70    4 entries fit, 10.20.5.64/26 wins: to the databases
10.20.5.130   3 entries fit, 10.20.0.0/16 wins: to the data centre
10.9.9.9      2 entries fit, 10.0.0.0/8 wins: to the office
198.51.100.10 1 entries fit, 0.0.0.0/0 wins: out into the internet
```

Python can do all of this for you, with the module `ipaddress`. But whoever can do it by hand finds a mistake in a configuration much faster.

### Addresses with a special meaning

| Addresses | Meaning |
| --- | --- |
| `127.0.0.1`, also called `localhost` | This computer itself. Nothing leaves it. |
| `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | Private. Everybody may use them inside, and no router of the internet knows a way to them. |
| `169.254.0.0/16` | “Nobody has given me an address.” |
| `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` | Only for books and examples. This chapter uses them. |

## [L2] Code: two programs talk

### An order with TCP

Two functions are enough for a server and its visitor. This is `order.py`:

```python
def serve() -> None:
    with socket.create_server(("", 8000)) as door:
        while True:
            connection, _ = door.accept()
            with connection, suppress(ValueError):  # some visitors talk nonsense
                city, km = connection.recv(1000).decode().split()
                price = 325 + 95 * float(km)
                connection.sendall(f"{city}: {price:.0f} cents\n".encode())


def order(address: str) -> None:
    with socket.create_connection((address, 8000), timeout=3) as connection:
        connection.sendall(b"Lisbon 4.2\n")
        print(connection.recv(1000).decode(), end="")
```

Try it with two terminals on your own computer. Start `python order.py serve` in the first one, and `python order.py localhost` in the second one. The answer is `Lisbon: 724 cents`. In our small internet, the same two programs talk over five routers, and not a single line has to change. This is what the layers are good for.

- **`create_server`** opens a door at a port. The empty address means that everybody may come. With `localhost` instead, only programs on the same computer can come in, and this is the right choice for everything that the world should not see, such as a database.
- **`accept`** waits for a visitor and returns a new socket for this visitor alone. The door stays open for the next one. So thousands of visitors can use the same port at the same time: each connection has its own four numbers.
- **`create_connection`** goes to a door. Its own port does not matter, so the kernel chooses a free one.
- **`recv(1000)`** returns as soon as anything has arrived, and at most 1,000 bytes. Remember this for the next layer.

### A position with UDP

With UDP, there is no connection and no `accept`, only a letterbox with a number. This is `positions.py`:

```python
def listen() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as letterbox:
        letterbox.bind(("", 9000))
        while True:
            message, (address, port) = letterbox.recvfrom(1500)
            print(f"{address}:{port} says: {message.decode()}", flush=True)


def tell(address: str) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as post:
        post.sendto(b"Ana is at 38.7139 -9.1394", (address, 9000))
```

Whoever sends learns nothing. The message can be lost, the program can be switched off, and `sendto` returns happily all the same.

### The fourth message gets lost

What happens when the post is careless? In `ten.py`, the phone of a driver sends ten positions, one every 20 ms, once with UDP and once with TCP. Each time, our wire swallows the fourth one. How long does it take until the program on the server has each message?

```text
message       1    2    3    4    5    6    7    8    9   10
UDP ms       20   20   21    –   21   20   21   20   21   21
TCP ms       21   21   21   82   61   41   21   21   21   21
```

![After one lost packet, UDP has a gap, and TCP has a pause. Ten positions of a driver, one every 20 ms, from sending to the moment when the program has them · measured by ten.py](images/06-3-after-one-lost-packet-udp-has.png)

*Ten positions of a driver, one every 20 ms, from sending to the moment when the program has them · measured by ten.py*

With UDP, the fourth message is gone, and all others come in time. With TCP, nothing is missing. But the kernel may not hand over the messages 5, 6 and 7 before it has the fourth one again, because it has promised the right order. So four messages arrive in the same moment.

For an order, this is exactly right. For a car that moves, it is wrong: the program waits for an old position while newer ones are already there. This waiting behind a lost packet is called **head-of-line blocking**. Video calls and fast games use UDP because of it, and so does HTTP/3 (chapter [4.8](08-http-and-the-web.md)).

## [L2] Code: a stream, and not a row of messages

TCP has a property that surprises nearly everybody once. In `glued.py`, the phone sends three orders, one after the other, and then the server reads:

```text
sent 3 orders, received: b'Lisbon 4.2Madrid 3.1Porto 7.5'
```

TCP carries bytes, and knows nothing of messages. It is a pipe, and not a row of parcels. Where one `sendall` ends and the next one begins gets lost on the way. The opposite happens as well. A single message of 300,000 bytes arrives in pieces:

```text
sent 300000 bytes, received pieces of: [65482, 95232, 139286]
```

This mistake can hide for years. On your own computer, a small message nearly always arrives alone and in one piece. Over a real distance, with many visitors, it does not. Our `order.py` makes this mistake, too, and so do the three servers of chapter [4.5](05-concurrency.md): they trust that one `recv` brings exactly one order.

So messages need borders, and your program has to draw them. There are two usual ways: a sign at the end, such as a new line, or the length in front. This is the second one:

```python
def send(connection: socket.socket, message: bytes) -> None:
    """Writes the length in front of the message, always with four bytes."""
    connection.sendall(len(message).to_bytes(4) + message)


def exactly(connection: socket.socket, size: int) -> bytes:
    """Reads on until all bytes are there."""
    data = b""
    while len(data) < size:
        piece = connection.recv(size - len(data))
        if not piece:
            raise ConnectionError("the line went dead in the middle of a message")
        data += piece
    return data


def receive(connection: socket.socket) -> bytes:
    size = int.from_bytes(exactly(connection, 4))
    if size > LARGEST:
        raise ValueError(f"a message of {size} bytes? No, thank you")
    return exactly(connection, size)
```

Now every message arrives as it was sent:

```text
Lisbon 4.2
Madrid 3.1
Porto 7.5
300000 bytes
a message of 1195725856 bytes? No, thank you
```

The last line shows what the limit is for. A visitor has sent `GET / HTTP/1.1`, with which a web browser begins, and our server has taken the four letters of ` GET  ` for a length. **Never trust a number that comes from the network.** Without the limit, four bytes would be enough to make the server wait for more than a gigabyte. And if you ever find the number 1195725856 in a log, you now know who was there.

If your messages are lines of text, `connection.makefile()` does this work and gives you whole lines. HTTP uses both ways: its headers end with an empty line, and one of them says how long the rest is (chapter [4.8](08-http-and-the-web.md)).

## [L2] Code: when nobody opens

A program on a network must expect that nobody answers. How does it notice? In `doors.py`, the phone knocks at seven doors, each time with a limit of three seconds:

```text
a program is waiting            connected after 44 ms, answer after 85 ms
nobody is waiting               ConnectionRefusedError: Connection refused after 41 ms
waiting, but only at localhost  ConnectionRefusedError: Connection refused after 41 ms
a program that hangs            connected after 41 ms, TimeoutError: timed out after 3044 ms
a firewall that says nothing    TimeoutError: timed out after 3002 ms
no such computer                OSError: No route to host after 40 ms
no such network                 OSError: Network is unreachable after 6 ms
the firewall, without a limit   TimeoutError: Connection timed out after 135 s
```

- **“Refused” is good news.** The computer is alive, and its kernel has said at once that no program waits at this port. So the program is not running, or the port is wrong. Or, as in the third line, the program listens only to `localhost`. Many stories that begin with “but it works on my computer” end here.
- **Silence means nothing at all.** The firewall throws the packet away without a word. Perhaps the packet got lost, perhaps the computer is switched off, and perhaps somebody does not want you. The phone cannot know, so it tries again and again. Without a limit, it gives up after more than two minutes, and no user waits so long.
- **Connected does not mean that somebody is at home.** The fourth program has opened its door, and then it hangs. The kernel greets every visitor in its name, so there is a connection after 41 ms, but never an answer. This is why you need a limit for the answer as well, and not only for the connection. In Python, `timeout` sets both.
- **“Unreachable” comes from a router.** “No route to host” means that the last router knows the network, but not this computer. “Network is unreachable” means that nobody even knows the network. Here, the router in Lisbon says so, and therefore the answer is there after only 6 ms.

So the message and the time together tell you where to look. And one rule follows from the last line: **give every connection a limit.** A few seconds are enough for most programs that people wait for.

## [L3] How it works inside: a packet, byte by byte

This is what really travels through the air when `positions.py` tells where Ana is:

![28 of the 53 bytes only say where the message belongs. A packet from the Wi-Fi of the small internet, sent by positions.py · every byte as two hexadecimal digits](images/06-4-28-of-the-53-bytes-only.png)

*A packet from the Wi-Fi of the small internet, sent by positions.py · every byte as two hexadecimal digits*

The program `packet.py` takes this packet apart. Follow some of its fields with a pencil:

- **The addresses.** `c0 a8 01 14` is 192, 168, 1 and 20.
- **The port.** `23 28` is 35 × 256 + 40 = 9000. Networks write the byte with the highest value first. Your processor does it the other way round (chapter [4.2](02-how-a-computer-runs-a-program.md)). So every program that builds a header has to turn the bytes, and forgetting it is a classic mistake. In Python, `int.from_bytes` and the `!` of the module `struct` do it for you.
- **The steps.** `40` is 64. Every router takes one away, and whoever reaches zero throws the packet away. So a packet cannot travel in a circle for ever. The field is called **TTL**, time to live, although it counts steps and not time.
- **One piece.** Long ago, routers could cut a packet that was too large for the next line. Today, almost everybody forbids it, and this is what `40 00` says.

### A sum that finds mistakes

How does a router notice that a bit has changed on the way? The sender adds up the pairs of bytes of the header, without the checksum itself:

```text
4500 + 0035 + b59c + 4000 + 4011 + c0a8 + 0114 + c633 + 640a = 366db
```

This is one digit too many, so the 3 is added at the other end: `66db` + 3 = `66de`. Then every bit is turned, 0 to 1 and 1 to 0. The result is `9921`, exactly what the packet says. In Python:

```python
def checksum(data: bytes | bytearray) -> bytes:
    """Adds up all pairs of bytes, brings back what is too much, and turns every bit."""
    data = data + bytes(len(data) % 2)
    total = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while total > 0xFFFF:
        total = (total >> 16) + (total & 0xFFFF)
    return (0xFFFF - total).to_bytes(2)
```

The rule is from 1981, and it had to be quick, not clever. It finds every single wrong bit, but not two mistakes that cancel each other out, and not two pairs that have changed places. Whoever must be sure that a file has arrived unchanged compares a real fingerprint at the end (chapter [4.9](09-cryptography-and-https.md)).

## [L3] How it works inside: a router by hand

### Look up, and pass on

What does a router do all day? This is the heart of ours, from `internet.py`:

```python
    def receive(self, packet: bytes, wire: Wire) -> None:
        target, steps_left = IPv4Address(packet[16:20]), packet[8]
        route = self.look_up(target)
        if target == self.address:
            self.answer(packet)
        elif steps_left <= 1:
            self.complain(packet, TOO_OLD)
        elif route is None:
            self.complain(packet, NO_NETWORK)
        elif route.wire is None:
            self.complain(packet, NO_COMPUTER)
        elif len(packet) > route.wire.largest:
            self.complain(packet, TOO_LARGE, route.wire.largest)
        else:
            self.send(change(packet, (8, bytes([steps_left - 1]))), route.wire)
```

The last line is the work: take one step away, and send the packet to the next one. Everything before it is about things that can go wrong. The router complains with small packets of a protocol of its own, **ICMP**. `ping` uses the same protocol.

To find the way, the router follows the rule from the worked example:

```python
    def look_up(self, address: IPv4Address) -> Route | None:
        """Several entries can fit. The longest one wins, because it says the most."""
        fitting = [network for network in self.routes if address in network]
        if not fitting:
            return None
        return self.routes[max(fitting, key=lambda network: network.prefixlen)]
```

Nothing in this class remembers a packet or a connection. So a router can serve millions of people, and if it fails, another one can take its place in the middle of a conversation.

### A wire has a length, a width and a queue

The wires are made by hand, too. Three lines contain everything that the L1 layer has said about speed:

```python
        begins = max(clock.now, self.free_at[sender.name])  # others are waiting, too
        ends = begins + 8 * len(packet) / self.width  # a wide wire is quicker here
        arrives = ends + self.length  # and a short wire here
```

In front of every wire, there is a queue. When more packets arrive than the wire can take, they wait, and when the queue is full, the next packet is thrown away. This is how most packets get lost: not because a cable is broken, but because too many people want to use it at the same time.

### How to ask for the way

No packet knows by which way it has come. So how can `traceroute` print a list of all routers? With a trick. It sends a packet that may take only one step. The first router must throw it away, and complains. The complaint carries the address of the router. The next packet may take two steps, and so on, until the goal itself answers. In our own `trace.py`, one function is enough:

```python
def who_complains(address: str, steps: int) -> tuple[str, float] | None:
    """Sends a packet that may take only so many steps, and waits for the complaint."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        sender.setsockopt(socket.IPPROTO_IP, socket.IP_TTL, steps)
        sender.setsockopt(socket.IPPROTO_IP, socket.IP_RECVERR, 1)  # keep complaints
        start = time.perf_counter()
        sender.sendto(b"", (address, 33434))  # hopefully nobody listens at this port
        ear = select.poll()
        ear.register(sender, 0)
        if not ear.poll(1000):
            return None
        _, [(_, _, complaint)], _, _ = sender.recvmsg(0, 100, socket.MSG_ERRQUEUE)
        ms = 1000 * (time.perf_counter() - start)
        return socket.inet_ntoa(complaint[20:24]), ms
```

```text
 1  home    192.168.1.1      2.6 ms
 2  lisbon  203.0.113.1      6.4 ms
 3  madrid  192.0.2.1       18.4 ms
 4  paris   192.0.2.2       38.5 ms
 5  centre  198.51.100.1    40.5 ms
 6  server  198.51.100.10   40.7 ms
```

Read such a list with care. For a router, complaining is unimportant work, which it does late or not at all. So a line without an answer proves nothing as long as the lines after it are there. The same is true for a single slow line. Only a delay that stays until the last line is real. And the way back can be a different one, which you do not see at all.

## [L3] How it works inside: one home, one address

### Who has this address?

IP finds the right computer, but the last few metres belong to another layer. A cable knows nothing of IP. It knows only network cards, and every card has a number of its own, the **MAC address**, with six bytes. So before the phone can send its first packet, it has to ask. The program `neighbours.py` connects three computers with a switch, and prints everything that enters it:

```text
$ ping -c 1 198.51.100.10
phone  to everybody  Who has 192.168.1.1? Tell 192.168.1.20
router to phone      192.168.1.1 lives at 02:00:00:00:00:01
phone  to router     a packet for 198.51.100.10
$ ping -c 1 192.168.1.30
phone  to everybody  Who has 192.168.1.30? Tell 192.168.1.20
laptop to phone      192.168.1.30 lives at 02:00:00:00:00:30
phone  to laptop     a packet for 192.168.1.30
laptop to phone      a packet for 192.168.1.20
```

This question and its answer are called **ARP**. Now look at the third line. The outer envelope is addressed to the router, but the letter inside to the server. Every router on the way throws the outer envelope away and writes a new one, with the card of the next machine. The letter inside keeps its address until the end.

The **switch** connects the machines of one network. Ours is made by hand, and this is all of it:

```python
    def receive(self, frame: bytes, wire: Wire) -> None:
        target, source = frame[:6], frame[6:12]
        self.doors[source] = wire  # whoever sends from there also lives there
        for door in [self.doors[target]] if target in self.doors else self.wires:
            if door is not wire:
                door.carry(frame, self)
```

Nobody has to tell a switch anything. It learns from every frame that it sees, and as long as it does not know somebody, it asks at all doors. A router is different. It connects networks, and somebody has to tell it the way. The box in your home is both in one, together with a radio for the Wi-Fi.

### Two devices behind one address

The provider has given the home of Maya a single address, `203.0.113.7`. But her phone and her laptop are online at the same time. How does an answer find the right one? Their own addresses do not help, because millions of homes use the same private ones. In `home.py`, both of them visit the server, and by chance both use the same port:

```text
the phone  believes    192.168.1.20:5000
the server sees        203.0.113.7:40000
the laptop believes    192.168.1.30:5000
the server sees        203.0.113.7:40001

the table of the home router
    192.168.1.20:5000     <->  port 40000
    192.168.1.30:5000     <->  port 40001

a stranger wants to come in
    to 203.0.113.7     TimeoutError: timed out
    to 192.168.1.20    OSError: [Errno 101] Network is unreachable
```

The router has secretly rewritten both packets. It replaces the address by its own, and the port by a free one, and it writes both into a table. When an answer comes, it looks up the port and changes everything back. This is called **NAT**, network address translation. Here is the way out, and the way in looks the same with the sides changed:

```python
    def send(self, packet: bytes, wire: Wire) -> None:
        if wire is self.wires[-1]:  # out into the world
            place = 24 if packet[9] == ICMP else 20  # where the port of the sender is
            who = packet[12:16], packet[place : place + 2]
            if who not in self.table:
                self.table[who] = next(self.ports).to_bytes(2)
            packet = change(packet, (12, self.outside), (place, self.table[who]))
        super().send(packet, wire)
```

Three things follow from this table:

- **Nobody can call you.** If a packet comes from outside and its port is not in the table, the router does not know whom it is for, and drops it. This protects a home. It is also the reason why you cannot simply run a server for your friends on your laptop.
- **The table forgets.** Ours keeps everything for ever. A real router deletes an entry when nothing has passed for some minutes. Then a quiet line is dead, and neither end has been told (L4).
- **An address is not a person.** Behind one of them, there can be a family, an office with 500 people, or thousands of customers of a mobile provider. Whoever blocks an address blocks them all.

### Longer addresses

IPv4 has 4.3 billion addresses, and there are more people than that. NAT has hidden this for thirty years. **IPv6** solves it: with 128 bits, every device can have an address of its own again. On March 28, 2026, [more than half of the users of Google](https://pulse.internetsociety.org/blog/18-years-later-ipv6-reaches-majority) came with IPv6, for the first time. Everything in this chapter stays true, only the addresses are longer. But make sure that your servers listen to both. Ours do not, because they stay as simple as possible. In Python, the parameter `dualstack_ipv6` of `create_server` opens one door for both.

## [L3] How it works inside: a connection

### One question, one answer

How does TCP turn careless packets into a reliable line? The program `visit.py` writes down every packet that passes the Wi-Fi at home while the phone asks for a price:

```text
   0.0 ms  phone   SYN
  40.2 ms  server  SYN, ACK 1
  40.5 ms  phone   ACK 1
  40.7 ms  phone   bytes 1 to 5, ACK 1           "ride"
  80.9 ms  server  ACK 6
  81.1 ms  server  bytes 1 to 10, ACK 6          "724 cents"
  81.1 ms  server  FIN, ACK 6
  81.2 ms  phone   ACK 11
  81.4 ms  phone   FIN, ACK 12
 121.6 ms  server  ACK 7
```

![A new connection costs one trip before the first question. One question and one answer over a new connection · every arrow needs 20 ms, measured by visit.py](images/06-5-a-new-connection-costs-one-trip.png)

*One question and one answer over a new connection · every arrow needs 20 ms, measured by visit.py*

- **The beginning.** Every byte on a connection has a number, and both sides choose a secret number at which they begin to count. With SYN, each side tells its first number to the other one, and with ACK, each side confirms what it has heard. The middle packet does both, so three packets are enough. This is the **three-way handshake**. (Our program shows the numbers as if they began at 0, like most tools.)
- **The question.** “Bytes 1 to 5” is the text, with the new line at its end. The answer “ACK 6” means: I have everything before byte 6, and byte 6 is the next one that I expect.
- **The end.** FIN means: I have nothing more to say. Each side says it for itself, because one of them can still be talking when the other one has finished.

The question has needed two trips, one to connect and one to ask. So a small question over a new connection takes twice as long as over an open one. With encryption, another trip is added (chapter [4.9](09-cryptography-and-https.md)).

### One packet gets lost

Now the phone asks for a map. The answer has eight packets, and our wire swallows the third one. These are the interesting lines:

```text
  81.0 ms  server  bytes 1 to 1448, ACK 5
  81.0 ms  server  bytes 1449 to 2896, ACK 5
  81.1 ms  server  bytes 4345 to 5792, ACK 5
  81.1 ms  server  bytes 5793 to 7240, ACK 5
  81.3 ms  phone   ACK 1449
  81.3 ms  phone   ACK 2897
  81.3 ms  phone   ACK 2897
  81.3 ms  phone   ACK 2897
 121.8 ms  server  bytes 2897 to 4344, ACK 5
 122.0 ms  phone   ACK 11586
```

The bytes from 2897 to 4344 are missing. The phone keeps whatever comes after the gap, but it can only repeat: “I still wait for 2897”. (In a field that our program does not show, it also says which later pieces it already has.) After a few of these, the server understands and sends the missing piece again, and only this one. At once, the phone confirms everything up to the end.

The loss has cost one trip, 40 ms. No program had to do anything, and no program has noticed it.

### When nobody confirms anything

Sometimes all later packets get lost as well, or there are none. Then no repeated ACK comes, and only a clock can help. The kernel always measures how long a confirmation usually takes. If one is overdue, it sends the packet again, and doubles its patience before the next attempt. This becomes important when a cable breaks, as the L4 layer will show.

## [L3] How it works inside: how much at once?

If the server sent one packet and then waited for its confirmation, it would be terribly slow: 1,448 bytes for every trip. So it sends many packets before the first confirmation is back. The number of bytes that may be on their way is called the **window**. Two sides limit it:

- **The receiver** says in every packet how much room it has left. If the program does not read, the room shrinks to zero, and the sender has to stop. This is **flow control**.
- **The network** says nothing. The sender must find out itself how much it can take. This is **congestion control**.

How does one find out something that nobody says? By trying. A new connection begins with ten packets. If they are confirmed, it sends twenty, then forty, and so on. This is called **slow start**, although it doubles with every trip. You can measure it. In `stairs.py`, the phone fetches pages of different sizes over a wire on which a trip there and back takes 100 ms:

![The first 14 KB arrive in one trip, and then every doubling needs one more. Pages of 41 sizes, each over a new connection, 100 ms there and back · middle values of four runs of stairs.py](images/06-6-the-first-14-kb-arrive-in.png)

*Pages of 41 sizes, each over a new connection, 100 ms there and back · middle values of four runs of stairs.py*

Up to 14 KB, one trip is enough, because ten packets with 1,448 bytes fit into it. For 43 KB, it takes two, and for 101 KB three. The wire has 1 Gbit per second, so its width plays no part at all. Only two dots, at 380 and 440 KB, lie above the line. There, the receiver was the limit: the phone had announced too little room. Three things follow:

- What a visitor should see first belongs in the first 14 KB of a page.
- An open connection is valuable. Whoever uses it again saves the handshake, and does not begin at the bottom of the stairs. Every good library for HTTP keeps its connections open.
- A server that is nearer helps twice: every step of the stairs becomes shorter.

### Politeness holds the internet together

When a packet gets lost, the sender concludes that a queue on the way is full. It makes its window smaller, and then lets it grow again, step by step. The usual method in Linux is called **CUBIC**.

Everybody profits from this politeness. In October 1986, when computers did not have it yet, the speed between two places that were only 400 yards apart [fell from 32,000 to 40 bits per second](https://people.eecs.berkeley.edu/~sylvia/cs268/papers/congavoid.pdf). The queues were full, packets got lost, and all computers sent them again at once, which made the queues even fuller. Van Jacobson and Michael Karels found the reason, and slow start is one of their repairs.

## [L3] In practice

### From the bottom to the top

When something does not work, do not guess. Begin at the lowest layer and go up. The first “no” is the place of the problem:

| The question | The command | If the answer is no, look at |
| --- | --- | --- |
| Do I have an address and a gateway? | `ip address` and `ip route` | The cable, the Wi-Fi, or whoever gives out addresses |
| Does the gateway answer? | `ping 192.168.1.1` | The local network |
| Does a machine far away answer? | `ping 1.1.1.1` | The provider, or a route |
| Does the name have an address? | `dig example.com` | The names (chapter [4.7](07-dns-domains-and-hosting.md)) |
| Is the door open? | `nc -v -z -w 3 example.com 443` | “Refused”: the program. Silence: a firewall |
| Does the program answer? | `curl -v https://example.com` | The program, or its certificate (chapter [4.9](09-cryptography-and-https.md)) |

Some networks drop every `ping`. So a missing answer in the second or third line proves nothing if a later line works.

### Three tools

**Who is waiting on this computer?** `ss -tln` lists all open doors for TCP. The local address says who may come: `0.0.0.0` means everybody, and `127.0.0.1` only this computer. With `sudo ss -tlnp`, you also see the programs. On a Mac, take `lsof -nP -iTCP -sTCP:LISTEN`.

```text
$ ss -tln
State  Recv-Q Send-Q Local Address:Port Peer Address:PortProcess
LISTEN 0      128          0.0.0.0:8000      0.0.0.0:*
```

**Is this door open?** `nc` knocks and tells you what it hears. These are an open door, a closed one and a silent firewall:

```text
$ nc -v -z -w 3 server 8000
Connection to server (198.51.100.10) 8000 port [tcp/*] succeeded!
$ nc -v -z -w 3 server 8001
nc: connect to server (198.51.100.10) port 8001 (tcp) failed: Connection refused
$ nc -v -z -w 3 server 5432
nc: connect to server (198.51.100.10) port 5432 (tcp) timed out: Operation now in progress
```

**What really passes?** `tcpdump` shows every packet at a network card. This is an order from `order.py`, seen by the server. We have left out some details:

```text
$ tcpdump -n -c 9 port 8000
23:56:13.692330 IP 203.0.113.7.40003 > 198.51.100.10.8000: Flags [S], seq 3554231385, length 0
23:56:13.692380 IP 198.51.100.10.8000 > 203.0.113.7.40003: Flags [S.], seq 3985788924, ack 3554231386, length 0
23:56:13.732863 IP 203.0.113.7.40003 > 198.51.100.10.8000: Flags [.], ack 1, length 0
23:56:13.732981 IP 203.0.113.7.40003 > 198.51.100.10.8000: Flags [P.], seq 1:12, ack 1, length 11
23:56:13.732999 IP 198.51.100.10.8000 > 203.0.113.7.40003: Flags [.], ack 12, length 0
23:56:13.733273 IP 198.51.100.10.8000 > 203.0.113.7.40003: Flags [P.], seq 1:19, ack 12, length 18
23:56:13.733307 IP 198.51.100.10.8000 > 203.0.113.7.40003: Flags [F.], seq 19, ack 12, length 0
23:56:13.773662 IP 203.0.113.7.40003 > 198.51.100.10.8000: Flags [.], ack 19, length 0
23:56:13.777349 IP 203.0.113.7.40003 > 198.51.100.10.8000: Flags [F.], seq 12, ack 20, length 0
```

`[S]` is SYN, `[F.]` is FIN, `[P.]` carries data, and the dot is an ACK. An `[R]` would mean that one side has broken off. The server sees the router of Maya, and not her phone. When two teams discuss whose fault it is, watch the same packet at both ends. Then you know how far it has come, and the discussion is over. The program Wireshark shows the same in a window, on every system.

### 40 milliseconds out of nowhere

In `stall.py`, the phone sends an order in two pieces, first the city and then the kilometres. The server answers as soon as it has both. Everything happens on one computer, so there is no distance at all:

```text
in two pieces                 43.08 ms for each order
in two pieces, TCP_NODELAY     0.04 ms
in one piece                   0.03 ms
```

Two good ideas get in each other’s way. The sender keeps a small piece back while an earlier one is not confirmed yet, because it hopes to fill a whole packet. This is the **algorithm of Nagle**. The receiver waits up to 40 ms with its confirmation, because it hopes to send it together with an answer. This is the **delayed ACK**. Now each of them waits for the other one. The best repair is to hand over the whole message with one `sendall`. The other one is the option `TCP_NODELAY`, which switches the first idea off. If you ever find 40 ms for which there is no reason, think of this.

### A network for Rides

In a cloud, you plan your own networks. This is a first plan for Rides:

| Network | Who lives there | Who may come in |
| --- | --- | --- |
| `10.20.0.0/20` | The load balancer | Everybody, but only at port 443 |
| `10.20.16.0/20` | The servers of Rides | Only the load balancer, at port 8000 |
| `10.20.32.0/20` | The databases | Only the servers, at port 5432 |

Two thoughts are behind it. First, only the load balancer has a public address. Nobody in the world can even knock at the door of a database. Second, the addresses are chosen with care. Two networks with the same addresses can never be connected, and one day you will want to connect yours with an office, a partner or a second cloud. So do not take `192.168.1.0/24` or `10.0.0.0/24`, which half of the world uses already. Chapter 9.3 builds such networks.

### What you see, and what it may mean

| What you see | What it may mean | What you can do |
| --- | --- | --- |
| “Connection refused” | Nobody listens at this port, or only at `localhost` | `ss -tln` on the server |
| A timeout | A firewall, a wrong address, or a server that is switched off | Try from a machine that is nearer, and watch with `tcpdump` |
| It works with the address, but not with the name | The names | Chapter [4.7](07-dns-domains-and-hosting.md) |
| “Address already in use” | Another program has this port, or the old one has not ended yet | `sudo ss -tlnp` |
| Small answers come, large ones hang | The packets are too large for a line on the way | See “When large things get stuck” (L4) |
| Every request takes 40 ms longer | A message in small pieces | One `sendall`, or `TCP_NODELAY` |
| Quiet connections die after some minutes | A router, a firewall or a load balancer has forgotten them | Signs of life (L4) |
| “Connection reset by peer” | The other program has crashed or closed the line, or somebody on the way has forgotten it | Look into its log, and try again if this is safe |
| “Cannot assign requested address” | All ports for new connections are used up | Keep connections open (L4) |

### Five habits

1. Give every connection and every answer a limit.
2. Try again only if this is safe, and with growing pauses. Asking twice for a price is harmless. Ordering twice is not, unless the server can recognise the second order (chapter [5.10](../part-05-software-design-and-construction/10-api-design.md)).
3. Keep connections open, and use them again.
4. Never trust a number that comes from the network.
5. Open a door to the world only if the world needs it.

## [L3–L4] Rust

### Two careful ends

Let us build the three tricks from the beginning of this chapter ourselves: numbers, confirmations, repetition. The crate `postcards` has a sender and a receiver. They know nothing of sockets and clocks. Somebody tells them what has arrived and what time it is, and asks them what to send. The sender remembers which cards are on their way:

```rust
pub struct Sender {
    cards: Vec<Vec<u8>>,
    next: usize,                       // the first card that was never sent
    on_the_way: BTreeMap<usize, Time>, // cards without a receipt, and when they left
    window: usize,                     // so far it may run ahead of the oldest of them
    patience: Time,                    // so long it waits for a receipt
}
```

```rust
    /// The card that should leave now, if there is one.
    pub fn card(&mut self, now: Time) -> Option<(usize, &[u8])> {
        let late = |(_, left): &(&usize, &Time)| **left + self.patience <= now;
        let oldest = self.on_the_way.keys().next().copied().unwrap_or(self.next);
        let number = if let Some((&number, _)) = self.on_the_way.iter().find(late) {
            number // no receipt has come, so send it again
        } else if self.next < self.cards.len() && self.next < oldest + self.window {
            self.next += 1;
            self.next - 1
        } else {
            return None;
        };
        self.on_the_way.insert(number, now);
        Some((number, &self.cards[number]))
    }

    /// Somebody has confirmed a card.
    pub fn receipt(&mut self, number: usize) {
        self.on_the_way.remove(&number);
    }
```

The receiver puts the cards in order, and keeps those that come too early:

```rust
    /// Takes a card, in any order, and even twice. Send a receipt for each one:
    /// if it comes twice, the first receipt was probably lost.
    pub fn take(&mut self, number: usize, content: &[u8]) {
        if number >= self.next {
            self.early.insert(number, content.to_vec());
        }
        while let Some(content) = self.early.remove(&self.next) {
            self.text.extend(content);
            self.next += 1;
        }
    }
```

This is all. TCP gives one receipt for everything up to a certain byte, and ours gives one for every card, but the idea is the same.

### A thousand bad worlds

How do you test something that must survive bad luck? Because the two ends have no sockets and no clock, a test can put them into an artificial world, in which time is only a number. The one in `world.rs` loses three of ten cards, doubles every fifth one, and lets many overtake each other:

```rust
        for seed in 0..1_000 {
            let mut dice = Dice(seed);
            let size = dice.number() as usize % (30 * CARD);
            let text: Vec<u8> = (0..size).map(|_| dice.number() as u8).collect();
            let window = 1 + dice.number() as usize % 20;
            // …
            let (receiver, _) = world.deliver(&mut Sender::new(&text, window, 100_000));
            assert!(receiver.text == text, "world {seed} has damaged the text");
        }
```

The test goes through a thousand worlds in less than a second, because nobody really waits. And when one of them fails, its seed brings back exactly the same bad luck, as often as you like. This design has a name, **sans I/O**, and serious libraries for encryption and for QUIC are built in the same way.

### The window decides the speed

In the same artificial world, `windows.rs` sends 10 MB over a wire for 100 Mbit per second, with 40 ms there and back:

```text
 window   0% lost   1% lost  10% lost
      1   286.6 s   295.5 s   384.6 s
     10    28.7 s    34.6 s    66.1 s
    100     2.9 s     5.8 s    11.3 s
   1000     0.9 s     1.0 s     1.9 s
```

With a window of one card, the sender waits 40 ms after each of them, and needs nearly five minutes. With 1,000, the wire is full, and less than a second is enough. How large must the window be? As large as the wire itself: 100 Mbit per second for 40 ms is 500 KB, or about 330 cards. This number is called the **bandwidth-delay product**. A smaller window wastes the wire, no matter how wide it is.

### Over a real network

The program `post.rs` gives the same two ends a real UDP socket and a real clock. It carries one megabyte over the small internet, through five routers, the first of them with NAT:

```text
0 percent of all packets get lost
    our cards  0.37 s, 715 cards, and 0 of them again
    the text   is complete
    TCP        0.44 s
2 percent of all packets get lost
    our cards  0.92 s, 715 cards, and 25 of them again
    the text   is complete
    TCP        2.35 s
```

Ours is quicker than TCP? Do not be proud of it. When packets get lost, TCP slows down, because others may need the wire, too. Our sender does not care about others. If all programs were like this, the network would collapse, as it did in 1986 (see above). A lot is still missing: a beginning and an end, a second direction, a patience that is measured and not guessed (exercise 10), and protection against strangers. So take TCP for real work, or **QUIC**, which runs over UDP and has all of this.

### A table with a million entries

Our router in Python looks at every entry of its table. A router in the middle of the internet has more than a million of them. The program `routes.rs` compares three ways to find the longest one that fits:

| How to find it | Time for one packet | Memory |
| --- | --- | --- |
| Look at every entry | 1.6 to 5.4 ms | 8 MB |
| Walk down a tree, one step for each bit | 816 to 1,002 ns | 52 MB |
| Look into a big table | 16 to 18 ns | 67 MB |

The big table has one place for each of the 16.8 million networks with 24 bits. The answer already stands there, for short prefixes many times. Only the few prefixes with more than 24 bits need a second small table:

```rust
    pub fn look_up(&self, address: u32) -> Option<u16> {
        let found = self.first[(address >> 8) as usize];
        let goal = if found & MORE == 0 {
            found as u16
        } else {
            self.second[(found & !MORE) as usize][(address & 0xff) as usize]
        };
        (goal != NONE).then_some(goal)
    }
```

The tree must wait for the memory at every step, up to 24 times. The table waits only once, and the processor can fetch many answers at the same time (chapter [4.2](02-how-a-computer-runs-a-program.md)). Pankaj Gupta, Steven Lin and Nick McKeown described this idea in 1998. Still, a line for 100 Gbit per second can bring 148 million small packets in one second, which leaves less than 7 ns for each. This is why large routers have special chips for this one question.

## [L4] Guarantees and limits

### What TCP promises, and what it does not

| TCP promises | TCP does not promise |
| --- | --- |
| The bytes come in the right order, without gaps and without doubles | They come in the same pieces |
| A quick sender does not drown a slow receiver | The program at the other end has read anything |
| An error if it has to give up | An error soon, or any error at all while you only wait |
| Accidental damage is nearly always found | Nobody has read or changed the bytes on purpose (chapter [4.9](09-cryptography-and-https.md)) |
| It shares the line with others | A certain speed |

### Sent is not received

What do you know when `sendall` has returned without an error? The program `unread.py` makes two experiments:

```text
1.8 MB are sent, and no program has read a single byte
order 1: sent without an error
order 2: [Errno 32] Broken pipe
```

In the first one, the server never reads. All the same, 1.8 MB disappear without an error into the memory of the kernels at both ends. In the second one, the server has already ended. The first order is still sent without an error, and it is lost. Only its echo tells the kernel that nobody is there any more, and so the second order fails.

`sendall` only says that your own kernel has taken the bytes. Whether an order has arrived, only an answer from the other program can tell.

### The last message can always get lost

Maya orders a ride, and no answer comes. Did the order get lost, or the answer? Her phone cannot know. Perhaps a car is on its way, and perhaps not.

Could the two sides agree on a better way, so that in the end both are sure? The phone could confirm the answer. But this confirmation can get lost as well, and now the server does not know. It could confirm the confirmation, and so on. The last message can always get lost, and whoever has sent it never knows. It has been proved that no protocol can solve this. It is known as the problem of the **two generals**, who can win only if they attack together, and whose messengers must pass through the land of the enemy.

The way out is not certainty, but a repetition that does no harm. The phone gives its order a number, and sends it again with the same number until an answer comes. The server remembers the numbers, and sends only one car (chapters [5.10](../part-05-software-design-and-construction/10-api-design.md) and 6.12).

### A dead line looks like a quiet one

What happens when somebody cuts the cable? The program `cut.py` needs 18 minutes to find out:

```text
The wire is cut for 10 seconds, and the phone sends a message.
    sendall returns after 0.1 ms
    the message arrives after 16.5 s
The wire is cut for ever. What does the phone notice?
    only waits, with signs of life  Connection timed out after 6 s
    sends, with a limit of 10 s     Connection timed out after 11 s
    sends                           Connection timed out after 974 s
    only waits                      no error yet after 1050 s
```

A connection is nothing but two notes in two kernels. If the cable is broken for ten seconds, the connection survives. But the kernel doubles its patience with every attempt, so it takes 16 seconds until it tries again at a good moment.

If the cable stays broken, it depends. Whoever sends gets an error after more than 16 minutes. Whoever only waits never gets one. A program that waits for orders on such a line looks healthy, and is dead. Two settings help:

- **Signs of life**, or keep-alive. After five seconds of silence, our kernel asks “Are you still there?”, then every two seconds, and after three questions without an answer it gives up. Without a setting of your own, Linux begins with this only after two hours.
- **A limit for bytes without a confirmation**, `TCP_USER_TIMEOUT`. In our example, it is ten seconds.

In a cloud, silence is dangerous for another reason. NAT and load balancers forget a connection on which nothing happens, at Amazon for example [after 350 seconds](https://repost.aws/knowledge-center/vpc-troubleshoot-nat-gateway-connection). So let your connections give a sign of life every few minutes.

### When large things get stuck

Not every line takes packets of 1,500 bytes. The tunnel of a VPN puts every packet into another one, and needs room for a second header. Usually, this is no problem. The router in front of the tunnel complains and tells the right size, and the sender cuts smaller pieces. But some firewalls throw away all complaints, because somebody has heard that ICMP is dangerous. In `too_large.py`, one wire takes only 1,400 bytes:

```text
                                               500 bytes   50000 bytes
all wires take 1500 bytes                          84 ms        166 ms
one takes 1400, and its router complains           84 ms        167 ms
the same, but the router says nothing              84 ms    nothing
the server tries smaller packets by itself         84 ms       4223 ms
```

In the third line, the server sends its large packets again and again, and never learns why nobody confirms them. For the people in front of the screen, it is a riddle: `ping` works, they can log in, small pages come, and large ones never do. **If small things work and large things hang, think of the size of the packets.** Linux can try smaller packets by itself, with the setting `tcp_mtu_probing`. But this is switched off by default, and it needs four seconds to become suspicious.

### Why the network promises so little

Would it not be better if the network itself guaranteed that everything arrives? In 1984, Jerome Saltzer, David Reed and David Clark [gave the answer](https://web.mit.edu/Saltzer/www/publications/endtoend/endtoend.txt) that has shaped the internet. Imagine that every router checked every packet perfectly. The last computer could still crash before it has saved the file, or its disk could damage it. So the two ends must check in any case, and if they do, the perfect network in the middle was hardly worth its price. This is called the **end-to-end argument**. It is the reason for the careless post, and it is good advice for your own systems: check at the ends, where the meaning is known.

## [L4] At scale and in production

### Why is my wide line so slow?

Between two of your servers lies a line for 100 Mbit per second, with 40 ms there and back. Everything is fine, until now and then a packet gets lost:

![One lost packet in a hundred takes 96 of 100 Mbit per second away from CUBIC. A wire for 100 Mbit per second, 40 ms there and back · middle values of four runs of lossy.py](images/06-7-one-lost-packet-in-a-hundred.png)

*A wire for 100 Mbit per second, 40 ms there and back · middle values of four runs of lossy.py*

CUBIC takes every lost packet as a sign of a full queue, and slows down. If one packet in a hundred gets lost, 4 of the 100 Mbit are left. [An old formula](https://www.cs.utexas.edu/~lam/395t/papers/Mathis1998.pdf) by Matthew Mathis and others tells how much you can expect:

```math
\text{speed} \approx \frac{\text{size of a packet}}{\text{round-trip time}} \times \frac{1.22}{\sqrt{\text{loss}}}
```

With packets of 1,448 bytes, 40 ms and one lost packet in a hundred, this gives 3.5 Mbit per second, not far from what we have measured. The width of the line does not appear in the formula at all. And if the distance doubles, the speed falls to a half. So a loss that does no harm inside of a data centre can ruin a connection to another continent.

**BBR**, a method that Google published in 2016, does not slow down because of single losses. It measures how wide and how long the way is, and sends just as much as fits in. In our test, it keeps more than 90 Mbit per second even if three packets in a hundred get lost. Should everybody use it, then? Not without a test. When it shares a line with CUBIC, it can take more than its part. In Linux, you choose the method for the whole computer with the setting `tcp_congestion_control`, or for a single socket.

### When all ports are used up

The program `ports.py` opens a connection, closes it, and opens the next one, always to the same server:

```text
ports for our own connections: 32768 to 60999, which is 28232
now we allow only 100 of them
after 100 connections: [Errno 99] Cannot assign requested address
closed, but still waiting: 100
so with all ports: 471 new connections per second
```

Four numbers name a connection. If a server always talks to the same database, three of them never change, and only its own port is left. And after the end, a port is not free at once. Whoever says goodbye first keeps the connection for one more minute, in the state `TIME_WAIT`, so that a late packet cannot get into the next connection. So a computer can open at most 471 connections per second to the same door, if it closes each of them again. In a test with few visitors, nobody notices this limit. The repair is an old habit: keep connections open, in a pool (chapter [6.6](../part-06-backend-engineering-with-rust/06-data-access-in-rust.md)).

### Who tells the routers the way?

Nobody has written the tables of our small internet by hand. The routers tell each other. This is the heart of the function `gossip`:

```python
            for network, route in tables[router.name].items():
                if not route.chain or neighbour.name in route.chain:
                    continue  # only for us, or the way would lead in a circle
                chain = [neighbour.name, *route.chain]
                shorter = network not in table or len(chain) < len(table[network].chain)
                if shorter and neighbour.believes(network, chain):
                    table[network] = Route(wire, chain)
                    news = True
```

Each router tells its neighbours which networks it can reach, and through whom. If a neighbour finds its own name in the chain, it does not listen, so that no way can lead in a circle. When a cable breaks, the gossip begins again, and everybody finds another way.

The networks of the internet do the same with **BGP**, the Border Gateway Protocol. In their tables, there are [more than a million entries](https://blog.apnic.net/2026/01/08/bgp-in-2025/). Two things are different from our small world. Contracts are more important than the length of the chain: nobody wants to carry foreign packets for nothing. And nobody looks at the clock. The way with the fewest names is not always the quickest one.

On October 4, 2021, Facebook, WhatsApp and Instagram disappeared for about six hours. During some routine work, a command [cut all connections between the data centres](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/) of the company. Its name servers noticed that they could no longer reach the data centres. They took this as a sign that they were ill themselves, and did what they were built to do: they stopped telling the world the way to them. So nobody could find the names of Facebook any more. The servers themselves were intact. The world had only lost the way to them.

### Whoever is more precise gets the visitors

BGP believes what it hears. In `stolen.py`, the router in Porto claims one half of our network, and behind it stands a computer with the address of our server:

```text
The table in Lisbon, and what the phone hears:
    198.51.100.0/24  by madrid > paris > centre
    198.51.100.10 says: I am the server of Rides
Porto claims one half of our network:
    198.51.100.0/24  by madrid > paris > centre
    198.51.100.0/25  by porto
    198.51.100.10 says: I am the server of Rides, really!
We claim a quarter of it, which is even more precise:
    198.51.100.0/24  by madrid > paris > centre
    198.51.100.0/25  by porto
    198.51.100.0/26  by madrid > paris > centre
    198.51.100.10 says: I am the server of Rides
```

The longest prefix wins, and so the thief wins, although the phone has used the right address. On February 24, 2008, [this happened to YouTube](https://www.ripe.net/about-us/news/youtube-hijacking-a-ripe-ncc-ris-case-study/). A provider in Pakistan claimed a small part of its network, and for more than two hours, routers all over the world sent the visitors there. YouTube defended itself as in our last step, with two entries that were even more precise.

Today, the owner of a network can sign who may announce it. This is called **RPKI**. At the end of January 2026, such a signature existed for [59 percent of all entries](https://mailman.ripe.net/archives/list/routing-wg@ripe.net/2026/1), and more and more networks check it. Exercise 12 builds such a check. But the lesson is larger than BGP: **an address is not an identity.** Whether you really talk to the right server, only a certificate can prove (chapter [4.9](09-cryptography-and-https.md)).

### One address in many places

The same trick has a useful side. If a company announces its own network from many places, the packets of every phone go to a place that is near. This is called **anycast**. It is the reason why the address `1.1.1.1` answers quickly almost everywhere, and chapter 8.3 uses it to bring content near its readers.

### What to watch

The kernel knows a lot about every connection. This is a long download over the small internet, while one packet in a hundred gets lost:

```text
$ ss -tin
    cubic rto:244 rtt:40.781/0.339 mss:1448 cwnd:14 retrans:0/27 minrtt:40
    send 3976754bps
```

- **Packets that are sent again.** Here, there are 27 of them so far. The command `nstat TcpRetransSegs` counts them for the whole computer. If it is more than one in a thousand, look for the reason.
- **The round-trip time.** `rtt` is the usual one and `minrtt` the best one, in milliseconds. If the first is much larger than the second, the packets stand in a queue somewhere on their way.
- **The window**, `cwnd`, in packets. Window times packet size, divided by the round-trip time, is the speed: 14 × 1448 × 8 bit / 0.041 s are 4 Mbit per second.
- **Connections by state**, with `ss -s`. Thousands in `TIME-WAIT` mean that a pool is missing. Many in `CLOSE-WAIT` mean that your own program forgets to close them.
- **Errors by kind.** Count refused, timed out and reset connections separately, because each of them has another reason.
- **The time to connect**, separately from the time for the answer. The first one belongs to the network, and the second one to the program.

## Summary

- A message travels in packets. The network promises nothing, and the two ends repair whatever gets lost: with numbers, confirmations and repetition.
- No router knows the whole way. Each one looks up the address in its table, and the longest prefix wins.
- Bandwidth is the width of a line, and latency is its length. For small questions, only the length matters.
- TCP carries a stream of bytes, complete and in order, but it knows nothing of messages, so they need borders. UDP carries single messages and guarantees nothing.
- “Refused” means that nobody listens. Silence means nothing at all. So give every connection and every answer a limit.
- NAT hides many devices behind one address. Nobody can call them from outside, and it forgets a connection that is quiet for too long.
- A new connection begins slowly, and a lost packet makes it slow again. Keep connections open, and stay near your users.
- `sendall` says only that your own kernel has the bytes. An answer from the other program says more, but it can get lost. So a repetition must do no harm.
- An address is not an identity. Networks believe what others tell them about the way.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| Protocol | Rules on which both sides have agreed |
| Packet, frame | A piece of a message with a header; the envelope around it for one single cable |
| Bandwidth, latency | How much fits through in a second; how long one packet is on its way |
| Prefix, mask | The bits that all addresses of a network share; the same, written with ones |
| Switch, router, gateway | Connects the machines of one network; connects networks; the way out |
| Port, socket | The number of a program on a computer; the end of a line in a program |
| SYN, ACK, FIN | Here I begin to count; I have everything before this byte; I have nothing more to say |
| Handshake | The three packets at the beginning of a connection |
| ICMP, TTL | The protocol of the complaints and of `ping`; how many steps a packet may still take |
| MAC address, ARP | The number of a network card; the question who has a certain IP address |
| NAT | One address for many devices, with a table of ports |
| Window, bandwidth-delay product | How much may be on its way; how much must be on its way to fill the line |
| Flow control, congestion control | Not too much for the receiver; not too much for the network |
| Slow start | A new connection doubles its window with every trip |
| Head-of-line blocking | What has arrived must wait for what is missing |
| MTU | The largest packet that a line takes |
| Keep-alive | A sign of life on a quiet connection |
| BGP, RPKI | How networks tell each other the way; signatures that say who may announce a network |
| Anycast | One address in many places |

## Exercises

1. **L1.** The printer at home prints what your phone sends, but no website opens. Which parts work, and where do you look first?
2. **L1.** A film has 4 GB, and your line has 50 Mbit per second. How long does the download take? A game server is 255 ms away, there and back. What changes for the film and for the game if you buy a line for 500 Mbit per second?
3. **L2.** A server has the address `172.16.37.200/20`. Which addresses belong to its network, and how many are there? Are `172.16.40.1` and `172.16.50.1` its neighbours?
4. **L2.** A router has four entries: `10.0.0.0/8` to A, `10.1.0.0/16` to B, `10.1.128.0/17` to C, and `10.1.2.0/24` to D. Where does it send packets for `10.1.2.3`, `10.1.200.3`, `10.2.2.3` and `8.8.8.8`?
5. **L2.** A colleague has written a server with `socket.create_server(("localhost", 8000))`. On her computer, everything works. In the data centre, nobody can reach it, and the phone says “Connection refused” at once. Why? And why is it not the firewall?
6. **L2.** A chat program shows whatever `recv(1000)` returns as one message. Its users complain that sometimes two messages stand in one line, and that long ones are cut in two. What is wrong, and how do you repair it?
7. **L3.** This is a part of another visit, recorded by `visit.py`. How long is a trip there and back? Which bytes got lost? When did the server send them again, and when did the phone have the whole map?

```text
   0.0 ms  phone   SYN
  46.3 ms  server  SYN, ACK 1
  93.4 ms  server  bytes 5793 to 7240, ACK 5
  93.5 ms  server  bytes 8689 to 10136, ACK 5
  93.5 ms  server  bytes 10137 to 11584, ACK 5
  93.6 ms  phone   ACK 7241
  93.6 ms  phone   ACK 7241
  93.6 ms  phone   ACK 7241
 140.0 ms  server  bytes 7241 to 8688, ACK 5
 140.3 ms  phone   ACK 11586
```

8. **L3.** A university could send e-mails only to places that were less than about 500 miles away. The reason was a wrong setting: its mail server gave up every new connection after about 3 ms. What does the one have to do with the other? How far does light travel in this time?
9. **L3.** In the output of `traceroute`, line 4 shows only a star, line 5 shows 90 ms, and the lines 6 to 9 show 21 ms. Is router 4 broken? Is router 5 overloaded?
10. **L3–L4.** In the crate `postcards`, run `cargo run --release --bin patience`. On a wire with 200 ms there and back, every card is sent four times, although nothing gets lost. Why? Let the sender measure how long a receipt takes, and set its patience by itself.
11. **L4.** You want to copy 1 TB from Frankfurt to Sydney. The line has 10 Gbit per second, and a trip there and back takes 280 ms. A TCP connection may have at most 4 MB on its way. How long does the copy take? How long would the line alone need? What can you do?
12. **L4.** Write the method `believes` of the class `Router` so that the theft in `stolen.py` fails. What do the routers have to know for this? Which lie is still possible?

### Answer sketches

1. The phone, the Wi-Fi and the switch at home work, because the printer is a neighbour. Something behind them is broken: the router, the line to the provider, or the names. `ping 192.168.1.1` and `ping 1.1.1.1` tell you more.
2. 4 GB are 32,000 Mbit, and 32,000 / 50 = 640 seconds, almost 11 minutes. The wider line needs about one minute. For the game, nothing changes, because its messages are small and the way is as long as before.
3. 20 bits belong to the network, and 4 of them are in the third byte. 37 is `00100101`, and with the first four bits `0010`, the third byte can go from 32 to 47. So the network goes from `172.16.32.0` to `172.16.47.255`, and has 4,096 addresses. `172.16.40.1` is a neighbour, and `172.16.50.1` is not.
4. To D, because /24 is longer than /16 and /8. To C. To A. And the last packet goes nowhere: there is no entry for `0.0.0.0/0`, so the router complains that it does not know the network.
5. With `localhost`, only programs on the same computer can come in. For all others, the kernel says that nobody listens, and it says so at once. A firewall that drops packets would be silent. Take the empty address, or better the address of the inner network.
6. TCP is a stream, and `recv` returns whatever is there: two messages, or half of one. So the messages need borders. For a chat, a new line at the end is enough, and `connection.makefile()` returns whole lines. If a message may contain new lines itself, write the length in front.
7. A trip takes 46 ms, from the SYN to its answer. The bytes 7241 to 8688 got lost, because the phone asks for byte 7241 again and again. The server sent them again after 140.0 ms, and at 140.3 ms the phone had everything. Without the loss, it would have had the map after 93.5 ms.
8. A new connection needs an answer, and the answer must come within 3 ms. So the limit of the time was a limit of the distance. In 3 ms, light travels 899 km, or 559 miles. (The way back and the slower light in a fibre are missing in this calculation, and the author of the story knows it. The link is below.)
9. Neither of them. The lines after them are quick, and their packets have passed both routers. Router 4 does not answer such questions, and router 5 answers them late, because it has more important work.
10. The patience is 60 ms, but a receipt needs 200 ms. So every card is sent again after 60, 120 and 180 ms. The solution in `exercise_10.patch` measures an average and a spread, and waits for the average plus four times the spread, as TCP does. Two details are easy to miss. If a card was sent twice, its receipt says nothing about the time, because nobody knows which of the two it belongs to. And therefore the sender must double its patience when it repeats a card, or it would never learn anything on a long wire. Now every card is sent 1.14 times, because only the first ones are repeated.
11. With 4 MB for every 0.28 s, the copy has 14.3 MB per second, and needs 19.4 hours. The line alone would need 13 minutes, but for this, 350 MB must be on their way. So allow a much larger window, or use many connections at the same time, as the tools for large files do. If packets get lost, CUBIC is the next limit, and BBR can help.
12. The routers need a list, signed and the same for everybody, that says who owns which network. Then one line is enough: `return OWNERS.get(network) == chain[-1]`. The owner must stand at the end of the chain. A liar can still claim to be a neighbour of the right owner, and write this name at the end. To prevent that, every single step of the chain would have to be signed.

## Interview questions

**L2. What is the difference between TCP and UDP, and when do you take which?** TCP gives me a stream of bytes, complete and in order, and repeats what gets lost. For this, it needs a trip to connect, and later data waits for lost data. UDP sends single messages without any promise. I take TCP for almost everything, and UDP if a late message is worth nothing, as in calls, games or positions.

**L2. How can thousands of visitors use port 443 of a server at the same time?** A connection is named by four numbers: the address and the port of both sides. The port of the server is the same for all visitors, but their own addresses and ports differ. So the kernel can tell the connections apart, and `accept` returns a socket for each of them.

**L2. How many addresses does a /26 have? Which ones belong to `10.20.5.70/26`?** 6 bits are free, so there are 64. The blocks begin at 0, 64, 128 and 192, and 70 lies in the second one: from `10.20.5.64` to `10.20.5.127`. The first and the last address are not for computers, so 62 are left, and in a cloud a few less.

**L2–L3. Once you get “Connection refused”, and once a timeout. What do you conclude?** Refused means that a packet has come back: the computer is alive, but nobody listens at this port, or only at `localhost`. A timeout means that nothing has come back. A firewall drops the packets, the address is wrong, or the computer is off. I look at the program in the first case, and at the way in the second one.

**L3. What happens in the three-way handshake, and why are there three packets?** Both sides must tell the other one at which number they begin to count, and both must confirm it. These are four messages, and the server puts its confirmation and its own number into one packet. So there are three, and the client can send its first data after one trip there and back.

**L3. What is NAT, and what does it make difficult?** A router replaces the private addresses of many devices by its own address, and tells the answers apart by the port, with a table. So nobody outside can begin a connection to a device inside. And if a connection is quiet for some minutes, its entry disappears, and neither end is told.

**L3. How does `traceroute` work?** It sends packets that may take only one step, then two, then three. Each time, the router at which the packet dies complains, and the complaint contains its address. Some routers do not complain or do it slowly, so only the last line tells me whether there is really a delay.

**L3. A server reads a message with `recv(1024)`. What can go wrong?** TCP has no messages. One call can return half of a message, or one and a half. In a test on one computer, it nearly always works, and in production it does not. I write the length in front or a sign at the end, read until the message is complete, and set a limit for its size.

**L3. What is the difference between flow control and congestion control?** Flow control protects the receiver: it says how much room it has left. Congestion control protects the network, which says nothing. The sender must find out itself how much is possible, from losses as in CUBIC, or from its own measurements as in BBR.

**L4. A service gets “Cannot assign requested address”, but only at busy times. Why?** It opens a new connection for each request to the same server. Each one needs a port of its own, and after the end, the port stays occupied for a minute. Linux has 28,232 of them, so about 471 new connections per second are the limit. I would keep connections open in a pool.

**L4. `send` has returned without an error. What do you know?** Only that my own kernel has taken the bytes. They can still get lost, and the other program can have ended. I need an answer from the program itself. If none comes, I ask again with the same number for the order, so that the server can recognise it.

**L4. A line has 10 Gbit per second, but your copy gets only 100 Mbit per second. What do you look at?** First at the window: speed is at most the window divided by the round-trip time. Then at losses, because CUBIC becomes slow with one lost packet in a thousand. And then at the ends: a disk or a single busy core is often slower than the line. More connections at the same time, larger windows or BBR help with the first two.

**L4. Small requests work, and large ones hang. What do you suspect?** The size of the packets. Somewhere on the way is a tunnel that takes less than 1,500 bytes, and a firewall that throws away the complaint about it. I test it with large pings that may not be cut, and then I set a smaller MTU, or let the complaints of ICMP pass.

**L4. How do networks tell each other the way, and what can go wrong?** With BGP, each network tells its neighbours which prefixes it can reach, and through whom. If a network stops telling, it disappears, as Facebook did in 2021. If somebody tells a more precise prefix that is not his own, he gets the visitors, as with YouTube in 2008. Signed prefixes make this harder, and certificates protect the visitors in any case.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L2 | Brian “Beej” Hall, [*Beej’s Guide to Networking Concepts*](https://beej.us/guide/bgnet0/), free on the web | Networks from zero, with small projects in Python |
| L2–L4 | James Kurose and Keith Ross, [*Computer Networking: A Top-Down Approach*](https://gaia.cs.umass.edu/kurose_ross/index.html), 9th edition (Pearson, 2025) | The best-known textbook, with videos and exercises on its website |
| L3 | Ilya Grigorik, [*High Performance Browser Networking*](https://hpbn.co/) (O’Reilly, 2013), free on the web | Its first chapters explain latency, TCP and UDP for developers |
| L3 | Trey Harris, [*The case of the 500-mile email*](https://ibiblio.org/harris/500milemail.html) (2002) | The detective story behind exercise 8 |
| L3–L4 | Van Jacobson and Michael Karels, [*Congestion Avoidance and Control*](https://people.eecs.berkeley.edu/~sylvia/cs268/papers/congavoid.pdf) (1988) | How the internet became a thousand times slower, and which few lines of code repaired it |
| L4 | Jerome Saltzer, David Reed and David Clark, [*End-to-End Arguments in System Design*](https://web.mit.edu/Saltzer/www/publications/endtoend/endtoend.txt) (1984) | Why the middle can stay simple, a thought for every system |
| L4 | Neal Cardwell and others, [*BBR: Congestion-Based Congestion Control*](https://research.google/pubs/pub45646/) (ACM Queue, 2016) | How a sender can be quick without waiting for losses |
| L4 | Marek Majkowski, [*How to stop running out of ephemeral ports and start to love long-lived connections*](https://blog.cloudflare.com/how-to-stop-running-out-of-ephemeral-ports-and-start-to-love-long-lived-connections/) (Cloudflare, 2022) | What Linux really does with ports, and how far one can go |
| L4 | RIPE NCC, [*YouTube Hijacking*](https://www.ripe.net/about-us/news/youtube-hijacking-a-ripe-ncc-ris-case-study/) (2008) | Minute by minute, how the longest prefix won |
| L4 | Santosh Janardhan, [*More details about the October 4 outage*](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/) (Facebook, 2021) | How a company removed itself from the internet |

Now you can reach every server whose number you know. But nobody remembers numbers. The next chapter is about names (4.7).

---

[Contents](../README.md) · [Part IV](README.md) · [← 4.5 Concurrency](05-concurrency.md) · [4.7 DNS, domains and hosting →](07-dns-domains-and-hosting.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
