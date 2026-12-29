# 6.4 REST and gRPC APIs in Rust

[Contents](../README.md) · [Part VI](README.md) · [← 6.3 An HTTP service from scratch](03-http-service-from-scratch.md) · [6.5 Relational databases in depth →](05-relational-databases-in-depth.md) · [Code](code/)

On May 2, 1889, at Wuchale in the north of Ethiopia, two men sign [a treaty](https://gspi.unipr.it/sites/gspi/files/allegatiparagrafo/17-02-2015/documenti_-_treaty_of_wuchale_1889.pdf). One of them is Menelik II, the king of kings of Ethiopia. The other one is Count Pietro Antonelli, and he signs for Italy. There are two papers, one in Amharic and one in Italian. Article 19 says that “the two versions agree with each other perfectly”.

Article 17 is about letters. What does Menelik do if he wants to speak with another power? In the Amharic paper, he *may* do this through the government of Italy. In the Italian paper, he agrees to do it in this way, so there, he *must*. In one language, Italy offers him a service. In the other language, Ethiopia has given its voice away.

For seven months, this makes no difference to anybody. Then, in December, Menelik writes to Queen Victoria and to Kaiser Wilhelm, as one ruler writes to another. [Their answers](http://www.ityopis.org/Issues-Extra-2_files/ityopis-extra2-zewde.pdf) come in 1890, and both tell him the same: by Article 17, he should have written through Italy.

![One treaty, two languages, and one small word. The two papers of the Treaty of Wuchale. In the Amharic one, the king of kings may send his letters through the government of Italy. In the Italian one, he must. Below them, Menelik writes to London and Berlin in December 1889, and in 1890, both answer that he should have written through Italy](images/4-1-one-treaty-two-languages-and-one-small.png)

*The two papers of the Treaty of Wuchale. In the Amharic one, the king of kings may send his letters through the government of Italy. In the Italian one, he must. Below them, Menelik writes to London and Berlin in December 1889, and in 1890, both answer that he should have written through Italy*

So Menelik learns from London and Berlin what he is said to have signed. He has never agreed to this, and he takes the article back. Was it a mistake, or was it a trick? Historians have [argued about it](https://www.cambridge.org/core/journals/journal-of-african-history/article/abs/protectorate-paragraph-of-the-wichale-treaty/A3D4433C066D6FDA30C9F5D29482B0A8) for a long time. The quarrel became a war, and at the end of this chapter, we shall come back to it, because its last page has something for us.

For now, only one thing matters. Both papers were signed, and each side knew its own one very well. The mistake lay there from the first day, and nobody saw it. It only came out when somebody used the treaty.

At the end of chapter [6.3](03-http-service-from-scratch.md), there was a letter on the table of Rides. It came from the hotel at the harbour. Nuno works there at the night desk, and his guests forget hats, umbrellas and teddy bears in our cars. The hotel has booked these rides, so all of these things belong to its badge. Nuno has written a small program, and it would like to ask our house for them, a hundred times a day. It only wants to know: *What may I ask you? What do your answers look like? And what will you never change?*

Clara begins to write an answer. “If he wants us to bring something home, he sends us the name at the bell, and the floor”, she says.

“*May* he send the floor, or *must* he?”, asks Oscar.

Clara looks into the code. “He may. If he does not, the courier asks at the door.”

“And if he writes `null`? Or a 3 with quotation marks around it?”

She does not know. The code knows it, but nobody outside can read our code. And soon, there will be two papers, because our house is going to learn a second language. A browser speaks JSON. But the programs behind the front doors of many companies speak gRPC. Both papers shall promise the same.

“This has gone wrong before”, says Oscar.

So here is the question of this chapter: ***what have we promised, and does everybody read the same?***

We shall not answer it by being more careful. The people in the story were careful, too. Instead, we build the house in such a way that code and paper come out of the same line. Then we write a program that reads the paper, and asks the house whether it keeps its word. It asks our own house, and it asks four others, which are built with libraries that many people use. In the end, we send the same fourteen letters to all five. They agree about four of them.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself | Say what a promise between two programs is made of, and why *optional* is its most dangerous word |
| L3 | + Formal setup, by hand, the counter and its two doors, news, other stacks | Build one service for JSON and for gRPC, let its description come out of the code, and check any house against its own paper |
| L4 | + One port, the cost, one changed line, in practice, guarantees and limits | Choose a language for your guests with numbers in your hand, and change a promise without breaking the programs of others |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [5.10 API design](../part-05-software-design-and-construction/10-api-design.md) | The plan of this door: pages, bookmarks, wishes that may come twice, one form for every *no*. Here, we build it | L2 |
| [6.3 An HTTP service from scratch](03-http-service-from-scratch.md) | The door with `axum`, and what goes for every letter | L3 |
| [6.2 Async Rust](02-async-rust.md) | The office behind the door, tasks, and how a house closes | L3 |
| [5.8 Application architecture](../part-05-software-design-and-construction/08-application-architecture.md) | An inside that does not know its doors | L3 |
| [4.2 How a computer runs a program](../part-04-how-software-works/02-how-a-computer-runs-a-program.md) | Bits and bytes, for the worked example | L3 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Traits and generics | L3 |

This chapter begins with L2. If you only want to know which language you should choose, read the first two layers, and then the layers about the cost and about practice.

The programs were run with Rust 1.100.1, axum 0.8.9, tonic 0.14.10 and utoipa 6.0.0, and with Python 3.15.2, on Linux, on a virtual machine with two cores. The office of chapter [6.2](02-async-rust.md) has learned a few new things for this chapter. Above all, it can take in a find while it is open, so Ben can find an umbrella while somebody listens.

## [L2] The big idea

### A promise is made of two lists

An **API** is a promise to programs that we do not know. It is made of two lists. The first one says which questions are allowed. The second one says, for each of these questions, which answers can come back, and every *no* belongs to it, too. Whoever has both lists can build the other side, and never has to call us.

This sounds easy, and most of it is. Everybody agrees about what a name at the bell is. The trouble hides in the small words, and above all in one of them: **optional**. Look at four letters from the night desk:

| What Nuno’s program sends | What does it say about the floor? |
| --- | --- |
| `{"ring":"Reception"}` | Nothing |
| `{"ring":"Reception","floor":null}` | Nothing. Or: *I have this field, but I do not know what to write into it* |
| `{"ring":"Reception","floor":0}` | The ground floor |
| `{"ring":"Reception","floor":"3"}` | The third floor. Or: *there is a mistake in my program* |

Every house has to do something with each of them. One house sends the last letter back, and the next one takes it for a 3. There are good reasons for both. But Nuno sees only one house, and he builds his program for it. If this house is friendly today and strict tomorrow, his program breaks, although nobody has touched the paper.

This is the story of Menelik again. In the Amharic paper, the field was optional. In the Italian paper, it was required.

### One original, and all others are copies

How does one get such a paper? There are three ways:

- **By hand.** Somebody writes it next to the code. On the first day, both say the same. Then somebody changes the code.
- **The contract comes first.** Somebody writes the paper, and a program makes a part of the code out of it. This is how gRPC works.
- **The code comes first.** Somebody writes the code, and a program makes the paper out of it. This is how we shall do it for JSON.

The second and the third way look like opposites, but they have the same idea: there is only one original, and everything else is a copy that a machine has made. The treaty had two originals, and people had to look whether they said the same.

### Two languages, and one counter

Why does our house need two languages at all? Because they are made for different guests:

- **JSON over HTTP** is a language of *names*. Next to every value stands what it is called. So a person can read such a letter, and so can a program that has never seen our paper. Every browser speaks it.
- **gRPC** is a language of *numbers*. A letter says only: here is field 3, a text with eight signs. That field 3 is called `what` stands on the paper, and only there. So both sides need the paper, and their code is made from it. In return, the letters are short, and one line can carry many of them in both directions.

But two languages mean two papers, and we know how this can end. If each door had its own rules, then one day, the courier would climb to floor 40 for one guest, and only to floor 30 for the other. So nothing about which both doors have to agree may live in a door. Who may ask? Which floors are there? What are the reasons for a *no*? All of this lies between the doors, in a crate that speaks neither of the two languages. We call it the **counter**.

![One counter, two doors, and a paper in front of each of them. Our house from above. In the middle stands the counter. It knows who may ask, what is allowed, and every reason for a no, and it speaks no language. On its left is the door for HTTP and JSON, with openapi.json in front of it. On its right is the door for gRPC, with lost.proto in front of it. Behind the counter lies the office with its shelf](images/4-2-one-counter-two-doors-and-a-paper.png)

*Our house from above. In the middle stands the counter. It knows who may ask, what is allowed, and every reason for a no, and it speaks no language. On its left is the door for HTTP and JSON, with openapi.json in front of it. On its right is the door for gRPC, with lost.proto in front of it. Behind the counter lies the office with its shelf*

Chapter [5.8](../part-05-software-design-and-construction/08-application-architecture.md) has a name for this drawing: *ports and adapters*. The rules are inside, and every door is only a translator.

Still, two originals are left. For JSON, it is a few lines of Rust, and for gRPC, it is the file `lost.proto`. Nobody can take this from us. So at the end, a test stands between the doors, asks both of them the same questions, and compares the answers. ***Does everybody read the same?*** There is only one honest way to find out, and this is to ask.

## [L2] See for yourself

Open the house. It needs a folder with the evening of Rides, a port, and the day:

```bash
cd ch6_4/rides
cp -r ../evening /tmp/evening
cargo run --release -p house -- server /tmp/evening 8080 12
```

In a second window, you can be the hotel. First read the paper, and then ask for the things:

```bash
curl localhost:8080/v1/openapi.json
curl -H 'authorization: Bearer hotel-harbour' 'localhost:8080/v1/things?limit=2'
```

Or let a program do it. It opens a house of its own, and asks in both languages:

```bash
cd ch6_4
uv run --project stacks/python talk.py
```

### Bring it home

Thing number 5 is a grey hat. A guest wants to have it back, and Nuno’s program writes:

```text
> PUT /v1/things/5/delivery  {"ring": "Reception", "floor": 0}
< 201 application/json
{
 "thing": "5",
 "state": "on_its_way",
 "price": {"amount": 830, "currency": "EUR"},
 "ring": "Reception",
 "floor": 0
}
```

The reception is on the ground floor, and the answer says so. The 0 has come back as a 0, and not as *nothing*. For the courier, this makes a difference: with a 0 he walks in, and without a number he stands at the door and asks.

Now the same with two mistakes in it:

```text
> PUT /v1/things/5/delivery  {"ring": "", "flor": 3}
< 422 application/problem+json
{
 "type": "https://rides.example/problems/question-is-wrong",
 "title": "Something in your question is wrong",
 "status": 422,
 "errors": [
  {"field": "flor", "code": "unknown", "problem": "nobody here knows this field"},
  {"field": "ring", "code": "too_short", "problem": "it cannot be empty"}
 ]
}
```

Nuno hears about both of them at once, and does not have to come back for the second one. And look at `flor`. It is only one letter too short. Many houses would say nothing about it. Then the courier would ask at the door every single time, and Nuno would wonder why, for weeks.

### The other language

The house is the same, and so is the port. Only the language is different:

```text
> ListThings(limit=1)
< ListThingsResponse
things {
  number: "5"
  kind: KIND_CLOTHES
  what: "grey hat"
  found_on: "2026-12-11"
  price {
    amount: 830
    currency: "EUR"
  }
}
bookmark: "05ea9299eb4f"
more: true
```

There are names in this answer, but do not be fooled. Python has printed them, because it has the paper. On the line, there were only numbers. In the worked example, we shall look at every single sign.

And here is a mistake in the second language. The name at the bell is missing, and no house of our city has a floor 41:

```text
> BringThing(thing='7', floor=41)
< ('INVALID_ARGUMENT', 'QUESTION_IS_WRONG', [('ring', 'TOO_SHORT'), ('floor', 'TOO_HIGH')])
```

The words are the same as in JSON, only in capitals. But one thing is strange. Nuno has not sent any name, and the house says that it is *too short*, and not that it is *missing*. This is no mistake in our house. In this language, nobody can see the difference, unless the paper takes care of it. The formal setup explains why.

### Somebody listens

So far, the hotel has always asked first. In the last part of the program, it only listens. Then Ben finds something in his car:

```text
Now we listen, and Ben finds something:

< thing {
  number: "15"
  kind: KIND_UMBRELLA
  what: "pink umbrella"
  found_on: "2026-12-12"
```

Nobody has asked for this umbrella. The house has spoken by itself, at the moment when it had something to say. In JSON, it can do this, too, and we shall build both.

## [L3] Formal setup

### The words

| Word | What it means here |
| --- | --- |
| **Description** | The promise, written in such a way that a machine can read it. We simply say *the paper*. For HTTP and JSON, it is written in **OpenAPI**, and for gRPC, in a `.proto` file |
| **Schema** | The part of a paper that says what one letter looks like: its fields, their kinds, and their borders |
| **Handler** | The function in our house that answers one kind of question |
| **Protocol Buffers**, or protobuf | The way in which gRPC writes a letter: a number for every field, and a length in front of everything that can be long |
| **Call** | One question in gRPC, with everything that comes back. With one letter on each side, it is a **unary** call |
| **Stream** | One side sends as many letters as it likes, one after the other |
| **Trailer** | A field of HTTP that comes after the letter, and not in front of it. In gRPC, the last word of the house stands there |
| **Deadline** | How long the guest is going to wait. He writes it on the envelope, so the house knows it, too |
| **Presence** | Can one see whether somebody has written a field at all? |

### Five questions

The hotel may ask us five things, and it can do this in both languages:

| What the hotel wants | HTTP and JSON | gRPC |
| --- | --- | --- |
| What have our guests left behind? | `GET /v1/things` | `ListThings` |
| Tell me about this one | `GET /v1/things/{thing}` | `GetThing` |
| Please bring it home | `PUT /v1/things/{thing}/delivery` | `BringThing` |
| What has become of it? | `GET /v1/things/{thing}/delivery` | `GetDelivery` |
| Tell me as soon as there is something new | `GET /v1/news` | `WatchThings`, a stream |

Chapter [5.10](../part-05-software-design-and-construction/10-api-design.md) has explained the reasons for this plan. A `PUT` says how it should be in the end, so asking twice is the same as asking once. And a long list comes page by page, with a bookmark that only we can read.

### What does it mean to keep a promise?

Let *Q* be everything that somebody can send to us, silly things included. The paper names a part of it, the allowed questions *A*. For every allowed question *q*, it also names the answers *R(q)* that can come back. The house is a function *h*, and it has an answer to everything. It keeps its promise if this is true for every question:

```math
q \in A \;\Rightarrow\; h(q) \in R(q) \;\text{ and }\; h(q) \text{ is not: your question is wrong}
```

There are three ways to fail, and a program can look for all of them:

| Name | What the paper says | What the house does | Who finds it? |
| --- | --- | --- | --- |
| **Broken promise** | You may ask this | *No, your question is wrong* | The guest, on the first day |
| **Hidden promise** | You may not ask this | It answers, as if nothing were wrong | Nobody, until somebody changes the house |
| **Strange answer** | Nothing about such an answer | It gives this answer | The guest, on a bad day, when his program falls over |

The second one looks harmless, because the house is only a little more friendly than its paper. But think of Hyrum’s law from chapter [5.10](../part-05-software-design-and-construction/10-api-design.md). If there are enough guests, somebody relies on everything that a house does. From then on, this is a promise, too, and it stands on no paper. With the next update of some library, it can be gone.

### *May* and *must* in two languages

What does it mean if a field is not there? JSON and protobuf have different answers to this:

|  | In a question | In an answer |
| --- | --- | --- |
| JSON, *must* | The field is there, and there is a value in it | The same |
| JSON, *may* | The field can be missing, or it is `null`. Both mean *nothing* | The field is always there, but it can be `null` |
| gRPC, with `optional` | One can see whether somebody has written it | The same |
| gRPC, without this word | 0, an empty text and *nothing* are the same | The same |

The first two rows are a decision of ours. Others decide differently, and this is fine, as long as they write it down. The last two rows belong to the language.

Now look for *must* in the last two rows. The second language has no word for it. It once had one, `required`, and it has [taken it away](https://protobuf.dev/best-practices/dos-donts/), because nobody could get rid of such a field any more. So the house has to look by itself whether there is a name at the bell, and a missing name looks exactly like an empty one. This is why Nuno has heard *too short*.

The last row is a trap. If the floor were a simple number, the ground floor and *I have not said anything* would be the same letter. One word helps, and the documentation [recommends it](https://protobuf.dev/programming-guides/field_presence/) for all simple fields:

```protobuf
  optional sint32 floor = 3;
```

### One reason, one word, and two numbers

Every *no* has a reason, and the reason belongs to the counter. The doors only translate it:

| The reason | Our word | HTTP | gRPC |
| --- | --- | --- | --- |
| We do not know this badge | `who-are-you` | 401 | `UNAUTHENTICATED` |
| There is nothing here, or it is not yours | `nothing-here` | 404 | `NOT_FOUND` |
| Something in your question is wrong | `question-is-wrong` | 422 | `INVALID_ARGUMENT` |
| No courier is free at the moment | `no-courier` | 409 | `UNAVAILABLE` |
| Too many people are here | `too-many` | 503 | `RESOURCE_EXHAUSTED` |
| We could not store it, so it has not happened | `not-stored` | 500 | `INTERNAL` |

Nobody can translate these numbers by a fixed rule. HTTP has dozens of them, and gRPC has [sixteen for everything that goes wrong](https://github.com/grpc/grpc/blob/master/doc/statuscodes.md). There is [a table between the two](https://github.com/grpc/grpc/blob/master/doc/http-grpc-status-mapping.md), but it is only for clients who have got no real answer, and it says clearly that a server must not use it.

So a good program does not decide by the numbers, because there are too few of them. It decides by our word. In JSON, it stands in the field `type`, and in gRPC, in a field with the name `reason`. The sentences for people may change at any time. The words never do.

## [L3] Worked example by hand

### A grey hat, sign by sign

Take a pencil. The program `pieces.py` asks our house for the grey hat in both languages, and puts the fields next to each other. On the right, every sign is written with two hexadecimal digits:

```text
JSON                                      signs   protobuf                                    signs
"number":"5"                                 12   0a 01 35                                        3
"kind":"clothes"                             16   10 05                                           2
"what":"grey hat"                            17   1a 08 67 72 65 79 20 68 61 74                  10
"found_on":"2026-12-11"                      23   22 0a 32 30 32 36 2d 31 32 2d 31 31            12
"price":{"amount":830,"currency":"EUR"}      39   2a 08 08 be 06 12 03 45 55 52                  10
and { , , , , }                               6
                                            113                                                  37
```

Chapter [5.10](../part-05-software-design-and-construction/10-api-design.md) has shown the rule for the right side. Every field begins with one sign: its number times 8, plus its kind. Kind 0 is a number. Kind 2 is something with a length in front of it. With this, you can read the whole hat:

| Signs | Calculate | What it says |
| --- | --- | --- |
| `0a 01 35` | 10 = **1** · 8 + **2**, then 1 | Field 1 has one sign, and this sign is `5` |
| `10 05` | 16 = **2** · 8 + **0**, then 5 | Field 2 is the number 5. The paper says that this kind is `KIND_CLOTHES` |
| `1a 08` and more | 26 = **3** · 8 + **2**, then 8 | Field 3 has eight signs: `grey hat` |
| `22 0a` and more | 34 = **4** · 8 + **2**, then 10 | Field 4 has ten signs: `2026-12-11` |
| `2a 08` | 42 = **5** · 8 + **2**, then 8 | Field 5 has eight signs, and they are a small letter of their own: the price |
| `08 be 06` | 8 = **1** · 8 + **0**, and then? | In the price, field 1 is a number. We calculate it below |
| `12 03 45 55 52` | 18 = **2** · 8 + **2**, then 3 | In the price, field 2 has three signs: `EUR` |

The number 830 does not fit into one sign, because there, 255 is the end. So in every sign, only seven bits belong to the number, and the eighth one says whether there is more. `be` is 190, and this is 128 + 62. So there is more, and the first part is 62. `06` is 6, and this is the end. Together, this makes 62 + 6 · 128 = 830.

![The same grey hat, with 113 signs and with 37. The grey hat as two strips. In JSON, it has 113 signs, and 81 of them are names and marks. In protobuf, it has 37 signs, and 12 of them say which field it is and how long it is. The names of the fields stand only on the paper, in lost.proto. Source: pieces.out](images/4-3-the-same-grey-hat-with-113-signs.png)

*The grey hat as two strips. In JSON, it has 113 signs, and 81 of them are names and marks. In protobuf, it has 37 signs, and 12 of them say which field it is and how long it is. The names of the fields stand only on the paper, in lost.proto. Source: pieces.out*

The names are gone, and most of the length has gone with them. This has a price, too. Whoever finds these 37 signs somewhere, and does not have the paper, sees two numbers and a few texts. He will never know that 830 is money.

### The envelope

Around every letter, gRPC puts five more signs. For the hat, they are `00 00 00 00 27`. The first one says that nothing is packed. The other four are the length, and `27` is 39.

But the hat has 37 signs. Where do the other two come from? We have asked for a thing, and the answer is not the thing itself. It is a `GetThingResponse`, and this has only one field, in which the thing lies: `0a 25`, so field 1, with 37 signs. If we ever want to say one more thing in this answer, there is room for it.

### The ground floor, and no floor at all

Now to our small word. Somebody orders thing 5 to the bell of Costa, and says something about the floor, or nothing. All four letters begin with the same ten signs. Then they go on like this:

| What he says | What follows |
| --- | --- |
| The third floor | `18 06` |
| The ground floor | `18 00` |
| The garage, floor −1 | `18 01` |
| Nothing | Nothing |

`18` is 24, and this is field 3, with kind 0. If the word `optional` were not in `lost.proto`, the second row would look like the last one. A zero is not worth two signs, says the language, and leaves it out. With this word, it has to write it.

And why is the third floor a 6, and the garage a 1? For a computer, −1 is a row of 64 bits, and all of them are 1. With seven of them in every sign, this needs ten signs. So in a field of the kind `sint32`, the numbers change their places: 0, −1, 1, −2, 2, and so on. This is called **zigzag**:

```math
\text{zigzag}(n) = 2n \;\text{ for } n \ge 0, \qquad \text{zigzag}(n) = -2n - 1 \;\text{ for } n < 0
```

Both sides have to know it. If the paper of the hotel says `int32`, and ours says `sint32`, nobody gets an error message. The hotel says *third floor* and sends a 3, and our courier goes to the second floor below the ground. ***Does everybody read the same?*** While the two talk to each other, no program can notice it. One can only see it if one puts the two papers next to each other.

## [L3] Code: a counter that knows no language

The workspace of this chapter has twelve crates, and most of them are small. We begin in the middle, with everything about which both doors have to agree. There are two crates for it. `rules` knows what may stand in a field, and `counter` knows what one can ask, and what can go wrong.

### A rule that one can read

This is what everything that comes from outside has to be able to do:

```rust
/// Something that can only be made right. Whoever holds one never has to look again.
pub trait Field: Sized {
    /// What we want to have.
    const RULE: Rule;

    /// Makes one, if it keeps to the rule.
    ///
    /// # Errors
    /// What is wrong with it.
    fn read(given: Given<'_>) -> Result<Self, Fault>;
}
```

And this is the floor:

```rust
impl Field for Floor {
    const RULE: Rule = Rule::Whole { lowest: -3, highest: 40 };

    fn read(given: Given<'_>) -> Result<Self, Fault> {
        whole::<Self>(given).and_then(|n| n.try_into().map(Self).map_err(|_| Fault::NotWhole))
    }
}
```

The number inside of a `Floor` is private, and `read` is the only way to make one. So nobody in the house ever has to ask again whether a floor is allowed. If there is a `Floor`, it is a good one.

But the important line is the one with `RULE`. Usually, a rule is an `if` somewhere in the code. A computer can run it, but nobody can ask it what it wants. Here, the rule is a value. The reader looks into it when a letter comes. And whoever writes the paper can look into it, too. This is the whole trick of the chapter.

`Given` is what a door hands over. It is a text, a whole number, or something strange, such as a list. Both languages have texts and numbers, so nothing here knows from which of them it has come.

### *May* and *must* are functions

The two words of the treaty are here, too. A `Reader` goes from field to field, and collects everything that is wrong:

```rust
    /// A field that may be missing.
    pub fn may<F: Field>(&mut self, field: &str, given: Option<Given<'_>>) -> Option<F> {
        match given.map(F::read) {
            None => None,
            Some(Ok(value)) => Some(value),
            Some(Err(fault)) => {
                self.wrong(field, fault);
                None
            }
        }
    }

    /// A field that has to be there.
    pub fn must<F: Field>(&mut self, field: &str, given: Option<Given<'_>>) -> Option<F> {
        if given.is_none() {
            self.wrong(field, Fault::Missing);
        }
        self.may(field, given)
    }
```

Neither of them stops at the first mistake. At the end, the function `done` gives back either the finished order, or the list of all mistakes. It has at most twenty entries. Otherwise, somebody could send us a short letter with 500 wrong fields, and we would have to write a long answer to each of them.

### A function that says everything in its first lines

Now the counter itself. This is the wish to bring something home:

```rust
    pub async fn bring(
        &self,
        caller: Caller,
        thing: Thing,
        order: Order,
    ) -> Result<Brought, NotBrought> {
```

You do not have to read any further to know what can happen here. Nobody can make a `Caller`, except the function that looks at the badge. So no door can forget to ask for it. Nobody can make a wrong `Order`. And if it does not work, `NotBrought` has exactly four reasons for it: there is nothing here, no courier is free, we could not store it, or too many people are here.

The first reason is a little unfriendly, and this is on purpose. Thing number 3 is Ana’s umbrella. If the hotel asks for it, a friendly house would say: *this is not yours*. But then, the hotel would know that there is something under this number, and that it belongs to somebody else. This is none of its business. So it only hears *there is nothing here, or it is not yours*.

A function `why` gives every reason its word and its sentence. There is no number in it, no 404 and no `NOT_FOUND`. These belong to the doors.

So ***what have we promised?*** So far, a few types. They have no idea of JSON, and still, nearly the whole promise stands in them.

## [L3] Code: the first door, and a paper that writes itself

### One line for every field

The first door is made with `axum`, as in chapter [6.3](03-http-service-from-scratch.md). What is new is how it talks about its letters. An order to the courier looks like this:

```rust
promise! {
    /// Where shall the courier ring?
    pub question Order for counter::Order {
        /// The name at the bell.
        must ring: Bell,
        /// The floor. 0 is the ground floor. If nobody says it, the courier asks at the door.
        may floor: Floor,
    }
}
```

This is not quite Rust. It is a small language of our own, and the **macro** `promise!` turns it into Rust. For every line, it makes three things:

![One line of Rust, and three things are made out of it. On the left stands one line of the promise, may floor: Floor, and below it the rule of the counter, from −3 to 40. Three arrows lead from it to the right: to the value that the counter gets, an Option of Floor, to the answer to a wrong letter, such as too\_high, and to the paper, which says integer or null, minimum −3, maximum 40](images/4-4-one-line-of-rust-and-three-things.png)

*On the left stands one line of the promise, may floor: Floor, and below it the rule of the counter, from −3 to 40. Three arrows lead from it to the right: to the value that the counter gets, an Option of Floor, to the answer to a wrong letter, such as too\_high, and to the paper, which says integer or null, minimum −3, maximum 40*

One of the lines in this macro is worth a closer look:

```rust
                $(let $field = reader.$word::<$type>(
                    stringify!($field),
                    fields.get(stringify!($field)),
                );)+
```

Where the promise says `may` or `must`, the macro calls the function with the same name. So the word on the paper and the word in the code cannot be different. They are the same word. And if Clara changes `may floor` to `must floor`, our own code does not compile any more, because the counter still expects that there may be no floor. Then somebody has to think about it, and this is what we want.

This part of the paper comes out of it:

```json
          "floor": {
            "description": "The floor. 0 is the ground floor. If nobody says it, the courier asks at the door.",
            "type": [
              "integer",
              "null"
            ],
            "minimum": -3,
            "maximum": 40
          }
```

Even the sentence for people comes from the code. It is the comment above the field.

### The signature is the rest of the paper

A paper also has to say who may ask, and what can go wrong. Look at the handler for one thing:

```rust
/// One thing.
async fn one(
    State(counter): Here,
    Badge(caller): Badge,
    At(thing): At,
) -> Result<Json<Thing>, Nothing> {
    Ok(Json(counter.one(caller, thing)?.into()))
}
```

Everything is here. It needs a badge and a number, and it gives back a thing, or *nothing*. For `axum`, each argument is an extractor. For our paper, it is somebody who can tell us what he wants, and what can go wrong with him:

```rust
impl Asks for Badge {
    fn asks(page: &mut Page<'_>) {
        page.badge();
        page.refusals(Stranger::REASONS);
    }
}
```

So nobody writes *401* next to a handler. It comes to the paper, because there is a `Badge` among the arguments. If somebody writes a new handler and forgets the badge, he does not have a `Caller`, and cannot ask the counter for anything.

### No reason without a number

The reasons of the counter have to become numbers somewhere. This happens here, and only here:

```rust
refusals! {
    /// Why we cannot bring it home.
    pub NotBrought for counter::NotBrought {
        counter::NotBrought::Nothing => 404,
        counter::NotBrought::Courier => 409,
        counter::NotBrought::NotStored => 500,
        counter::NotBrought::Full => 503,
    }
}
```

The macro makes a `match` out of this, and in Rust, a `match` has to be complete. If somebody adds a fifth reason to the counter, this door does not compile until the reason has a number. The same list goes to the paper. So there is no reason that only the code knows.

At the end, every handler gets its address, and the router and the paper grow together:

```rust
        .page("getThing", get, "/v1/things/{thing}", "One thing", one)
```

The first name is not for us. Many tools make a function out of it in the program of the hotel, so `getThing` is a promise, too. This is why we write it by hand. Our own function has the name `one`, and we can call it something else tomorrow.

The finished paper has 25,874 signs, and nobody has written one of them. `house paper` prints it, and a copy lies in the folder `promise`. A test compares the two. If a change in the code changes the paper, the test fails, and we see in the *pull request* what we are about to promise.

### Do others do it like this, too?

You do not need a crate of your own for this. We have written ours to see how it works. [`aide`](https://docs.rs/aide) has the same idea: it asks the arguments and the results of a handler. [`utoipa`](https://docs.rs/utoipa) is used much more often, with 31 million downloads in the last 90 days. There, the shapes come from the types, too. But by default, somebody writes next to every handler what can come back:

```rust
#[utoipa::path(
    get, path = "/v1/things/{thing}", params(("thing" = String, Path)), security(("badge" = [])),
    responses(
        (status = 200, description = "The thing", body = Thing),
        (status = 404, description = "There is nothing here", body = Problem),
    )
)]
```

Oscar has built our first door a second time, with this library, just as one does it on a normal afternoon. His door works. But look at the list again. Is something missing?

## [L3] Does the house keep its word?

A paper that comes out of the code is a good beginning. But it is only what the code *says* about itself. There is a second question, and only somebody outside can answer it: does the house do what is written there?

### Questions out of the paper

The program `contract.py` reads the paper of a house, and nothing else. For every page, it invents questions. Good ones are boring, so it stays close to the borders. If a name may have 40 signs, it tries 39, 40 and 41:

```python
def tries(paper: Json, schema: Json) -> Iterator[Any]:
    """Values on both sides of every border, and one of every other kind."""
    yield from (None, True, 0, 3.0, 3.5, "", "3", "a", " ", "é", "x" * 300, [], {})
    for kind in kinds_of(paper, schema):
        edges = [kind[edge] for edge in ("minimum", "maximum") if edge in kind]
        yield from (edge + step for edge in edges for step in (-1, 0, 1))
```

For each question, the paper says whether it is allowed. Then the program asks the house, and compares. These are the two faults from the formal setup:

```python
    if question.allowed and answer.status in (400, 413, 415, 422):
        yield "broken"
    if not question.allowed and answer.status < 400:
        yield "hidden"
```

The third fault is an answer that is not on the paper, or one that does not look as it is drawn there. This is what comes out for our door, and for the one that Oscar has built with `utoipa`:

```text
rust: 116 questions
     0  the paper says yes, and the house says no
     0  the paper says no, and the house says yes
     0  the answer is not on the paper
utoipa: 90 questions
    10  the paper says yes, and the house says no
           9 x 422 application/problem+json, such as GET /v1/things, after=0
           1 x 422 text/plain, such as PUT /v1/things/{thing}/delivery, floor: 3.0
     0  the paper says no, and the house says yes
    80  the answer is not on the paper
```

Eighty answers are a lot, but there are only three causes:

- **39 of them come from `axum`.** If a letter does not fit, `axum` says *no* before Oscar’s function is called, and it does so in plain text. His function does not know this, and neither does his list.
- **19 of them, he has forgotten.** In the list above, the 401 for strangers is missing. And if somebody asks for the same delivery twice, the house says 200 the second time, but on the paper, there is only a 201.
- **22 of them have the wrong name.** On the paper, a *no* is `application/json`. The house says `application/problem+json`, which is right. But a program that goes by the paper does not expect it.

This is not the fault of the library. It has written down exactly what Oscar has told it. He is careful, he knows the house well, and he had the code in front of him. It has happened all the same. If one switches on the feature `auto_into_responses`, `utoipa` takes the answers out of the signature, too. Then it works in the same way as our crate.

### Fourteen letters

The contract only knows what stands on the paper of one house. Now we compare the houses with each other. `readers.py` sends the same fourteen letters to all five of them, and asks which floor they have understood. Nobody has switched anything on. This is how the libraries come out of the box:

![Fourteen letters, and only four rows in which all houses agree. A table with fourteen letters and five houses: ours, the one with utoipa, FastAPI, ASP.NET Core and Spring Boot. All of them agree only about no floor, null, 0, and one comma too many. In all other rows, at least one house understands something that our paper does not allow, or it refuses 3.0, which our paper allows. Source: readers.out](images/4-5-fourteen-letters-and-only-four-rows-in.png)

*A table with fourteen letters and five houses: ours, the one with utoipa, FastAPI, ASP.NET Core and Spring Boot. All of them agree only about no floor, null, 0, and one comma too many. In all other rows, at least one house understands something that our paper does not allow, or it refuses 3.0, which our paper allows. Source: readers.out*

***Does everybody read the same?*** No. They agree about four rows. Some of the others are more than a curiosity:

- **`3.0`** is a whole number for [JSON Schema](https://github.com/json-schema-org/json-schema-spec/blob/2020-12/jsonschema-validation.xml), and so it is one for every OpenAPI paper. But two of the houses refuse it. If the program of the hotel is written in Python, it only has to calculate `6 / 2` once, and it sends `3.0`.
- **`3.7`** becomes floor 3 in one house, without a word. Somebody has made a mistake in his program, and he will hear about it from an angry guest.
- **Two floors** in one letter: the standard for JSON says that names [should be unique](https://www.rfc-editor.org/rfc/rfc8259.html), and that nobody can predict what happens if they are not. Three houses take the last one. If a porter in front of the house takes the first one, there are two scholars again, as in chapter [6.3](03-http-service-from-scratch.md).
- **`flor`** is silently forgotten by four houses of five. A typing mistake like this can happen to everybody, and nobody hears about it.
- **`"ring": null`** gets into the house with ASP.NET Core, although the type there says that there is always a text. For the compiler of C#, this is a promise. JSON does not know anything about it.

None of this is a bug. All of it stands in some documentation, and for most of it, there is a switch. If we use the switches, ours, ASP.NET Core and Spring Boot agree about all fourteen rows. FastAPI differs in one of them, and serde, which reads the letters for `utoipa`, in three.

### Strict or friendly?

There is an old piece of advice for people who write such programs: be strict with what you send, and friendly with what you get. In 2023, [RFC 9413](https://www.rfc-editor.org/rfc/rfc9413.html) has looked at the price of it. If nobody hears about a mistake, it stays, and one day, everybody has to copy it.

Our house is strict for one more reason. One of the two directions is easy, and the other one is not. Whoever is strict today can become friendly tomorrow, and no program breaks. Whoever is friendly today can never become strict again, because somebody already relies on it. So in a *question*, we take only what stands on the paper.

In an *answer*, it is the other way round. There, new fields may appear at any time, and our paper says so in its first lines. A guest who falls over a field that he does not know has built his program too strictly.

## [L3] Code: the second language

### A question, an answer, and a last word

Many people believe that gRPC is something completely different from HTTP. So let us look at the line. The program `frames.py` speaks HTTP/2 by hand, and writes down every piece that goes over it. This is the question for the grey hat, without the small talk of the two sides:

```text
who        length  kind           about  what
...
we            176  HEADERS            1  :path: /rides.lost.v1.LostThings/GetThing, …
we              8  DATA               1  00 00000003 (3), 0a 01 35… END
...
the house      38  HEADERS            1  :status: 200, content-type: application/grpc
the house      44  DATA               1  00 00000027 (39), 0a 25 0a 01 35 10 05 1a…
the house      12  HEADERS            1  grpc-status: 0 END
```

This is a letter of HTTP, with a head and a body. The address is always the name of the service, and then the name of the function. The method is always `POST`. And in the body lies what we have read by hand: five signs of envelope, and then the message.

Only the line is new. In HTTP/2, everything is cut into **frames**, and every frame begins with nine signs. The first three of them say how long it is. So nobody has to look for a mark any more. This is what we have promised at the end of chapter [6.3](03-http-service-from-scratch.md), and in this language, it is true at every level: the frame, the envelope, and every text inside.

Now look at the last row. The number on the envelope is 200, and it came first. But what has really happened stands in a **trailer**, and this one comes after the letter: `grpc-status: 0`. Why so late? Because the house can send a hundred things, one after the other, while it is still looking for the next one. At the beginning, nobody knows how it will end. A house that has already said 200 cannot take it back. But here, it has a last word.

![One call is five frames, and each of them says how long it is. Above, one call as five frames. We send a head with 176 signs and a letter with 8. The house sends a head with 38 signs, the hat with 44, and the last word with 12. In front of every frame stand nine signs with its length. Below, two calls share one line. The three frames of the quick call 3 come back before those of the slow call 1. Source: frames.out](images/4-6-one-call-is-five-frames-and-each.png)

*Above, one call as five frames. We send a head with 176 signs and a letter with 8. The house sends a head with 38 signs, the hat with 44, and the last word with 12. In front of every frame stand nine signs with its length. Below, two calls share one line. The three frames of the quick call 3 come back before those of the slow call 1. Source: frames.out*

The fourth column is the number of the call. Our program also asks for two things at the same time: first a slow one, with the number 1, and then a quick one, with the number 3. This is how the answers come back:

```text
we ask 1 (slow) and 3 (quick), and the frames come back in this order: 3 3 3 1 1 1
```

On the line of chapter [6.3](03-http-service-from-scratch.md), the quick answer would have to stand in the queue behind the slow one. Here, every frame knows to whom it belongs.

### One function by hand

If this is all, we can write it ourselves. The crate `by_hand` does it for one function, `GetThing`. The answer is an ordinary answer of `axum`, and only the end is new:

```rust
        Ok(item) => {
            let last_word = HeaderMap::from_iter([(STATUS, HeaderValue::from_static("0"))]);
            let letter = Full::new(Bytes::from(written(&item).envelope()));
            let letter = letter.with_trailers(async { Some(Ok(last_word)) });
            ([(CONTENT_TYPE, GRPC)], Body::new(letter)).into_response()
        }
```

Reading is harder than writing, because what we read comes from a stranger. Here is the most important function of the crate `wire`:

```rust
    /// Are so many signs really there? We only point to them, so a lie costs us nothing.
    fn signs(&mut self, length: u64) -> Result<&'a [u8], Broken> {
        let length = usize::try_from(length).map_err(|_| Broken)?;
        let (signs, rest) = self.0.split_at_checked(length).ok_or(Broken)?;
        self.0 = rest;
        Ok(signs)
    }
```

In this language, every text begins with its length. This is comfortable, but a length is only a **claim**. Somebody can write that now four gigabytes will follow, and then send three signs. Whoever makes room for them first has already lost. So we count what is really there, and never what somebody says.

Is our reader right? There is a good library for this, `prost`, and we can ask it. A test throws 200,000 letters at both of them. Some are good, and most of them are broken at a random place. Both have to come to the same decision every time, and they do. From outside, nobody can tell our function from the one in the next section.

### The paper comes first

One function by hand is a good exercise. Nobody would write all of them like this. So for the second door, we take [`tonic`](https://docs.rs/tonic/0.14.10/tonic/), which is built on `hyper`, as `axum` is. Here, the paper is the original:

```protobuf
  // Please bring it home. Twice is the same as once.
  rpc BringThing(BringThingRequest) returns (BringThingResponse);
```

The crate `scribe` reads this file, and writes the types and a trait in Rust. Usually, one does this again at every build. We do it only if the paper has changed, and keep the result in the repository. There are two reasons. Whoever builds our house does not need the scribe, who brings 53 packages of others along. And whoever looks at a *pull request* sees what a change of the paper does to the code. A test makes sure that nobody forgets to call him.

Then a door is a type with this trait. If one of the functions is missing, it does not compile. This is the wish to bring something home:

```rust
    async fn bring_thing(
        &self,
        request: Request<BringThingRequest>,
    ) -> Result<Response<BringThingResponse>, Status> {
        let caller = self.who(&request)?;
        let BringThingRequest { thing, ring, floor } = request.into_inner();
        let thing = number(&thing)?;
        let order = order(&ring, floor).map_err(|mistakes| wrong(&mistakes))?;
        let Brought { first, delivery } =
            self.0.bring(caller, thing, order).await.map_err(not_brought)?;
        let delivery = Some(letters::delivery(delivery));
        Ok(Response::new(BringThingResponse { delivery, first }))
    }
```

The line with `BringThingRequest { … }` takes the letter apart, and it names every field. If the paper gets a new field, this line does not compile any more. So nobody can add something to the paper that our house does not read.

And this is the place where both doors meet:

```rust
/// The same order as in the other door. Only what comes in looks different.
fn order(ring: &str, floor: Option<i32>) -> Result<counter::Order, Vec<rules::Mistake>> {
    let mut reader = Reader::default();
    let ring = reader.must("ring", Some(Given::Text(ring)));
    let floor = reader.may("floor", floor.map(|floor| Given::Whole(floor.into())));
    reader.done(ring.map(|ring| counter::Order { ring, floor }))
}
```

It is the same reader, with the same two words. In the line for the name, you can see what the language cannot say. Protobuf always hands us a text for the name, so we have to write `Some`. An empty one is *too short*.

### Both doors, and the same question

Still, there are two papers with two originals, and the compiler cannot compare them. So a test does it. It knows how to ask every question in both languages, and it translates what comes back into the same words:

```rust
    for &ask in asks {
        let answer = json(&rest, badge, ask).await;
        assert_eq!(answer, grpc(&rpc, badge, ask).await, "{ask:?}");
        heard.push(answer);
    }
```

This is the test that nobody made in 1889. It asks for lists, for single things and for deliveries, with good letters and with bad ones. Only one difference is left, and it has a test of its own: a name that is missing, and a name that is empty.

## [L3] News that nobody misses

The hotel could ask every second whether there is something new. Most of the time, the answer is *no*, and every such question costs 283 signs. It is better if the house speaks by itself. Both languages have a way for this, and in both of them, it is an answer that does not end.

In gRPC, it is one word on the paper: `returns (stream WatchThingsResponse)`. In HTTP, it has the name [server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html), and every browser knows it. The house keeps the line open, and sends small letters, each of them with a few rows:

| Row | What it is for |
| --- | --- |
| `id: 05ea9299eb4f` | Our bookmark. If the line is cut, a browser comes back by itself, and shows it to us in the field `Last-Event-ID` |
| `event: thing` | What kind of news is it? |
| `data: {"number":"5", …}` | The thing, as in every other answer |
| An empty row | This letter is complete |

Here, a letter ends at a mark again. This is safe, because an empty row can never stand inside of our JSON. We write it in one row, and JSON has a sign of its own for a new line in a text.

### What if it stops exactly here?

This is the question of the whole Part VI. The line is cut. In the meantime, Ben finds a scarf, and Eva finds a phone. Then the hotel comes back. What has it missed?

We could keep a list for every listener, with everything that he has not heard yet. But for how long? Some of them will never come back. And we do not need such a list at all. All things lie on our shelf anyway, and every listener has a bookmark. He shows it to us, and we go on from there. So our news are only another page of the list, and this page has no end. Even the address stands in the list: in every answer, `news` says where one can listen, and nothing falls in between.

This is the heart of it, in the crate `counter`:

```rust
            // First we say that we have heard the bell, and then we look. The other way round, we
            // could miss something that comes in between.
            self.news.borrow_and_update();
            let handful = self.office.mine(self.account, self.seen, HANDFUL, |_| true);
            self.seen = handful.seen;
            if handful.mine.is_empty() {
                tokio::select! {
                    news = self.news.changed() => news.ok()?,
                    _ = self.closing.wait_for(|closing| *closing) => return None,
                }
            }
```

It is short, but there are three ways to lose something here, and all three are easily overlooked.

### First the bell, and then the shelf

The first way stands in the comment. Imagine that we look at the shelf first, and there is nothing new. Then Ben finds a scarf, and the bell rings. Only now we say: *I have heard the bell*. Then we lie down and wait for the next ring. The scarf lies there, and nobody goes to look. With the two lines in the right order, this cannot happen. At worst, we look once too often.

### Number 3 is ready before number 2

The second way is better hidden. A find gets its number, and then it is stored. Several finds can be on their way to the disk at the same time, and nobody knows which one arrives first:

![Number 3 is ready before number 2, and one listener never hears of number 2. Four things get their numbers one after the other. Storing number 2 takes long, so number 3 is ready first. A listener whose bookmark is the largest number that he has seen hears 1, 3 and 4, and never 2. A listener who goes only as far as there is no gap hears 1, then 2 and 3 together, and then 4. Source: exercises.out](images/4-7-number-3-is-ready-before-number-2.png)

*Four things get their numbers one after the other. Storing number 2 takes long, so number 3 is ready first. A listener whose bookmark is the largest number that he has seen hears 1, 3 and 4, and never 2. A listener who goes only as far as there is no gap hears 1, then 2 and 3 together, and then 4. Source: exercises.out*

If we tell the hotel about number 3, its bookmark stands behind the 3. Then number 2 arrives, and nobody will ever ask for it. In a simulation with twenty finds shortly after each other, on a thousand evenings, 6,440 of 20,000 things got lost in this way. This is almost a third of them. But on a quiet afternoon, everything is right, and so are most tests.

The office has to know how far its shelf is complete, and may not show anything behind this place:

```rust
        // Perhaps number 6 is here before number 5. Whoever heard of 6 now would never hear of 5.
        while shelf.things.contains_key(&Thing(shelf.whole + 1)) {
            shelf.whole += 1;
        }
        self.newest.send_replace(shelf.whole);
```

Remember this for chapter [6.5](05-relational-databases-in-depth.md). Many programs ask their database again and again for *everything with a larger number than last time*, and most databases hand out their numbers in the same way as we do.

### Somebody falls asleep

The third way: what happens if a listener does not read? Many libraries give him a queue. When it is full, they throw something away, or they hang up. With us, nothing gets full. In Rust, a stream is a loop that somebody else turns. Only if there is room on the line, it asks for the next thing. If the hotel does not read, nobody turns the loop, and it stands still, with a bookmark in its hand. This is called **backpressure**.

In our test, fifty programs listen, and none of them ever reads. In the meantime, 20,000 things are found. The house grows by 2.8 MB, and most of this is the shelf itself. With a queue for each of them, it would have been at least 95 MB.

### The end is not the end

What does the hotel hear if our house closes? The news stop. For a program, this looks like *that was all*, and it goes home and is content. So we need the last word again:

```rust
        // The news only ends if we close. Without this word, the end would look like *that was all*.
        let goodbye = stream::once(async {
            Err(Status::unavailable("we close now, please come back with your bookmark"))
        });
        Ok(Response::new(Box::pin(news.chain(goodbye))))
```

In JSON, we do not have to say it. There, the browser comes back by itself whenever the line ends, unless we answer with a 204. And to tell silence from a dead line, the house breathes: if there is no news, it sends an empty remark every fifteen seconds.

The test for all this is not friendly. It cuts the line again and again, while 250 things are found at the same time, and 200 of them belong to the hotel. In the end, both languages have heard the same numbers, in the right order, and none of them twice.

## [L3] Other stacks

Our question is the same in every language: ***what have we promised, and does everybody read the same?*** So here is the house three more times. The file `lost.proto` did not have to be written again. All four houses have made their second door out of the same paper, and this is the great strength of a contract that comes first. For JSON, every house writes a paper of its own, and it should say the same as ours. This was the harder half.

### Python with FastAPI

[FastAPI](https://fastapi.tiangolo.com) was built around this idea. What a handler wants, and what it gives back, stands in its types, and the paper comes out of them:

```python
    @house.get("/v1/things/{thing}", operation_id="getThing", responses=no(401, 404))
    async def one(office: Here, who: Badge, thing: Number) -> Thing:
        return Thing.of(office.one(who, thing))
```

Only the reasons for a *no* have to be written next to it. They are raised somewhere inside, and a type in Python does not know anything about that.

The letters are read by `pydantic`. Out of the box, it is friendly, and makes a 3 out of `"3"`, and a 1 out of `true`. If one says `strict`, it becomes so exact that it even refuses `3.0`. For our contract, we need something in the middle:

```python
Floor = Annotated[int, BeforeValidator(whole), Field(ge=-3, le=40, strict=not LAX)]
```

`LAX` is our switch for the experiment with the fourteen letters. If it is on, the house is as friendly as the library.

### C# with ASP.NET Core

```csharp
        v1.MapGet("/things/{thing}", Results<Ok<Thing>, Nothing> (string thing, Badge badge, Office office) =>
            Number(thing) is { } number && office.One(badge.Caller, number) is { } item
                ? TypedResults.Ok(Thing.Of(item))
                : Nothing.Here).WithName("getThing");
```

This is closest to our own door. The type `Results<Ok<Thing>, Nothing>` says everything that can come out. The compiler looks whether this is true, and the paper reads the same type.

The reader of the letters has a switch for nearly everything, and we have needed all of these:

```csharp
            json.AllowDuplicateProperties = false;
            json.NumberHandling = JsonNumberHandling.Strict;
            json.PropertyNameCaseInsensitive = false;
            json.RespectNullableAnnotations = true;
            json.RespectRequiredConstructorParameters = true;
            json.UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow;
            json.Converters.Add(new Whole());
```

The last line is no switch. It is a small reader of our own, because .NET does not take `3.0` for a whole number.

### Java with Spring Boot

Spring Boot 4.2 brings a starter for gRPC along, so both doors live in one program. This is the first one:

```java
    @GetMapping("/things/{thing}")
    @Operation(operationId = "getThing", summary = "One thing")
    @ApiResponse(responseCode = "200")
    @ForGuests
    @PerhapsNothing
    Thing one(@Parameter(hidden = true) Caller caller, @PathVariable String thing) {
        return office.one(caller, number(thing)).map(Thing::of).orElseThrow(Reason.NOTHING_HERE::refused);
    }
```

Here, a *no* is an exception, and the signature does not show it. So what can go wrong stands above the handler. `@ForGuests` and `@PerhapsNothing` are names of our own for a few longer annotations, so nobody has to write them ten times. The library `springdoc` makes the paper out of all this.

### What we had to repair

All three houses now answer the same 23 tests as ours, and `contract.py` finds nothing in any of them:

```bash
HOUSES="fastapi aspnet spring" uv run --project stacks/python pytest -q test_houses.py test_promise.py
```

```text
113 passed
```

Of course, this was not so at the first try. All of these things came to light because a program had read the paper, and then asked:

| House | What we have found | What we have done |
| --- | --- | --- |
| FastAPI | If a field comes twice, the last one counts. The fields are in a dictionary before anybody can look | Nothing. This difference is left |
| FastAPI | It says 422 to everything, even to a letter that nobody can read | A function of our own, which says 400 and 415, too |
| ASP.NET Core | The switch against unknown fields also writes on the paper that our *answers* will never have a new field. We do not want to promise this | A correction in the file `Paper.cs` |
| ASP.NET Core | Our own reader for `3.0` is a hole in the paper. For the floor, it only said: *something* | The same file |
| ASP.NET Core | One description stood at an unlucky place. The house worked, but whoever asked for the paper got a 500 | We have moved it |
| Spring Boot | The house says `found_on`, but the paper said `foundOn`, because the name came from a setting | The name stands on the field now |
| Spring Boot | It made 3 out of `3.7`, a text out of `7`, and nothing out of an empty text | A reader of our own, and three settings |
| Spring Boot | If gRPC went through Tomcat, it hung up after the first small letters, because of *too much overhead* | gRPC has a server and a port of its own |
| gRPC for Java | Whoever writes never has to wait. If somebody listens and does not read, everything stays in our memory | We wait until there is room on the line |

Nobody has made a mistake here. Every library does what it was made for. But a paper and a house are two things, and between them, there is always some room.

One difference is left at the end. Our own house speaks both languages at the same port. The other three have two ports. For ASP.NET Core, the documentation says why: [without a certificate](https://learn.microsoft.com/aspnet/core/grpc/aspnetcore?view=aspnetcore-11.0#protocol-negotiation), its server cannot find out at one port which kind of line it is. How do we do it?

## [L4] One port for two languages

### The first 24 signs

Somebody opens a line, and we do not know which language he is going to speak. But the first signs tell us. A letter of the old kind begins with a word such as `GET`. A line of [HTTP/2](https://www.rfc-editor.org/rfc/rfc9113) always begins with the same 24 signs, and somebody has chosen them in such a way that no old letter looks like this. It is a small hello:

```text
PRI * HTTP/2.0

SM
```

The package `hyper-util` can wait for these signs, and then take the right reader. This is how our house uses it:

```rust
    let mut builder = Builder::new(TokioExecutor::new());
    builder.http1().timer(TokioTimer::new()).header_read_timeout(LETTER);
    let new = &mut builder.http2();
    new.timer(TokioTimer::new()).max_concurrent_streams(AT_ONCE);
    new.keep_alive_interval(SILENCE).keep_alive_timeout(LETTER); // are you still there?
```

Outside of our house, every line should have a certificate anyway (chapter [4.9](../part-04-how-software-works/09-cryptography-and-https.md)). Then both sides agree on a language while they still shake hands, and nobody has to look for the hello.

And the two doors? They do not get in each other’s way, because their addresses are different. One begins with `/v1/`, and the other one with the name of the service. So one router is enough for both:

```rust
pub fn house(counter: &Arc<Counter>) -> Router {
    let (rest, rpc) = (rest::door(Arc::clone(counter)), rpc::door(Arc::clone(counter)));
    rest.merge(rpc).layer(from_fn(envelope))
}
```

### Strangers on the new line

A new line also brings new guests who do not behave well. In chapter [6.3](03-http-service-from-scratch.md), we have written our own loop with limits. Do they still hold? The program `strangers.py` visits our house, and next to it a house that is opened with `axum::serve`, which needs only one line of code:

| What somebody does | Our house | `axum::serve` |
| --- | --- | --- |
| He says nothing at all | Gone after 10 seconds | Still there after 45 |
| He says only `PRI *` | Gone after 10 seconds | Still there after 45 |
| He says hello, and asks nothing | Gone after 40 seconds | Still there after 45 |
| He asks once, and then nothing more | Gone after 40 seconds | Still there after 45 |
| He asks 300 questions on one line | 100 good, 200 refused | 200 good, 100 refused |
| He announces a message of four gigabytes | Refused at once | Refused at once |
| He names two houses in one letter | 400 | 400 |
| He brings a head with 20,000 signs | 431 | 431 |

The lower half is good news. `h2` and `tonic` take care of it, and we do not have to do anything. The upper half is our business. The simple way to open a house has no limits for silence, and on a new line, silence is easy: somebody says hello, and then he can sit there for ever.

`hyper` does not see anything wrong in this, because a line without questions is allowed. So we count the open questions of every line ourselves:

```rust
    /// Waits until nobody has asked anything for a while. A new line can be silent for ever, and
    /// hyper does not mind. But it would keep its seat.
    async fn silence(&self) {
        let mut open = self.0.subscribe();
        loop {
            let asked = open.wait_for(|open| *open == 0).await.is_ok();
            if !asked || timeout(SILENCE, open.changed()).await.is_err() {
                return;
            }
        }
    }
```

Whoever listens to our news has an open question, so he may be silent as long as he wants.

And there is something else to remember. In chapter [6.3](03-http-service-from-scratch.md), a seat was a line, and on a line, there was one question at a time. Now, one line can carry a hundred questions. If you count your guests by their lines, you count too few of them. In 2023, somebody turned this into an attack: he opened a question and took it back at once, again and again, much faster than the limit could count ([Rapid Reset](https://github.com/advisories/GHSA-qppj-fm5r-hxr3)). Many well-known servers had to be repaired. This is a good reason to keep `h2` young.

## [L4] What do the two languages cost?

gRPC is faster than JSON. You can read this in many places. Is it true for our house? We have written the client of the hotel in Rust, let it ask the same questions in both languages, and counted.

### Signs on the line

![For one thing, the line costs most. For a hundred things, the names do. Signs on the line for each thing, there and back. For a single thing, JSON needs 412 signs on an old line and 282 on a new one, and gRPC needs 176. With twenty things on a page, it is 132, 126 and 49 for each of them, and with a hundred things 120, 119 and 44. Packed with gzip, the page with a hundred things has 1,157 signs in JSON and 1,039 in protobuf. Source: measure.signs.out, measure.packed.out](images/4-8-for-one-thing-the-line-costs-most.png)

*Signs on the line for each thing, there and back. For a single thing, JSON needs 412 signs on an old line and 282 on a new one, and gRPC needs 176. With twenty things on a page, it is 132, 126 and 49 for each of them, and with a hundred things 120, 119 and 44. Packed with gzip, the page with a hundred things has 1,157 signs in JSON and 1,039 in protobuf. Source: measure.signs.out, measure.packed.out*

For a single thing, most signs do not belong to the thing at all. They are the head of the letter. On a new line, both sides remember what they have said before, and only send a short sign for it. This helps JSON as much as gRPC. For many things on one page, the names decide, and there, protobuf needs hardly more than a third.

But look at the note below the picture. Names that come again and again are the easiest thing in the world for a program like `gzip`. If the page is packed, the two languages are nearly the same. So whoever only wants shorter letters does not need a new language for it.

### Work

How long does the house work for one question? Here, house and hotel sit on the same core, and everything is repeated 21 times:

```text
µs for one question        1 thing       (calm half)  100 things       (calm half)
JSON on an old line           10.3       10.1 - 10.7        70.6       68.9 - 81.3
JSON on a new line            16.0       15.4 - 18.3        79.9       77.9 - 84.9
gRPC                          21.5       20.5 - 22.1        77.2       74.6 - 81.4
```

This is not what one reads in many places. For a single thing, gRPC needs twice as much work as our old JSON. This is not the fault of protobuf. The new line has to be cut into frames, and it has tables to remember, and `tonic` has a few layers of its own. For a hundred things, all three are about the same. `serde` writes JSON so quickly that there is not much left to win.

And above all, look at the unit. These are millionths of a second. The disk needs much longer than this, and our bank needs a quarter of a second. In a house like ours, nobody will ever notice the difference. If your letters are full of numbers, or if you send a million of them in a second, measure it again, with your own letters.

### Listening

For news, the picture is clearer. A thousand programs wait, and then Ben finds something:

| What they do | Memory for one of them | Signs for one piece of news | Work for one piece of news | All have heard it after |
| --- | --- | --- | --- | --- |
| They listen, JSON on an old line | 18.4 KB | 160 | 23.9 µs | 22 ms |
| They listen, JSON on a new line | 6.9 KB | 163 | 18.4 µs | 18 ms |
| They listen, gRPC | 11.2 KB | 70 | 12.6 µs | 12 ms |
| They ask every second |  | 283, even if there is nothing new | 31 µs | Up to a second |

Whoever asks every second costs us 283 signs and 31 µs, again and again, to hear that there is nothing new. The great step is from asking to listening. Between the languages, there is only a small one.

### Packages

Everybody who works in our house also has to trust the packages of others. The first door, with its paper, needs 55 of them, and with `utoipa`, it would be 57. The second door needs 67. Even our single function by hand needs 51, because it stands on `axum` and `hyper`, too.

But the whole house needs only 71, because both doors share nearly everything. They stand on `hyper`. So the second language costs us 16 more packages. And the counter, with everything that is really ours, gets by with 17.

## [L4] Somebody changes one line

Today, the paper is right. But tomorrow, somebody changes the house. *And what will you never change?*, the hotel has asked. This is the third question in its letter, and the most difficult one.

The program `changes.py` copies our workspace, changes one line in it, and looks who notices. First comes the compiler. If he is content, the new paper goes to a guard:

| What somebody changes | Who notices? |
| --- | --- |
| The counter gets one more reason for a *no* | The compiler, in both doors |
| An order gets one more field: a room | The compiler, in both doors |
| In JSON, nobody has to say a name any more | The compiler, in the first door |
| A name at the bell has at most 20 signs, and not 40 | **Only the guard** |
| A name at the bell has at most 60 signs, and not 40 | Nobody, and nobody has to |
| If there is nothing here, we say 410, and not 404 | **Only the guard** |
| In gRPC, a thing gets one more field: a colour | The compiler, in the second door |
| In gRPC, the floor is an `int32`, and not a `sint32` | **Only the guard** |
| In gRPC, the floor is not `optional` any more | The compiler, in the second door |
| In gRPC, `ring` is called `bell` | The compiler, but nobody on the line |

The compiler is very good at one thing. It sees whether the two halves of *our own* house still fit together. If the counter says something new, both doors have to learn it.

But look at the three rows in bold. There, everything in our house fits together, all of our tests could be green, and the program of the hotel is broken. The compiler cannot know this, because the other half does not lie in our repository. Somebody has to remember what we have said yesterday.

This is what the folder `promise` is for. It holds the paper that we have really handed out. A test fails as soon as our paper is not like this copy any more, but it says the same about a good change and about a bad one. The guard from chapter [5.10](../part-05-software-design-and-construction/10-api-design.md) knows the difference. He compares both papers, and says `+` for something that hurts nobody, `?` for something that one should think about, and `!` for a broken promise. In this chapter, he has learned three more things: he looks at limits, at the reasons for a *no*, and at `lost.proto`. This is what he says about the floor:

```text
In gRPC, a floor is an int32, not a sint32
    ! BringThingRequest, number 3 (floor): it was optional sint32, and now it is optional int32
```

In Rust, both kinds are an `i32`, so for the compiler, nothing has changed. On the line, the third floor becomes a garage.

In `lost.proto`, he only looks at the numbers:

```python
            if after is None:
                if before.number not in kept:
                    yield f"! {where} ({before.name}): it is gone, and nobody has reserved the number"
            elif kind(before) != kind(after):
                yield f"! {where} ({before.name}): it was {kind(before)}, and now it is {kind(after)}"
```

If a field is gone, its number has to stand on the list of reserved numbers. Otherwise, somebody will use it again next year for something else, and an old program will read a colour where a price used to be.

### A smaller limit is a broken promise

The row about the 20 signs is worth a second look, because it happens so often. Somebody finds out that the small screen of the courier only shows 20 signs. He changes a number, and it is a good idea. But last week, the hotel has registered a guest with the name *Maria da Conceição Vasconcelos*. She lost her umbrella, and now the house says: *it can have at most 20 signs*.

Making a limit larger is free in a question. Making it smaller breaks somebody. In an answer, it is the other way round. If we suddenly send names with 60 signs, a program with room for 40 falls over. So ***what have we promised?*** Every number on the paper, in both directions.

If there is no other way, a new version is needed. It stands in the address, `/v1/`, and in the name of the service, `rides.lost.v1`. Then both doors can stay open for a while, the old one and the new one, in front of the same counter. Chapter [5.10](../part-05-software-design-and-construction/10-api-design.md) has shown how one says goodbye to the old one.

## [L4] In practice

### Which language for whom?

| Who asks? | Take | Because |
| --- | --- | --- |
| Programs of people whom you do not know | HTTP and JSON, with an OpenAPI paper | Everybody can try it at once, with a browser or with `curl` |
| Your own pages and apps | HTTP and JSON | A browser cannot speak gRPC without a translator in between (chapter [5.10](../part-05-software-design-and-construction/10-api-design.md)) |
| Your own houses among each other, in several languages | gRPC | One file is the contract, both sides are made from it, and news can go in both directions |
| One house and one partner | One of the two. Begin with JSON, until something hurts | Every door has to be cleaned, watched and repaired |

Most houses do not need both. We have built both doors to be able to compare them. And if you really have two, put the rules in the middle.

Do not choose gRPC because it is *faster*. In our house, it saves signs, but no work. Choose it because nothing works without the paper. In many teams, this is worth more than all milliseconds together: nobody can forget to write down what he has changed.

### Too late does not mean not happened

In gRPC, a guest can write on the envelope how long he is going to wait. If this time is over, both sides know it, and the house can stop working on an answer that nobody needs any more. But look at what happens here. The hotel waits for 300 milliseconds, and the bank needs a whole second. Then the hotel asks what has become of it, and a second later, it asks again:

```text
12. DEADLINE_EXCEEDED, then STATE_ASKED, then STATE_ON_ITS_WAY
```

The hotel has heard an error, and the hat comes all the same. **What if it stops exactly here?** This question has a twin on the side of the guest: *I have heard nothing. Has it happened?* He cannot know it. So he has to be able to ask again without any danger, and this is why bringing something home twice is the same as once.

By itself, a client of gRPC has [no deadline at all](https://grpc.io/docs/guides/deadlines/), and waits for ever. So give one to every call. And do not rely on the guest: our house stops after ten seconds, even if somebody would wait for a whole day.

### Tools

- **For JSON**, you have everything already. `curl` can ask, every browser can show an answer, and there are many programs that turn an OpenAPI paper into a page for people, or into a client in their language.
- **For gRPC**, there is [`grpcurl`](https://github.com/fullstorydev/grpcurl). It needs `lost.proto`, or a house that shows its paper by itself. This is called **reflection**. Our house does not do it, because the paper lies in the repository.
- **For `.proto` files**, [Buf](https://github.com/bufbuild/buf) checks the style, and it has a guard that knows many more rules than ours.
- **For your contract**, let a program from outside ask your house what stands on the paper. You can write it in an afternoon, as we have done with `contract.py`.

### The packages

| Package | What for | Downloads in 90 days |
| --- | --- | --- |
| `tonic`, with `prost` | gRPC and protobuf. In Rust, nearly everybody takes them | 134 million |
| `protox` | Reads `.proto` files without the compiler of Google | 13 million |
| `utoipa` | An OpenAPI paper from the types, and from what you write next to the handlers | 31 million |
| `aide`, with `schemars` | An OpenAPI paper from the signatures | 3 million |
| `garde`, `validator` | Rules for fields, as attributes above them | 3 and 19 million |

The numbers come from crates.io, from December 29, 2026. `aide` works in the way that we like best, but it is much less used, and its last stable version is from August 2025. For a house that has to stand for ten years, look at this before you decide.

And packages bring other packages along. When we built the Java house, the library for gRPC came with Guava 33.6.0, and there is [a known problem](https://github.com/advisories/GHSA-xxph-c9ww-hj94) in this version. A few lines in the build file take a newer one. You only find such a thing if you look at *all* packages, and not only at those that you have chosen yourself (chapter [0.9](../part-00-orientation/09-your-workstation.md)).

### What goes wrong

| What happens | Why | What helps |
| --- | --- | --- |
| All tests are green, and the program of a partner is broken | The tests only know both halves of your own house | Keep the paper that you have handed out, and let a guard compare |
| Somebody gets a 400 in plain text, and his program falls over | The framework has said *no* before your function was called | Send wrong letters from outside, and look at every answer |
| The floor is 0, and nobody knows whether somebody has said it | In `lost.proto`, there is no `optional` in front of it | Write it in front of every simple field |
| There is a new kind of thing, and old programs fall over | On the paper, the list of kinds looked complete | Say that it can grow. And whoever reads it needs a case for *something else* |
| A listener never hears about some things | His bookmark is the largest number that he has seen | Show only what lies in front of the first gap |
| The memory of the house grows, although nothing happens | Somebody listens and does not read, and he has a queue | A bookmark for each of them, and no queue |
| There are three houses, and only one of them works | Clients of gRPC keep one line open for hours, and the porter shares out *lines* | [A porter who can share out calls](https://grpc.io/blog/grpc-load-balancing/), or clients who do it themselves |
| The statistics show only 200, and the guests complain | In gRPC, what has happened stands in the trailer | Count `grpc-status`, and not the number on the envelope |
| Somebody waits for ever | Nobody has said how long he wants to wait | A deadline for every call, and a limit in the house |

## [L4] Guarantees and limits

### What our house promises

- **The paper is what the code does with a letter.** The names, the kinds, the borders and the reasons come out of the same lines as the reader. `contract.py` has asked 116 questions, and has found no difference.
- **Both doors know the same rules**, because there is only one place for them. A test asks both of them the same things.
- **Nobody misses a piece of news** if he comes back with his bookmark. And the news come in the order of their numbers.
- **A letter has one meaning, or none.** If something stands there twice, or if we do not know a field, we ask back.

### What it does not promise

- **116 questions are not all questions.** The program goes to every border, but only to one of them at a time. Two strange fields together can still surprise us.
- **Once is a matter of both sides.** Imagine that the hotel stores the umbrella, and then its computer stops, before it has stored the bookmark. It comes back, and hears about the umbrella for the second time. Only if it stores both together, each thing really comes once.
- **The name at the bell is not stored on the disk.** If our house falls over, it still knows in the morning that a courier has the hat, but not where he should ring. The paper says so, and the courier calls. In chapter [6.5](05-relational-databases-in-depth.md), we get a better shelf.
- **After one *no* from the disk, no find comes in any more**, until somebody opens the house again. This rule is from chapter [6.2](02-async-rust.md), and it protects us from gaps that nobody can explain.
- **Nobody counts how often a badge asks.** A program with a mistake can ask us a thousand times in a second. Limits for this are a topic of chapter 6.10.
- **There is no certificate.** On an open line, everybody could read the badge. In front of a real house, there has to be one (chapter [4.9](../part-04-how-software-works/09-cryptography-and-https.md)).

### What the two languages cannot say in the same way

|  | JSON | protobuf |
| --- | --- | --- |
| A text is missing, or it is empty | Two different things | The same, without `optional` |
| A field that the house does not know | We say *unknown* | The library reads over it, and nobody hears about it |
| A field comes twice | Every reader does what it wants | The last one counts, and this [stands in the rules](https://protobuf.dev/programming-guides/encoding/) |
| Large whole numbers | Above 2⁵³, some readers lose digits | Safe up to 64 bits |
| Somebody finds the letter in a drawer | He can read it | He needs the paper |

The second row is important if a partner is newer than you. He sends a field that your house does not have yet, such as the room. Our first door says so. The second one brings the hat to the reception, and says that all is well. This is a decision of the people who have made protobuf, and there are good reasons for it: old and new programs can talk to each other. But you have to know it.

### What no paper can say

A paper says what a letter looks like. It does not say what it means. Our paper says that a floor is a whole number from −3 to 40. A machine can check this, and it finds everything that is wrong.

But which floor is number 1? In Lisbon, one has to climb a staircase to get there. In New York, it is where the front door is. Both programs send a perfect letter, and the courier stands at the wrong door. No type can help here, and no guard. There is only a sentence for people, *0 is the ground floor*, and somebody has to read it.

***Does everybody read the same?*** A machine can take over most of this question, much more than people usually let it do. The last part stays with us.

## Summary

- A promise to other programs is made of two lists: what one may ask, and what can come back. So ask of every door: ***what have we promised, and does everybody read the same?***
- The most dangerous word is *optional*. Nothing, `null`, 0 and an empty text are four different things, until the paper says what they mean.
- There should be only one original, and a machine should make all the copies. In gRPC, the original is the `.proto` file. For our JSON, it is the code.
- Put the rules between the doors, in a place that speaks no language. A rule that is a value can be asked by the reader, and it can be drawn on the paper.
- The signature of a handler can say everything: who may ask, what is needed, what comes back, and every reason for a *no*.
- A paper is only what a house says about itself. Let a program from outside read it, and ask. Five houses have read the same fourteen letters, and they agreed about four.
- Be strict with questions, and patient with answers. Whoever is strict today can be friendly tomorrow, and the other way round, somebody breaks.
- gRPC is a `POST` over HTTP/2, with a length in front of everything, and with a last word at the end. It saves signs. In our house, it does not save any work.
- News are a page of the list that has no end. With a bookmark, nobody misses anything, if you never show what lies behind a gap.
- The compiler looks after both halves of your own house. For the other half, keep the paper that you have handed out, and give it a guard.
- *Too late* does not mean *not happened*. Let everybody ask again without danger.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| **API** | A promise to programs that we do not know |
| **OpenAPI** | The way to write this promise down for HTTP and JSON, so that a machine can read it |
| **Contract first**, **code first** | Which of the two is the original, the paper or the code |
| **Broken promise** | The paper says yes, and the house says no |
| **Hidden promise** | The paper says no, and the house says yes. Somebody will rely on it |
| **Counter** | Our own word for the crate between the doors. It knows all rules and no language |
| **Protocol Buffers** | A number for every field, and a length in front of everything that can be long |
| **Presence**, `optional` | One can see whether somebody has written a field |
| **Zigzag** | 0, −1, 1, −2, 2: small numbers stay short, on both sides of zero |
| **gRPC** | Functions in another house. Protocol Buffers over HTTP/2 |
| **Unary call**, **stream** | One letter on each side, or as many as one likes |
| **Frame** | A piece on a line of HTTP/2. It says how long it is, and to which call it belongs |
| **Trailer** | A field that comes after the letter. There, gRPC says what has really happened |
| **Deadline** | The guest says how long he is going to wait |
| **Server-sent events** | An answer of HTTP that does not end, with one small letter after the other |
| **Backpressure** | Whoever writes has to wait until the other side reads |
| **Reflection** | A gRPC house that shows its paper by itself |
| **Guard** | A program that compares the old paper with the new one |

## Exercises

1. **L2.** Look at the story with the words of the formal setup. Was it a broken promise for Menelik, or a hidden one? And for Italy? What should somebody have tried before both sides signed?
2. **L2.** In a question, the floor may be missing. In an answer, it is always there, even if there is only a `null` in it. Why do we not use the same rule for both?
3. **L3.** Thing 6 shall go to the bell *Ana*, and into the garage, so to floor −1. Write the `BringThingRequest` by hand. The letters `A`, `n` and `a` are `41`, `6e` and `61`.
4. **L3.** How many signs would floor −1 need in a field of the kind `int32`? And where does our courier go if the paper of the hotel says `int32`, and a guest lives on the first floor?
5. **L3.** Read this: `0a 02 31 35 12 05 43 6f 73 74 61`.
6. **L3.** Your letter from exercise 3 goes over the line, as the last frame of call 1. Write the nine signs of the frame: three for the length, one for the kind (`DATA` is 0), one for *this was the last one* (1), and four for the number of the call. Then write the five signs of the envelope.
7. **L3.** Which of these floors does our first door take, and what does it understand? `1e1`, `-0`, `3.0000000000000001`, `3.000001`, `4e1`, `41`
8. **L3.** Four things are found, and they are stored in the order 1, 3, 2, 4. What does a listener hear whose bookmark is the largest number? What does he hear in our house? How do you write a test that finds the mistake?
9. **L4.** What does the guard say, `+` or `!`? (a) Every thing gets a field `colour`. (b) An order may have a field `room`. (c) An order must have a field `room`. (d) `limit` is at most 50. (e) One can also search for `hats`. (f) A delivery does not say the floor any more. (g) `getThing` is called `showThing`. One of these, he does not notice at all. Is he right?
10. **L4.** A thousand hotels want to know what is new. They can ask every five seconds, day and night. Or they listen, and each of them hears forty pieces of news a day. How many signs go over the line in a day? While there is no news, the house sends a remark with nine signs every 15 seconds.
11. **L4.** The same thousand hotels listen, and all of them fall asleep. In the meantime, 2,000 things are found, with about 100 signs each. How much memory does the house need with a queue for everybody? And with a bookmark?
12. **L4.** The hotel waits for 300 milliseconds, and the bank needs a second. What does the hotel hear? What does it hear if it asks for the delivery at once, and what after a second? What should its program do?
13. **L4.** Somebody sends a name at the bell that consists of three spaces. Does our house take it? Write a rule against it. Where do you have to change something so that both doors know it?
14. **L4.** On Sundays, nobody brings anything home. Which number and which word of gRPC do you take for this reason? What helps you not to forget a place?
15. **L4.** The hotel is newer than our house, and sends a `room` along with its order. What does it hear from each of our doors? How could the second door help it?
16. **L4.** Marta wants a third door, for people who write from an old phone: one line of text for every question. What do you have to write, and what not? How do you know that it says the same as the other two?

### Answer sketches

1. Menelik’s paper says that he may write by himself, and the answer says that this is wrong. So for him, it was a broken promise. By the Italian paper, everything was in order. One letter to a friendly court would have been enough as a test, before anybody signed.
2. In both cases, we make it easy for the hotel. It need not say what it does not know. But when it reads, it can rely on finding the field. In many languages, a field that is not there is a mistake, and `null` is only a value. And it can see that our house knows this field, and has nothing to say.
3. `0a 01 36 12 03 41 6e 61 18 01`. These are ten signs.
4. Eleven, and not two. For the computer, −1 has 64 bits. They need ten signs, and the head of the field is one more. The first floor would be `18 01`, and our house reads −1. The courier stands in the garage.
5. Field 1 has two signs, `15`, and field 2 has five, `Costa`. There is no field 3. So nobody has said a floor, and the courier asks at the door.
6. `00 00 0f 00 01 00 00 00 01`, and then `00 00 00 00 0a`. The frame has 15 signs, because the envelope belongs to it.
7. 10, 0, 3, no, 40, no. The third one is a surprise. The reader stores such numbers with about 16 digits, and there, the last 1 has already disappeared. Nobody behind it can see that it was ever there.
8. With the largest number, he hears 1, 3 and 4. In our house, he hears 1, then 2 and 3 together, and then 4. A test has to store many things at the same time, on a disk that is sometimes slow, and compare all numbers at the end. On a quiet day, both listeners hear the same.
9. (a) `+` (b) `+` (c) `!` (d) `!` (e) `+` (f) `!`. To (g), he says nothing, and he is wrong. If the hotel has made its program out of our paper, there is a function with this name in it. A guard only sees what somebody has taught him.
10. Asking: a thousand hotels, 17,280 questions each, and 283 signs for a question. This is 4.9 GB a day. Listening: 58 MB, and 52 of them are the small remarks.
11. 200 MB, and nobody ever reads them. With a bookmark, there is nothing to keep.
12. First `DEADLINE_EXCEEDED`. Then *asked*, because the house is still working on it, and after a second *on its way*. The program should not tell the guest that it did not work. It should ask again, with the same order or with `GetDelivery`.
13. At the moment, yes: three spaces are a text with three signs. One line in the crate `rules` is enough for both doors, for example in `check`, if nothing is left after `trim`. For the paper, `drawn` needs one more word, `"pattern": "\\S"`. If you do this, `contract.py` finds a broken promise. The paper is right, but our own small reader of papers does not know the word `pattern` yet. There is always one more reader who reads something else.
14. For example 503 with a field `retry-after`, and `UNAVAILABLE`, because it helps to wait. Somebody else may take 409. What counts is the word, such as `closed-today`. Give the counter one more reason, and the compiler shows you every place in both doors.
15. The first door says 422, and that it does not know the field. The second one says that all is well, and has not even seen it. The house cannot change this. But the answer could repeat everything that the house has understood. Then a careful hotel sees that its room is missing.
16. Only a reader for the line, a writer for the answer, and a word for every reason. Everything else lies in the counter. Then teach the test between the doors the third language, so that it compares three answers and not two. And do not forget the paper.

## Interview questions

- **L2. What is an API contract?** Everything that one may ask, and everything that can come back, errors included. It is good if somebody who has never talked to me can write a client from it.
- **L2. REST with JSON, or gRPC?** It depends on who asks. For strangers and browsers JSON, because everybody can read it and try it. Between my own services gRPC, if there are several teams or languages, because one file is the contract for all of them. If there is no good reason for the second language, I stay with one.
- **L2. What is the difference between a missing field, `null`, 0 and an empty text?** There is none, or there are four, and the contract has to decide. Missing and `null` often both mean that nobody has said anything. 0 is a value. If my language cannot see the difference, I need something like `optional`.
- **L3. Contract first or code first?** Both are fine, as long as there is only one original. Contract first is good if several teams have to agree before anybody writes code. Code first is good if one team owns the service, and the types can say everything. In both cases, a test has to look whether the running service does what the description says.
- **L3. How do you make sure that an OpenAPI document is right?** I generate it, so that it cannot become old. Then I let a program read it, invent questions around the borders, ask the running service, and compare status, content type and shape. The most frequent surprise is an error that comes from the framework, and not from my code.
- **L3. Where do you validate?** At the border, once. There, the input becomes a type that can only be made right. Behind it, nobody checks again. The rules lie in the middle, so that every door uses the same ones.
- **L3. What does a good error look like?** It has a number for machines in the middle, a stable word for the program, a sentence for people, and a list with all wrong fields at once. In HTTP, this is a problem document as in RFC 9457. In gRPC, it is a status with details.
- **L3. How does Protocol Buffers write a field?** First comes a number that contains the number of the field and its kind. Then comes the value, and if it can be long, its length stands in front of it. The names are only in the `.proto` file.
- **L3. What does `optional` do in proto3?** Without it, a simple field that is 0 or empty is not sent, and the reader cannot see whether somebody has set it. With it, he can.
- **L3. Why is the status of gRPC in a trailer?** Because an answer can be a stream. At its beginning, nobody knows how it will end. So the HTTP status is nearly always 200, and I have to count `grpc-status` in my monitoring.
- **L4. Clients listen to a stream of events. How do you make sure that nobody misses one?** Every event has a position, and the client gives me the last one that he has seen when he comes back. I read from the store, and not from a queue in memory. And I never show an event as long as an earlier one is still being written.
- **L4. What is backpressure?** If the reader is slow, the writer has to become slow, too. Without it, everything that nobody has read stays in my memory. So I look at what happens with a client that does not read at all.
- **L4. Somebody changes a field from `int32` to `sint32`. What happens?** The code compiles, and no program reports an error. But both sides read the same signs in a different way, and 3 becomes −2. The kind of a field belongs to the contract, just as its number does.
- **L4. Which changes to an API are safe?** In a question, everything that allows more: a new optional field, a larger limit, a new word. In an answer, everything that promises more: a new field, if the contract says that new ones may come. The other direction breaks somebody, and then a new version is needed.
- **L4. A call ends with `DEADLINE_EXCEEDED`. Has it happened?** I do not know. It may have happened, or it may still happen. So I only ask again if the call is idempotent, or if it carries a key of its own.
- **L4. Why is it difficult to balance the load of gRPC?** A client keeps one connection open for a long time, and sends all calls over it. A balancer that shares out connections sends all of them to the same server. I need one that understands HTTP/2, or clients that know several servers.
- **L4. Is gRPC faster than JSON?** It needs fewer bytes, as long as nothing is compressed. The work for one small call can even be more. Beside a database, one hardly ever sees the difference. I would measure my own messages before I use this as a reason.

## Further reading

- **For everybody.** [The Protectorate Paragraph of the Wichale Treaty](https://www.cambridge.org/core/journals/journal-of-african-history/article/abs/protectorate-paragraph-of-the-wichale-treaty/A3D4433C066D6FDA30C9F5D29482B0A8) by Sven Rubenson, 1964. A historian looks at both papers, and asks who knew what, and when.
- **L2.** [OpenAPI 3.2.0](https://github.com/OAI/OpenAPI-Specification/blob/main/versions/3.2.0.md), the language of our first paper. Nobody reads it from the first page to the last. But it is good to know where one can look something up.
- **L3.** [Encoding](https://protobuf.dev/programming-guides/encoding/) and [Field Presence](https://protobuf.dev/programming-guides/field_presence/), from the documentation of Protocol Buffers. After the worked example, the first page is easy to read. The second one is only about the question whether somebody has said something.
- **L3.** [gRPC over HTTP2](https://github.com/grpc/grpc/blob/master/doc/PROTOCOL-HTTP2.md). It is short, and the whole of gRPC stands in it. Read it with the output of `frames.py` next to it.
- **L3.** [RFC 9457](https://rfc-editor.org/rfc/rfc9457.html), *Problem Details for HTTP APIs*. One form for every *no*.
- **L3.** [Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html), the standard. The part about reading the rows is only one page long.
- **L3.** The documentation of [`tonic`](https://docs.rs/tonic/0.14.10/tonic/), [`utoipa`](https://docs.rs/utoipa) and [`aide`](https://docs.rs/aide).
- **L4.** [Parsing JSON is a Minefield](https://seriot.ch/projects/parsing_json.html) by Nicolas Seriot, 2016. The same idea as our fourteen letters, with many more letters, and many more readers.
- **L4.** [RFC 9413](https://www.rfc-editor.org/rfc/rfc9413.html), *Maintaining Robust Protocols*, by Martin Thomson and David Schinazi, 2023. Why it can hurt in the long run to be friendly with every mistake.
- **L4.** The rules of Google for its own doors: [AIP-180](https://google.aip.dev/180) about changes that break nobody, and [AIP-193](https://google.aip.dev/193) about errors.
- **L4.** [gRPC Load Balancing](https://grpc.io/blog/grpc-load-balancing/), and the guide about [deadlines](https://grpc.io/docs/guides/deadlines/). Read both before you put the second house next to the first one.

What became of the treaty? There was a war, and Ethiopia won it, at Adwa in March 1896. On October 26 of the same year, both countries signed [a new treaty](https://mjp.univ-perp.fr/constit/et1896.htm) in Addis Ababa. One of its articles cancels the old one, and the next one says that Ethiopia is independent, without any reservation.

And again, there is an article about the paper itself. It is written in two languages, and both texts say the same. This sentence was not new. What was new were the languages. One text is in Amharic. But the other one is not in Italian any more. It is in French, the language in which diplomats all over the world wrote to each other at that time. So not only the two sides could compare the papers, but everybody else could do it, too.

“They have let somebody from outside read it”, says Clara. She likes this end.

“As we do”, says Oscar. Then he sends a letter to the hotel at the harbour. There are two papers in it, and one sentence for people: *You may ask us everything that stands here. New things will come, but nothing of this will go.*

In the same night, Nuno’s program asks for the first time. Early in the morning, a courier walks into the hotel, with a grey hat, a blue scarf and a teddy bear. He does not have to climb any stairs. Somebody has told him that the floor is 0, and he knows that this is not the same as nothing.

A week later, the hotel would like to know something that stands on no paper. *Which things have our guests forgotten in the whole year, and which of them did nobody ever ask for?* Clara goes to the shelf. It is a list in memory, and next to it lies a file with one line after the other. To answer this question, she has to walk along the whole shelf, every single time. And since the power was gone for a moment last night, nobody knows any more at which bell the couriers should ring.

“We need a better shelf”, she says. In chapter [6.5](05-relational-databases-in-depth.md), we get one. It finds a thing without looking at all the others. And it can keep things together that belong together, even if it stops exactly here.

---

[Contents](../README.md) · [Part VI](README.md) · [← 6.3 An HTTP service from scratch](03-http-service-from-scratch.md) · [6.5 Relational databases in depth →](05-relational-databases-in-depth.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
