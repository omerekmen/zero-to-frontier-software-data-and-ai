# 6.3 An HTTP service from scratch

[Contents](../README.md) · [Part VI](README.md) · [← 6.2 Async Rust](02-async-rust.md) · [6.4 REST and gRPC APIs in Rust →](04-rest-and-grpc-apis-in-rust.md) · [Code](code/)

It is the last night of Troy. The city burns, and outside, on a hill, a crowd of people waits for Aeneas. They want to go away with him. In the second book of the [Aeneid](https://github.com/PerseusDL/canonical-latinLit/blob/master/data/phi0690/phi003/phi0690.phi003.perseus-lat2.xml), Virgil needs only three words to say who they are. In a book without spaces, as people read them for many centuries, these words look like this:

```text
COLLECTAMEXILIOPVBEM
```

There is no room between two words, and no comma. Whoever read such a book had to find out by himself where one word ended and the next one began. In the fourth century, two scholars did not agree about [this line](https://en.wikipedia.org/wiki/Scriptio_continua). Donatus cut it here: *collectam ex Ilio pubem*. This is a people gathered from Troy, because Ilium is another name for the city. His colleague Servius cut it there: *collectam exilio pubem*, a people gathered for exile.

Both had the same twenty letters in front of them. None of them was missing, and none was wrong. Only the mark between the words was missing, and this was enough for two different stories.

![The same twenty letters, and two places to cut. One row of twenty letters, read twice. Above it, Donatus cuts between EX and ILIO, and the people come from Troy. Below it, Servius leaves EXILIO whole, and the same people go into exile](images/3-1-the-same-twenty-letters-and-two-places.png)

*One row of twenty letters, read twice. Above it, Donatus cuts between EX and ILIO, and the people come from Troy. Below it, Servius leaves EXILIO whole, and the same people go into exile*

For a long time, nobody found anything wrong with this. Then, in the seventh and eighth centuries, scribes in Ireland began to leave a little room after every word. On the continent, it took [until the late tenth century](https://mitpressbookstore.mit.edu/book/9780804740166) before others did the same. It is perhaps the cheapest invention in the history of writing: a place where nothing stands.

At the end of chapter [6.2](02-async-rust.md), Clara looked at the letters that lie on the table of Rides. Now she has one of them in her hand, or she thinks so.

“Where does it end?”, she asks.

“The line does not say”, says Oscar. “It brings us one sign after the other, and never a space.”

If our house cuts this row in another place than the phone, the end of one letter becomes the beginning of the next one. Nobody would notice anything, as long as both halves make some sense. The two scholars did not notice it by themselves, either. And there are people who do it on purpose.

So here is the question of this chapter: ***where does the letter end, and where does our own work begin?*** The first half is as old as Servius, and we have to answer it before anybody can bring an umbrella home. The second half is about us. Somebody has to read the letters, find the right desk, keep the strangers out, and say no in such a way that it can be heard. How much of this do we write ourselves, and what do we leave to a package?

We shall try it four times: by hand, with `hyper`, with `axum`, and with `actix-web`. Nearly everybody who builds a house in Rust asks which of the last two is better, and the answers on the web contradict each other. So we build the same house with both of them, ask both the same questions, and measure them ourselves.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself | Look at a letter of HTTP with your own eyes, and say where it ends |
| L3 | + Formal setup, by hand, the four doors, other stacks | Build the same service by hand, with `hyper`, `axum` and `actix-web`, and ask all of them the same questions |
| L4 | + axum or actix-web?, in practice, guarantees and limits | Compare two frameworks fairly, choose one of them with reasons, and know what each of them leaves to you |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.6 Networks](../part-04-how-software-works/06-networks.md) | What a line promises: every sign, and in the right order | L2 |
| [4.8 HTTP and the web](../part-04-how-software-works/08-http-and-the-web.md) | Methods, status codes and fields, as a browser sees them | L2 |
| [6.1 The backend engineer’s job](01-the-backend-engineers-job.md) | The house of Rides, and its first, very small door | L3 |
| [6.2 Async Rust](02-async-rust.md) | Tasks, limits for time and for guests, and what happens if it stops exactly here | L3 |
| [5.10 API design](../part-05-software-design-and-construction/10-api-design.md) | One contract for everybody, and how an API says no | L3 |
| [4.10 What a server is](../part-04-how-software-works/10-what-a-server-is.md) | A queue in front of a door, and how to measure it | L4 |

This chapter begins with L2. If you only want to know what happens after the tap, read the first two layers, and then the answers for the phone in the formal setup. If you have come because of the question *axum or actix-web?*, you can jump to the layer with this name, and come back later.

The programs were run with Rust 1.100.1, Tokio 1.53.4, hyper 1.13.1, axum 0.8.9, actix-web 4.23.1 and Python 3.15.2 on Linux, on a virtual machine with two cores. The office of chapter [6.2](02-async-rust.md) has moved in as it is. Nobody has changed a line of it, and this was the plan: a door can be replaced without anybody in the office noticing it.

## [L2] The big idea

### A line brings signs, and no letters

Every phone has a line to our house. Chapter [4.6](../part-04-how-software-works/06-networks.md) has shown what such a line promises: every sign arrives, none of them arrives twice, and they come in the right order. This is a lot. But the line knows nothing about letters. It does not know that one of them has ended, just as the old books did not know that a word had ended.

So both sides have to agree on something, and there are only two ways to do it:

- **A mark.** After every word comes a sign that never stands inside a word, for example a space. Whoever reads looks for the next mark.
- **A count.** Before the thing itself comes, somebody says how long it is. Whoever reads counts, and does not look at what he is counting.

Each of them has a weakness. A mark only works if it can never stand inside. In a photo, everything can stand: any sign, and any row of signs. And a count only works if somebody knows it beforehand.

HTTP uses both. The **head** of a letter is made of lines, and every line ends with a mark. An empty line means that the head is over. The **body** has a count, and this count stands in the head:

```text
POST /things/3/bring HTTP/1.1     the wish: what shall happen, with what, and in which language
host: rides                       a field: a name, a colon, and a value
content-type: application/json
content-length: 26                after the empty line, so many signs will follow
                                  the empty line: here, the head ends
{"ring":"Costa","floor":3}        the body: 26 signs. Count them!
```

![The head ends at a mark, and the body after a count. Four boxes in a row, without any space between them: the head with content-length 26, the empty line as a mark, the body with 26 signs, and the beginning of the next letter. An arrow leads from the count in the head to the body](images/3-2-the-head-ends-at-a-mark-and.png)

*Four boxes in a row, without any space between them: the head with content-length 26, the empty line as a mark, the body with 26 signs, and the beginning of the next letter. An arrow leads from the count in the head to the body*

And if nobody knows how long the body will be? Imagine that somebody sends a film while he is still filming. Then the body comes in **pieces**. Every piece has a count of its own, and the last one is empty. This is like an old book in which every page says how many letters stand on it, and the last page is blank.

So ***where does the letter end?*** First at the mark, and then at the count. But what if there are two counts, or a count and pieces? Then there are two scholars again, and they do not read the same story. Keep this in mind. It is the most dangerous place of the whole chapter.

### Where does our own work begin?

Finding the end of a letter is the same work for a house that sells tickets, and for a house that finds umbrellas. Only what happens with Ana’s wish is really ours. Between the two, there is a whole row of small duties:

| Duty | In our house | Who can do it for us? |
| --- | --- | --- |
| Open the door, and give everybody a seat | 3,400 phones at the same time | Tokio. We have done this in chapter [6.2](02-async-rust.md) |
| Find the beginning and the end of a letter | The empty line, a count, or pieces | `hyper`, or `actix-http` |
| Find the desk for it | `POST /things/3/bring` belongs to *bring it home* | `axum`, or `actix-web` |
| Take out what this desk needs | A badge, the number 3, and a note in JSON | `axum` or `actix-web`, together with `serde` |
| Do what goes for everybody | Limits for time and length, and a clock on every envelope | `tower`, or `actix-web` |
| **Ana’s wish itself** | May she have the umbrella, and who pays for it? | Nobody. This is our work |

A package that takes over a part of these duties, and calls us when it needs us, is a **framework**. This is the difference to other packages: you call a library, but a framework calls you.

The last row of the table has a name in this chapter: the **desk**. It is a small crate that stands in front of the office of chapter [6.2](02-async-rust.md). It has five functions, such as `things(badge)` and `bring(badge, thing, note)`, and nothing in it knows what a header is. All doors of this chapter lead to the same desk. So whatever is different between them comes from the door, and not from the umbrella.

Each door draws the border at another place. When we build it by hand, everything belongs to us, from the first sign on. With a framework, our own work begins where a note in JSON has already become a value in Rust. This is comfortable. But a border that somebody else has drawn is also a place at which nobody looks any more, and in this chapter, we shall find quite a lot there.

## [L2] See for yourself

### How often does the postman come?

The small program `pieces.py` opens a line on your own computer, and sends a letter in one go. On the other side, somebody asks again and again: is there something new? This function is called `recv`. He notes how many signs he gets each time. Before you look: in how many parts does a letter of two million signs arrive? And what happens if ten small letters come while he looks away for a moment?

```text
1 letter of       200 signs:   1 piece, the smallest 200, the largest 200
1 letter of    20,000 signs:   1 piece, the smallest 20,000, the largest 20,000
1 letter of   200,000 signs:   4 pieces, the smallest 6,491, the largest 65,536
1 letter of 2,000,000 signs:  36 pieces, the smallest 29,696, the largest 65,536
10 letters of     200 signs:   1 piece, with 2,000 signs
```

A short letter arrives as a whole. A photo arrives in 36 parts of different lengths, and next time, the lengths are others. And ten short letters lie on the table in one single heap.

So the sentence *one `recv`, one letter* is wrong in both directions. The mean part is that it works in every small test, as long as the letters are short and nobody is busy.

### Two letters on one line

Now to the house of Rides. Start it with its first door, the one that we shall build by hand:

```bash
cd ch6_3/rides
cp -r ../../ch6_1/evening /tmp/evening
cargo run --release -p by_hand -- server /tmp/evening 8080 12
```

In a second window, `curl -v -H 'authorization: Bearer ana-17' localhost:8080/things` shows you the letter of a real program, and the answer to it. The program `talk.py` does something that `curl` does not do. It writes two letters in one go. Ana wants her umbrella, and in the same breath she asks for the list. This is what goes over the line:

```text
POST /things/3/bring HTTP/1.1
host: rides
authorization: Bearer ana-17
content-type: application/json
content-length: 26

{"ring":"Costa","floor":3}GET /things HTTP/1.1
host: rides
authorization: Bearer ana-17
connection: close
```

Look at the seventh line. ***Where does the letter end?*** In the middle of it, between `}` and `G`, and nothing shows it. Only the number 26 knows. The answers come back in the same way, one behind the other:

```text
HTTP/1.1 201 Created
date: Tue, 29 Dec 2026 10:38:10 GMT
server-timing: desk;dur=252.58
content-length: 51
content-type: application/json

{"on its way":"black umbrella","home":"7.20 euros"}HTTP/1.1 200 OK
date: Tue, 29 Dec 2026 10:38:10 GMT
server-timing: desk;dur=0.02
content-length: 57
content-type: application/json
connection: close

[{"thing":3,"what":"black umbrella","home":"7.20 euros"}]
```

The second answer was ready after two hundredths of a millisecond. But it had to wait for the first one, and the first one had to wait for the bank. On one line, the answers always come in the order of the letters.

### And if Ana counts wrong?

What happens if she writes 25 or 27 into the head, instead of 26? The house does not know that this is a mistake. It counts, and it believes her:

```text
she counts 25: 400 this is no JSON    and then 400 I cannot read this
she counts 26: 201 yes                and then 200 yes
she counts 27: 400 this is no JSON    and then 405 this is not possible here
```

With 25, the last bracket is missing in the note. It lies in front of the next letter, and a letter that begins with `}` is no letter. With 27, it is even stranger. Now the note has swallowed the `G`, and the next wish is `ET /things`. This can be read very well. A method may have any name, and so our house politely says that it cannot do *ET* here.

Note what has happened: Ana has made one mistake in the first letter, and the second one is destroyed. On a line, every mistake about the length is passed on to the next letter.

## [L3] Formal setup

### The words

| Word | What it means |
| --- | --- |
| **Request** and **response** | A letter, and the answer to it. Both are made of a head, an empty line, and perhaps a body |
| **Method** and **target** | The first two words of a request: what shall happen, and with what? The third word is the version. Between them stands exactly one space |
| **Status code** | The number in the first line of a response. 2xx: it is done. 3xx: look somewhere else. 4xx: you have made a mistake. 5xx: we have made one |
| **Header field** | A name, a colon, and a value. *Host* and *host* are the same name |
| **CRLF** | The two signs at the end of a line, number 13 and number 10. They come from the typewriter: back to the left, and one line down |
| **Framing** | To find the borders between the letters. The whole first half of this chapter is about it |
| **Chunked** | A body in pieces. In front of every piece stands its length in base 16 |
| **Keep-alive** | The line stays open for the next letter. In HTTP/1.1, this is normal, and whoever wants to hang up says `connection: close` |
| **Pipelining** | To write the next letter before the last answer is here, as Ana has just done |
| **Route** and **handler** | A route says which wishes belong to which desk, and a handler is the function that is called there |
| **Extractor** | Something that a handler can ask for, and that knows by itself how to get it out of a letter |
| **Middleware** | Something that lies around the handlers like an envelope. It sees every letter before them, and every answer after them |

Written as a formula, a line carries one long row of signs, and every letter is a head *h*, the empty line, and a body *b*:

```math
\text{row} = h_1 \,\text{CRLF CRLF}\, b_1 \; h_2 \,\text{CRLF CRLF}\, b_2 \; \dots \qquad |b_i| = \ell(h_i, \text{what follows})
```

Everything hangs on the small letter ℓ, the rule for the length of the body. As long as all readers use the same ℓ, all of them cut the row at the same places.

### How long is the body?

The standard for HTTP/1.1, [RFC 9112](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3), answers this for a request with a list, and the order matters:

1. **There are a count and pieces.** One of them is not true. You may refuse the letter. Or you believe the pieces, give your answer, and then you have to hang up.
2. **There are pieces,** `transfer-encoding: chunked`. Read them up to the empty one.
3. **There is a count, but it is no number, or there are two different ones.** Refuse the letter with a 400, and hang up. From here on, nobody knows where the next one begins.
4. **There is one good count,** `content-length`. Read exactly so many signs.
5. **There is neither of them.** Then the letter has no body.

For a response, there is one more way. If it says nothing about its length, it goes on until the other side hangs up. And some answers never have a body, whatever stands in their head: 204, 304, and every answer to the method `HEAD`.

### One contract for all doors

Before we build four doors, we write down what each of them has to do. These are the wishes:

| Wish | Who may do this? | The answer |
| --- | --- | --- |
| `GET /health` | Everybody | 200, `{"ok":true}` |
| `GET /things` | Whoever has a badge | 200, with the things that she has lost and we have found |
| `POST /things/3/bring`, with a note in JSON | Only the person who has lost it | 201 for the first tap, and 200 for all others. If the bank needs more than half a second: 202, *still working on it* |
| `PUT /things/3/photo`, with a photo | The same | 204, there is nothing to say |
| `GET /things/3/photo` | The same | 200, with the photo |

And this is how the house says no. Every *no* has a number for the program, and a few words for people, such as `{"error":"nothing here"}`:

| Number | When? |
| --- | --- |
| 400 | We cannot read the letter without a doubt, or the note is no JSON |
| 401 | We do not know this badge |
| 404 | There is nothing here, or it belongs to somebody else. We do not say which of the two |
| 405 | This place exists, but it cannot do this. The field `allow` says what it can do |
| 408 | The letter needs more than ten seconds to arrive |
| 413 | The note is longer than 4 KiB, or the photo is longer than 2 MiB |
| 415 | The note does not say that it is JSON |
| 422 | It is JSON, but we do not know where to ring |

There is one more promise. Every answer that our own code gives carries a field `server-timing`, with the time that the house has needed for it. So a phone can see which part of its waiting belongs to us. This is ***where our own work begins***, measured in milliseconds.

A contract that nobody checks is only a wish. So `test_doors.py` asks twenty questions, such as this one:

```python
def test_a_letter_is_a_letter_wherever_it_is_cut(door: Door) -> None:
    signs = letter("GET /things", "ana-17") + letter("GET /health")
    for cut in (1, 9, 30, len(signs) - 40, len(signs) - 1):
        with Phone(door.port) as phone:
            phone.write(signs[:cut])
            sleep(0.01)
            phone.write(signs[cut:])
            assert [phone.read().json(), phone.read().json()] == [
                [UMBRELLA],
                {"ok": True},
            ]
```

The test does not know who stands behind the door. It is the same for all four doors in Rust, and later also for Python, C# and Java. Such a list has a second advantage. If you want to change from one framework to another one some day, you already have the most important thing: you know what must not change.

## [L3] Worked example by hand

### A body in pieces

Ana sends a photo of her umbrella, and her phone does not know yet how long it will be. So its head says `transfer-encoding: chunked`. To have something that we can read, we take the fourteen signs `black umbrella` instead of a photo. The head has already been read, and this lies on our table. The sign ⏎ stands for CRLF:

```text
5⏎black⏎9⏎ umbrella⏎0⏎⏎GET /hea
```

Take a pencil, and cut:

| What lies on the table | What we do | The body so far |
| --- | --- | --- |
| `5⏎black⏎9⏎ umbrella⏎0⏎⏎GET /hea` | We look for the mark. In front of it stands 5 |  |
| `black⏎9⏎ umbrella⏎0⏎⏎GET /hea` | We count five signs, without looking at them | `black` |
| `⏎9⏎ umbrella⏎0⏎⏎GET /hea` | The next two signs have to be CRLF. They are | `black` |
| `9⏎ umbrella⏎0⏎⏎GET /hea` | The mark again. In front of it stands 9 | `black` |
| `  umbrella⏎0⏎⏎GET /hea ` | We count nine, and check the end | `black umbrella` |
| `0⏎⏎GET /hea` | The mark again: 0. This was the last piece | `black umbrella` |
| `⏎GET /hea` | Now a few more fields could follow. But the line is empty, and the letter is over | 14 signs |
| `GET /hea` | This is not ours. It stays where it is, and waits for the rest of the next letter |  |

Two things are worth remembering. The lengths are written in base 16, so that a piece `1a` has 26 signs. And the pieces cost nearly nothing. With 65,536 signs in a piece, there are nine more for every piece: `10000` and two times CRLF. This is one sign in seven thousand.

### If the cut goes through a mark

The line cuts wherever it likes. Perhaps only `5` and the first half of the CRLF have arrived. Or the first `b` of `black`. What do we do then?

Nothing at all. We leave everything on the table, and wait for more. This sounds simple, but it is the most important rule of every reader: **take nothing away before you know that all of it is there.** Whoever takes the 5 away because it is already here, and then has to wait, must remember that he has taken it. And if somebody throws him away while he waits, as chapter [6.2](02-async-rust.md) has shown, then he forgets it, and the next one begins to read in the middle.

### Two readers, and one row

In front of many houses stands a porter: a proxy, or a load balancer. He reads every letter first, and lets only some of them through. In our house, for example, nobody from outside may see `/office`. Then the letter goes on to the house, and there it is read for the second time. So there are two readers again.

The program `two_readers.py` has both of them as small functions. The porter is old, and has never heard of pieces. The house knows both ways, and follows the standard: if there are pieces, the count does not matter. Now somebody sends them this:

```text
POST /things/3/bring HTTP/1.1
host: rides
content-length: 48
transfer-encoding: chunked

0

GET /office/bills HTTP/1.1
host: rides
```

Before you read on, be the porter first, and then the house. How many letters do you see?

```text
porter   POST /things/3/bring HTTP/1.1
house    POST /things/3/bring HTTP/1.1 | GET /office/bills HTTP/1.1
strict   400: I cannot read this
```

![The same row of signs, and the house finds one letter more than the porter. One row of signs, read twice. For the porter, everything behind the head is a body of 48 signs. For the house, the body is empty, and a second letter begins there, GET /office/bills](images/3-3-the-same-row-of-signs-and-the.png)

*One row of signs, read twice. For the porter, everything behind the head is a body of 48 signs. For the house, the body is empty, and a second letter begins there, GET /office/bills*

This is called **request smuggling**. No lock has been broken. Each of the two has read carefully, by his own rule, and now a letter is in the house that the porter has never seen. It can become even worse. A porter often uses the same line for many guests. Then the hidden half lies in front of the next letter, and this one comes from somebody else.

The third reader, `strict`, does not read better than the other two. He only refuses to choose. If a row can be cut in two ways, he says so, and hangs up. Servius and Donatus could argue about their line, and nobody was hurt. We cannot afford this.

## [L3] Code: the first door, by hand

The door of chapter [6.1](01-the-backend-engineers-job.md) only understood one kind of letter: one line, a badge, and an empty line. The new one consists of two crates. The crate `letters` finds the borders, and knows nothing about umbrellas. The crate `by_hand` finds the right desk. From outside, `letters` needs only Tokio and `bytes`, a small package for rows of signs that can be cut without copying them.

### A table, and a hand that only takes whole things

Every line has a table. Whatever arrives lands there first:

```rust
/// One line to a phone, and everything that has arrived on it, but has not been read yet.
#[derive(Debug)]
pub struct Line<S> {
    stream: S,
    table: BytesMut,
}
```

And this is how it finds the end of a head. It is the rule from the worked example, and nothing else:

```rust
pub async fn head(&mut self) -> Result<Head, Unreadable> {
    if !self.begins().await {
        return Err(Unreadable::Torn);
    }
    loop {
        let end = find(&self.table, b"\r\n\r\n");
        let seen = end.unwrap_or(self.table.len());
        head::no_doubt_yet(&self.table[..seen.min(LONGEST_HEAD + 3)])?;
        match end {
            Some(end) if end <= LONGEST_HEAD => {
                let head = self.table.split_to(end + 4);
                return head::read(&head[..end]);
            }
            None if seen <= LONGEST_HEAD + 3 => self.more(0).await?, // half a mark can be here
            _ => return Err(Unreadable::LongHead),
        }
    }
}
```

There are three ways out of the loop. The mark is here. Or there is already something wrong, and then nobody has to wait for the end. Or it is too long. The third one is easily forgotten. Without it, somebody could send a head that never ends, and our table would grow until the computer has no room any more. Every reader needs a limit for everything that he does not know the length of. And the small `+ 3` has a story of its own. You will find it in the layer *Guarantees and limits*.

### The most dangerous question

Now the head is here, and we have to decide ***where the letter ends***. The function `how_long` first collects all counts, and all ways in which the body may be packed. Then it looks at both lists together:

```rust
match (counts.as_slice(), ways.as_slice()) {
    ([], []) => Ok(Body::Nothing),
    ([count], []) => number(count.as_bytes(), 10).map(Body::Counted),
    (_, []) => Err(Doubtful("it says twice how long it is")),
    ([_, ..], _) => Err(Doubtful("it is counted, and it comes in pieces")),
    ([], ["chunked"]) if new => Ok(Body::InPieces),
    ([], [other @ .., "chunked"]) if new && !other.contains(&"chunked") => Err(Packed),
    _ => Err(Doubtful("it is not clear how it is packed")),
}
```

With a row of `if`, it is easy to forget a case. Here, the compiler looks whether all of them are there. And look at the last line. It does not say *otherwise, there is no body*. It says *otherwise, we do not read this*.

Even a number is not as simple as it looks. The standard wants digits, and only digits. But `"+3".parse::<usize>()` in Rust is happy, and says 3. If the porter thinks that `+3` is no number, and the house takes it for a 3, we have two readers again. In 2021, `hyper` had [a problem of this kind](https://rustsec.org/advisories/RUSTSEC-2021-0078.html): it was too friendly to strange counts. So our own function `number` looks at every single sign before it calculates.

### Always the same, wherever it is cut

How do you test such a reader? The line may cut a letter at any place, and nobody can think of all places. But a computer can try them all. For every letter in our tests, this helper does so:

```rust
/// In one piece, in two pieces cut at every place, and sign by sign: it is always the same.
async fn wherever_it_is_cut(signs: &str) -> Read {
    let signs = signs.as_bytes();
    let whole = all(vec![signs.to_vec()]).await;
    for cut in 1..signs.len() {
        let (one, two) = signs.split_at(cut);
        assert_eq!(all(vec![one.to_vec(), two.to_vec()]).await, whole, "cut at {cut}");
    }
    assert_eq!(all(signs.iter().map(|&sign| vec![sign]).collect()).await, whole, "sign by sign");
    whole
}
```

There are forty rows of signs, and 32 of them are doubtful: two counts, a space before a colon, a line that ends with only half a CRLF. Together, they are read 3,373 times, and this needs a fiftieth of a second. It is possible because `Line` does not care what a line is. In the test, it is only a list of pieces in memory.

### One line, many letters

The crate `by_hand` goes from letter to letter. Without the parts that you know from chapter [6.2](02-async-rust.md), its loop looks like this:

```rust
let mut letter = Letter { line: &mut line, open: true, only_head: false };
let reply = match timeout(LETTER, letter.reply(&desk)).await {
    Ok(Ok(reply)) => reply,
    Ok(Err(why)) => match why.status() {
        None => return, // nobody is there any more
        Some(413) => Reply::no(Refused::TooLong),
        Some(status) => Reply { status, ..Reply::no(Refused::Doubtful) },
    },
    Err(_) => Reply::no(Refused::Late),
};
let (last, only_head) = (!letter.open || *closing.borrow(), letter.only_head);
```

The small word `open` is important. Imagine that João sends a photo for Ana’s umbrella. We look at the head, and say 404, without reading the photo. This is polite to our memory. But the two million signs are still on their way, and as long as nobody has counted them away, we do not know where the next letter begins. So this line can never be used again. `open` becomes true only when the last sign of a letter has been read.

And here, finally, is the place where ***our own work begins***:

```rust
Ok(match desk.bring(badge, number(thing)?, desk::note(body)?).await? {
    Said::Now(coming) => Reply::json(201, &coming),
    Said::Before(coming) => Reply::json(200, &coming),
    Said::Working => Reply::json(202, &desk::STILL_WORKING),
})
```

And now: 543 lines of code, without comments and empty lines. This is not much for something that understands HTTP/1.1, but we have left out a lot: encryption, HTTP/2, packed bodies, and answers in pieces. Would you use this at work? No. The next three doors have been read by many people for many years, and ours by two. But now you know what a framework has to do before it calls you for the first time, and so you know what to ask it.

## [L3] Code: hyper reads the letters

Many houses in Rust stand on the same foundation. It is called [`hyper`](https://hyper.rs), and it does what our crate `letters` does, only much better. In this chapter, `axum`, Salvo, poem, Rocket and warp all use it.

`hyper` is no framework. It knows letters, but no desks. From us, it wants a single thing, a **service**. This is a function that gets a request, and gives back a future with a response:

```math
\text{service}: \quad \text{request} \;\longrightarrow\; \text{future}\,\langle\, \text{response} \,\rangle
```

For every phone, we build such a service, and hand over the line:

```rust
let mut line = pin!(
    http1::Builder::new()
        .timer(TokioTimer::new())
        .header_read_timeout(LETTER)
        .serve_connection(TokioIo::new(Polite::new(phone)), service)
);
tokio::select! {
    _ = &mut line => return,
    _ = closing.wait_for(|closing| *closing) => {}
}
line.as_mut().graceful_shutdown(); // this answer, and no other one
let _ = line.await;
```

From now on, `hyper` does the reading. It looks for the empty line, counts, puts pieces together, keeps the line open, and writes the date on every answer. We are called once for every letter, and look for the right desk:

```rust
let reply = match (method, path.as_slice()) {
    (Method::GET, ["health"]) => Ok(json(200, &Health { ok: true })),
    (Method::GET, ["things"]) => desk.things(badge).map(|things| json(200, &things)),
    (Method::POST, ["things", thing, "bring"]) => {
        bring(desk, badge, thing, &head.headers, body).await
    }
    (Method::PUT, ["things", thing, "photo"]) => keep_photo(desk, badge, thing, body).await,
```

This looks nearly the same as by hand, and for a house with five desks, it is quite enough. Our 543 lines have become 144.

### A body is not here yet

There is one thing that surprises nearly everybody. When `hyper` calls us, only the head has arrived. The `body` is no row of signs, but something that we can ask for more. So it is up to us whether we want to have it at all, and how much of it:

```rust
/// The rest of the letter, if it is not longer than this.
async fn rest(body: Incoming, longest: usize) -> Result<Bytes, Refused> {
    if body.size_hint().lower() > longest as u64 {
        return Err(Refused::TooLong); // it says so itself, and we need not read it
    }
    match Limited::new(body, longest).collect().await {
        Ok(rest) => Ok(rest.to_bytes()),
        Err(why) if why.is::<LengthLimitError>() => Err(Refused::TooLong),
        Err(_) => Err(Refused::NoJson), // the line is dead, or a piece makes no sense
    }
}
```

This fits well to an old custom. A phone that wants to send something large can ask first. It writes `expect: 100-continue` into the head, and waits. If we ask for the body, `hyper` says `100 Continue`, *go on*. If we say no without ever asking, the phone hears the no, and keeps its photo.

### What hyper leaves to you

`hyper` says clearly what it does, and what it does not do. But one has to read it. Without our own work, all of this would be missing:

- **A clock.** The limit of ten seconds for a slow head only works because we have given it a `timer`. Without a timer, there is no limit at all.
- **A limit for the body.** `hyper` hands over as much as comes.
- **The house on the envelope.** The standard says that a letter in HTTP/1.1 must have exactly one field `host`, and that a server has to refuse all others. `hyper` lets them through, with two houses and with none. We have noticed this only because we have asked it, with a list of doubtful letters that you will see later. Now we count the houses ourselves.
- **A goodbye.** If we refuse a photo that is already on its way, our answer is often lost. This has a story of its own, and it comes in the layer *In practice*.

This is how the four doors share the work:

![Every door draws the border at another place. A table with six duties and four doors. By hand, all six are ours. With hyper, one of them belongs to the package, with axum four, at least in part, and with actix-web five. Ana’s wish itself is ours in every column. Source: measure.price.out](images/3-4-every-door-draws-the-border-at-another.png)

*A table with six duties and four doors. By hand, all six are ours. With hyper, one of them belongs to the package, with axum four, at least in part, and with actix-web five. Ana’s wish itself is ours in every column. Source: measure.price.out*

Read the picture from the bottom to the top. The further we go to the right, the more duties have moved into packages. Only the first line never moves. ***Where our own work begins*** is different in each column, but Ana’s wish is always ours.

## [L3] Code: axum and actix-web, side by side

Here are the two about which everybody asks. [`axum`](https://docs.rs/axum/0.8.9/axum/) comes from the people behind Tokio, and stands on `hyper`. [`actix-web`](https://actix.rs) is older, and has a reader of its own, `actix-http`. We build the same house with both, and lay the code side by side.

### Which desk is for which wish?

In `axum`, a `Router` is a list of paths, and behind each of them stands what is possible there:

```rust
let photo = get(photo).put(keep_photo).layer(DefaultBodyLimit::max(LONGEST_PHOTO));
Router::new()
    .route("/health", get(async || Json(Health { ok: true })))
    .route("/things", get(things))
    .route("/things/{thing}/bring", post(bring).layer(DefaultBodyLimit::max(LONGEST_NOTE)))
    .route("/things/{thing}/photo", photo)
    .fallback(async || No(Refused::Nothing))
    .method_not_allowed_fallback(async || No(Refused::Method))
```

In `actix-web`, every path is a `resource`. This is the one for the photo:

```rust
web::resource("/things/{thing}/photo")
    .route(web::get().to(photo))
    .route(web::head().to(photo))
    .route(web::put().to(keep_photo))
    .default_service(web::to(async || not_here("GET, HEAD, PUT"))),
```

`axum` does two things by itself that we have to say here. If somebody asks for `HEAD`, it calls the handler for `GET` and leaves out the body. And if somebody wants something that is not possible, it writes the field `allow` with the right list. In `actix-web`, we write both by hand, and our list of questions looks whether we have forgotten one.

### What does a desk need?

This is the part that people like most about both of them. A handler says in its first lines what it needs, and somebody brings it. This is *bring it home* in `axum`:

```rust
async fn bring(
    State(desk): Office,
    Badge(badge): Badge,
    Number(thing): Number,
    note: Result<Json<Note>, JsonRejection>,
) -> Result<Response, No> {
    let Json(note) = note?;
    Ok(match desk.bring(&badge, thing, note).await? {
        Said::Now(coming) => (StatusCode::CREATED, Json(coming)).into_response(),
        Said::Before(coming) => Json(coming).into_response(),
        Said::Working => (StatusCode::ACCEPTED, Json(desk::STILL_WORKING)).into_response(),
    })
}
```

And this is the same desk in `actix-web`:

```rust
async fn bring(
    desk: Office,
    Badge(badge): Badge,
    Number(thing): Number,
    web::Json(note): web::Json<Note>,
) -> Result<HttpResponse, No> {
    Ok(match desk.bring(&badge, thing, note).await? {
        Said::Now(coming) => HttpResponse::Created().json(coming),
        Said::Before(coming) => HttpResponse::Ok().json(coming),
        Said::Working => HttpResponse::Accepted().json(desk::STILL_WORKING),
    })
}
```

This is already the first result of our comparison. In everyday life, the two are sisters. Whoever knows one of them can read the other one after an hour.

`Badge`, `Number` and `Json` are extractors. You can write your own ones, and this is worth it. In our house, there is a slip of paper that nobody gets without a check:

```rust
/// A badge and a thing that belong together. Whoever holds this slip has asked the office already.
pub struct Hers {
    pub badge: String,
    pub thing: u32,
}

impl FromRequestParts<Arc<Desk>> for Hers {
    type Rejection = No;

    async fn from_request_parts(head: &mut Parts, desk: &Arc<Desk>) -> Result<Self, No> {
        let Ok(Badge(badge)) = Badge::from_request_parts(head, desk).await;
        let Number(thing) = Number::from_request_parts(head, desk).await?;
        desk.is_hers(&badge, thing)?;
        Ok(Self { badge, thing })
    }
}
```

Both handlers for photos ask for `Hers`. So nobody can forget the question whether the umbrella is hers. The name of the trait says one more thing: *request parts* means the head alone. The body can only be taken once, and this is always the last parameter of a handler. So the check comes first, and João hears his no before he sends two million signs.

### What goes for everybody

A clock on every answer, exactly one house on every envelope, and a limit of ten seconds: this belongs to no single desk. For this, both have middleware. In `axum`, ours is a normal function. It gets the letter and `next`, which stands for everything that lies further inside:

```rust
/// It lies around everything else. The standard wants exactly one house on every envelope, and
/// axum leaves this to us. On the envelope of the answer, we write how long we have needed.
async fn envelope(letter: Request, next: Next) -> Response {
    let begin = Instant::now();
    let mut answer = if letter.headers().get_all(header::HOST).iter().count() == 1 {
        next.run(letter).await
    } else {
        No(Refused::Doubtful).into_response()
    };
```

In `actix-web`, it looks nearly the same. But below the surface, there is a real difference. `axum` has no collection of middleware of its own. It uses [`tower`](https://docs.rs/tower/0.5/tower/), a package that only knows one word: *service*. This is the same service as in `hyper`, a request in and a future out. A middleware is then a service with another service inside. So everything that has ever been written for `tower` fits: limits for time, compression, traces for chapter 6.14. And `tonic`, the package for gRPC in chapter [6.4](04-rest-and-grpc-apis-in-rust.md), is built of the same bricks. `actix-web` has its own word, `Transform`, and its own collection. The two worlds do not fit together.

In chapter [5.4](../part-05-software-design-and-construction/04-design-patterns.md), such envelopes were the layers of an onion, and we asked of every one of them: what does it see, and what flies past it? Now we can look. Whatever goes through our envelope carries our clock. So the program `doubtful.py` asks for a *no* four times, and then looks whose *no* it was:

```text
whose no is it?           by_hand        hyper          axum           actix
GET /nowhere              404 ours       404 ours       404 ours       404 ours
a photo of 3 MB           413 ours       413 ours       413 ours       413 ours
two counts, 3 and 5       400 ours       400 not ours   400 not ours   400 not ours
a head of 800,000 signs   431 ours       431 not ours   431 not ours   431 not ours
```

By hand, every *no* is ours. With a package, we only see the letters that it can read. If it cannot read one, it says *no* by itself, without our clock and without a word, and no line of our code ever hears of it. Remember this when you count your guests in a middleware: you will miss exactly the strange ones.

### Two ways to share the work

The greatest difference stands in no handler. It is about who does the work:

![One house with two helpers, or two houses with one helper each. On the left, axum: six phones, one queue for all of them, and two workers who both take from it. On the right, actix-web: two houses, and in each of them three phones, a queue and a worker of its own](images/3-5-one-house-with-two-helpers-or-two.png)

*On the left, axum: six phones, one queue for all of them, and two workers who both take from it. On the right, actix-web: two houses, and in each of them three phones, a queue and a worker of its own*

`axum` lives in a normal runtime of Tokio, as we know it from chapter [6.2](02-async-rust.md). All workers share all tasks. `actix-web` gives every worker a thread with a runtime of its own, and builds the whole house once for each of them. When a phone calls, it is given to one of the workers, and stays there. For your code, this means:

|  | `axum` | `actix-web` |
| --- | --- | --- |
| What may a handler hold while it waits? | Only what is `Send` | Anything, also an `Rc` |
| How often is the house built? | Once | Once for every worker. What they share has to be made outside of the function that builds it, and be handed in as `web::Data` |
| Where does a `tokio::spawn` live? | In the one runtime of `main` | In the runtime of this worker, and it ends with him |
| Who waits if a handler does not look up? | We shall measure it. The answer has surprised us | We shall measure it, too |

The second line is a famous trap. If you make the shelf inside the function that builds the house, there are as many shelves as workers, and whether Ana finds her umbrella depends on which of them picks up. The third line has cost us an umbrella as well. It comes later.

### Why our axum has a loop of its own

If you look at a tutorial for `axum`, the last line is always the same: `axum::serve(door, house).await`. Ours has a loop instead, the one of the `hyper` door, and a Router goes into it as a service. The reason is a gap. In version 0.8, `axum::serve` has no limit for somebody who writes his head very slowly, and there is no switch for it. In the [change log](https://github.com/tokio-rs/axum/blob/main/axum/CHANGELOG.md) of the next version, this limit already stands. Until it comes out, you go down one floor, and do it yourself. This is possible because the floors of this house can be opened. It costs one function with fourteen lines, and the loop at the door is still the one of chapter [6.2](02-async-rust.md).

## [L3] Other stacks

Many houses are not written in Rust, and the question is the same everywhere: ***where does the letter end, and where does our own work begin?*** So here is the house of Rides three times more, in Python, C# and Java. The rules of the office had to be written again in every language. The contract did not.

### Python with FastAPI

[FastAPI](https://fastapi.tiangolo.com) calls an extractor a *dependency*. What a handler needs stands in its first lines, just as in `axum`:

```python
@house.post("/things/{thing}/bring")
async def bring(
    badge: Badge, thing: Number, _: Annotated[Note, Depends(note)]
) -> JSONResponse:
    status, what, home = await office.bring(badge, thing)
    if status == 202:
        return JSONResponse({"we are": "still working on it"}, status)
    return JSONResponse({"on its way": what, "home": home}, status)
```

Below it, `uvicorn` finds the borders of the letters, and `pydantic` checks the note. If you simply write `note: Note`, FastAPI does everything by itself. But then a wrong kind, a broken JSON and a wrong field all get the same number, 422. Our contract wants three different ones, and so `note` is a small function of our own.

### C# with ASP.NET Core

The reader is called Kestrel, and it comes with .NET. In a *minimal API*, a route is one call with a function in it:

```csharp
house.MapPost("/things/{thing}/bring", async (string thing, HttpContext letter) =>
{
    await ReadNote(letter);
    var (status, what, home) = await office.Bring(Badge(letter), Number(thing));
    return status == 202
        ? Results.Json(new Working("still working on it"), statusCode: status)
        : Results.Json(new Coming(what, home), statusCode: status);
}).WithMetadata(new RequestSizeLimitAttribute(LongestNote));
```

The limits for slow heads, for silence and for long bodies are three lines at the door, and the last line shows a limit for a single desk. For somebody who comes from Rust, this feels like home. The words `async` and `await` were in C# long before they were in Rust.

### Java with Spring Boot

Here, Tomcat reads the letters, and Spring finds the desk. The wishes stand above the methods, as annotations:

```java
@PostMapping("/things/{thing}/bring")
ResponseEntity<Record> bring(
        @RequestHeader(defaultValue = "") String authorization,
        @PathVariable String thing,
        HttpServletRequest letter)
        throws Exception {
    readNote(letter);
    var said = office.bring(badge(authorization), number(thing));
    return ResponseEntity.status(said.status()).body(said.status() == 202
            ? new Working("still working on it")
            : new Coming(said.what(), said.home()));
}
```

Do you see what is missing? There is no `await`. With a single line in its settings, Spring gives every letter a **virtual thread**. This is a thread that costs hardly more than a task, because Java takes it away from the core when it waits. So the office can simply say `wish.get(500, MILLISECONDS)`, and wait. This is the other way out of chapter [6.2](02-async-rust.md): not to hide the waiting in a slip of paper, but to make threads cheap.

### The same twenty questions

Each stack has its own way to test a house from inside. FastAPI has a `TestClient` that needs no line, and Spring has `MockMvc`. In C#, the test opens the house at a free port. Our own list asks from outside, and does not care about the language:

```bash
DOORS="fastapi aspnet spring" python3.15 -m pytest -q test_doors.py
```

```text
140 passed
```

Seven doors and twenty questions. Of course, this was not so at the first try. What the list has found is more interesting than the green result:

| Door | What was different, and what we had to do |
| --- | --- |
| `hyper` and `axum` | They let letters through with two houses, or with none. We count them ourselves |
| `axum` | Its limit for a body only looks at what has already arrived. A photo that says itself that it is too long was first read up to the limit |
| `actix-web` | It says *go on* to everybody who asks first, before one of us has seen the letter. We have found no switch for this, and so it stands as an exception in the test. And one wish was forgotten when the house closed. This has a section of its own |
| FastAPI and ASP.NET Core | `HEAD` does not come by itself. We name it for every route |
| Spring Boot | Tomcat also says *go on* to everybody, but it has a switch. The field `allow` leaves out `HEAD`, although it works. And if we closed the house 50 milliseconds after it had opened, the very first letter was lost, because Java was still waking up |

No documentation would have told us all this on one page. A contract with tests has done it in an afternoon.

### What does it cost to run them?

Chapter 6.17 will compare the four languages in full. Here is only a first look, on one core, with `GET /things`, and after twenty seconds in which Java and C# may warm up:

| Door | From the start to the first answer | Memory when empty | Memory after the work | Work for one letter |
| --- | --- | --- | --- | --- |
| `axum` | 0.01 s | 4 MB | 5 MB | 6.3 µs |
| `actix-web` | 0.01 s | 6 MB | 7 MB | 5.4 µs |
| ASP.NET Core | 0.36 s | 66 MB | 216 MB | 8.8 µs |
| Spring Boot | 2.6 s | 177 MB | 201 MB | 17.5 µs |
| FastAPI | 0.94 s | 57 MB | 64 MB | 166 µs |

Do not read this as a race. ASP.NET Core is much nearer to Rust than many people think. FastAPI needs 26 times as much work as `axum`, and this sounds terrible. But 166 microseconds are still only a sixth of a millisecond, and the bank needs 250. With 500 wishes in a second, a single core would be busy for less than a tenth of its time. The memory and the start are what you notice first: when a new version comes, when a small computer is full, and when you pay for it.

So a language is seldom the reason why Ana has to wait. Let us now look at the question for which many people have opened this chapter, and look for a reason there.

## [L4] axum or actix-web?

### The answer first

For Rides, and for most new houses, we take `axum`. This is not because of its speed. In our house, `actix-web` is the quicker one: it needs between 13 and 21 percent less work for a letter.

This sounds like a contradiction, until one looks at the size of the thing. The difference is about one millionth of a second. On a busy evening, 500 taps come in every second. For all of them together, the door with `axum` works 4.2 thousandths of this second, and the door with `actix-web` works 3.6. For a single one of them, the bank needs 250 thousandths. No guest will ever notice it, and no bill will be smaller.

So something else has to decide, and for us, it is this:

- **The neighbours.** `axum` is made of the same bricks as `hyper`, `tower` and `tonic`. In chapter [6.4](04-rest-and-grpc-apis-in-rust.md), our house learns a second language, and it will come in through the same door.
- **One home for all tasks.** With `axum`, a task lives as long as the house. With `actix-web`, it lives as long as its worker, and this has cost us an umbrella.
- **Fewer guests.** There are 45 packages of others instead of 112. Somebody has to look after each of them.
- **More company.** In the last 90 days, `axum` was downloaded [221.6 million times](https://crates.io/crates/axum), also because packages such as `tonic` bring it along, and `actix-web` [14.8 million times](https://crates.io/crates/actix-web). Whatever goes wrong, somebody has probably asked about it before.

Take `actix-web` if one of these sentences is about you:

- My house gives small answers out of its memory, all its cores are busy, and I pay for each of them.
- Many people write handlers for my house, and I cannot be sure that all of them look up.
- I already have a good house with it. No number in this chapter is a reason to move.

The rest of this layer is the ground on which this answer stands. Look at it before you believe us.

### How to lie to yourself with a clock

On the web, you can find whatever you want to hear. One article says that `actix-web` is [10 to 15 percent ahead](https://medium.com/@abhinav.dobhal/actix-web-vs-e1e019714542). Another one has measured that `axum` is [38 percent faster](https://dev.to/johalputt/deep-dive-how-axum-07-handles-http-routing-for-high-throughput-rust-185-services-52ii). Perhaps both were honest. We wanted to be honest, too, and still we had wrong numbers in our hands four times:

1. **A switch that was off.** We take packages without their extras, so that fewer guests come into the house. With `actix-web`, this had also turned off the extra called `unicode`, and then its router looks for `{thing}` with a much slower machine. One tap needed 43,005 instructions instead of 33,552. We had made it slower by 28 percent, and nobody told us.
2. **A crowd on the other core.** One core for the server, and one for the crowd: this sounds fair. But the two cores of a rented computer can be two halves of a single one, and then the crowd on one half slows down the server on the other. The same server needed between 6.9 and 14.5 microseconds for the same letter. When both shared one core, it was between 4.3 and 5.5.
3. **A counter with a strange habit.** The program `valgrind` counts instructions. If a processor clears a whole piece of memory with one instruction, `valgrind` counts it once for every sign. `actix-http` clears a list of fields for every letter. So the smallest letter seemed to cost 18,239 instructions instead of 12,441, and suddenly `axum` was the winner.
4. **A crowd that is too polite.** Our first crowd always took a line that was free. If a worker did not look up, nobody wrote to him any more, and nearly nobody had to wait. Real people do not do this. Each of them has a phone of his own, and waits for his own answer.

Each of these tables looked convincing, with two digits behind the point. A number without its story is worth nothing. So here is ours: the crowd and the server share one core. There are 64 lines, and 21 rounds of one second for every door and every wish, always in turns, so that a bad second hits all of them. We take the middle round. And beside the clock, we count instructions, because they stay nearly the same from one run to the next.

### The work for one letter

![For one letter, actix-web needs about a millionth of a second less than axum. Three groups of four bars, in microseconds for one letter. For the tap, it is 6.02 by hand, 6.36 with hyper, 8.45 with axum and 7.17 with actix-web. In the two other groups, axum is the slowest one as well, and actix-web needs 1.2 and 0.8 less. Source: measure.speed.out](images/3-6-for-one-letter-actix-web-needs-about.png)

*Three groups of four bars, in microseconds for one letter. For the tap, it is 6.02 by hand, 6.36 with hyper, 8.45 with axum and 7.17 with actix-web. In the two other groups, axum is the slowest one as well, and actix-web needs 1.2 and 0.8 less. Source: measure.speed.out*

`hyper` is nearly as quick as our own reader, although it can do much more. Between the two frameworks, there is about one microsecond. The counted numbers say the same, and they show something else as well:

| For one tap | by hand | `hyper` | `axum` | `actix-web` |
| --- | --- | --- | --- | --- |
| Instructions in our program | 29,611 | 26,617 | 40,064 | 33,552 |
| New pieces of memory | 22 | 17 | 48 | 26 |

`axum` asks for a new piece of memory nearly twice as often. What for? In a very small house without anything around it, the two are nearly equal: 13,165 instructions against 12,405. So the search for the right desk is not the reason. Most of it comes from the envelopes. We have put more and more of them around the small house, and each of them does nearly nothing:

![With eight envelopes, the way they are put around counts more than the framework. Four lines that begin at nearly the same place. With eight envelopes, axum needs 57,281 instructions if each of them has a layer of its own, and 31,061 if they share one. As services of tower in a single layer, it is 18,052, about as much as the 18,609 of actix-web. Source: measure.envelopes.out](images/3-7-with-eight-envelopes-the-way-they-are.png)

*Four lines that begin at nearly the same place. With eight envelopes, axum needs 57,281 instructions if each of them has a layer of its own, and 31,061 if they share one. As services of tower in a single layer, it is 18,052, about as much as the 18,609 of actix-web. Source: measure.envelopes.out*

The upper line is what many tutorials show: a function, and a `.layer` for each of them. For every letter, `axum` copies everything that lies inside such an envelope, and puts the rest of the work into a box. With eight envelopes, one letter needs 9.7 microseconds, and in `actix-web` 5.0.

But now look at the lowest line. This is `axum`, too, with two changes. All eight envelopes stand in one single `layer`, and each of them is a service of `tower` instead of an `async` function. Now `axum` also needs 5.0 microseconds. This is how the program puts them around the house:

```rust
let house = match std::env::var("WAY").as_deref() {
    Ok("together") => together!(house, from_fn(envelope)),
    Ok("services") => together!(house, MapResponseLayer::new(seen)),
    _ => (0..small::envelopes()).fold(house, |house, _| house.layer(from_fn(envelope))),
};
```

The macro `together!` writes all envelopes into a single `layer`. At work, a `ServiceBuilder` does this for you. So this difference does not lie where the framework ends. It lies ***where our own work begins***: how you build the house counts more than the name on the box. And the [change log](https://github.com/tokio-rs/axum/blob/main/axum/CHANGELOG.md) of the next version of `axum` promises that the price will no longer grow faster than the number of the layers. Then the upper line will be a straight one.

### What do the guests notice?

A race at the limit says little about an evening. So here is a quiet one. There are 5,000 letters in a second on 200 lines, and the server may use both cores:

| 5,000 letters in a second | by hand | `hyper` | `axum` | `actix-web` |
| --- | --- | --- | --- | --- |
| Half of the answers came within | 0.18 ms | 0.18 ms | 0.17 ms | 0.18 ms |
| 99 of 100 came within | 0.33 ms | 0.33 ms | 0.32 ms | 0.33 ms |
| Work for one letter | 21.4 µs | 23.6 µs | 24.8 µs | 24.9 µs |

Here, a letter costs about four times as much as in the race. After nearly every letter, the server has nothing to do, falls asleep, and has to be woken up again. Most servers spend their life in this way, and in this life, nothing is left of the difference between the two.

And with the bank? For ten seconds, 500 people tap for the first time in every second, and the bank needs 250 milliseconds. Half of them have their answer after 253 milliseconds, at all four doors. For 99 of 100, it is 255 with `axum`, and 254 with the three others.

### A guest who needs a lot of work

Now something that nobody should do, and that happens in every team. Once in a second, a handler calculates for 300 milliseconds, and does not look up. At the same time, 200 other guests write 2,000 small letters in a second. Who has to wait?

![One worker does not look up: in axum everybody waits, in actix-web only his own guests. Late letters in a hundred, for two, four and eight workers. With axum, it is 25.3, 22.7 and 25.2, and with actix-web 12.6, 6.3 and 3.1. If the heavy work is set aside, it is 0.0 with both. Source: measure.heavy.out](images/3-8-one-worker-does-not-look-up-in.png)

*Late letters in a hundred, for two, four and eight workers. With axum, it is 25.3, 22.7 and 25.2, and with actix-web 12.6, 6.3 and 3.1. If the heavy work is set aside, it is 0.0 with both. Source: measure.heavy.out*

With `actix-web`, it is as we have expected. Every worker has a runtime and phones of his own. This is called **thread per core**. If one worker does not look up, his guests wait, and all others notice nothing. The more workers there are, the fewer guests are hit.

With `axum`, we had expected even less. All workers share all tasks, so one of them can help the other one. Instead, *everybody* had to wait, and with eight workers, it was no better. We did not believe our own program, and looked into Tokio. Somebody has to listen to the lines, and this is always only one of the workers, while he sleeps. When a letter arrives, he wakes up, takes it, and begins to work. If this is the heavy one, he calculates for 300 milliseconds, and nobody listens to the lines any more. The other workers are asleep as well, but not at the lines, and nobody tells them that there is something to do.

In a busier house, it gets better, because then the others are awake, and look for themselves. With 40,000 letters in a second, 14.5 in a hundred were late. So this trap snaps above all on a quiet evening, when nobody is looking for it. The people behind Tokio know this. There is a switch against it, [`enable_eager_driver_handoff`](https://docs.rs/tokio/1.53.4/tokio/runtime/struct.Builder.html#method.enable_eager_driver_handoff), but it is still an experiment.

You can calculate all this beforehand. A handler needs *s* seconds, and is called *r* times in a second. A guest gets angry after *d* seconds, and there are *c* workers. Then this is the share of angry guests:

```math
\text{actix-web:}\;\; \frac{r\,(s-d)}{c} \qquad\qquad \text{Tokio, on a quiet evening:}\;\; r\,(s-d)
```

With our numbers, this is 0.25 / 2, or 12.5 in a hundred, and 25 in a hundred. We have measured 12.6 and 25.3.

The remedy is the same for both: `spawn_blocking` from Tokio, or `web::block`. The heavy work goes to a thread of its own, and the worker looks up again. Then not one of 40,000 letters was late, and the longest one waited for 4 milliseconds.

### Everything else, side by side

|  | `axum` | `actix-web` |
| --- | --- | --- |
| Our twenty questions | All answered as we want it | The same, but it says *go on* to everybody who asks first |
| Limits for slow and silent guests | You build them, up to version 0.8 | They are there |
| A *no* that can be heard | You build it. This comes in the next layer | It is there |
| Memory for a silent line | 12.1 KB | 10.7 KB |
| 10,000 phones are there, and the house closes | 1.1 s | 0.4 s |
| Packages of others | 45 | 112 |
| Building from nothing, on our two cores | 28 s | 74 s |
| Size of the program | 2.5 MB | 6.1 MB |
| Our own lines for the door | 179 | 209 |
| Changes in 2026 | 238, by 82 people | 782, by 51 people, and nearly half of them by a single one |
| Known problems, written down in 2026 | None. One in `h2`, the reader for HTTP/2 | Seven, and five more repairs in December |

The last line needs a few words. In November 2026, [RustSec](https://rustsec.org/advisories/) has written down six problems in `actix-http` and one in `actix-web`, and three of them are about the borders of letters. Is `actix-web` dangerous, then? This row can be cut in two ways as well. Somebody has looked very carefully, and a problem that has been found is a problem that has been repaired. `hyper` had such years, too: in 2020 and 2021, four of its known problems were about borders. On the other hand, each of them is a morning on which somebody has to build the house again. So this line names no winner. It names a duty. Somebody in your team has to read these lists, every week, whatever you choose.

### How to choose

| Your house | We would take | Because |
| --- | --- | --- |
| A new service with some wishes, and a database behind it | `axum` | The neighbours, the packages and the company. For your guests, the speed is the same |
| HTTP and gRPC behind one door | `axum` | `tonic` is made of the same bricks |
| Small answers out of memory, all cores busy, and a bill that hurts | `actix-web`, or `hyper` alone | Up to a fifth less work. But count your envelopes first |
| Handlers that sometimes calculate, written by many people | `actix-web` | Only the guests of one worker have to wait |
| Handlers that hold something that is not `Send` while they wait | `actix-web` | A task never leaves its worker |
| A package that needs a small door | `hyper` or `axum` | They bring 30 or 45 packages along, and not 112 |
| A good house with one of the two | The one you have | A new door costs weeks, and nobody outside will notice it |

### And the others?

There are more than two. We have built the same very small house with nine programs: it can say hello, find a thing by its number, and calculate for too long. The first column of numbers is the work for `GET /things/3`, and the second one is the experiment from above, with two workers:

| House | Work, µs | Late, of 100 | Packages | Downloads in 90 days | Look at it if |
| --- | --- | --- | --- | --- | --- |
| `hyper` alone | 3.8 | 22.6 | 28 | 377.7 million | You write a package, a porter, or a house with three desks |
| [`warp`](https://crates.io/crates/warp) | 4.2 | 25.2 | 66 | 6.1 million | You like to put a house together out of small filters. It comes from the author of `hyper` |
| [`ntex`](https://crates.io/crates/ntex) | 4.7 | 8.8 | 146 | 0.2 million | You like `actix-web`, and want to go further. The same man has begun both |
| `actix-web` | 5.0 | 12.6 | 112 | 14.8 million | See above |
| `axum` | 5.2 | 25.2 | 41 | 221.6 million | See above |
| `axum`, one runtime for each core | 5.3 | 12.7 | 41 |  | You want the bricks of `axum`, and share the work like `actix-web` |
| [`poem`](https://crates.io/crates/poem) | 6.1 | 24.1 | 85 | 0.9 million | Your types shall become the description of your API, with `poem-openapi` |
| [`salvo`](https://crates.io/crates/salvo) | 7.3 | 17.6 | 106 | 1.1 million | HTTP/3 and OpenAPI shall come out of one box |
| [`rocket`](https://crates.io/crates/rocket) | 12.2 | 25.5 | 111 | 1.8 million | You are at the beginning, and a friendly guide is worth more to you than ten microseconds |

Three more are made for something else, and so we have not measured them. [Loco](https://loco.rs) builds a whole web application on top of `axum`, with a database, letters by e-mail, and work for the night. [Dropshot](https://github.com/oxidecomputer/dropshot) is for people who want the description of an API more than anything else. And [Pingora](https://github.com/cloudflare/pingora) is a box of bricks for porters.

If you want a third one beside `axum` and `actix-web`, we would look at `salvo` or `poem`, because of their descriptions. But look at the middle columns again. Between the quickest and the slowest framework lie eight microseconds, and the bank is still thinking.

## [L4] In practice

Which of the two you choose is one question. Another one is more important for the people in front of the door: what has nobody told you about it? In this layer, we collect the places at the border where nobody was looking.

### A no that nobody hears

João’s phone wants to send a photo of 3 MB, and we take 2 MiB at most. The head already says how long it is. So our `hyper` door does not read it at all. It answers 413, and closes the line. This is right, and quick, and polite to our memory. And João’s phone says: *no connection*.

Why? The phone was still writing. When our program has closed the line, its signs hit a closed door. Then the system tears the line, and tells the phone that it is dead. The 413 has arrived long ago. But most programs do not look into their letter box when their pen breaks. We have asked two kinds of phones, a hundred times each:

![A door that slams takes its own answer away. Two time lines between a phone and a house. On the left, the house says 413 and closes, the next signs hit a closed door, and the line is dead. On the right, the house says 413, and goes on listening until the phone has finished. Then the phone reads the answer. Source: measure.no.out](images/3-9-a-door-that-slams-takes-its-own.png)

*Two time lines between a phone and a house. On the left, the house says 413 and closes, the next signs hit a closed door, and the line is dead. On the right, the house says 413, and goes on listening until the phone has finished. Then the phone reads the answer. Source: measure.no.out*

```text
100 photos of 3 MB, 64 KB in half a millisecond: how often is the 413 heard?
                             hasty phone careful phone
by_hand                              100           100
with_hyper                           100           100
with_hyper           slams             0           100
with_axum                            100           100
with_axum            slams             0           100
with_actix                           100           100
```

The lines with *slams* are the doors as we had them first. The remedy stands in section 9.6 of the RFC. First, we say that we have nothing more to say. Then we go on listening, and throw away whatever still comes, until the other side has finished as well, or until nothing comes for a second. Our reader by hand does this, and so does `actix-web`. For `hyper`, we have written a line around the line. It is called `Polite`, and has eighty lines. `hyper` closes it like every other one, and does not notice that it takes a little longer:

```rust
/// We have nothing more to say. Now we listen until the other side has nothing more to say.
fn poll_shutdown(mut self: Pin<&mut Self>, turn: &mut Context<'_>) -> Poll<io::Result<()>> {
```

### Three kinds of strangers

In chapter [6.2](02-async-rust.md), 5,000 strangers wrote one sign every four seconds. There are two more kinds. One comes in, and never says anything. And one asks for a large photo, and then does not listen. The program `strangers.py` measures when a door loses its patience. Here are the small houses from above, with no limit from us. The one called `axum_alone` has a runtime for each core:

```text
                   never speaks          slow head  one, then silence
hyper                     never              never              never
axum                      never              never              never
axum_alone                never              never              never
actix                  5 s, 408           5 s, 408                5 s
ntex                   2 s, 408           2 s, 408                5 s
salvo                      30 s               30 s               30 s
poem                      never              never              never
rocket                    never              never              never
warp                      never              never              never
```

*Never* means that the line was still open after 45 seconds. Whoever puts such a server directly on the street gives everybody a key to all of its seats. This is no secret, and a good porter in front of the house can help. But you have to know that you need one.

And these are our four doors:

```text
                   never speaks          slow head  one, then silence         slow photo    does not listen
by_hand                    30 s          10 s, 408               30 s          10 s, 408               10 s
with_hyper                 10 s               10 s               10 s          10 s, 408               10 s
with_axum                  10 s               10 s               10 s          10 s, 408               11 s
with_actix            10 s, 408          10 s, 408               30 s          10 s, 408               11 s
```

The last column was the most difficult one. Neither hyper nor actix-web looks whether somebody listens. But the system can do it for us, with one word for every line. If nobody takes our signs for ten seconds, Linux gives up the line:

```rust
pub fn manners(phone: &TcpStream) {
    let _ = phone.set_nodelay(true);
    #[cfg(target_os = "linux")]
    let _ = socket2::SockRef::from(phone).set_tcp_user_timeout(Some(LETTER));
}
```

The first word, `set_nodelay`, is as important. Without it, the system sometimes waits for more signs before it sends a small answer. `actix-web` has it switched on, `axum::serve` in version 0.8 does not.

### The wish that nobody remembered

When we asked our questions for the first time, 73 of 76 answers were right. One of the three others was worse than a wrong number. This test closes the house at a mean moment. The bank is slow. Ana has already heard 202, *still working on it*. Then somebody says stop. When the house is dark, her umbrella must stand in the log of the day. With `actix-web`, it did not.

The small example `forgotten` shows it without any umbrella. A handler begins with some work, and answers at once. Then the house closes in peace, and we wait for a whole second:

```text
HTTP/1.1 202 Accepted   begun on the worker     it is lost
HTTP/1.1 202 Accepted   begun at home, in main  it is done
```

The answer is the same both times. But `tokio::spawn` puts a task into the runtime in which it is called. In `actix-web`, this is the small runtime of the worker. When the last phone has hung up, the worker goes home, and takes everything with him that still lies there. The office of chapter [6.2](02-async-rust.md) has done everything right, with a task of its own and a point of no return. It was only in the wrong house.

The repair stands in the desk, so that it holds for all doors. When it is opened in `main`, it remembers where it is at home, and whatever begins there lives as long as the house:

```rust
let mut wish = {
    // A door may have a runtime of its own, which ends when the door closes. The work that
    // begins here belongs to the house.
    let _at_home = self.home.enter();
    self.office.bring(badge, Thing(thing))?
};
```

***Where does our own work begin?*** Here, this was no question of style. Our work had begun in a room that was just being locked.

### Packages are guests, too

With the four doors, 127 packages of others have come into our house. In chapter [6.2](02-async-rust.md), there were 13. The rules of chapter [0.9](../part-00-orientation/09-your-workstation.md) hold for all of them: old enough, exact versions, compared with the list of known problems. This time, two of the rules contradicted each other.

On December 17 and 19, 2026, three new versions of `actix-http` came out. They repair known problems, and one of these is about a count that was not taken seriously. When we wrote this chapter, the last one of them was ten days old. *Take nothing that is younger than two weeks*, says one rule. *Take a repair at once*, says the other one. The first rule protects you from an attack that nobody has noticed yet, and the second one from a mistake that everybody knows. So we did by hand what the two weeks normally do for us. We compared the package with the public code of the same version, and it was the same. We read the changed lines, and looked for network, for started programs and for build scripts, and there were none. Then we made one exception for exactly this version, and wrote it down in `SECURITY.md`.

The second surprise was in the house that is written in Java. The list of RustSec only knows Rust. So we have also read [the list of GitHub](https://github.com/github/advisory-database), which knows all four languages. There we found that Spring Boot 4.2.0 brings along a Tomcat with [a known problem](https://github.com/advisories/GHSA-hjgg-fgrg-v37h). Our house does not use the part in question. All the same, we have taken the repaired version, because this costs only one line in the file `pom.xml`. A framework that is up to date can bring guests along that are not.

### What goes wrong

| What you see | What has happened | What helps |
| --- | --- | --- |
| It works with short letters, but sometimes not with photos | Somebody has written *one `recv`, one letter* | Read up to the mark, or up to the count |
| *Connection reset* instead of a 413 | The door has slammed | Stop talking, and go on listening for a moment |
| Ana has heard 202, and after the new version nobody knows about it | The task lived in the runtime of a worker | Begin it at home, in `main`, and wait for it at the end |
| João finds his umbrella only every other time | The shelf was made inside the function that builds the house, once for every worker | Make it outside, and hand it in |
| Once in a while, everybody waits for a third of a second | A handler calculates | `spawn_blocking` or `web::block`, and a row of seats in front of it |
| The house is full, and nobody does anything | There is no limit for slow heads | Give every line a clock, and try it with `strangers.py` |
| A photo is refused only after two million signs | The limit counts what arrives, and does not look at the head | Look at the count first |
| In `axum`, the compiler says that your function is no `Handler` | The body is not the last parameter, or something is not `Send` | The attribute `#[debug_handler]` tells you which one it is |
| In `actix-web`, a middleware compiles, and then every letter ends with a dead line | It has kept a copy of the request, and the router wants to have it alone | Take out what you need before you call `next` |
| Paths with `{thing}` are strangely dear | `actix-web` without its feature `unicode` | Switch it on again, or count with `valgrind` |
| A house with `axum` gets slower with every new middleware | Every envelope has a layer of its own, and copies everything that lies inside | One single `layer` with a `ServiceBuilder`, and services of `tower` |
| `HEAD` gives a 405 | Nobody has thought of it | Ask your own door, with a list of questions |

## [L4] Guarantees and limits

### What our reader promises

The test has cut forty rows of signs at every place. But there are more rows in the world than forty. Can we promise it for all of them?

**Claim.** For every row of signs, our reader finds the same letters and the same mistakes, no matter into which parts the line has cut the row.

**Proof.** Let *p* be the place up to which everything has been taken from the table. At every moment, the reader looks for exactly one thing, and this is either a mark or a count. If it is a mark, the end of the thing is the first mark behind *p*. If it is a count of *n*, the end is *p + n*. In both cases, the row alone decides where the end is, and not the time at which its parts arrive. And the reader takes nothing before all of it is there. So the arrival can only change *when* he takes the next thing, but never *what* he takes. At the beginning, *p* is 0 in both cases. If *p* and the thing that he looks for are the same in both cases before a step, they are the same after it. So they are always the same. ∎

This is short, and one wants to believe it at once. But read it again, and look for the place where our program does something else. *He takes nothing before all of it is there.* This is true. *The row alone decides.* Is this true as well?

Not quite, and we have only seen it while we were writing this proof. The first version of `head` had a limit for its table: if there are more than 8,192 signs and still no mark, the head is too long. Now take a head with exactly 8,192 signs. This is allowed. If it arrives as a whole, everything is fine. But if the line cuts it one, two or three signs before the end of its mark, there are up to 8,195 signs on the table, and no whole mark. Our reader said 431, *too long*. So here, the arrival decided, and not the row.

```text
assertion failed: 8192 signs, cut at 8193: [Err(LongHead)]
```

This is what a new test said about the old version. The repair is the small `+ 3` that you have seen above. Then we looked at the proof once more, and found a second place of the same kind. Exercise 7 asks you to find it, too. Both mistakes were nearly harmless, but they are worth thinking about. There were 3,373 successful readings, and none of them had found anything, because none of our letters was so long. A test shows what happens in the cases that you have thought of. A proof makes you look at the others.

### What the four doors promise about doubtful letters

It is much more difficult to prove such a thing about a large package that others have written. But we can ask it. The program `doubtful.py` sends sixteen doubtful letters to our own four servers. Behind each of them stands a normal `GET /health`. If two numbers come back, the house has gone on reading after the doubtful letter:

```text
                              RFC 9112  by_hand    hyper      axum       actix
two counts, 3 and 5           no        400        400        400        400
two counts, 3 and 3           free      400        204+200    204+200    400
a count of +3                 no        400        400        400        400
a count and pieces            free      400        204        204        400
pieces of a strange kind      no        400        400        400        400
pieces in pieces              free      400        204+200    204+200    400
a space before the colon      no        400        400        400        400
pieces in HTTP/1.0            no        400        400        400        400
a piece of 0x3 signs          no        400        400        400        400
a piece that is too short     no        400        400        400        400
half a line end in a piece    no        400        400        400        400
half a line end in the head   free      400        204+200    204+200    204+200
the other half in a field     no        400        400        400        400
a field on two lines          free      400        400        400        400
two houses                    no        400        400+200    400+200    400
no house                      no        400        400+200    400+200    400
```

In the column *RFC 9112*, *no* means that a server has to refuse such a letter, and *free* means that it may read it. All four doors refuse everything that they have to refuse. In the last two lines, `hyper` and `axum` only do so because we count the houses ourselves. Where the standard leaves them free, `hyper` is a little more friendly than `actix-http`. In the fourth line, it believes the pieces, gives its answer, and then hangs up. This is exactly what the standard wants.

### What HTTP does not promise

- **A letter is no wish.** If the line dies after Ana has written, she does not know whether we have read her letter. The methods `GET`, `PUT` and `DELETE` may simply be repeated, because twice is the same as once. `POST` is different. Our house still allows it, but only because the office remembers that somebody is already working on this umbrella.
- **An open line can close at any moment.** Perhaps we hang up after thirty seconds of silence, and at the same moment, Ana writes her next letter. Nobody has made a mistake. Every phone must be able to open a new line, and to ask again.
- **One strict reader is not enough.** If the house refuses everything doubtful, nobody can smuggle anything into it, as long as the porter reads all other letters as the standard wants it. But a house cannot repair a porter who reads normal letters wrongly. This is why both should be kept up to date, and why it helps if they come from the same family.
- **HTTP/2 does better, but only on its own line.** There, everything is cut into frames, and every frame begins with a count. There are no marks at all, and so nobody can argue about them. But many porters speak HTTP/2 with the phone, and HTTP/1.1 with the house. Then the old question comes back at the back door.

### What our numbers do not say

All times in this chapter come from one rented computer with two cores, where phones and house live next to each other. The letters are small, and the versions are those of December 2026. On a server with 32 cores, with encryption, and with a real network, the numbers will be others. What you can take with you is the order of magnitude, the way in which we have asked, and the program. It is on GitHub. Run it on your own computer, with your own letters, before you decide something important because of it.

## Summary

- A line brings signs, and no letters. The head ends at a mark. The body ends after a count, or after an empty piece. So ask at every door: ***where does the letter end, and where does our own work begin?***
- Take nothing from the table before all of it is there. Then it does not matter where the line has cut.
- If a row can be cut in two ways, refuse it, and hang up. Two honest readers with two rules are enough to smuggle a letter into the house.
- Every reader needs a limit for everything whose length he does not know, and a clock for everybody who is slow, silent or deaf.
- A *no* has to be heard. Stop talking, and go on listening for a moment.
- A framework finds the end of the letter, the right desk, and what this desk needs. The wish itself stays our work. One list of questions for all doors shows you what is different between them.
- For one letter, `actix-web` needs about 15 percent less work than `axum`. No guest in our house notices it.
- If a handler does not look up, the guests of one worker wait in `actix-web`. In a runtime of Tokio, it can be everybody. The remedy is the same for both.
- A task lives in the runtime in which it has begun, and it dies with it.
- For Rides, and for most new houses, we take `axum`, because of its neighbours. A good house with `actix-web` can stay as it is.
- How you put the envelopes around the house counts more than the name of the framework. With `axum`, put all of them into one single `layer`.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **Framing** | To find the borders between the letters |
| **Chunked** | A body in pieces, each with a count of its own |
| **Keep-alive** | The line stays open for the next letter |
| **Pipelining** | To write the next letter before the last answer is here |
| **Request smuggling** | A letter that the porter has not seen, because he cuts the row at another place than the house |
| **Proxy** | A porter. He reads every letter first, and hands it on |
| **Framework** | A package that calls you |
| **Service** | A function from a request to a future with a response |
| **Route** and **handler** | Which wish belongs to which desk, and the function behind it |
| **Extractor** | A slip of paper that knows how to get itself out of a letter |
| **Middleware** | An envelope around all handlers |
| **Thread per core** | Every worker has a runtime and phones of his own, as in `actix-web` |
| **Virtual thread** | A thread of Java that costs hardly more than a task |
| **Hasty phone** | Our own word for a program that does not look for an answer when its line breaks |

## Exercises

1. **L2.** On the table lies `PUT /things/3/photo HTTP/1.1⏎host: rides⏎content-length: 5⏎⏎photoGET /health HTTP/1.1⏎host: rides⏎⏎`. What is the body, and with which sign does the next letter begin? What is the second wish if the count says 4?
2. **L2.** João writes `7.20 €`. How many letters are these for people? And how many signs go over the line?
3. **L2.** Write the body `black umbrella` in pieces of five signs, with ⏎ for CRLF.
4. **L2.** The head ends with an empty line. Why can the body not end in the same way? What would you have to do with a photo so that it would work?
5. **L3.** Which number does our house answer? (a) `GET /things/3/bring`, with Ana’s badge (b) her note `{"ring":"Costa","flor":3}` (c) a photo of 3 MB for João’s wallet, with Ana’s badge (d) a note that is no JSON, and does not say what it is (e) `GET /things` with the badge `ana-18`
6. **L3.** A head says `transfer-encoding: gzip, chunked`. Our reader answers 501, and not 400. Why?
7. **L3.** Our proof had a second hole. Think of a head that is wrong in two ways at once: it is too long, and somewhere in it, a line ends with only half a CRLF. What did the first version say if it arrived as a whole, and what if it arrived in parts? How would you repair it?
8. **L3.** Somebody writes `async fn keep_photo(photo: Bytes, Hers { badge, thing }: Hers)` in `axum`. Does it compile? What would happen if it did?
9. **L3.** In a house with `actix-web` and two workers, the shelf for the photos is made inside the function that builds the house. Ana sends a photo, and asks for it again. When does she find it, and when not? Why does a test with a single line never see the mistake?
10. **L3.** `curl -I -H 'authorization: Bearer ana-17' localhost:8080/things` shows `content-length: 57`, and nothing follows. Why does the number stand there? What would a phone do that believes it?
11. **L4.** A house has eight workers. Four times in a second, a handler calculates for 100 milliseconds. Whoever waits longer than 20 milliseconds gets angry. How many guests in a hundred are angry with `actix-web`? And with `axum`, on a quiet evening?
12. **L4.** Let the crowd write sixteen letters in one go, with `ahead=16`. Why is everything so quick now? And why is this no good picture of an evening with Ana?
13. **L4.** Rides becomes famous, and 20,000 taps come in every second. With `axum`, one tap needs about 8.5 microseconds of work, and with `actix-web`, about 7.2. How many cores do you need for the door?
14. **L4.** We move the calculation of 300 milliseconds to `spawn_blocking`. How many such wishes can a computer with two cores carry in a second? What happens if ten of them come? What do you put in front of it?
15. **L4.** Somebody shows you a table: *axum is 38 percent faster than actix-web*. Which five questions do you ask?
16. **L4.** Rides wants to change its door from `actix-web` to `axum`, and the house must stay open. What do you need, in which order do you do it, and what do you look at afterwards?

### Answer sketches

1. The body is `photo`, and the next letter begins with `G`. With 4, the body is `phot`, and the next wish is `oGET /health`. This can be read, but nobody can do *oGET* here: 405.
2. Six for people, and eight signs. The euro sign needs three of them. `content-length` counts signs on the line, and never letters.
3. `5⏎black⏎5⏎ umbr⏎4⏎ella⏎0⏎⏎`
4. In a photo, an empty line can stand anywhere. You would have to write something else for each of them, and to put it right again on the other side. Old e-mail does it in this way. With a count, nobody has to touch the photo.
5. (a) 405. The place exists, but it only knows `POST`. (b) 422. (c) 404. We ask first whether it is hers, and only then how long it is. (d) 415. (e) 401.
6. There is no doubt where it ends, because the pieces say so. But we cannot unpack it. 501 means: I have understood you, and I cannot do this.
7. As a whole, the first version found the mark, looked at the length, and said 431. In parts, it looked for doubts in everything that was already there, and said 400. The repair: always look at the same signs, and always in the same order. First, look for doubts in the first 8,195 signs, and only then look at the length.
8. No. `Bytes` takes the body, and so it has to be the last one. The compiler says that this function is no `Handler`. If it did compile, the house would first read two million signs, and only then find out that the umbrella does not belong to him.
9. There are two shelves, one for each worker. As long as Ana keeps her line, she always meets the same worker, and finds everything. With a new line, she may get the other one, and he has never seen her photo. So make the shelf outside, and give every worker a clone of the same `web::Data`.
10. It is the length that the answer to `GET` would have. This is what `HEAD` is for: to learn something about a thing without loading it. A phone that waits for 57 signs would wait until the line is dead, or take the next answer for the body.
11. 4 · 0.08 / 8 = 4 in a hundred. On a quiet evening with `axum`, it can be everybody who writes in this time: 4 · 0.08 = 32 in a hundred.
12. Sixteen letters lie on the table in one heap. The server is woken up once for all of them, and reads them in one go. On our core, `axum` gets from 129,000 letters in a second to 162,000, and `actix-web` from 132,000 to 265,000. This is how famous tables get their millions. But Ana does not write sixteen letters before she reads the first answer, and no browser does so.
13. 20,000 times 8.5 microseconds are 0.17 seconds of work in every second, and with `actix-web`, they are 0.14. Both fit easily into a single core. Look at what stands behind the desk.
14. Two cores have two seconds of work in every second, and this is enough for six or seven. With ten, more than three are left over in every second. After a minute, 200 of them wait, and a new one waits for half a minute. `spawn_blocking` does not show you this. It simply takes more and more threads, up to 512, and all of them share two cores with the small letters. Put a `Semaphore` with one or two seats in front of it. Whoever finds no seat gets a 503, or a 202 and a place in the queue of the workshop.
15. Which versions, and which features? Did both do the same: the same fields, the same limits, the same JSON? How many letters were on one line at the same time? Where did the crowd sit, and was the server really the slowest part? How long did the slowest one in a hundred wait, and how often was it repeated? And then: does it matter beside the database?
16. First, one list of questions that both doors have to answer. The desk stays as it is. Then build the new door, and open it beside the old one. The porter sends it a few lines at first, and then more and more. Compare how often each of them says no, how long the slowest guests wait, and how each of them goes home. Ask both the doubtful letters, and send them the strangers. Keep the old door until a whole week was quiet.

## Interview questions

- **L2. How does a server know where an HTTP request ends?** The head ends at an empty line. The length of the body stands in the head: either a count, `content-length`, or it comes in pieces, and each of them has a count of its own. If there is neither of them, a request has no body.
- **L2. You read from a socket, and get 4,096 bytes. What do you know about the request?** Nothing. It can be a part of one, exactly one, or several. TCP keeps the order, but it knows no borders.
- **L2. What is keep-alive good for?** The next request needs no new line, no greeting and no encryption from the beginning. But both sides must know exactly where the last letter has ended.
- **L3. What is chunked transfer encoding for?** For a body whose length nobody knows when he begins to write. An empty piece says that it is over.
- **L3. What does `expect: 100-continue` do?** The client sends only the head, and asks whether the body is welcome. So nobody uploads a film to hear at the end that he is not allowed to.
- **L3. What is an extractor?** A type that knows how to get itself out of a request. The handler asks for it in its parameters. If it cannot be made, the handler is not called at all, and the extractor gives the answer.
- **L3. Why does the body have to be the last parameter of a handler in `axum`?** The body is a stream, and can only be read once. Everything else needs only the head, and may be asked in any order before it.
- **L3. What is `tower`?** A package with one idea: a service is a function from a request to a future with a response. A middleware is a service around another service. So the same middleware works for `hyper`, `axum` and `tonic`.
- **L3. 400, 401, 404, 409 or 422?** 400: I cannot read this. 401: I do not know who you are. 404: it is not here, or I do not tell you. 409: it does not fit to what is already there. 422: I can read it, but it makes no sense here.
- **L4. What is request smuggling, and how do you prevent it?** Two servers in a row find different ends for the same request. Then the rest of one request becomes the beginning of the next one. Every server has to refuse what can be read in two ways, and has to hang up after it. And I keep the porter and the house up to date.
- **L4. `axum` or `actix-web`?** Both are quick enough for nearly everybody, and both are well made. `actix-web` needs a little less work for a letter. `axum` shares its bricks with `hyper`, `tower` and `tonic`, and brings fewer packages along. For a new service, I would take `axum`, unless the team already knows the other one. And I would measure my own service before I say that one of them is too slow.
- **L4. A handler calculates for 300 milliseconds. Who has to wait?** In `actix-web`, everybody whose line belongs to the same worker. In a runtime of Tokio with several workers, it can be everybody, if this worker is the one who listens to the lines. So I give such work to `spawn_blocking` or `web::block`, and I limit how much of it may run at the same time.
- **L4. You start a task in a handler, and answer 202. What happens at the next deployment?** I have to ask to which runtime the task belongs, and who waits for it. In `actix-web`, a `tokio::spawn` belongs to the worker, and ends with him. In `axum`, it belongs to `main`, but `main` has to wait for it. And against a crash, only something that is written down helps.
- **L4. A client uploads too much. You answer 413, and he says that he has got no answer, only *connection reset*. Why?** The server has closed the line while signs were still coming in. Then the system tears the line. I have to stop writing first, and to go on listening for a moment.
- **L4. How do you protect a server against slow clients?** With a limit for the head, one for the whole body, one for the silence between two requests, and one for somebody who does not listen to our answer. I test all four, because the defaults of the frameworks are very different.
- **L4. How would you compare two frameworks?** I build the same service with both, and check with one list of tests that it is the same. I use the features that I would use at work. I measure under a small load, and not only at the limit, and I look at the slowest one in a hundred. Then I ask whether the difference matters beside my database.
- **L4. A benchmark says that one server answers a million requests in a second. What do you ask?** How many requests went over one line at once? How many cores were there, and who else was on them? What did a request do? And how long did the slowest one wait?

## Further reading

- **For everybody.** Alberto Manguel, *A History of Reading*, 1996. The two scholars and their line appear in it, and so do many other people who had to find out by themselves where a word ends. And [Space Between Words](https://mitpressbookstore.mit.edu/book/9780804740166) by Paul Saenger, 1997, a whole book about the place where nothing stands.
- **L2.** [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html), *HTTP Semantics*. What the methods, the numbers and the fields mean, in every version of HTTP. It is long, but you can look up single words in it.
- **L3.** [RFC 9112](https://www.rfc-editor.org/rfc/rfc9112.html), *HTTP/1.1*. It has fewer than fifty pages, and this is the whole language of the lines in this chapter. Read section 6 about the length, and section 9.6 about the goodbye.
- **L3.** [Inventing the Service trait](https://tokio.rs/blog/2021-05-14-inventing-the-service-trait), 2021. How one gets from a function with a request and a response to `tower`, step by step. If you read one page about middleware in Rust, take this one.
- **L3.** The documentation of [`axum`](https://docs.rs/axum/0.8.9/axum/), above all its pages about extractors and middleware, and the guide of [`actix-web`](https://actix.rs). Read the same topic in both, one after the other.
- **L3.** [`hyper`](https://hyper.rs). Its guides build a small server and a small client.
- **L4.** [HTTP Desync Attacks: Request Smuggling Reborn](https://portswigger.net/research/http-desync-attacks-request-smuggling-reborn) by James Kettle, 2019. The article that made an old problem famous again. Read it to understand why our reader is so strict. In 2025, he wrote [HTTP/1.1 must die](https://portswigger.net/research/http1-must-die): in his opinion, the borders between the letters can never be repaired, and at least between porter and house, everybody should speak HTTP/2.
- **L4.** [The known problems of Rust packages](https://rustsec.org/advisories/), collected by RustSec. Look for `hyper`, `actix-http` and `h2`, and see how many of them are about borders.
- **L4.** The change logs of [`axum`](https://github.com/tokio-rs/axum/blob/main/axum/CHANGELOG.md) and [`actix-http`](https://github.com/actix/actix-web/blob/main/actix-http/CHANGES.md). A change log tells you more about a package than its home page.
- **L4.** [The end of the TechEmpower benchmarks](https://github.com/TechEmpower/FrameworkBenchmarks/issues/10932), 2026. For more than ten years, these tables were a famous race between web frameworks. Now it is over, and this is a good moment to ask what it has measured.

Who was right, Donatus or Servius? Look at the text behind the first link of this chapter. There, the word is printed as *exsilio*. This is only another way to write the same word. But with this one additional sign, nobody can find Troy in it any more. The editors have not only cut the row at the right place. They have written it in such a way that nobody can cut it wrongly.

Clara likes this. “So a good reader refuses what he does not understand”, she says. “And a good writer does not even bring him into this situation.”

Oscar nods. On the table of Rides, there are no heaps any more. Every letter lies there alone, with a beginning and an end, and whoever is strange has gone home with a clear answer. Four doors lead into the house now, and behind all of them sits the same desk.

Then the next letter comes. It is from a hotel at the harbour, and it is not from a person, but from a program. Its guests forget umbrellas, too, and it would like to ask our house for them, a hundred times a day. It only wants to know: *What may I ask you? What do your answers look like? And what will you never change?*

Clara looks at Oscar. Our house can read every letter now. But outside, nobody knows what one can write to it, unless he reads our code. In chapter [6.4](04-rest-and-grpc-apis-in-rust.md), the house gets a description that a machine can read. And it learns a second language, in which everything begins with its length, so that nobody ever has to look for a mark again.

---

[Contents](../README.md) · [Part VI](README.md) · [← 6.2 Async Rust](02-async-rust.md) · [6.4 REST and gRPC APIs in Rust →](04-rest-and-grpc-apis-in-rust.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
