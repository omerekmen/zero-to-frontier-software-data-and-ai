# 6.9 Authentication and authorization

[Contents](../README.md) · [Part VI](README.md) · [← 6.8 Caching](08-caching.md) · [Code](code/)

In the summer of 1556, a man stood at the door of a house in Artigat, a village at the foot of the Pyrenees, and said that he was Martin Guerre. This was a great surprise. Eight years before, after he had taken some grain from his father, Martin had left, and nobody had heard anything of him since then.

There were no photographs and no passports. How should he prove it? He did what all of us would do: he told what only Martin could know. He greeted his old friends by name, and reminded them of what they had done together. To Bertrande, Martin’s wife, he said things that no stranger could know. He even asked her to bring him his white hose, lined with taffeta, out of a certain chest. She opened the chest, and there they were. His four sisters recognised him, and so did his uncle. He lived with Bertrande for three years, and they had two children.

Then he asked his uncle what had become of the money from his fields in all these years. From this day on, his uncle was sure that this man was not Martin.

We know what happened next in every detail, because one of the judges, Jean de Coras, [wrote a book about it](https://people.wku.edu/nathan.love/Multi-handouts/coras_arrest_memorable.pdf). 150 witnesses came to the court. Between 30 and 40 of them said: this is Martin, I have known him since he was a child. About 45 said: this is Arnaud du Tilh, from another village. And 60 or more said that they could not say.

So the judges looked at him. The witnesses remembered a scar on Martin’s forehead, two broken teeth and warts on his right hand. The prisoner had all of this. But then came the shoemaker. Martin had needed shoes of twelve points, and this man needed nine. Can a foot get smaller? The first court sentenced him to death, and he appealed. In Toulouse, new judges asked him ten or twelve questions about his life for which nobody could have prepared him. He knew every answer. The court was about to decide for him.

Then a man with a wooden leg came through the door, and said that he was Martin Guerre.

They asked him the same questions, and something strange came out: he answered them worse. He was less certain, and he had forgotten more. If knowledge had decided, the true Martin would have lost against the false one. But his oldest sister saw him, and began to weep. On September 12, 1560, the prisoner was sentenced, and four days later, he was hanged in front of Martin’s house.

![The false Martin won the first question, and nobody could ask the third one. Two men say that they are Martin Guerre, and there are three questions. What does he know? The false one answers better. What is he? Scar, broken teeth and warts fit, but his shoes are too small, and the oldest sister weeps when she sees the other one. What does he have? Nothing, on both sides, because nobody had ever given Martin such a thing.](images/9-1-the-false-martin-won-the-first-question.png)

*Two men say that they are Martin Guerre, and there are three questions. What does he know? The false one answers better. What is he? Scar, broken teeth and warts fit, but his shoes are too small, and the oldest sister weeps when she sees the other one. What does he have? Nothing, on both sides, because nobody had ever given Martin such a thing.*

How had he done it? Before he died, he told it. On the road, people had once taken him for Martin. This had given him the idea. And then he had only listened: one friend had told him this, another one that.

Look at what the village had in its hands. It asked what this man **knew**. But whatever one person knows, another one can find out. It looked at what he **was**. The marks were similar, and nobody could say how similar is enough. There is a third question, and nobody asked it, because there was no answer to it: what do you **have** that only Martin can have? Nobody had ever given him such a thing.

At Rides, it is the evening of January 1. Clara sits on her sofa with her phone in her hand, and looks at everything that the hotel at the harbour has lost. She has not broken into anything. She only knew a word.

“It stands in our tests”, she says to Oscar on the phone. “It stands in Nuno’s program. I think that I have even sent it to him in an e-mail once. Who else has read it?”

“Nobody can say that”, says Oscar. “I can see here that somebody has asked. It was *hotel-harbour*. It is always *hotel-harbour*.”

So we have to go back to the door. This chapter asks three questions that belong together: ***who is standing at the door, how do we know it, and what may he do?***

It is one of the longest chapters of this guide, and there is a reason for it. Whoever makes a mistake here does not lose a hat. He gives away the data of people who have trusted him. So we take our time. We build the six digits of a code app by hand. A million strangers lay a finger on our sensor. We build passkeys with nothing but the curve of chapter [4.9](../part-04-how-software-works/09-cryptography-and-https.md), and a real Chrome comes in with them. We let two houses dance around each other, with a thief between them, in every possible order. And then the house of Rides gets a new door in Rust, and we send everybody there whom we have met on the way.

At the end, we come back to Artigat. Because one day, somebody will stand at our door who has lost everything, who knows all the answers, and who asks us for a new key. What do we do then?

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself | Say what a sign-in really proves, choose the safer one of two ways for your own accounts, and know why a finger is not a password |
| L3 | + Formal setup, what she knows, what she has, what she is, a key for one house, what the house remembers | Keep passwords as a house should, build a code app and passkeys by hand, read the two kinds of mistakes of a sensor, and give a badge that nobody can steal from your tables |
| L4 | + The porter of Rides, a letter with a seal, one house vouches for another, what may he do, the back door, in practice, guarantees and limits, other stacks | Build a real door in Rust, check a JWT, understand every step of OAuth, write down who may do what so that nobody can forget it, and let somebody in who has lost everything, but not the thief who says so |
| L5 | + A book of a thousand pages, every order of the dance | Explain why a password needs room and not only time, and find the hole in a protocol by trying out all orders |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.9 Cryptography and HTTPS](../part-04-how-software-works/09-cryptography-and-https.md) | A quick hash and a slow one, seals with a shared secret and with a pair of keys, the curve that we have built by hand | L2 |
| [4.8 HTTP and the web](../part-04-how-software-works/08-http-and-the-web.md) | Cookies, `SameSite`, and forms on the pages of other people | L3 |
| [6.7 Beyond relational](07-beyond-relational.md) | Redis as a cloakroom: slips that are good for five minutes, and only once | L4 |
| [6.8 Caching](08-caching.md) | Notes on the own desk, and the bell that wipes them | L4 |
| [6.4 REST and gRPC APIs in Rust](04-rest-and-grpc-apis-in-rust.md) | The counter of Rides, its two languages, and how it says no | L4 |
| [5.10 API design](../part-05-software-design-and-construction/10-api-design.md) | Why a stranger must not hear whether a thing exists | L4 |

The programs were run with Rust 1.100.1, Python 3.15.2, PostgreSQL 19.0, Redis 8.12.2, .NET 10.0.16, Java 25 and Chrome 159, on Linux, on a virtual machine with two cores. Three libraries are new in our house: `argon2` 0.6.0, `webauthn-rs` 0.6.3 and `jsonwebtoken` 12.0.0.

## [L2] The big idea

You come to a hotel in the evening. At the reception, you show your passport. The lady behind the desk looks at the picture, and then at you. She gives you a card, and with this card you can open your room and the door of the pool. The room next door stays closed.

Three different things have happened there, and each of them has a name:

- She has found out **who you are**. This is **authentication**. It happened once, and it took half a minute.
- She has given you something, so that nobody has to ask you again. This is a **session**. The lift does not know your name. It only knows the card.
- And somebody has decided **what you may do**. This is **authorization**. It happens at every single door, and each door may say no.

People mix up the three, and so do programs. A passport says who you are, and not which rooms are yours. A card opens a door, no matter who holds it in his hand. Most of the holes in this chapter are of this kind: a house has found an excellent answer to one of the three questions, and has forgotten another one.

### Three kinds of proof

How can somebody prove who he is? In the village of Artigat, we have already seen all the ways that there are.

**Something that she knows.** A password, a number, the name of her first dog. This costs nothing, and she always has it with her. But whatever she knows, she has to say, and whoever hears it knows it as well. He can do this from the other side of the world, and nobody notices that anything is missing.

**Something that she has.** A key, a card, her phone. This can be lost. But then she notices it, and a thief has to come close to her.

**Something that she is.** Her finger, her face. She cannot forget it, and she cannot leave it at home. But she cannot change it either. And it is no secret at all: she shows her face to everybody, and leaves her fingerprints on every glass.

![Three kinds of proof, and each of them has a hole of its own. Three boxes. Something that she knows: a thief gets it from the other side of the world, and she can change it on the same day. Something that she has: he has to come close to her, and she notices it. Something that she is: it is on every glass that she has held, and she can never change it. Two proofs only count as two if they come from two different boxes.](images/9-2-three-kinds-of-proof-and-each-of.png)

*Three boxes. Something that she knows: a thief gets it from the other side of the world, and she can change it on the same day. Something that she has: he has to come close to her, and she notices it. Something that she is: it is on every glass that she has held, and she can never change it. Two proofs only count as two if they come from two different boxes.*

None of the three is good enough alone. So careful houses ask for two of them, and they have to be of **different kinds**. This is called **two-factor authentication** (2FA). Two passwords are not two proofs, because one thief at one keyhole hears both of them.

### Does the secret leave her hand?

There is one more difference, and it is more important than the three kinds. Most people have never heard of it.

A password, the six digits in a message, the code of an app: with all of them, she has a secret, and she has to say it. Every honest door hears it, and every false door hears it as well. If she stands at the wrong door for one moment, it is over.

There is another way. The house asks a question that nobody has ever asked before, such as a long random number. Her phone signs it with a key, and only sends the answer (chapter [4.9](../part-04-how-software-works/09-cryptography-and-https.md)). The key never leaves the phone. Whoever listens hears an answer that is good for this one question, and tomorrow, the house asks another one. This is a **passkey**, and it is by far the best thing that has happened to our doors in sixty years.

How large is the difference? We have written down in plain words what eight kinds of doors do, and what ten kinds of thieves can do. For example: *our house asks for the code + she stands at the false door → she types the code of her app there*. A small program finds out what follows from these rules. `IN` means that the thief is inside. `+a` means that he needs the first thief as a helper, who knows her password from another house.

```text
                                             a   b   c   d   e   f   g   h   i   j
1 a password                                IN  IN  IN   -   -  IN   -  IN  IN  IN
2 digits in a message                        -   -  IN  IN  IN  IN   -   -  IN  IN
3 a password, and digits in a message        -   -  IN  +a  +a  IN   -   -  IN  IN
4 a password, and a code from an app         -  IN  IN   -   -  IN   -   -  IN  IN
5 a password, and a tap on the phone         -   -  IN   -   -  IN  +a   -  IN  IN
6 a password, and a number to type over      -   -  IN   -   -  IN   -   -  IN  IN
7 a passkey in her phone                     -   -   -   -   -  IN   -  IN  IN  IN
8 a key on her key ring, and its number      -   -   -   -   -   -   -   -  IN  IN

    a  he knows her password from another house
    b  he has read our tables
    c  he has a false door
    d  he has taken over her number
    e  he has her phone, locked
    f  he has her phone, and its number
    g  he asks until she is tired
    h  he has taken over the account that copies her keys
    i  he sits in her browser
    j  he calls our help desk
```

![Only the last two doors hold in front of a false one. The table from above in colours. The column of the false door is marked: the first six doors fall, and only the passkey and the key on the key ring hold. In the last two columns, her browser and our help desk, all eight doors fall. Source: thief.out.](images/9-3-only-the-last-two-doors-hold-in.png)

*The table from above in colours. The column of the false door is marked: the first six doors fall, and only the passkey and the key on the key ring hold. In the last two columns, her browser and our help desk, all eight doors fall. Source: thief.out.*

Read the table by its columns. The third thief has a **false door**, a page that looks like ours. Six of eight doors fall in front of him, and among them are four with two proofs. Only the last two hold. And now look at the last two columns. A thief who sits inside her browser, or who talks our own help desk into something, does not care which door we have built. For him, we need the second half of this chapter.

You do not have to believe us. The rules stand at the beginning of the program, in plain English. Change one of them, and look at the table again.

### The doors of Rides

Who comes to our house? Not everybody is the same, and so not everybody gets the same door:

- **Ana** is a guest. She has lost an umbrella. She comes once a year, and she will not learn anything for it. We know the number of her phone.
- **Nuno** sits at the night desk of the hotel, at a computer that many people use. **Teresa** is the manager there. She knows who works for her, and we do not.
- **Nuno’s program** asks us every five seconds. It has no finger, and it cannot read a message.
- **Rui** brings things home. He has to know at which door he shall ring, but only as long as he has the umbrella in his car.
- **Marta** works for Rides. She has an account with our own company already, and she does not want a second one.

Behind these five doors, everything looks the same. Whoever has proved who he is gets a badge, and from then on, there are only two questions left: whose badge is this, and may he do it?

![Five doors, one badge, and one place for the rules. From left to right: five doors, for Ana, for Nuno and Teresa, for the program, for Rui and for Marta, lead to one porter. He writes a badge, on which stands who it is, how we know it and since when. With this badge, everybody comes to the rules, and they say yes, no, or: show me your key again.](images/9-4-five-doors-one-badge-and-one-place.png)

*From left to right: five doors, for Ana, for Nuno and Teresa, for the program, for Rui and for Marta, lead to one porter. He writes a badge, on which stands who it is, how we know it and since when. With this badge, everybody comes to the rules, and they say yes, no, or: show me your key again.*

***Who is standing at the door, how do we know it, and what may he do?*** In this picture, these are three different places. Nobody who works at one of them has to know how the others do it. So we can change a door without touching a rule, and a rule without touching a door.

## [L2] See for yourself

Many people have an app on their phone that shows six digits. Every thirty seconds, there are new ones. The house to which they belong knows the same digits at the same moment, and it even works in flight mode, without any network. How can this be?

`digits.py` does what the phone does, and what the house does. It needs nothing but Python. Before you start it, make a guess: how often does the number change in the last minute of the year?

```bash
python3.15 digits.py
```

```text
the clock    Marta's phone    the house    the step
23:59:29     202281           202281       59958718
23:59:30     940239           940239       59958719
23:59:59     940239           940239       59958719
00:00:00     386398           386398       59958720

Marta types 386398
    at midnight:                        come in
    somebody has seen it, and types it: no
Her phone is 40 seconds slow, and she types 806449
    one minute and 40 seconds later:    come in
```

Both of them know the same secret. It was in the square picture that Marta has photographed once, when she set up the app. And both of them look at the same clock. So they find the same number, and nobody has to send it. This is a **TOTP**, a *time-based one-time password*, and it has stood in a [public standard](https://www.rfc-editor.org/rfc/rfc6238) since 2011. The whole secret of the app stands in four lines:

```python
def digits(secret: bytes, step: int, length: int = 6) -> str:
    """Out of a secret and the number of the step comes one number (RFC 4226)."""
    seal = hmac.digest(secret, step.to_bytes(8), "sha1")
    place = seal[-1] % 16  # the seal says itself which four bytes we take
    number = int.from_bytes(seal[place : place + 4]) % 2**31
    return f"{number % 10**length:0{length}}"
```

First, both count the steps of thirty seconds since January 1, 1970. Out of the secret and the number of the step comes a seal of 20 bytes, the HMAC of chapter [4.9](../part-04-how-software-works/09-cryptography-and-https.md). Nobody can calculate it without the secret, and nobody can calculate back. The last byte of the seal says at which place we shall read four bytes, and out of them come six digits.

You may have heard that SHA-1 is broken. This is true: somebody can find two texts with the same fingerprint. But nobody can calculate an HMAC without its secret, and this is all that we need here.

### Now with your own phone

If you have such an app, you can try it for real:

```bash
python3.15 digits.py new
```

The program shows you a new secret. Type it into your app by hand (there is a menu item for a *setup key*). Then start the program once more, with the secret behind it. Your phone and your computer show the same six digits, and neither of them has heard anything from the other one.

### What the house does with it

```python
class Door:
    """What the house does: it is patient with clocks, and takes every number only once."""

    def __init__(self, secret: bytes) -> None:
        self.secret = secret
        self.last = -1

    def opens(self, said: str, now: float) -> bool:
        today = int(now) // STEP
        for step in (today - 1, today, today + 1):
            if step > self.last and hmac.compare_digest(
                digits(self.secret, step), said
            ):
                self.last = step
                return True
        return False
```

Two things here are easy to forget. The house is **patient**: clocks are never exactly right, and Marta needs a moment to type. So the step before and the step after are good as well. And it takes every number **only once**. Without this, somebody who looks over her shoulder has half a minute to use the same digits again.

![Nobody sends the number ahead: both of them calculate the same one. Marta’s phone and the house have the same secret, which was exchanged once on the first day, and each of them has its own clock. At midnight, both of them calculate 386398. Marta types the number of her phone. The first time, the house says come in, and the second time no. Source: digits.out.](images/9-5-nobody-sends-the-number-ahead-both-of.png)

*Marta’s phone and the house have the same secret, which was exchanged once on the first day, and each of them has its own clock. At midnight, both of them calculate 386398. Marta types the number of her phone. The first time, the house says come in, and the second time no. Source: digits.out.*

So how good is this proof? It is something that Marta *has*: the secret lies in her phone. This is much better than only a password. But look at two weak points, because they will follow us through the whole chapter. The house has to know the secret as well, and in plain form, or it could not calculate. Whoever steals our tables steals the secrets of all apps. And at the end, Marta reads six digits and types them in. She will type them in at a false door, too.

***How do we know who is standing at the door?*** Here, the answer is: somebody has read a number from a screen, at most a minute ago. It does not say more than that.

## [L3] Formal setup

### What does a door find out?

A sign-in never tells us *it is Ana*. It tells us something smaller, and it is good to write down exactly what. An **identity** is a row in our tables, such as person 17. **Authentication** connects whoever is speaking to us now with such a row. Its result has three parts, and none of them may get lost:

- **who**: person 17, or the program `harbour-desk`,
- **how** we know it: by a word, by digits in a message, by a sheet of paper, or by a key,
- **since when** we know it.

The second part has an order. A key is stronger than digits, and digits are stronger than a word. In the United States, a standard for all offices of the government has made three levels out of this, and the whole world reads it: [NIST SP 800-63B](https://pages.nist.gov/800-63-4/sp800-63b.html), fourth edition, August 2025. For the first level, one proof is enough. The second one needs two, and the house has to offer a way that no false door can use. The third one needs a key that nobody can copy out of its device.

The third part gets old. In the morning, Teresa has shown her key. In the afternoon, it is still her computer, but is it still Teresa? So we call a proof **fresh** if it is at most five minutes old, and for dangerous things, we ask for a fresh one.

### How strong is a guess?

If a secret has `N` possible values, and all of them are equally probable, then a thief with `k` tries finds it with the probability `k / N`. This is all, and it already shows where most houses are wrong. They only count the tries for one person:

```math
P(\text{this guest}) = \frac{k}{N} \qquad\qquad E(\text{open doors}) = m \cdot \frac{k}{N}
```

Here, `m` is the number of guests. Our digits have `N` = 1,000,000 values. There are five tries for each message, and at most ten messages a day, so `k` = 50. For Ana alone, this is 1 in 20,000 a day. She can sleep well. But a thief who does not care whose door opens tries it with all 10,000 guests, and on average, **every second day one door opens**. Nobody has made a mistake, and no account has seen more than fifty wrong tries.

Instead of `N`, one often says how many **bits** a secret has, the logarithm of `N` to the base of two. Six digits have 20 bits. Each bit more doubles the work.

```text
how long is a word
six digits        20 bits: 0.00 seconds
a spare code      80 bits: 1,915,427.4 years
a badge          256 bits: 10 to the power of 59 years
```

The program lets a thief try a million words in every second, and 10,000 of our secrets are good at the same time.

For passwords, this calculation is wrong, because people do not roll dice. A thief begins with the word that most people take. In 2012, Joseph Bonneau looked at the passwords of [70 million users of Yahoo](https://doi.org/10.1109/SP.2012.49), without seeing a single one of them, only how often each one occurs. Against somebody who tries a few words at many doors, they were worth fewer than 10 bits. Against somebody who has the whole table at home, they were worth about 20. Which age, which language, whether a credit card depended on it: this changed very little.

### Two kinds of mistakes

A finger is not a word. Two pictures of the same finger are never equal, so a sensor calculates **how similar** they are, a number `s`. And somebody has to say from which number on this is enough. This is the **threshold** `t`, and with it come two kinds of mistakes:

```math
\text{FMR}(t) = P(s \ge t \mid \text{a stranger}) \qquad\qquad \text{FNMR}(t) = P(s < t \mid \text{the owner})
```

The **false match rate** says how often a stranger comes in. The **false non-match rate** says how often the owner has to try again. If we move `t`, one of them gets smaller and the other one larger. This is why no sensor in the world is “100 % safe”, and whoever says so has only told you one of the two numbers.

It gets worse if we do not ask *is this Ana?*, but *who is this?* Then we compare with everybody whom we know, with `n` people, and a stranger has `n` chances:

```math
P(\text{a stranger is taken for somebody}) = 1 - (1 - \text{FMR})^{n} \approx n \cdot \text{FMR}
```

### A question and an answer

How can somebody show that he has a secret, without saying it? The house rolls a large random number `q`, the **challenge**. He signs it with his secret key, together with the name of the house, and the house checks this with his public key (chapter [4.9](../part-04-how-software-works/09-cryptography-and-https.md)). Three things follow from this. Whoever has listened has nothing, because tomorrow, there is another `q`. A signature for one house is worth nothing in another one. And the house itself has no secret that somebody could steal.

### A rule

**Authorization** is a function: *may (who, wish) → yes, no, or: prove it again*. One could write down the whole table, with a row for each person and a column for each thing. Nobody does this for 10,000 guests and a million things. So we write rules from which the table follows. The most important one comes first: whatever no rule allows is forbidden. Jerome Saltzer and Michael Schroeder called this [*fail-safe defaults*](https://doi.org/10.1109/PROC.1975.9939) in 1975, and nobody has found anything better since then.

### What has to hold

Here are five sentences. Our house has to keep them, whatever happens. In the end, we go through all of them again, and there is a test for each one:

1. Nobody comes in without a proof, and every proof is good for one time and for one house.
2. Whoever steals all of our tables cannot come in with them.
3. Whoever is no longer allowed to be here is outside within a second, in every house.
4. Nobody does anything for which there is no rule. A stranger does not even hear what there is.
5. Whoever loses everything finds a way back, and this way is not easier for a thief than the front door.

## [L3] What she knows: passwords

At the beginning of the 1960s, there was a computer at the MIT that many people could use at the same time. It was one of the first ones that needed passwords. Every user had his own one, and a small number of hours for his work. Allan Scherr needed more. So one Friday night in 1962, he sent a punched card to the computer, with a wish: please print this file. On Saturday, he took the paper out of the box, and on it stood [all passwords of all users](https://history.computer.org/pubs/2011-06-ctss.pdf).

A few years later, there was an afternoon on which nobody even had to ask. Whoever signed in at this computer usually saw a short greeting. On this day, everybody saw the list of all passwords instead. Two people had worked with an editor at the same moment, one on the greeting and one on the list, and the editor had used the same name for both of its temporary files. Fernando Corbató, who had built the system, told the story himself when he received the [Turing Award](https://doi.org/10.1145/114669.114686).

Two very different mistakes, and the same end. So the first rule of this chapter has nothing to do with thieves. **Do not try to protect the passwords. Do not have any.**

### Stir it

A house does not have to know a password. It only has to notice whether somebody says the same one again. So it stirs it with a function that nobody can turn round, and it keeps what comes out. This is called **hashing** (chapter [4.9](../part-04-how-software-works/09-cryptography-and-https.md)). When somebody comes and says a password, the house stirs once more and compares.

But a thief can stir, too. He takes our table home, and stirs one word after the other, until something fits. We cannot forbid it. We can only make it expensive. There are three ways, and Robert Morris and Ken Thompson described the first two [in 1979](https://doi.org/10.1145/359168.359172):

- **Salt.** We stir a few random bytes into each password, and write them down next to it. Now two people with the same password have different rows, and the thief has to begin again for each of them.
- **Slowly.** We stir for a very long time. An honest guest notices nothing if it takes a fiftieth of a second. A thief needs this time for every single word.
- **Pepper.** We stir in one more secret, the same one for everybody. It does not stand in the database, but in another place. Whoever has only stolen the table has nothing to begin with.

### Time or room?

How slowly is slowly enough? We measure how long one guess takes on one core of our computer, with the settings that [OWASP recommends](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) at the end of 2026:

```text
                              one guess       a million words    room for       of them fit
                            on one core    against 214 people   one guess       into 24 GiB
SHA-256, no salt                0.10 µs           0.1 seconds           -                 -
PBKDF2, 600,000 times             80 ms            197.9 days           -                 -
bcrypt, cost 10                   69 ms            170.4 days       4 KiB           6291456
scrypt, 2^17                     296 ms             2.0 years     128 MiB               192
Argon2id, 19 MiB, 2 times         20 ms             49.4 days      19 MiB              1293
```

Look at the first line. If a house has only used SHA-256, without any salt, one core tries a million words against all 214 people in a tenth of a second. SHA-256 is an excellent function. It was made to be fast, and here, this is the wrong thing.

If you only look at the time, **Argon2id** seems to be the weakest of the other four. This is not true, and the last two columns say why. A thief does not take a computer like ours. He takes graphics cards, with thousands of small cores. PBKDF2 needs almost no room. So every one of these cores guesses, all at the same time. Argon2id needs 19 MiB for each guess, and into the 24 GiB of a large card, not more than 1,293 of them fit. The other cores have nothing to do.

![1,293 guesses with Argon2id fit into one card, and six million with bcrypt. Bars on a scale where each line means ten times as many. 192 guesses with scrypt find room in 24 GiB, 1,293 with Argon2id and 6,291,456 with bcrypt. PBKDF2 needs nearly nothing, so there are as many as the card has cores. Source: guess.out.](images/9-6-1-293-guesses-with-argon2id-fit-into.png)

*Bars on a scale where each line means ten times as many. 192 guesses with scrypt find room in 24 GiB, 1,293 with Argon2id and 6,291,456 with bcrypt. PBKDF2 needs nearly nothing, so there are as many as the card has cores. Source: guess.out.*

So room is a lock that time alone cannot be. On L5, we look inside, and build Argon2id by hand. For a new house, the choice is simple: take Argon2id, with at least 19 MiB and two passes. If you have bcrypt already, you do not have to hurry. But bcrypt only looks at the first 72 bytes of a password, and some libraries do not tell you.

### A kitchen for passwords

In Rust, the crate [`argon2`](https://docs.rs/argon2) does the stirring. What stands around it is our own work, and most mistakes happen there. This function looks whether a password fits:

```rust
fn look(pepper: &[u8], password: &str, kept: &str) -> Fits {
    let (old, said) = match kept.strip_prefix(OLD) {
        Some(kept) => (Some(kept), as_in_the_old_list(password)),
        None => (None, password.to_owned()),
    };
    let Ok(stirred) = PasswordHash::new(old.unwrap_or(kept)) else { return Fits::No };
    let cook = cook(pepper);
    if cook.verify_password(said.as_bytes(), &stirred).is_err() {
        return Fits::No;
    }
    // Only now, and never again until he comes back, we know the password. So this is the moment.
    let today = Params::try_from(&stirred).is_ok_and(|much| {
        (much.m_cost(), much.t_cost()) == (ROOM, TIMES) // as much as today?
    });
    if old.is_none() && today { Fits::Yes } else { Fits::YesAndKeep(stir(pepper, password)) }
}
```

It does more than compare. There is an old list of 214 colleagues, from a time when somebody had only used SHA-256. What do we do with it? We do not know their passwords. But we can stir the old hashes once more, all of them, today, and burn the old list. This is what `rescue` does, and in front of such a row stands `old:`. And when a colleague comes the next time, we know her password for one moment. So this is the moment to stir it properly, and to say `YesAndKeep`. After a year, most of the old rows are gone, and nobody has noticed anything. The same happens when we ask for more room one day.

Now something that does not stand in the documentation of any library. Every guess needs 19 MiB, also a wrong one, and also the one of a thief. If he sends a thousand passwords at the same moment, this is 19 GiB, and our house falls down. He does not even need a right one. So our kitchen has two stoves and a short queue:

```rust
    async fn cook<T: Send + 'static>(
        &self,
        work: impl FnOnce() -> T + Send + 'static,
    ) -> Result<T, Full> {
        let _place = match self.queue.try_acquire() {
            Ok(place) => place,
            Err(TryAcquireError::NoPermits | TryAcquireError::Closed) => return Err(Full),
        };
        let stove = Arc::clone(&self.stoves).acquire_owned().await.map_err(|_| Full)?;
        let done = spawn_blocking(move || {
            let _stove = stove; // even if somebody hangs up, the stove is hot until the end
            work()
        });
        done.await.map_err(|_| Full)
    }
```

A test sends a thousand passwords at once. 34 of them hear a no, and 966 hear that the house is full. Nobody falls.

And there is a last trap. If somebody types in a name that we do not know, there is nothing to stir. So the no comes back at once, while for a name that we know, it takes 20 milliseconds. With a clock in his hand, a thief can read our whole list of names out of this. So for a stranger, we stir as well, and throw it away.

### Which password is a good one?

For decades, houses have asked for a capital letter, a digit and a sign, and for a new password every three months. What came out of it was `Summer2026!`, and three months later `Autumn2026!`. The standard of NIST forbids both rules today. What helps is much simpler:

```rust
pub fn look_at(password: &str, alone: bool) -> Result<(), Bad> {
    let (signs, least) = (password.chars().count(), if alone { ALONE } else { WITH_ANOTHER });
    if signs < least {
        return Err(Bad::Short(least));
    }
    if signs > MOST {
        return Err(Bad::Long);
    }
    let small = password.to_lowercase();
    let letters = small.trim_end_matches(|sign: char| !sign.is_alphabetic());
    let known = KNOWN.contains(&small.as_str()) || KNOWN.contains(&letters);
    if known || OURS.contains(&letters) { Err(Bad::Known) } else { Ok(()) }
}
```

A password has to be **long**: at least 15 signs if there is nothing else, and 8 if there is a second proof. And it must **not be known**. A real list of known passwords has hundreds of millions of lines, collected from the tables of houses that have lost them. A house also has to let people paste. Whoever forbids this forbids the **password manager**, and a password manager is the best thing that somebody with passwords can have: it makes a different random one for each house, and it looks at the address before it fills it in.

Because this is how most accounts are really opened. Nobody guesses. The thief takes the names and passwords that another house has lost, and tries them at our door. This is called **credential stuffing**. The first thief in our table does exactly this, and against him, neither salt nor Argon2id helps at all. Her password is right.

***How do we know it?*** Because somebody has said the right word. After sixty years, we know what this is worth. So Rides has made a decision: guests do not get a password, and hotels do not get one either. What we do not have, nobody can steal.

## [L3] What she has: digits, codes and taps

Ana has a phone. How can our house notice that it is really this phone? In the last fifteen years, people have invented five answers. All of them are still around us, so you should know what each of them is worth.

### Digits in a message

We send six digits to her number, and she types them in. She needs no app and no explanation, and every phone in the world can do it. This is why Rides uses it for a guest who comes for the first time.

But what does she prove with it? Not that she holds her phone. Only that she can read messages to her number. These are two different things. A thief calls her telephone company, says that he is Ana and that he has lost his card, and gets a new one. From this moment on, all of her messages come to him. This is called a **SIM swap**. If he only has her locked phone in his hand, this is often enough as well, because the message lights up on the screen. For these reasons, NIST has put it into a class of its own: it is the only *restricted* proof. A house may still use it, but it has to offer something better, and it has to say so.

Since we cannot make it strong, we make it small. The digits are good for five minutes and for one time. After five wrong tries, they are gone. Whoever asks for a new message does not get new patience for ever: ten messages a day, and not one more. And whether we know a number or not, our answer is always the same.

One little thing helps more than one would believe. The last line of our message looks strange:

```text
482913 opens the door of Rides, for five minutes. Nobody from Rides will ever ask you for it.
@rides.example #482913
```

It is not for Ana, it is for her phone. The phone understands [this line](https://wicg.github.io/sms-one-time-codes/), and offers the digits by itself, but only on a page of `rides.example`. On a false page, nothing is offered. Ana can still type them by hand. But for a moment, she wonders why.

And an e-mail instead of a message? It is only as good as the door of her mailbox. NIST does not allow it as a second proof at all. The same is true for a link that she only has to tap, a so-called *magic link*. It is comfortable, and it opens the door for everybody who can read her mails.

### A code from an app

This is what we have built at the beginning. No telephone company stands in between, and no message lights up on the screen. There are two weak points. The house has to keep the secret in plain form, so it belongs in a drawer of its own, with a lock whose key is not in the database. And she still types it in by hand.

### A tap

Then somebody had an idea that sounded wonderful. Why should she type at all? Her phone shows a question, *is this you?*, and she taps *yes*.

In September 2022, somebody had the password of a man who worked for Uber. He signed in, and the phone of this man asked: is this you? The man did not accept it. The thief tried again. And again. [“Eventually, however, the contractor accepted one”](https://www.sec.gov/Archives/edgar/data/1543151/000155278122000558/e22427_ex99-1.htm), wrote Uber afterwards.

This is called **push fatigue**. A yes that costs nothing is worth nothing. The question came to the right man, but he could not know from whom. So today, the page shows a number, and she has to type this number into her phone. A thief does not see her phone, and she does not see his page. NIST no longer accepts the simple tap.

### The false door

Against all of these proofs, there is one single trick that always works. It does not need a clever thief.

```text
he stands at our door
our house asks for her password
he has a false door
she stands at the false door
she types her password there
he knows her password
our house believes her password
our house asks for the code
she types the code of her app there
he knows the code
our house believes the code
he is in
```

On July 20, 2022, at least 76 people who worked for Cloudflare got a message, all of them in less than one minute. Their schedule had changed, and here was a link. The page behind it looked exactly like the one where they always signed in. It had stood on the net for less than forty minutes. Whatever somebody typed in there, the thieves had it in the same second, and used it at the real door, also the code of an app.

At nearly the same time, the people of another company, Twilio, got such messages as well. There, the thieves came in, and they reached the data of its customers.

And at Cloudflare? [Three people typed in their password](https://blog.cloudflare.com/2022-07-sms-phishing-attacks). Three of 76, and all of them knew a lot about computers. Nothing happened. Cloudflare does not use codes. Everybody there has a small key on the key ring, and this key looks itself at which door it stands. The false door was not in its list, so it said nothing.

A better experiment is hard to imagine: the same trick, the same summer, and clever people on both sides. **What made the difference was not whether people noticed it. It was whether it mattered.**

So we do not have to teach people to look at addresses. We have to build a door for which they do not have to. This is the subject of the section after the next one. But first, we need to know what the finger does there.

### A sheet of paper

There is a fifth answer, the oldest one: a list of codes on paper, each one good for one time. Nobody can read it from the other side of the world, and it needs no battery. For every day, it is a nuisance. For the day on which the phone lies in the river, it is the best that there is. We come back to it at the back door.

## [L3] What she is: fingers and faces

Ana lays her finger on the button, and a quarter of a second later, her phone is open. What has happened there? And why should our house believe it?

### How a sensor sees a finger

The skin of a finger has lines. Most of them run next to each other and tell us nothing. But here and there, a line ends, or it splits into two. These places are called **minutiae**, and as far as anybody knows, no two fingers in the world have them at the same places. A sensor finds a few dozen of them, and writes down three numbers for each: where it is, and into which direction the line runs there.

So a finger becomes a small map with points. On the first day, the phone looks at the finger again and again, until its map is complete. From then on, it compares each touch with this map. The touch only shows a piece of the finger, a little turned and pushed aside. So the phone tries every way to lay the touch onto the map, and counts how many points fit:

```rust
    pub fn compare(&self, touch: &[Point]) -> usize {
        let mut best = 0;
        for here in touch {
            for there in &self.points {
                if turned(there.way, here.way).abs() > TURNED {
                    continue;
                }
                let place = Move::between(*here, *there);
                let mut fit = 0;
                for (seen, point) in touch.iter().enumerate() {
                    if fit + touch.len() - seen <= best {
                        break; // this way cannot be the best one any more
                    }
                    fit += usize::from(self.fits(place.of(*point)));
                }
                best = best.max(fit);
            }
        }
        best
    }
```

There is no moment in it at which somebody says *yes, this is Ana*. There is only a number: so many points fit.

### A million strangers

How good is this number? We have built such a sensor as a small Rust program, without any package, and invented 10,000 fingers for it. (Real sensors see more than points. They are better than ours, but they work in the same way.) Each owner touches the sensor once, and after him come a hundred strangers:

```bash
cd finger && cargo run --release
```

```text
so many         its                   the owner has           strangers
   fit       owner  a stranger        to try again          who get in
     0            0           0          0.0 of 100              1 in 1
     1            0           3          0.0 of 100              1 in 1
     2            1       10476          0.0 of 100              1 in 1
     3            6      308662          0.0 of 100              1 in 1
     4           28      494799          0.1 of 100              1 in 1
     5           57      159391          0.3 of 100              1 in 5
     6          122       23959          0.9 of 100             1 in 37
     7          217        2463          2.1 of 100            1 in 369
     8          420         219          4.3 of 100           1 in 4049
     9          644          28          8.5 of 100          1 in 35714
    10          949           0         14.9 of 100                none
    11         1247           0         24.4 of 100                none
    12         1395           0         36.9 of 100                none
    13         1291           0         50.9 of 100                none
    14         1195           0         63.8 of 100                none
    15          984           0         75.7 of 100                none
```

Both of them have a hump. With a stranger, four points fit by accident. With the owner, it is about twelve. But the two humps touch each other, and somebody has to draw a line between them.

![With 8 points, too many strangers come in. With 9, too many owners stay outside. Two humps. With strangers, most touches have 3 to 5 points that fit, and 494,799 of a million have 4. With the owners, there are about 12. Two lines stand between the humps: if 8 points are enough, one stranger of 4,049 comes in, and if 9 are enough, 8.5 of 100 owners have to try again. Source: finger.out.](images/9-7-with-8-points-too-many-strangers-come.png)

*Two humps. With strangers, most touches have 3 to 5 points that fit, and 494,799 of a million have 4. With the owners, there are about 12. Two lines stand between the humps: if 8 points are enough, one stranger of 4,049 comes in, and if 9 are enough, 8.5 of 100 owners have to try again. Source: finger.out.*

Where? NIST wants two things from such a sensor: a stranger may get in at most once in 10,000 times, and the owner may have to try again in fewer than 5 of 100 cases. If we ask for 8 points, 4.3 of 100 owners have to try again. This is fine, but one of 4,049 strangers gets in. With 9 points, only one of 35,714 gets in, but now 8.5 of 100 owners have to try again. **There is no line that fulfils both.** Our sensor has failed, and no programmer can repair it with a better threshold. It needs better pictures.

This is how you should read every advertisement of this kind. *Only one of a million strangers* is no answer, as long as nobody tells you how often you will stand in front of your own door.

### A face

Face ID of an iPhone does not take a photograph. It throws thousands of invisible dots of light onto the face, and measures how they lie. So it sees the shape, and a printed picture does not help. Then it calculates a long row of numbers out of it, and compares this row with the one of the first day. In the end, there is a number again, and a threshold.

[Apple gives numbers](https://support.apple.com/guide/security/sec9479035f1/web) for both of its sensors: a random stranger opens Touch ID with a probability of less than 1 in 50,000, and Face ID with less than 1 in 1,000,000. The word *random* is important. For twins, for brothers and sisters, and for children, Apple itself says that [these numbers do not hold](https://support.apple.com/102381).

There is a small calculation in this document that is easy to miss. You can teach Touch ID five fingers. Then the number is no longer 1 in 50,000, but 1 in 10,000. Each finger is one more chance for a stranger. If you let in five people, five locks have to hold.

### Is this Ana, or who is this?

It gets really bad if we ask the other question. At the door of a large office, there is a sensor, and nobody says his name. *Who is this?* Now the stranger does not have one chance, but as many as there are people who work here:

```text
9 points are enough. We look for a stranger among so many people. He is one of them:
         1     0.003 of 100 times
        10     0.028 of 100 times
       100     0.280 of 100 times
      1000     2.761 of 100 times
     10000    24.422 of 100 times
    100000    93.919 of 100 times
```

One of 35,714 sounded wonderful. But in an office with 10,000 people, every fourth stranger is taken for somebody. So first let people say who they are, with a card or a name, and only then compare. Whoever searches in a list of millions always finds somebody who is similar.

### Not a secret

In 2008, the German minister of the interior, Wolfgang Schäuble, wanted fingerprints in every passport. So the Chaos Computer Club took his from a glass, and printed it 4,000 times, on a thin film that everybody could stick onto his own finger. It came [as a supplement in their magazine](http://www.ccc.de/updates/2008/schaubles-finger). Five years later, the first iPhone with a sensor came into the shops. It took the same club [less than two days](https://www.ccc.de/en/updates/2013/ccc-breaks-apple-touchid) to open one, with a fingerprint from a glass, a photograph and some wood glue.

And in 2015, an office of the American government had to say that somebody had stolen [the fingerprints of 5.6 million people](https://www.opm.gov/news/releases/2015/09/cyber-statement-923). A stolen password, you change on the same day. What do these people change?

So a finger is not a password that one cannot forget. It is the opposite: a name that one cannot change. NIST says it in one short sentence: “Biometric characteristics do not constitute secrets.” A house that sends pictures of fingers over the net, or keeps them in a table, has understood nothing.

### Is it alive?

Glue on a finger, a mask, a film on a second phone: a good sensor should notice this. So it looks whether something alive is in front of it. Does it have a depth? Does it move as a face moves? This is called **liveness detection**, or *presentation attack detection*. NIST demands it for faces, and recommends it for fingers. It does not accept a voice at all, and this is wise, because today, a program can imitate one.

But there is a trick that goes around all of this. The thief does not hold anything in front of the camera. He puts a film *in the place of* the camera, and the program believes that it sees somebody. So it makes a great difference where the sensor is. In a phone, it is connected with a small computer of its own, and nobody can push anything in between. If a page on the net says *please look into your camera*, the pictures come from a computer that may belong to the thief. Then a face proves very little.

### What is it good for, then?

For something small and very useful. The finger never leaves the phone. It opens a drawer *in* the phone, and in this drawer lies the key:

![The finger never leaves the phone. Only a signature and one mark do. Ana’s phone as a large box. In it, the sensor sees a finger and passes it on to a small computer of its own, in which the map of her finger and the key for Rides lie. Only one line leaves the phone: a signature, and one mark which says that the phone has seen its owner. The picture, the number of points and the secret half of the key never leave it.](images/9-8-the-finger-never-leaves-the-phone-only.png)

*Ana’s phone as a large box. In it, the sensor sees a finger and passes it on to a small computer of its own, in which the map of her finger and the key for Rides lie. Only one line leaves the phone: a signature, and one mark which says that the phone has seen its owner. The picture, the number of points and the secret half of the key never leave it.*

The sensor is connected with a small computer of its own inside the phone, and not even the operating system can look into it. There lies the map of her finger, and there the comparison happens. If enough points fit, the key signs the question of our house. The house gets a signature, and with it one single mark: *I have seen my owner*. It does not get a finger, and not even the number of points.

Now look what a thief needs. The finger alone is worth nothing to him, because he does not have the phone. The phone alone is worth nothing to him, because he does not have the finger. After five wrong tries, the phone asks for its number, and there, he has to wait longer after every mistake. He has to come close to Ana, twice, for one single account. A thief who sits on the other side of the world and wants a thousand accounts has nothing in his hands at all.

This is why it does not matter so much that a sensor makes mistakes. One in 50,000 would be a terrible password. But it is an excellent second lock on a drawer that a thief first has to steal.

***How do we know who is standing at the door?*** Not because of the finger. We know it because of the key. The finger only says that the key is in the right hands.

## [L3] A key for one house: passkeys

Now we put everything together: a secret that never leaves the phone, a finger that opens the drawer, and a door that nobody can imitate. The standard for this is called [Web Authentication](https://www.w3.org/TR/webauthn-3/), or WebAuthn. Its third edition has been finished since August 2026, and every browser and every phone speaks it. For people, it has a shorter name: **passkeys**.

The idea fits into three sentences. For every house, the phone makes a new pair of keys. The house gets the public one, and the phone keeps the secret one. From then on, the house asks a question, and the phone signs it.

It is so simple that we build the house ourselves, and the phone as well. The curve comes from chapter [4.9](../part-04-how-software-works/09-cryptography-and-https.md), and we need no package at all.

### Who writes what?

The clever part is not the signature. It is the question of who is allowed to write down what. Three of them work together, and each one writes only what it has seen with its own eyes:

- The **house** rolls 32 random bytes. This is the question. Nobody has ever seen it before.
- The **browser** writes a note: which question is this, and **on which page are we standing**? The page itself cannot write this, and it cannot change it.
- The **phone** writes a slip of 37 bytes. On it stands for which house this key is, whether somebody has touched the phone, and whether the phone has recognised its owner.

Then the phone signs both, the slip and the note. This is the slip:

```python
class Slip(NamedTuple):
    """What the phone itself writes down (authenticator data): 37 bytes, and sometimes more."""

    house: bytes  # the fingerprint of the name of the house (rpIdHash)
    marks: int  # eight answers, each of them yes or no (flags)
    used: int  # how often has this key been used? Many phones always say 0 (signCount)
    more: bytes  # only the first time: the new key
```

The marks are eight bits, and each of them answers one question:

```python
TOUCHED = 1  # somebody was there (UP)
KNOWN = 4  # the phone has seen its owner: a finger, a face or a number (UV)
MAY_TRAVEL = 8  # this key can be copied to the other devices of its owner (BE)
HAS_TRAVELLED = 16  # and this has happened (BS)
NEW_KEY = 64  # behind the slip follows a new key (AT)
```

![Each of the three writes down only what it has seen itself. Three boxes in a row. The house writes a question of 32 random bytes. The browser writes a note with this question and the page on which we stand. The phone writes a slip: for which house it is, and that it has seen its owner. Then it signs both, and this letter goes back to the house, which looks at nine things.](images/9-9-each-of-the-three-writes-down-only.png)

*Three boxes in a row. The house writes a question of 32 random bytes. The browser writes a note with this question and the page on which we stand. The phone writes a slip: for which house it is, and that it has seen its owner. Then it signs both, and this letter goes back to the house, which looks at nine things.*

### What the house looks at

When the letter comes back, the house looks at six things, whether somebody brings a new key or shows an old one:

```python
    def looks(self, kind: str, letter: Letter, slip: Slip) -> dict[str, bool]:
        """These six have to be right, whether somebody brings a new key or shows an old one."""
        said = json.loads(letter.browser)
        # Every question only once, whether the answer is right or wrong.
        good_until = self.questions.pop(said["challenge"], 0.0)
        return {
            "the kind": said["type"] == f"webauthn.{kind}",
            "the question": time.monotonic() < good_until,
            "the door": said["origin"] == self.door and not said.get("crossOrigin"),
            "the house": slip.house == sha256(self.name.encode()).digest(),
            "the finger": slip.says(TOUCHED) and slip.says(KNOWN),
            "the travels": slip.says(MAY_TRAVEL) or not slip.says(HAS_TRAVELLED),
        }
```

And if it is an old key, three more things come after that: is the signature right, is it still the same key, and has its counter gone on? Each of these looks is one line. But is each of them really necessary? We have tried it out. `mistakes.py` writes ten wrong letters. The house refuses all of them, and says at which look they have failed. Then we take away exactly this look:

```text
somebody shows                  the house looks at    and if it forgets this look
the right one                   come in, Ana
a letter for a new key          the kind              come in, Ana
the same letter again           the question          come in, Ana
from a forgotten page           the door              come in, Ana
a key of another house          the house             come in, Ana
her key ring in the street      the finger            come in, Ana
a slip that cannot be           the travels           come in, Ana
signed with his own key         the signature         come in, Ana
a key that has changed          the same key          come in, Ana
a copy of her key ring          the count             come in, Ana
a key that nobody knows         the key               the key
```

Nine times out of ten, the thief is in. There is no look that we could save. In the tenth line, the house does not know the key at all, and there is nothing that one could forget. This is a good way to read any protocol: for every rule, there is a thief for whom it was made.

### A real Chrome at a false door

Our house by hand stands on two legs that we have built ourselves. Does it understand the real world? `visit.py` opens a real Chrome in front of it. Only the phone is played by Chrome, and we tell it whether it sees the right finger. First, Ana goes to the right door. Then she goes to a false one, `rides-help.localhost`. It looks exactly the same, and behind it stands a thief who passes on everything that he gets:

```text
At the door of rides.localhost
    Ana makes a key                                           welcome, Ana
    she comes back, and shows it                              come in, Ana
    somebody else holds her phone                             Chrome says NotAllowedError
At the door of rides-help.localhost, which looks exactly the same
    it asks for her key of rides.localhost                    Chrome says SecurityError
    it asks for a key of its own                              Chrome says NotAllowedError
    it even talks her into making one                         the house says no: the door
    now it asks for this one, and passes it on                the house says no: the door

A new key: a slip of 164 bytes. An old one: 37 bytes,
a signature of 72 bytes, and this note of the browser:
    {"type":"webauthn.get", "challenge":"gN3k...", "origin":"http://rides.localhost:PORT", "crossOrigin":false, "other_keys_can_be_added_here":"do not compare clientDataJSON against a template. See https://goo.gl/yabPex"}
    the marks on the slip: 00011101
```

The thief tries it in four ways, and each time, somebody else stops him. If he asks for her key of our house, the *browser* says no: this page does not belong to `rides.localhost`. If he asks for a key of his own house, the *phone* says no, because there is none. If he talks her into making one, he has a key for `rides-help.localhost`, and our *house* says no, because this is not the door that it knows. Ana has done everything wrong that she could do wrong. **Nothing has happened, and she did not have to notice anything.**

This is the difference between a passkey and everything else in this chapter. With a code, Ana checks the door, and she is tired. Here, the browser checks it, and it is never tired.

The strange words at the end of the note come from Chrome itself. It adds them now and then, so that no house compares the note with a pattern, sign by sign. One has to read it.

### Where does the key live?

At the beginning, such a key could never leave its device. This was as safe as it could be, and hardly anybody used it. Who wants to go to a hundred houses with a new phone and make a hundred new keys?

So the companies changed it. Today, most passkeys **travel**: the phone copies them to the other devices of its owner, over the account at Apple, Google or a password manager, and they are encrypted on their way. Two of the marks say it. `00011101` in the last line above means: somebody was there, the phone has recognised its owner, this key may travel, and it has already travelled. A new phone knows all keys at once. But now the door of our house also depends on the door of this account. For Ana’s umbrella, this is exactly right. For somebody who can move a million, one takes a key that never travels, a small one for the key ring. The house sees the difference, and it can ask for one or the other.

Two more things that people ask:

- *I sit at a strange computer, and my key is in my phone.* The computer shows a square picture, and she photographs it. Then the two devices look for each other by radio, over a few metres. Only this makes it safe: a thief on the other side of the world can show her his picture as well, but he is not near enough.
- *What does the phone do with a key that the house has forgotten?* It goes on offering it, and Ana does not understand why it fails. We fell over this ourselves in a test. Browsers have a way for the house to say it (`signalUnknownCredential`), and a good house uses it.

### Does it work?

In October 2026, the companies behind the standard published [numbers from 15 large services](https://www.corbado.com/blog/passkey-index-2026-enrollment-vs-usage). 36 of 100 successful sign-ins happened with a passkey, after 26 in the year before. And of 100 tries with a passkey, 93 succeeded. With passwords and older second proofs, it was 78. This is rare in our profession: the safer way is also the one with which fewer people give up.

***Who is standing at the door, and how do we know it?*** Somebody who holds Ana’s key in his hand, at this moment, in front of our own door, and whose finger her phone knows. For a door on the net, we do not have a better answer.

## [L3] What the house remembers: badges and cookies

On October 16, 1906, a captain of the Prussian guard stopped a few soldiers on a street in Berlin, and told them to come along. They went by train to the town of Köpenick, and marched to the town hall. The captain arrested the mayor, and took the cash box with him: 3,557.45 marks. The mayor asked him, very politely, for his papers. *Meine Legitimation sind meine Soldaten*, said the captain: my soldiers are my papers. So [a reporter wrote it down in the court](https://de.wikisource.org/wiki/Der_falsche_Hauptmann_von_K%C3%B6penick,_Wilhelm_Voigt).

He was a shoemaker. He had come out of prison a few months before, and had bought the uniform piece by piece in second-hand shops.

Nobody in Köpenick had made a mistake. A uniform means *captain*, and a captain, one obeys. But a uniform does not know who is inside it. In our language, there is a word for such things: a **bearer token**. Whoever bears it, is it. Our badge is one, too. After the best sign-in of the world, Ana gets a word, and from this moment on, this word is Ana. A thief who has it does not have to care about her finger any more.

We cannot change this, because nobody wants to show his finger for every click. But we can make this uniform very hard to get.

### A word that nobody can guess, and nobody can read

The first rule: the word comes from the dice, and from nothing else. No number that goes up, no name, no clock. 32 random bytes are 256 bits, and as we have calculated above, nobody ever guesses them:

```rust
pub(crate) fn word() -> String {
    let mut bytes = [0; 32];
    getrandom::fill(&mut bytes).expect("the operating system gives us random numbers");
    letters(&bytes)
}
```

The second rule: our own table does not know it. We only keep its hash. If somebody steals this table, he can see that there are badges, and he cannot wear a single one:

```rust
/// A badge has 256 random bits. So a quick hash is enough: nobody has a list of such words.
pub(crate) fn seal_of(word: &str) -> Seal {
    Sha256::digest(word).into()
}
```

Did we not say that SHA-256 is much too fast? For passwords, yes, because there, a thief has a list of probable words. Nobody has a list of probable badges. So here, fast is right.

Our badges begin with `rides_`. This is not for us. There are programs that read all public code in the world, and look for secrets that somebody has forgotten in it. With a beginning that they know, they can find ours, too.

### It gets old

A badge that is good for ever is stolen for ever. So it has two ends. One of them comes in any case. The other one comes if nobody has used it for a while:

```rust
const fn good_for(role: Role) -> (u64, u64) {
    match role {
        Role::Guest => (30 * 24 * HOUR, 30 * 24 * HOUR), // she looks for one umbrella a year
        Role::Reception | Role::Manager => (12 * HOUR, HOUR), // one shift, at a desk where many people pass
        Role::Courier => (14 * HOUR, 2 * HOUR),
        Role::Program => (HOUR, HOUR), // it can come back at any time, and nobody has to tap anything
    }
}
```

Where do these numbers come from? From the question of what somebody can do with it, and of how annoying it is to come back. Ana looks for an umbrella, on her own phone. If she had to sign in each time, she would not do it at all. Teresa can invite people, on a computer in a room through which everybody walks. An hour without a click, and it is over. For a middle level, NIST also asks for at most 24 hours in all, and one hour without a click.

There are three moments at which a badge dies earlier:

- **She goes home.** Then we delete the row. It is not enough to delete the word in her phone. Whoever has copied it does not notice that.
- **She goes home everywhere.** Her phone lies in the river, and she wants to be sure that nobody is inside in her name.
- **She has proved something new.** Whenever somebody signs in, there is a *new* word, and the old one is gone. Otherwise, a thief could slip a word of his own into her pocket before, and wait until it becomes valuable. This is called **session fixation**.

![Only her phone has the word. Our table has nothing that a thief could use. The word of a badge lies only in her phone. It goes to our own desk, where a note says for ten minutes whose badge it is, and from there, only its SHA-256 goes to our table. When she goes home, the bell rings in every house. Below, a line of time: a manager is outside one hour after the last click, and after 12 hours in any case.](images/9-10-only-her-phone-has-the-word-our.png)

*The word of a badge lies only in her phone. It goes to our own desk, where a note says for ten minutes whose badge it is, and from there, only its SHA-256 goes to our table. When she goes home, the bell rings in every house. Below, a line of time: a manager is outside one hour after the last click, and after 12 hours in any case.*

### A cookie, if it is a browser

Our app keeps the badge in the drawer that the phone has for such things, and sends it in the field `Authorization`. A web page has no such drawer. If a script can read the badge, every script can read it, also one that a thief has brought into our page (chapter 6.10). So a browser gets it as a **cookie**, and no script ever sees it:

```rust
pub(crate) fn cookie(badge: &str, seconds: u64) -> [(HeaderName, String); 1] {
    let words = "Path=/; Secure; HttpOnly; SameSite=Lax";
    [(SET_COOKIE, format!("{NAME}={badge}; Max-Age={seconds}; {words}"))]
}
```

Each of these words closes one hole, and you know them from chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md). `HttpOnly`: no script can read it. `Secure`: it never goes over an open line. `SameSite=Lax`: it does not come along if a page of somebody else sends us a form. And a name that begins with `__Host-` is a promise of the browser: only this very house has set the cookie, and not a page next to it.

A cookie has one weakness that a field does not have. The browser sends it by itself, no matter who has written the letter. So if a page of a thief sends a form to our house, it carries Ana’s cookie. This is **cross-site request forgery** (CSRF). `SameSite` stops most of it. For the rest, we look at the field `Origin`, in which the browser writes from which page a letter comes:

```rust
pub async fn only_from_our_own_pages(
    State(porter): State<Arc<Porter>>,
    mut letter: Request,
    next: Next,
) -> Response {
    let headers = letter.headers();
    let ours =
        headers.get(ORIGIN).map(|origin| origin.as_bytes() == porter.site().origin.as_bytes());
    let cookie = badge(headers).filter(|_| !headers.contains_key(AUTHORIZATION)).map(str::to_owned);
    let changes = !letter.method().is_safe();
    // `Some(false)` is a page of somebody else. `None` is no page at all, and then nobody may send us
    // a cookie either.
    if changes && (ours == Some(false) || (cookie.is_some() && ours.is_none())) {
        return Sorry::NotFromThere.into_response();
    }
    if ours == Some(true) {
        letter.extensions_mut().insert(Browser);
    }
    if let Some(badge) =
        cookie.and_then(|badge| HeaderValue::try_from(format!("Bearer {badge}")).ok())
    {
        letter.headers_mut().insert(AUTHORIZATION, badge);
    }
    next.run(letter).await
}
```

### A badge in a file

In October 2023, some customers of Okta had a problem with a web page. Okta builds doors for other companies, thousands of them. The help desk asked the customers for a recording of everything that their browser had sent, a so-called HAR file. They sent it. In such a file stands every field of every letter, and so the badge stands in it as well. Then somebody broke into the help desk, and took [the files of 134 customers](https://sec.okta.com/articles/2023/11/unauthorized-access-oktas-support-case-management-system-root-cause/). With the badges in them, he walked into five companies, without any password and without any second proof.

One of these five was Cloudflare. It was the same Cloudflare whose keys had stopped the false door so beautifully the year before. The key protects the moment at which you come in. After that, a word is a word.

So the badge belongs in the same drawer as a password. It must not get into a log, not into an address, not into a file for the help desk, and not into a program for statistics. In our code, `Badge` has no way to print itself:

```rust
impl std::fmt::Debug for Badge {
    /// A badge must not get into a log.
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "a badge for {:?}", self.good_for)
    }
}
```

There are ideas for a better uniform, one that only fits a single body: the browser also gets a key, and signs with it that the badge is still in the same device. For programs, there is [a standard](https://www.rfc-editor.org/rfc/rfc9449) for it already, and for browsers, [a draft](https://w3c.github.io/webappsec-dbsc/). As long as not everybody has it, short times are the best that we can do.

***How do we know who is standing at the door?*** From the second click on, only because he has a word. We should never forget how little this is.

## [L4] The porter of Rides

Until today, our house had a table with a column for the badge, and in it stood the word itself. Now a **porter** comes, a crate of his own. He knows five ways to come in, and all of them end in the same line of code, with a new badge.

What happens to everything that we have built in the last chapters? Nearly nothing. The office, the counter and both doors for programs have always asked one single question: *whose badge is this?* The shelf has answered it. Now it passes this question on to the porter, and nobody upstairs notices it.

### The old words move out

Nuno’s program still sends `hotel-harbour`. If we refuse it tonight, tomorrow morning no hotel in the town can work with us. So the old words are good for thirty days more. But from this moment on, only their seals stand in our tables:

```sql
INSERT INTO badges (seal, program, guest, proof, until, idle)
    SELECT sha256(convert_to(badge, 'UTF8')), 'old-' || guest, guest, 'word',
           now() + interval '30 days', interval '30 days'
    FROM guests;
UPDATE guests SET badge = 'gone-' || guest;
```

Nobody had to do anything for it. And a badge of this kind carries a remark with it, how we know who it is: by a *word*. Whoever comes with a word can still see the lost things. He cannot invite people, and he cannot make a key. After thirty days, it is over.

### Six digits, and only one winner

A guest types in her number, and we send her digits. They lie in Redis, because the answer may come to another house than the question. And now somebody sends fifty different numbers at the same moment. If we first look, then count, and then compare, all fifty are looking before the first one has counted. So looking and counting have to be one single step. Redis can do this: it runs a small script, and nobody else gets a turn in between.

```rust
const GUESS: &str = "
    local seal = redis.call('HGET', KEYS[1], 'seal')
    if not seal then return 0 end
    if seal == ARGV[1] then return redis.call('DEL', KEYS[1]) end
    if redis.call('HINCRBY', KEYS[1], 'wrong', 1) >= 5 then redis.call('DEL', KEYS[1]) end
    return 0";
```

If the digits are right, the slip is gone in the same step. A hundred people with the same right digits: exactly one of them comes in. A test sends fifty at once, and counts.

`seal` is not a hash of the digits. There are only a million of them, and a thief who has read our board would find them in less than a second. So we stir them with the pepper and with the number of her phone.

And this is how they are sent. Read it as a thief would read it. What does he learn if he types in a number that is not his own?

```rust
    pub async fn send_digits(&self, phone: &Phone) -> Result<(), No> {
        if self.slips.count(&format!("door:messages:{}", phone.0), DAY).await? > MESSAGES {
            return Ok(());
        }
        let digits = six_digits();
        let seal = self.seal_of_digits(phone, &digits);
        self.slips.riddle(&format!("door:digits:{}", phone.0), &seal, GOOD).await?;
        let words = message(&self.site.name, &digits);
        self.post.send(phone, &words);
        Ok(())
    }
```

Nothing. Whether we know this number or not, whether it is the tenth message today or the eleventh: the answer is the same. A house that says *this number is unknown* has given away its list of guests. For a new number, there is no special way either. If somebody reads the digits correctly and we do not know her, she is simply a new guest.

### A key

For passkeys, we take a library, [`webauthn-rs`](https://docs.rs/webauthn-rs), and not our own code from above. Why? Ours was made for one kind of key and for reading. The real world has many kinds, old browsers, and strange phones. And a mistake here is one that nobody notices. So we have built it by hand to understand it, and we use one that hundreds of people look at.

But a library never does everything. What is left for us?

```rust
    pub async fn with_key(&self, name: &str, signed: &PublicKeyCredential) -> Result<Badge, No> {
        // Out of the drawer, before we look at anything. So every question has one single answer.
        let state: DiscoverableAuthentication =
            self.take(&format!("door:question:{name}")).await?.ok_or(No::Stranger)?;
        let (handle, key) =
            self.keys.identify_discoverable_authentication(signed).map_err(|_| No::Stranger)?;
        let whose = "SELECT person, half FROM keys JOIN people USING (person)
            WHERE keys.name = $1 AND handle = $2::uuid";
        let found: Option<(i32, Json<Passkey>)> =
            query_as(whose).bind(key).bind(handle.to_string()).fetch_optional(&self.lines).await?;
        let (person, Json(mut half)) = found.ok_or(No::Stranger)?;
        // Our question, our house, the right door, a finger, a good signature, and no copy of her key:
        // all looks of this chapter are in this line.
        let done = match self.keys.finish_discoverable_authentication_v2(signed, state, &half) {
            Ok(done) => done,
            Err(why) => {
                let why = format!("{why:?}");
                self.write_down(Some(person), None, "a key was refused", &why).await?;
                return Err(No::Stranger);
            }
        };
        half.update_credential(&done);
        let used = "UPDATE keys SET used = now(), half = $2 WHERE name = $1";
        query(used).bind(key).bind(Json(half)).execute(&self.lines).await?;
        // The right one is here. So whoever is on the long way to a new key is somebody else.
        query("DELETE FROM waits WHERE person = $1").bind(person).execute(&self.lines).await?;
        self.come_in(&Holder::Person(person), Proof::Key).await
    }
```

Look at the first two lines. The question that we have asked lies in Redis, and we take it out *before* we look at anything. So for every question, there is exactly one answer, whether it is right or wrong. The library cannot do this for us, because it does not know where our questions lie. It is even a little afraid of us: to be allowed to store them at all, we have to switch on a feature that is called `danger-allow-state-serialisation`. The danger is real. Some houses give this piece to the browser, to keep it for them. Then the thief decides which question he answers.

And look at the end. After every success, the key is stored again, because it carries a counter. If this counter ever goes backwards, there are two keys of the same kind. The library notices it, and it stands in our journal.

### Whose badge is this?

This question comes with every single letter, so it has to be fast. We have notes on our own desk, as in chapter [6.8](08-caching.md). And if there is no note, one question to the database is enough:

```rust
const WHO: &str = "
    UPDATE badges SET seen = now()
    WHERE seal = $1 AND until > now() AND seen + idle > now()
    RETURNING person, program, guest, proof, proved, until,
        (SELECT role FROM belongs WHERE (belongs.person, belongs.guest) = (badges.person, badges.guest)),
        (SELECT metres FROM guests WHERE guests.guest = badges.guest),
        (SELECT courier FROM people WHERE people.person = badges.person)";
```

It changes a row, although we only want to read. This is on purpose. With *seen*, we know when somebody was here for the last time, and without this, the hour without a click would not work. Because of the notes, it happens at most once in ten minutes for each badge.

```rust
    pub async fn who(&self, badge: &str) -> Result<Option<Visitor>, Fault> {
        let seal = seal_of(badge);
        if let Some(visitor) = self.notes.get(&seal) {
            return Ok((SystemTime::now() < visitor.until).then_some(visitor));
        }
        let heard = self.notes.heard();
        let row: Option<Row> = query_as(WHO).bind(&seal[..]).fetch_optional(&self.lines).await?;
        let visitor = row.and_then(visitor);
        if let Some(visitor) = &visitor {
            self.notes.keep(heard, seal, visitor.clone());
        }
        Ok(visitor)
    }
```

The role stands nowhere on the badge. The question looks it up in the table `belongs`, each time. If Teresa dismisses somebody, this row is gone, and with it everything that he could do. The table rings its bell, and all houses wipe their notes. In our test, a colleague stands in another house when she is dismissed. A few milliseconds later, she is outside.

### Come in with your own finger

You can try all of this on your own computer. This opens the whole house, with its database and its Redis:

```bash
uv run --frozen ../ch6_8/board.py env PYTHONPATH=../ch6_6:../ch6_4 python come_in.py
```

It shows you an address that ends with `/door`. Open it in your browser, and type in any number of a phone. The message with the digits appears on your screen, because we have no contract with a telephone company. Then make a key. Your computer will ask for your finger, your face or your number. Go home, and come back with the first button.

If you add the word `chrome`, a Chrome without a screen does the same, and we watch it:

```text
Who am I?                               nobody
Please send me digits                   {}
Here they are                           {"good_for": 2592000}
Which cookies does the page see?        [""]
Please make a key                       guest, digits, 1 key(s)
I go home                               {}
Who am I?                               nobody
I come back, and show my finger         guest, key, 1 key(s)
Somebody else has my phone              NotAllowedError
```

The page asks for all cookies that it can see, and gets an empty text. And when somebody else holds the phone, the browser says no before our house has heard anything.

### Do the two understand each other?

Our phone from the last section is written in Python, by hand. The library in the house is written in Rust, by people who know nothing about us. Both of them have only read the same standard. In the 40 tests of `test_porter.py`, the first one stands at the door of the second one, and they understand each other. This is worth more than a thousand tests in which our own code agrees with our own code.

The 30 tests of the chapters [6.4](04-rest-and-grpc-apis-in-rust.md) and [6.6](06-data-access-in-rust.md) look at the new house as well. They still show the badge `hotel-harbour`, and they do not notice that somebody has given them a porter.

***How do we know who is standing at the door?*** From now on, every badge can answer this. It knows who it is, how we have found it out, and when.

## [L4] A letter with a seal

Nuno’s program has no finger, and it cannot read a message. How does it come in? It has something else: it can keep a key, and it never forgets anything. Teresa gives us the public half of this key once. From then on, the program writes a letter, puts a seal on it, and gets a badge for one hour.

For such letters, there is a form that everybody uses, the **JSON Web Token** ([RFC 7519](https://www.rfc-editor.org/rfc/rfc7519)), or **JWT**. You will meet it everywhere. So we write one by hand:

```text
Everybody can read it:

head   eyJhbGciOiJFUzI1NiIsImtp... {"alg":"ES256","kid":"h1","typ":"rides-door+jwt"}
words  eyJpc3MiOiJob3RlbC1oYXJi... {"iss":"hotel-harbour","aud":"https://rides.example","exp":1798822860,"jti":"7Qm2"}
seal   -3V-RujfULEAXlAAnNqE4Cin... 64 bytes

265 letters in all
```

Three parts, with two dots between them. The first one says with what kind of seal the letter comes, and with which key. The second one is what it says: who has written it (`iss`), for whom (`aud`), until when it is good (`exp`), and a number that never comes twice (`jti`). The third part is the seal over the first two.

It looks like a secret, but it is none. It is only written in letters that fit everywhere. **Everybody can read a JWT.** Only nobody can change it.

![Three parts that everybody can read, and eight looks before we believe them. The three parts of a letter: the head with the kind of seal and the name of the key, then what it says, and then the seal over both. Below them stand the eight looks: three at the head, four at what it says, and one at the seal.](images/9-11-three-parts-that-everybody-can-read-and.png)

*The three parts of a letter: the head with the kind of seal and the name of the key, then what it says, and then the seal over both. Below them stand the eight looks: three at the head, four at what it says, and one at the seal.*

### Ten letters and one reader

This is the whole magic: whoever knows the public half of the key can check the letter, without asking anybody. And this is the whole danger, too. The letter comes from a stranger. Everything that stands in it is something that a stranger says, also the first part. The reader has to look at everything himself, and he must not let the letter tell him how to look.

`sealed.py` has a careful reader, and ten letters for him:

```text
somebody shows                the house looks at    and if it forgets this look
the right one                 come in, hotel-harbour
without any seal              the kind of seal      come in, hotel-harbour
sealed with our public key    the kind of seal      come in, hotel-harbour
with his own key in it        the key               come in, hotel-harbour
with other words              the seal              come in, hotel-harbour
from the other hotel          the writer            come in, hotel-harbour
for another house             the reader            come in, hotel-harbour
from last month               the clock             come in, hotel-harbour
a letter of another kind      the kind of letter    come in, hotel-harbour
the same letter again         only once             come in, hotel-harbour
```

Two of these mistakes have really happened in libraries that everybody used. In 2015, somebody [looked at them](https://auth0.com/blog/critical-vulnerabilities-in-json-web-token-libraries/) and wrote letters whose first part said: `"alg": "none"`, this letter has no seal. Several libraries read this, nodded, and let it pass. Others knew two kinds of seals, one with a shared secret and one with a pair of keys. The thief took the *public* key, which everybody can see, used it as if it were a shared secret, and wrote `HS256` above it. The library read `HS256`, took the only key that it had, and everything fitted.

Both times, the reader had asked the letter how it wants to be read. This is as if a guard asked a visitor which papers he likes to have checked. There is a [list of such rules](https://www.rfc-editor.org/rfc/rfc8725) today, and it begins with this one: the house says which seal it takes, and nobody else.

In our porter, a library checks the seal. We tell it what we want, and for the last look, it needs us:

```rust
    pub async fn with_letter(&self, letter: &str) -> Result<Badge, No> {
        // We may read the head before we have looked at the seal. But we only take one thing out of it:
        // the name of the key. The key itself, and to whom it belongs, stands in our own table.
        let head = decode_header(letter).map_err(|_| No::Stranger)?;
        let whose = "SELECT program, half FROM programs WHERE key = $1";
        let key: Option<(String, Json<Jwk>)> =
            query_as(whose).bind(head.kid).fetch_optional(&self.lines).await?;
        let (program, Json(half)) = key.ok_or(No::Stranger)?;
        let key = DecodingKey::from_jwk(&half).map_err(|_| No::Stranger)?;

        let mut looks = Validation::new(Algorithm::ES256); // and never what the letter says
        looks.set_required_spec_claims(&["exp", "iss", "aud"]);
        looks.set_issuer(&[&program]);
        looks.set_audience(&[&self.site.origin]);
        looks.leeway = WRONG;
        let says = decode::<Says>(letter, &key, &looks).map_err(|_| No::Stranger)?;

        let now = SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |time| time.as_secs());
        if head.typ.as_deref() != Some(KIND) || says.claims.exp > now + GOOD + WRONG {
            return Err(No::Stranger);
        }
        // And now the look that no library can do for us: have we seen this one before?
        let seen = format!("door:letter:{program}:{}", says.claims.jti);
        if !self.slips.put(&seen, "seen", Duration::from_secs(GOOD + 2 * WRONG)).await? {
            return Err(No::Stranger);
        }
        self.come_in(&Holder::Program(program), Proof::Key).await
    }
```

`HS256` does not occur in this function, and neither does the word that the letter says about its own seal. The kind of the letter (`typ`) is a word of our own. So nobody can take a receipt that Teresa’s program has signed for some other reason, and open our door with it. And the number `jti` lies in Redis for six minutes. If the same letter comes again, there is already one.

The ten letters of the Python program come to the real house in a test as well. Nine of them stay outside.

### Why not a letter for everybody?

If letters are so practical, why does not every guest get one, instead of a badge? Many houses do this. Then we would never have to ask the database whose badge it is, and this must be much faster.

Must it? We measured how long one look takes:

```text
                                                    one look    if we take the badge back
a badge, and a note on our own desk                   0.3 µs    gone when the bell has rung
a badge, and a note on the board (Redis)             70.4 µs    gone at once
a badge, and our table (PostgreSQL)                 612.1 µs    gone at once
a letter with a seal, and a shared secret             1.1 µs    good until its end
a letter with a seal, and a pair of keys            180.0 µs    good until its end
```

![A letter with a pair of keys takes longer than a question to Redis. Bars on a scale where each line means ten times as long. A note on our desk takes 0.3 millionths of a second, a letter with a shared secret 1.1, Redis 70.4, a letter with a pair of keys 180.0, and our table 612.1. We can take back a badge in all three cases, and neither of the letters. Source: price.out.](images/9-12-a-letter-with-a-pair-of-keys.png)

*Bars on a scale where each line means ten times as long. A note on our desk takes 0.3 millionths of a second, a letter with a shared secret 1.1, Redis 70.4, a letter with a pair of keys 180.0, and our table 612.1. We can take back a badge in all three cases, and neither of the letters. Source: price.out.*

A letter with a pair of keys takes longer than a question to Redis, and six hundred times as long as a note on our own desk. A curve needs a lot of arithmetic. Only the shared secret is fast, but whoever can check it can also write it.

And there is the last column. A badge, we can take back. A letter that is on its way is good until its end, whatever happens. She has gone home, her phone lies in the river, Teresa has dismissed her: the letter does not know it. Some houses then make a list of letters that are no longer good, and look into it each time. This is the question to the database again that they wanted to avoid.

So letters have their place where asking is not possible, or where nobody wants to be asked:

- between houses that belong to different people, such as Nuno’s program and us,
- if one house vouches for somebody in front of many others, as in the next section,
- for a few minutes, and only for one reader.

And for people who come back again and again to the same house, there is nothing better than a random word and a table. It is old, it is boring, and it can forget.

### What else can a program show?

You will also meet three other ways for programs:

- **An API key.** This is a password for a program. It is simple, and it has all the weak points of a password: it goes over the net each time, it lies in files, and nobody ever changes it. If you have to give one away, make it random, keep only its hash, give it an end, and let it do as little as possible.
- **A certificate on both sides** (*mTLS*). In chapter [4.9](../part-04-how-software-works/09-cryptography-and-https.md), only the house has shown a certificate. Here, the program has one, too, and proves who it is while the line is being opened. This is strong. But somebody has to hand out the certificates, and to renew them in time.
- **The platform vouches for it** (*workload identity*). In a large cloud, nobody has to put a secret into a program at all. The platform knows which program it has started, and gives it a letter with a seal that is good for a few minutes. What nobody has written down, nobody can lose.

***How do we know it?*** For a letter: because the seal fits, and because we have looked at seven other things as well. If one of them is missing, the best seal in the world does not help.

## [L4] One house vouches for another

Marta works in the office of Rides. She needs our desk for the drivers, the page for the holidays, and a dozen other things. If every one of them had a door of its own, she would have a dozen keys. And on the day on which she leaves the company, somebody would have to remember all twelve.

So the company has one house that knows its people. Let us call it the **office**. Our desk sends Marta there, the office says who she is, and she comes back. This is **single sign-on**. You know it from other pages as well: *continue with Google*, *sign in with Apple*.

There is a second wish that sounds different and is solved in the same way. A travel agency has a program that shows a hotel all its business on one page. It wants to see the rides that Teresa has booked with us. What should she do? Ten years ago, she would have typed her password for Rides into the page of the agency. Then the agency *is* Teresa, for everything and for ever. What she really wants to say is: this program may see my rides, nothing else, until I change my mind.

The first wish is about who somebody is. The second one is about what a program may do. For the second one, there is [**OAuth 2.0**](https://www.rfc-editor.org/rfc/rfc6749). For the first one, people have put a small layer on top of it, [**OpenID Connect**](https://openid.net/specs/openid-connect-core-1_0.html). Most of the confusion in this field comes from mixing up the two.

### The dance

Both of them use the same steps. `vouch.py` plays them by hand, with Marta’s browser, our desk and the office, and prints everything that they say to each other:

```text
1  Marta's browser -> desk      I want to come in
2  desk -> Marta's browser      Go to https://accounts.example/authorize
        response_type = code
        client_id = desk
        redirect_uri = https://desk.rides.example/back
        scope = openid
        state = kCnyjHzxIL...
        nonce = Rh8H0ZvUEl...
        code_challenge = I5LESGVJFh...
        code_challenge_method = S256
3  office -> Marta's browser    I know you, Marta. Go to https://desk.rides.example/back
        code = sN2cgPWWN4...
        state = kCnyjHzxIL...
        iss = https://accounts.example
4  Marta's browser -> desk      Here I am again
5  desk -> office               the code, and the answer to the riddle
6  office -> desk               a letter with a seal
        iss = https://accounts.example
        sub = marta
        aud = desk
        nonce = Rh8H0ZvUEl...
        iat = 1798822800
        exp = 1798826400
7  desk -> Marta's browser      Come in, marta
```

Why so complicated? Why does the office not simply say to the desk, *this is Marta*? Because the two houses do not talk about her at the same moment. In between stands her browser, and everything that goes through the browser can be seen, copied and changed. So the browser only carries a **code**, a slip of paper that is worth nothing alone. Then the desk goes to the office itself, on a line of its own, and changes the code for a letter with a seal.

![The browser only carries a slip. The two houses talk on a line of their own. Three lines for Marta’s browser, our desk and the office, and seven steps between them. Steps 1 to 4 and step 7 go through her browser. Only steps 5 and 6, the code with the answer and the letter with a seal, go directly from house to house. Source: vouch.out.](images/9-13-the-browser-only-carries-a-slip-the.png)

*Three lines for Marta’s browser, our desk and the office, and seven steps between them. Steps 1 to 4 and step 7 go through her browser. Only steps 5 and 6, the code with the answer and the letter with a seal, go directly from house to house. Source: vouch.out.*

Every strange word in this conversation is there because of one thief:

- **`redirect_uri`**: where shall Marta go afterwards? The office has a list of addresses for each house, and compares them *exactly*. If it only looked at the beginning, a thief would write `https://desk.rides.example.evil.example`, and the code would come to him.
- **`state`**: did this browser ask at all? The desk puts a random word into its pocket, as a cookie. If somebody comes back with another word, or without having asked, somebody has sent him.
- **`code_challenge`**: the riddle. The desk thinks of a random answer, and only shows its hash to the office. Whoever wants to change the code has to know the answer. So a stolen code is worth nothing. This is called **PKCE** ([RFC 7636](https://www.rfc-editor.org/rfc/rfc7636)), and one says *pixy*.
- **`nonce`**: the same idea for the letter. It has to carry the word that this browser has asked with.
- **The code** is good for one minute and for one time.
- **`iss`**: who has sent you? This is important if a desk believes more than one office.

The original standard is from 2012, and it allowed many more ways. Two of them were so dangerous that they are gone in the [new edition](https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/): one that wrote the ticket itself into the address, and one in which she typed her password into the page of somebody else. In the new edition, PKCE is there for everybody. If you find an explanation of OAuth with five different ways, it is old.

Do we really need all of these words at once? On L5, we let a thief try out all orders, and leave out one word after the other. One of the results surprised us.

### Three tickets, and who may read them

At the end of the dance, the desk can get three different things. They look alike, and many holes come from giving the wrong one to the wrong reader:

|  | Who reads it? | What does it say? | How long? |
| --- | --- | --- | --- |
| **ID token** | Only the desk that has asked | This was Marta, at ten past eight, and I tell it to *you* | Once, right after the dance |
| **Access token** | The house with the rides | Whoever carries this may see the rides of the hotel | Minutes, or an hour |
| **Refresh token** | Only the office | Please give me a new access token | Weeks, until she takes it back |

An access token is no proof of who somebody is. If a page thinks *this ticket opens Marta’s calendar, so this must be Marta*, then every other program to which Marta has ever given such a ticket can walk in there as Marta. For *who*, there is the ID token, and its first look is `aud`: is this letter for me?

What a ticket may do stands in its **scope**: `rides:read`, and not `rides:write`. Give as little as you can, and for as short as you can.

### Seven hundred houses

How important this is could be seen in August 2025. A company called Salesloft had a chat program for web pages, and hundreds of companies had connected it with their customer data at Salesforce. For this, the program had an access token and a refresh token from each of them. Between August 8 and 18, somebody [had these tokens](https://cloud.google.com/blog/topics/threat-intelligence/data-theft-salesforce-instances-via-salesloft-drift) and used them. He walked through the data of more than seven hundred organisations.

Nobody had typed a password into a false page. All of them had excellent doors with excellent keys. But each of them had once clicked on *allow*, for a small and useful program, and then forgotten it. A ticket of this kind is a door that you have built into the wall of your own house for somebody else.

So a house needs a list of all programs that have a ticket, with a name, a reason and a date, and somebody has to read it. Ask yourself now: who has a ticket for your own mailbox?

More and more often, the program behind such a ticket is an assistant that acts on its own. The same rules hold for it, only more strictly: a ticket of its own and never hers, the smallest scope, a short time, and a question to her before everything that one cannot undo.

### What you will still meet

- **SAML** is older than OpenID Connect. It does the same for large companies, with letters in XML. A seal over XML is hard to check, and many holes have come from this. Never write it yourself.
- **Kerberos** and **LDAP** live inside the network of an office. The first one hands out tickets, and the second one is a list of all people and groups.
- **A television has no keyboard.** So it shows a short code, and she types it in on her phone ([RFC 8628](https://www.rfc-editor.org/rfc/rfc8628)). But here, no browser can check the door for her. If a thief sends her *his* code and she types it in, then his television is inside with her name. So the page has to say in large letters who wants to come in, and from where.

### What Rides does

Marta comes in through the office of our company, with the key that she has there already. We believe this one office, and nobody else. What she may do at Rides, *we* decide, and not the office. It only says who she is. If she leaves the company, one row disappears, and all doors are closed.

This is the only one of our five doors that does not stand in the Rust house yet. You can build it yourself, in exercise 15. For the two sides of this dance, we would not write our own code in a real house. Our Python program has a little more than 200 lines, and it is good for understanding. The office is a house of its own, and there are good ones to rent and to install, such as [Keycloak](https://www.keycloak.org). For the desk, ASP.NET Core and Spring Security bring a library along.

***How do we know who is standing at the door?*** Because somebody whom we trust has told us. So his door is now our door, too.

## [L4] What may he do?

Everybody inside has proved who he is. Now the second half begins, and it is the harder one. In the list of the most dangerous holes that [OWASP](https://owasp.org/Top10/2025/) publishes, the first place does not belong to stolen passwords. It belongs to doors behind which nobody has asked: may he?

Look at an address such as `/v1/things/5`. Ana sees her umbrella there. What happens if she types a 6? If the program only asks *does thing 6 exist?*, she sees the hat of somebody else. No tool is needed for it, and no knowledge. This is called **broken object level authorization** (BOLA), and it leads [the list for APIs](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/). In nearly all of these cases, there was a rule, and it was right. Somebody had forgotten to ask it.

So we have two questions here. What do good rules look like? And how do we make sure that nobody forgets them?

### Three kinds of rules

**By role.** Teresa is a manager, so she may invite people. Nuno works at the reception, so he may not. One gives a role to somebody, and the role has its rights. This is **RBAC**, *role-based access control*. If somebody new comes, there is only one decision to make. It is the right beginning for nearly every house.

**By facts.** Teresa may invite people, but only if she has shown her key within the last five minutes. She may dismiss a manager, but not the last one. Such rules look at the wish, at the moment, at the state of things. This is **ABAC**, *attribute-based access control*.

**By relation.** Rui may see at which door he has to ring, if *he* carries *this* umbrella. No role in the world can say this. It does not depend on what he is, but on how he is connected with this one thing. This is **ReBAC**, *relationship-based access control*. Whoever has ever shared a document with two colleagues knows it. At Google, one single house called [Zanzibar](https://www.usenix.org/conference/atc19/presentation/pang) answers such questions for all of them, millions in every second.

A real house needs a little of each. In our crate `rights`, every wish is a small type of its own, and it carries its rule with it:

```rust
pub struct Visit<'a> {
    /// Who carries it at the moment?
    pub carried_by: Option<&'a str>,
}

impl Wish for Visit<'_> {
    const NAME: &'static str = "visit";

    /// It does not matter who he is. It matters what he has to do with this delivery.
    fn rule(&self, who: &Visitor) -> Answer {
        match (&who.courier, self.carried_by) {
            (Some(me), Some(courier)) if me == courier => Answer::Yes,
            _ => Answer::No,
        }
    }
}
```

```rust
pub struct Dismiss {
    /// So many managers would stay.
    pub managers_left: i64,
}

impl Wish for Dismiss {
    const NAME: &'static str = "dismiss";

    fn rule(&self, who: &Visitor) -> Answer {
        match who.role {
            // If the last one goes, nobody can invite anybody any more.
            Role::Manager if self.managers_left > 0 => Answer::WithAFresh(Proof::Key),
            _ => Answer::No,
        }
    }
}
```

There is no database in this crate, no network and no clock. So we can try out every rule with every role in a few milliseconds. And we do not have to write a table for the manual. It comes out of the rules:

```bash
cargo run -p rights
```

```text
                                             guest reception   manager   program   courier
see what lies here, and have it brought        yes       yes       yes       yes         -
see an address, if Rui carries it                -         -         -         -       yes
see an address, if Inês carries it               -         -         -         -         -
see the colleagues                               -       yes       yes         -         -
invite somebody for the reception                -         -       key         -         -
make somebody a courier                          -         -         -         -         -
dismiss somebody, one manager stays              -         -       key         -         -
dismiss the last manager                         -         -         -         -         -
add the first key                              yes       yes       yes         -       yes
add another key                          key/paper key/paper key/paper         - key/paper
add another key, after three days              yes       yes       yes         -       yes
take a key away                          key/paper key/paper key/paper         - key/paper
read the journal                               yes         -       yes         -         -

key, key/paper: she has shown one of them within the last five minutes
```

![Some rules look at the role, some at the moment, and some at a connection. Three small drawings. By role: Teresa is a manager, so she may invite somebody. By facts: she is a manager, her key is 2 minutes old, and another manager stays, so she may dismiss one. By relation: Rui carries this umbrella, and it goes to Ana’s door, so he may see this address.](images/9-14-some-rules-look-at-the-role-some.png)

*Three small drawings. By role: Teresa is a manager, so she may invite somebody. By facts: she is a manager, her key is 2 minutes old, and another manager stays, so she may dismiss one. By relation: Rui carries this umbrella, and it goes to Ana’s door, so he may see this address.*

If many houses in several languages share the same rules, there are languages that are made only for this, such as [Cedar](https://www.cedarpolicy.com) and Rego from the [Open Policy Agent](https://www.openpolicyagent.org). They do the same as our crate: somebody and a wish go in, a yes or a no comes out, and one can test it without a house.

### How to make it impossible to forget

Our rules are in one place now. But who makes sure that somebody asks them? If the answer is a `true` or a `false`, one can simply not look at it. So `may` does not give back a `true`. It gives back a value:

```rust
    pub fn may<W: Wish>(&self, wish: W, now: SystemTime) -> Result<Allowed<'_, W>, Refused> {
        // The clock of the database may be a second ahead of ours. Then the proof is brand new.
        let fresh = now.duration_since(self.proved).unwrap_or_default() <= FRESH;
        match wish.rule(self) {
            Answer::No => Err(Refused::NotForYou),
            Answer::WithAFresh(least) if self.proof < least || !fresh => Err(Refused::ShowYourKey),
            Answer::Yes | Answer::WithAFresh(_) => Ok(Allowed { who: self, wish }),
        }
    }
```

An `Allowed<Invite>` is a piece of paper on which stands: *this visitor may do this*. Its fields are private, so nobody outside of this crate can write one. And whoever does something dangerous does not ask for a visitor. He asks for this paper:

```rust
    pub async fn invite(&self, allowed: &Allowed<'_, Invite>, name: &str) -> Result<String, No> {
```

If somebody writes a new page tomorrow and forgets the question, he has nothing in his hand with which he could call `invite`. His program does not compile. The compiler checks this as well, in a test that has to fail:

````rust
/// ```compile_fail,E0451
/// use rights::{Allowed, Leave, Visitor};
///
/// fn a_little_shorter(who: &Visitor) -> Allowed<'_, Leave> {
///     Allowed { who, wish: Leave } // field `who` of struct `Allowed` is private
/// }
````

And whoever invents a new wish has to write down its rule, or this does not compile either. So there is never a wish about which nobody has thought.

### Three ways to say no

- **401**, *who are you?* We do not know this badge. Or: we know you, but this is dangerous, so show us your key once more. With the second one, the browser asks for her finger, and then sends the same wish again. This is called **step-up**, and there is [a standard](https://www.rfc-editor.org/rfc/rfc9470) for how a program recognises it.
- **403**, *not for you.* We know you, and you know that this exists.
- **404**, *there is nothing here.* This is the answer if even the existence is a secret. If Teresa wants to dismiss number 99,999, there is nobody. If she wants to dismiss somebody from another hotel, there is nobody either. She must not be able to count the people of others.

### The look and the deed

Here is a hole that does not stand in any rule. A hotel has two managers. They have had an argument, and at the same moment, each of them dismisses the other one. The rule says: not the last manager. Both ask it, both see that another one is still there, and both go on. In the evening, the hotel has no manager at all.

Between the look and the deed, the world has changed. We know this from chapter [6.5](05-relational-databases-in-depth.md), and it helps to remember that a question about rights is a question to the database like every other one. So we close the door of this hotel first, then we look, then we ask the rule, and then we do it. All of this is one transaction:

```rust
    pub async fn dismiss(
        &self,
        who: &Visitor,
        colleague: i32,
        now: SystemTime,
    ) -> Result<Option<Result<(), Refused>>, No> {
        let (guest, by) = (account(who)?, person(who)?);
        let mut steps = self.lines.begin().await?;
        let close = "SELECT guest FROM guests WHERE guest = $1 FOR UPDATE";
        query(close).bind(guest).execute(&mut *steps).await?;
        let left = "SELECT count(*) FILTER (WHERE role = 'manager' AND person <> $2)
            FROM belongs WHERE guest = $1 HAVING bool_or(person = $2)";
        let left = query_scalar(left).bind(guest).bind(colleague);
        let Some(managers_left) = left.fetch_optional(&mut *steps).await? else { return Ok(None) };
        if let Err(why) = who.may(Dismiss { managers_left }, now) {
            return Ok(Some(Err(why)));
        }
        for gone in [
            "DELETE FROM belongs WHERE person = $1 AND guest = $2",
            "DELETE FROM badges WHERE person = $1 AND guest = $2",
        ] {
            query(gone).bind(colleague).bind(guest).execute(&mut *steps).await?;
        }
        steps.commit().await?;
        self.notes.wipe_where(|_, who| who.holder == Holder::Person(colleague));
        self.write_down(Some(by), Some(guest), "dismissed", &colleague.to_string()).await?;
        Ok(Some(Ok(())))
    }
```

A test lets two managers do it at the same moment, twenty times. One of them always stays.

### A second net

And if somebody forgets a line in the SQL? Our nicest types do not know what a question to the database says. For this, PostgreSQL has a net of its own, **row level security**: the table itself has a rule, and it looks at every row.

```sql
ALTER TABLE rides ENABLE ROW LEVEL SECURITY;
CREATE POLICY only_hers ON rides USING (guest = current_setting('rides.guest')::integer);
```

Now we say at the beginning of each transaction for whom we ask. `rows.py` leaves out the most important line of a question, and looks what happens:

```text
the right question                                        100 rides of 1 guests
somebody forgets WHERE guest = 5                          1,000,000 rides of 10,000 guests

Now the table has a rule of its own.
nobody has said for whom we ask                           no: unrecognized configuration parameter "rides.guest"
for guest 5, and WHERE is forgotten                       100 rides of 1 guests
for guest 5, and somebody asks for guest 6                0 rides of 0 guests
he writes a ride for guest 6                              no: new row violates row-level security policy for table "rides"
the next one on the same line                             no: invalid input syntax for type integer: ""

Two holes in this net.
with SET instead of SET LOCAL, the next one on the line   100 rides of 1 guests
the owner of the table                                    1,000,000 rides of 10,000 guests

One question for 100 rides: 119 µs before, 114 µs with the rule
```

Without the rule, one forgotten line shows a million rides of ten thousand guests. With the rule, it shows her own hundred. And if somebody has forgotten to say for whom he asks, there is no answer at all. This is how a net should be: whoever forgets something gets too little, and not too much.

The net has two holes, and you should know both. The owner of the table falls through, so your program must not be the owner. And whoever writes `SET` instead of `SET LOCAL` leaves his name on the line, and the next guest on the same line gets it (chapter [6.6](06-data-access-in-rust.md)). We could not measure what this net costs.

***What may he do?*** What a rule allows, and nothing else. And who asks the rule? Not a careful person. A type.

## [L4] The back door

On April 17, 2025, somebody pretended to be one of the people who work for Marks & Spencer, a chain of shops that everybody in Britain knows. He did not turn to Marks & Spencer itself, but to another company that looked after such things for them, and he wanted a new password. He got it.

Three months later, the chairman, Archie Norman, sat [in front of a committee of the British Parliament](https://committees.parliament.uk/oralevidence/16268/html), and was asked how the thieves had come in. They had not simply called and asked for a password, he said. “They appeared as somebody with their details.” For more than six weeks, nobody could buy anything on the page of this company. It cost about 300 million pounds.

Read his sentence once more. This is Artigat. Somebody stands at the door, and says that he is Martin Guerre. He knows everything that one can ask him.

You can build the best front door in the world. If there is a door at the back through which one gets a new key, then this is your door. **A house is as safe as its weakest way in, and the weakest way is nearly always the one for people who have lost something.** Remember the last column in our table of thieves: he calls our help desk, and all eight doors are open.

### She has really lost it

So why do we not close the back door? Because phones really fall into rivers. Every day, some of our guests lose everything, and they are not thieves. A house that never lets them in again is safe, and empty.

The way back has to exist. It must not be easier than the front door, and it must be slower and louder. We have built it with four steps, and each guest takes the first one that she can:

**She has a second key.** The best way back is one that you have prepared on a good day. If she has only one key, our page asks her at once whether she has a second device. And whoever can invite others should always have two.

**She has the sheet of paper.** Ten spare codes, each one good for one time. Our table only knows their hashes. They are 80 random bits, so nobody guesses them, and there are no signs in them that look like others: whoever types an *o* means a zero.

**Somebody knows her.** Nuno has lost his phone. For him, we do nothing at all. Teresa sees him in the hotel, she knows his face and his voice, and she sends him a new invitation. This is better than everything that we could ask on the phone. Those who know somebody should say who he is, and not those who have to believe him.

**She has only her number.** Then it takes three days.

![The way back exists, and it is slower and louder the less she can show. Four ways back: a second key, the sheet of paper, somebody who knows her, and only her number. The fourth one leads to a line of time: for three days, we wait and tell it on every way, and then there is one day for one new key. If the right one comes in with her old key before, it is over.](images/9-15-the-way-back-exists-and-it-is.png)

*Four ways back: a second key, the sheet of paper, somebody who knows her, and only her number. The fourth one leads to a line of time: for three days, we wait and tell it on every way, and then there is one day for one new key. If the right one comes in with her old key before, it is over.*

### Three days

Ana’s phone is in the river, she has no second key and no paper. She gets a new card for her old number, and reads our digits. Can she make a new key with them?

Here it gets difficult, because a thief who has talked her telephone company into something can do the same. Both of them stand at the door, and we cannot see any difference between them. But there is one. The right Ana has time, and a thief has not. And if it is a thief, then the right Ana is still there, with her old phone and her old key in her hand. So we wait, and we tell everybody:

```rust
pub struct NewKey {
    /// So many she has already.
    pub keys: usize,
    /// She has lost all of them, and has gone the long way. See [`Wait`].
    pub waited: bool,
}

impl Wish for NewKey {
    const NAME: &'static str = "new key";

    /// The first key comes with the digits of a message, because there is nothing better yet. From
    /// then on, only a key opens the door for another key, or the paper from a better day. Otherwise,
    /// whoever has taken over her number for one hour would have a key for ever.
    fn rule(&self, who: &Visitor) -> Answer {
        match who.role {
            Role::Program => Answer::No,
            _ if who.proof < Proof::Digits => Answer::No,
            _ if self.keys == 0 || self.waited => Answer::Yes,
            _ => Answer::WithAFresh(Proof::Paper),
        }
    }
}
```

```rust
    pub async fn wait(&self, allowed: &Allowed<'_, Wait>) -> Result<(), No> {
        let person = person(allowed)?;
        let new = "INSERT INTO waits VALUES ($1, now() + interval '3 days') ON CONFLICT (person)
            DO UPDATE SET opens = excluded.opens WHERE waits.opens < now() - interval '1 day'";
        query(new).bind(person).execute(&self.lines).await?;
        self.write_down(Some(person), None, "waits for a new key", "").await?;
        let words = "Somebody says that all keys for your account are lost. In three days, there can be \
                     a new one. If this was not you, please come in with your key. Then it is over.";
        self.tell(person, words).await
    }
```

But whom do we tell it? The message goes to her number, and if it is a thief, *he* reads it now. This is easy to miss, and it took us a while to notice it. So the news also has to go where only the right one is: into the app on her old phone, in which she is still inside. As long as somebody is on the long way, `/v1/me` says so, and the app shows it as large as it can.

For three days, nothing else happens. If the right Ana comes in with her key in this time, it is all over, and the thief has to begin again. If nobody says anything, the digits open the door for one new key, on the fourth day, and only for one day.

With digits alone, she can still see that her umbrella is here, and have it brought home. She does not have to wait for this. Only the thing that would make a thief a guest for ever takes three days.

### What the help desk may do

In our house, the help desk cannot let anybody in. There is no button for it. This sounds hard, but it is friendly to the people who work there. Whoever has no such button cannot be talked into pressing it, and nobody has to say no to a person who cries on the phone.

For houses that need such a button, a few rules have proved good:

- **No questions about knowledge.** Not the date of birth, not the last bill, not the name of the first teacher. All of this stands somewhere on the net. NIST has forbidden such questions.
- **Call back**, on the number that has stood in the table for a long time, and never on the one that he tells you now.
- **Two people** for everything that opens a door, and one of them is somebody who knows him.
- **Tell it to the owner**, on every way that you have, before it happens and not after it.
- **Write it down**, with the name of whoever has pressed the button.
- **Never come in as her.** If somebody from the house has to see what she sees, he does it under his own name, he can only look, and it stands in the journal.

### Whoever comes back clears up

When Ana is inside again, two things are left. Her old key still opens the door, and whoever fishes her phone out of the river has it in his hand. So she takes it away. In the same step, everybody else goes home who has come in with her name. Only the one who says it stays:

```rust
    pub async fn drop_key(
        &self,
        allowed: &Allowed<'_, DropKey>,
        badge: &str,
        key: &str,
    ) -> Result<bool, No> {
        let person = person(allowed)?;
        let ours = self.keys(allowed.who()).await?.into_iter().find(|ours| ours.name == key);
        let Some(Key { label, .. }) = ours else { return Ok(false) };
        let mut steps = self.lines.begin().await?;
        let gone = "DELETE FROM keys WHERE person = $1 AND label = $2 AND name = $3";
        query(gone).bind(person).bind(&label).bind(bytes(key)).execute(&mut *steps).await?;
        let gone = "DELETE FROM badges WHERE person = $1 AND seal <> $2";
        query(gone).bind(person).bind(&seal_of(badge)[..]).execute(&mut *steps).await?;
        steps.commit().await?;
        self.notes.wipe_where(|_, who| who.holder == Holder::Person(person));
        self.write_down(Some(person), None, "a key is gone", &label).await?;
        self.tell(person, &format!("The key {label} does not open your account any more.")).await?;
        Ok(true)
    }
```

And whenever something of this kind happens, a new key, a lost key, a used spare code, she gets a message. Most of the time, she will throw it away. On the one day on which she did not do it herself, it is the most important message of the year.

***Who is standing at the door?*** Somebody who has lost everything, and who knows all the answers. We do not know who it is. So we do the only honest thing: we say that we do not know it, and we take our time.

## [L4] In practice

### Who gets which door?

|  | How does she come in? | What may she do? | How long? | And if everything is lost? |
| --- | --- | --- | --- | --- |
| **Ana**, a guest | Six digits, and a passkey if she likes | See her things, and have them brought home | 30 days | Paper, or three days |
| **Nuno**, reception | An invitation, then a passkey. We do not even have his number | The same for the hotel, and see who works there | 12 hours, and one hour without a click | Teresa invites him again |
| **Teresa**, manager | The same, and two keys | Also invite and dismiss, each time with a fresh key | 12 hours, and one hour without a click | The other manager. With only one, somebody from Rides goes there |
| **Nuno’s program** | A letter with a seal | The same as Nuno at the counter | One hour | Teresa gives us a new public key |
| **Rui**, courier | Six digits, then a passkey | See the address of what he carries | 14 hours, and two without a click | The office knows him |
| **Marta**, office | The house of our company vouches for her | What her role at Rides allows | One day | The office of the company |

There is no line for *password* in this table. If you have one, it is not the end of the world. Keep it as above, and offer something better at once, right after somebody has signed in. This is the moment at which most people say yes.

### What goes wrong

- **A button that nobody sees is not a lock.** The page hides *invite somebody* from Nuno. But he can send the letter by hand. Every rule has to be asked in the house, and never only in the browser.
- **The role stands on the badge.** Then it stays there after somebody has lost it. Look it up, or make the badge very short.
- **A number that always works.** For the tests, somebody has built in `000000`. One day, this goes into the real house. Our tests read the message instead, as a guest would do it.
- **Five wrong tries, and the account is locked.** This sounds good, and it is a weapon. Whoever knows her name can lock her out, every morning. In one of the three stacks further below, nine wrong passwords also locked her passkey. Slow down the one who guesses, and never close the way that he cannot guess.
- **A secret in the address, in a log, in a mail.** All three are read by more people than you believe.
- **A pepper in the source code.** Then whoever has the code has the pepper. Our house reads it from its environment, and does not open without it.
- **A key that nobody can change.** One day, you need another pepper, or another key for your seals. So write the name of the key next to everything that was made with it, and let two of them be good at the same time for a while.
- **Two answers.** *We do not know this name*, and *the password is wrong*. Also the time is an answer, as we have seen.
- **Nobody ever goes.** People change the hotel, programs are switched off, and their badges live on. So write down for each right why it is there, and ask once every three months whether this is still true.

### What to watch

- Wrong digits in an hour, **over all guests together**. For one guest alone, a thief who tries it everywhere is invisible.
- Messages that we have sent, and how many of them came back as digits. If somebody sends messages to numbers that do not exist, this falls at once, and each of them costs us money.
- Keys that were refused, and why. A counter that goes backwards means that there is a copy.
- New keys, used spare codes, long ways: how many in a day, and for whom?
- Who still comes with an old word? When this is zero, we can clear up.

### When something looks strange

Her usual phone, her usual town, her usual time: many houses look at this as well. If Teresa comes from Lisbon at nine o’clock and from another continent at ten, one of the two is not Teresa. Then the house asks for one more proof. This is called **risk-based** or *adaptive* authentication. It is a good second net, and a bad first one. It only guesses, it is wrong for everybody who travels, and it needs data about people that somebody has to protect, too. With a passkey, there is much less left to guess.

### Build it, or rent it?

We have built a door in this chapter, because one only understands what one has built. Should you do it at work? There is a simple rule for it. The curves, the stirring and the reading of keys: never write this yourself. Take a library that many people look at. The table of badges, the rules and the back door: this is your house, and no library knows it.

Between them, there is a third thing, a whole house for people, rented or installed. It pays as soon as your customers want to bring their own office along, if there are many programs with one group of people, or if nobody in your company has time to read the news about doors. But ask three questions before. What happens to us if this house is closed for a day? What does it cost with ten times as many guests? And how do we get our people out again?

### A library at the door is a door

For the most dangerous place in our house, we have looked at every package three times as carefully as usual. We took the newest versions that had been out for at least two weeks, compared all of them with the two public lists of known problems, and wrote down the exact version of each one. A library for OpenID Connect had come out two days before, and brought along a package with an old weakness. We left it where it was.

How necessary this is could be seen in December 2026. In ASP.NET Core Identity, whoever was signed in could keep the whole house busy with a clever letter about a passkey ([CVE-2026-136581](https://github.com/advisories/GHSA-47j5-f64q-w7xc)). On the same day, there was a second one, about names in strange alphabets. Both were repaired within one version. But somebody has to read this, and install it.

### Three laws that you should have heard of

This is no advice from a lawyer, and it is written from Europe.

- A fingerprint or a face with which one recognises somebody belongs to the [most protected data](https://eur-lex.europa.eu/eli/reg/2016/679/oj) that there is (GDPR, article 9). With passkeys, you never have any. This alone would be a reason for them.
- Whoever moves money for people has to ask for [two different kinds of proof](https://eur-lex.europa.eu/eli/reg_del/2018/389/oj) out of the three.
- By the end of 2026, every country of the European Union had to give its people [a wallet on their phone](https://eur-lex.europa.eu/eli/reg/2024/1183/oj). With it, one can show a paper of the state, or only one line of it: *older than 18*, and nothing else. On Christmas Day, [not a single one was certified](https://www.zyphe.com/resources/news/eudi-wallet-deadline-passes-no-certified-wallet-december-2026), although several countries had wallets of their own already. It will come later. But it will come, and then the state itself vouches for people at your door.

## [L4] Guarantees and limits

In the formal part, we wrote down five sentences. Which of them does our house keep? For each one, there is a test in which somebody tries the opposite:

| We promise | And this is how we know it |
| --- | --- |
| Nobody comes in without a proof, and every proof is good once and for one house | Fifty people with the same digits, a signed letter for the second time, a key at the false door, ten letters of which one opens |
| Whoever steals all of our tables cannot come in | A test reads every row of every table, and looks for all badges, spare codes and invitations. It finds none, neither there nor in the log |
| Whoever is no longer allowed to be here is outside within a second | She is dismissed in one house, and stands in the other one. She goes home everywhere |
| Nobody does anything for which there is no rule | All roles with all proofs and all wishes. And a line that must not compile |
| The way back is not easier for a thief than the front door | A thief with her digits gets no key, no spare codes, and cannot take her key away. The long way ends as soon as she comes |

### Would we notice it?

A door has an unpleasant property. If a lock is missing, everybody who has a key still comes in, and nobody complains. So a test that lets the right people in says nothing. How do we know that our tests are any good?

We turn it round. `missing.py` takes one line out of our house, one that protects something, builds it, and lets all tests look at it. Then it puts the line back and takes the next one:

```text
without this line                         tests that say no
nothing                                   -
digits: five tries                        five tries and no more, and 1 more
digits: only once                         the digits are good once, and 1 more
digits: ten messages a day                no more than ten messages in a day
a question: only once                     a signed letter opens the door once, and 2 more
a new key: the question of this person    nobody answers the question of somebody else
a second key: only with a key             the first key is easy and the second one is not, and 2 more
a proof: at most five minutes old         the first key is easy and the second one is not, and 1 more
a letter: for our house                   ten letters and only one opens[for another house]
a letter: of the right kind               ten letters and only one opens[a letter of another kind]
a letter: only once                       ten letters and only one opens[the same letter again]
a badge: the old one goes                 every proof gives a new badge
a badge: too old if nobody uses it        a badge gets too old
the bell at the door                      go home everywhere also in the other house, and 5 more
a browser: only from our own pages        a browser gets a cookie and the page never sees the badge, and 1 more
a browser: never two badges               a browser gets a cookie and the page never sees the badge
a visit: only his own ones                only the courier who carries it
two managers: one after the other         two managers at the same moment
```

For every line, there is at least one test that says no. If you only do one thing from this chapter in your own house, do this: take a lock away on purpose, and see whether anybody notices it.

### What we do not promise

- **Whoever sits in her browser sits in our house.** If a program of a thief runs on her computer, or an evil extension in her browser, it waits until she is inside and then does what it wants. No door in the world can prevent this. It helps to ask for a fresh key before dangerous things, to keep the times short, and to tell her what has happened.
- **Until a guest has a key, her number is her door.** Whoever takes over the number takes over the account. We have decided that this is good enough for an umbrella. It would not be good enough for a bank.
- **Whoever has her phone and its number has everything.** The key does not ask who has typed the number.
- **A key that travels is as safe as the account over which it travels.**
- **We can say that the right key was there, and not that she wanted it.** Somebody can stand next to her.
- **We do not know who Ana is.** We only know that it is the same person as the last time. For an umbrella, this is all that we need. Whoever has to know a name needs a paper from the state, and this is another chapter.

And one more thing that belongs to an honest list. We have written this door ourselves, and we have tested it ourselves. Whoever builds a door does not see his own mistakes in it. Before a real house opens with it, somebody else has to look at it, and he has to be somebody who enjoys finding holes.

***Who is standing at the door, how do we know it, and what may he do?*** We can say it now, with a date and a reason. And we can say when we do not know it. This is worth nearly as much.

## [L4] Other stacks

In most stacks, a door is already in the box. This is good news, because it has been built by people who think about nothing else. But what exactly is in the box? We have built the same small door three times, for people who work at a hotel: a password, a passkey, a cookie, and two roles. All three keep the same promises, and one test looks at all of them. Its phone is the one that we have built by hand.

### Python with FastAPI

[FastAPI](https://fastapi.tiangolo.com) has no door in its box. It can read a cookie, and it can ask a function before each page, and this is all. So everything else is ours: we take `argon2-cffi` for passwords and [`webauthn`](https://github.com/duo-labs/py_webauthn) for passkeys, and write the table of badges ourselves. What a page needs stands in its types:

```python
def who(request: Request) -> Person:
    person, until = badges.get(seal(request, "__Host-badge"), (None, 0.0))
    if person is None or time.time() > until:
        raise HTTPException(401)
    return person


def manager(person: Annotated[Person, Depends(who)]) -> Person:
    if person.role != "manager":
        raise HTTPException(403)
    return person


type Me = Annotated[Person, Depends(who)]
```

Nobody can write a page for managers and forget the question, as long as he asks for a `manager` and not for a `Person`.

### C# with ASP.NET Core Identity

[Identity](https://learn.microsoft.com/aspnet/core/security/authentication/identity) has nearly everything: people, passwords, roles, a lock after wrong passwords, and since .NET 10 also passkeys. Two lines, and somebody is in:

```csharp
    var looks = await door.PerformPasskeyAssertionAsync(signed.GetRawText());
    if (!looks.Succeeded) return Results.Unauthorized();
    await people.AddOrUpdatePasskeyAsync(looks.User, looks.Passkey); // it has been used once more
    await door.SignInAsync(looks.User, isPersistent: false);
    return Results.NoContent();
```

Why do we take two steps here, when there is one method for both? We come to this in a moment.

### Java with Spring Security

[Spring Security](https://docs.spring.io/spring-security/reference/) is the oldest of the three, and one notices it. Many things are switched on that one would have forgotten. One says who may go where, and the rest is built around it:

```java
    SecurityFilterChain rules(HttpSecurity http) throws Exception {
        http.authorizeHttpRequests(may -> may
                        .requestMatchers("/register", "/kept").permitAll()
                        .requestMatchers("/colleagues").hasRole("MANAGER")
                        .anyRequest().authenticated())
                .csrf(lock -> lock.spa().ignoringRequestMatchers("/register"))
                .formLogin(form -> form.loginProcessingUrl("/login")
                        .usernameParameter("name")
                        .successHandler((asks, answer, who) -> answer.setStatus(204))
                        .failureHandler((asks, answer, why) -> answer.setStatus(401)))
                .webAuthn(keys -> keys.rpName("Rides").rpId(NAME).allowedOrigins(SITE))
                .exceptionHandling(no -> no.authenticationEntryPoint(new HttpStatusEntryPoint(HttpStatus.UNAUTHORIZED)))
                .logout(home -> home.logoutSuccessHandler(
                        new HttpStatusReturningLogoutSuccessHandler(HttpStatus.NO_CONTENT)));
        return http.build();
    }
```

### What is in the box?

Now the experiment. `boxes.py` opens each of the three houses twice. The first time, it is as it comes out of the box. The second time, with a few settings of our own. And each time, it asks the same questions. It does not read any documentation, it tries:

```text
as it comes                                         fastapi           aspnet           spring
new password: Ab1!ef                                    yes              yes              yes
new password: a grey hat and 14 oranges                 yes               no              yes
what it keeps of a password                 Argon2id 64 MiB   PBKDF2 100,000        bcrypt 10
two passwords, equal up to sign 72                different        different          refused
no after ... ms: known, unknown name                 147, 1            85, 3           92, 88
on the cookie, besides HttpOnly                  Secure Lax              Lax                -
comes in: a key without a finger                        yes               no              yes
comes in: a key at another page                          no               no               no
works: a form on a foreign page                         yes              yes               no
works: her cookie, after she has left                    no              yes               no
comes in: her key, after 9 wrong tries                  yes               no              yes
```

Every one of these lines is worth a second look.

- **The rules for a new password.** Identity takes `Ab1!ef`, because it has a capital letter, a digit and a sign. It refuses *a grey hat and 14 oranges*, because it has no capital letter and no sign. These are the rules that NIST forbids today, and they are still the ones in the box.
- **The time.** FastAPI is our own code, and we have simply said no to an unknown name. One millisecond against 147: everybody can read our list of names. Identity does the same. Only Spring stirs for a stranger as well.
- **The finger.** Spring and the package for Python ask for a finger, but they do not insist on it. If a phone says *I have a key, but I have not seen my owner*, both of them open the door. Then a passkey is only something that somebody has.
- **A copy of the cookie.** Identity writes the whole ticket into the cookie, with a seal. This saves a table. But when she goes home, the house only tells her browser to forget it. A copy is still good, for days. With 26 lines, one can give Identity a drawer of its own, and then this is over.
- **Nine wrong passwords.** Identity locks the account, and this is what we have asked it for. But it also locks the passkey. So whoever knows Teresa’s name can keep her outside, as often as he likes. With the two steps from above, her key opens the door in any case.

With our settings, all three give the same answers:

```text
with our settings                                  fastapi           aspnet           spring
new password: Ab1!ef                                     no               no               no
new password: a grey hat and 14 oranges                 yes              yes              yes
what it keeps of a password                 Argon2id 64 MiB   PBKDF2 220,000        bcrypt 10
two passwords, equal up to sign 72                different        different          refused
no after ... ms: known, unknown name               146, 141         167, 161           82, 81
on the cookie, besides HttpOnly                  Secure Lax       Secure Lax       Secure Lax
comes in: a key without a finger                         no               no               no
comes in: a key at another page                          no               no               no
works: a form on a foreign page                          no               no               no
works: her cookie, after she has left                    no               no               no
comes in: her key, after 9 wrong tries                  yes              yes              yes
```

What do we learn from this? No box is bad. But each of them is a decision that somebody else has made, for all houses in the world at the same time, and partly fifteen years ago. **Do not ask whether a box is safe. Ask it the questions of this table.** It takes an afternoon, and afterwards, you know your own door.

## [L5] A book of a thousand pages

Why can one not guess Argon2id with a cheap chip? We said that it needs room. But how can a function *need* room? A clever thief could simply calculate again whatever he has not kept. To understand why this does not help him, we have to look inside. `argon.py` builds the whole function by hand, in fewer than 200 lines of Python, and its result is equal to the example in [the standard](https://www.rfc-editor.org/rfc/rfc9106), down to the last bit.

### The cook writes a book

The cook has a book with empty pages. Each of them has room for 1,024 bytes. He stirs the first two out of the password and the salt. After that, every new page is stirred out of two old ones: the page right before it, and one further back.

Which one further back? This is the whole secret. The first number *on the page before* says it. So nobody knows it before this page has been written. And it always looks different, because it depends on the password.

```python
    def old(self, now: int, lane: int, part: int, i: int, dice: int) -> tuple[int, int]:
        """Which old page? The younger ones are taken more often."""
        other = lane if now == part == 0 else (dice >> 32) % self.lanes
        done = (3 if now else part) * self.part
        if other == lane:
            done += i - 1
        elif i == 0:
            done -= 1
        back = done * ((dice & HALF) ** 2 >> 32) >> 32
        start = (part + 1) * self.part if now else 0
        return other, (start + done - 1 - back) % self.length
```

The younger pages are taken more often than the older ones, and this is what the square is for. In the end, the last page is stirred once more, and 32 bytes of it are what we keep.

For half of the first pass, the choice does *not* depend on the password. This looks like a mistake, and it is the reason for the last two letters in **Argon2id**. If somebody else has a program on the same computer, he can see from the times which places in the memory we visit. In the first half, he learns nothing from it. The second half makes it hard for chips. It is a compromise between two kinds of thieves.

![With a fifth of the paper, the thief has 45,000 times as much work. Above, a row of pages: each one is stirred out of the one before it and one further back. Below, the work of a thief who keeps fewer pages: 1.0 with all of them, 1.9 with every second one, then 9.1, 308.1 and 45,559.3, and 199,792.0 with every sixth one. Source: argon.out.](images/9-16-with-a-fifth-of-the-paper-the.png)

*Above, a row of pages: each one is stirred out of the one before it and one further back. Below, the work of a thief who keeps fewer pages: 1.0 with all of them, 1.9 with every second one, then 9.1, 308.1 and 45,559.3, and 199,792.0 with every sixth one. Source: argon.out.*

### A thief without paper

Now the thief. He has a chip with a thousand small cores, and only a little paper for each of them. So he does not keep all the pages. He keeps every second one. If he needs one that is missing, he stirs it again. For this, he needs the two pages out of which it was made, and perhaps one of them is missing as well. Then he goes back one step further.

How much more work is this? We take the book that has really been written, and count:

```python
def work(looks: list[tuple[int, int]], every: int) -> float:
    """A thief keeps only every second page, or every third one. He has to stir a missing page
    again, whenever he needs it, and also the pages out of which it was made. How many pages does
    he stir for one page of the book?"""
    again: dict[int, int] = {}  # what one missing page costs
    total = 0
    for at, there in looks:
        needs = 1 + again.get(there, 0)
        total += needs
        if at % every:
            again[at] = needs + again.get(at - 1, 0)
    return total / len(looks)
```

```text
the thief keeps            pages that he has to stir for each page of the book
every page                 1.0
one page out of 2          1.9
one page out of 3          9.1
one page out of 4          308.1
one page out of 5          45,559.3
one page out of 6          199,792.0
```

With half of the paper, he works twice as much. This would still be fine for him. With a third, it is nine times as much, with a quarter 308 times, and with a fifth, more than 45,000 times. There is a cliff, and he falls down.

Where does it come from? With half of the pages, one of the two that he needs is often there, and the way back ends soon. With fewer pages, each missing page leads to more than one other missing page on average. Then the way back does not end any more, it grows like a tree. A family in which everybody has more than one child does not die out.

Our thief is not a very clever one. There are better tricks, and people have looked for them for years. The standard says what has come out of it: for a book with one pass, the best trick that is known makes time and room together about 2.1 times cheaper. With more passes, it is a factor of 1.33. This is all.

### What should you write into the settings?

There are two numbers: the size of the book, and how often we go through it. A thief pays for his room as long as he uses it. So what he pays is *room times time*. If the book gets twice as large, he needs twice the room, and twice as long. This makes four times as much for him, and only twice as much for us. **So take as much room as you can afford, and then go through it as often as you still have time.** OWASP has five settings that should be equally good. We have calculated what each of them costs a thief:

```text
room and time
 46 MiB, 1 times:  46 MiB stirred, 100%
 19 MiB, 2 times:  38 MiB stirred,  34%
 12 MiB, 3 times:  36 MiB stirred,  20%
  9 MiB, 4 times:  36 MiB stirred,  15%
  7 MiB, 5 times:  35 MiB stirred,  12%
```

For us, all five need about the same work. For the thief, the first one is the most expensive one by far. But if our house has a hundred guests at the same moment, 46 MiB for each of them is a lot. This is why there are five.

***How do we know who is standing at the door?*** With a password, we never know it for certain. We can only say how much it would cost to pretend. This book is a price list.

## [L5] Every order of the dance

The dance of the two houses has seven steps, and six strange words that protect it. Is each of them really needed? And are all of them together enough? One can think about this for a long time, and forget something. So we do it as in chapter [4.5](../part-04-how-software-works/05-concurrency.md): we let a program try out everything that can happen, in every possible order.

### The game

On the stage stand Marta’s browser, our desk, the office and a thief. The two houses run the real code of `vouch.py`, only without seals, because they are not our subject here. The thief may do the following, in any order:

- He begins to sign in himself, and stops in the middle. So he has a question of the desk in his hand.
- He sends Marta a link, and she opens it. It may lead to the office, with his question in it, and with any address that he likes. Or it leads to our desk, with a code and a state that he has seen somewhere.
- He brings a code to the desk himself.

There are three thieves. The first one can only send links. The second one can also read old addresses, in some log. The third one reads every address in the moment in which it is written, and he is quicker than Marta’s browser.

And there are two bad ends. Either *he is in as Marta*. This is clear. Or *Marta is in as him*, and this sounds harmless. But then she types her notes and her bank account into *his* account, and he reads them tomorrow.

The program takes every situation, tries every move, and never forgets a situation in between. The shorter stories come first, so the first bad end that it finds is also the simplest one:

```python
def play(careful: Iterable[str], thief: str) -> dict[str, list[str]]:
    """All scenes, the shorter ones first. For each bad end, we keep the first story."""
    careful = frozenset(careful)
    words = Words()
    desk = QuietDesk(QuietOffice(careful, words), careful, words)
    found: dict[str, list[str]] = {}
    waiting = deque([World(desk, thief)])
    while waiting and len(found) < 2:
        world = waiting.popleft()
        for name, move in moves(world):
            new = deepcopy(world)
            new.done.add(name)
            new.story.append(name)
            with suppress(No):
                move(new)
            # Even if somebody has said no: what the thief has read, he has read.
            for end in bad(new):
                found.setdefault(end, new.story)
            if len(new.story) < 6:
                waiting.append(new)
    return found
```

### The result

```text
the two houses have                             links       late        quick
nothing                                         he she      he she      he she
state                                           he          he          he she
riddle                                          he          he          he
riddle + exact                                  -           he          he
riddle + exact + once                           -           -           he
riddle + exact + once + state                   -           he          he
riddle + asked                                  -           -           -
riddle + exact + once + state + nonce + asked   -           -           -

    he      he is in as Marta
    she     Marta is in as him
    links   he can only send links to Marta
    late    he can also read old addresses, in a log
    quick   he reads every address, and he is quicker than she is
```

Read the first five lines from above to below. They are a small history of OAuth. `state` alone stops the first two thieves from sending Marta into their own account, but they still get into hers. The riddle alone does not help either, because he sends her to an address of his own, with a riddle of his own. Together with the exact address, the first thief is out. And if a code is good only once, the second one is out as well. **Riddle, exact address, only once: these three are what the new edition of the standard asks for.**

### One lock more, and the door is open

Now look at the sixth line. We add something, `state`. And the second thief, who was already out, is in again!

We thought that this was a mistake in our program. It is none. Here is the story that it has found:

```text
he is in as Marta:
    he wants to come in, and keeps the question
    Marta opens a link with his question
    her browser brings the answer to the desk
    he brings a code to the desk: Marta
```

The thief begins a sign-in, and sends his question to Marta. The office knows her, and sends her back to the desk with a code. It is a code for Marta, with the thief’s riddle in it. The desk looks at `state` first, sees that this browser has not asked, and says no. Everything seems fine. But the desk has said no *before* it has shown the code to the office. So the code has never been used. It is still good for one minute, and it stands in the log of the desk, in an address. The thief reads it there, and knows the answer to the riddle, because it is his own.

Without `state`, the desk would have gone to the office with this code, the office would have refused it because of the wrong answer, and the code would have been burnt.

![The desk says no too early, and the code stays alive. Two rows with the same beginning: a code for Marta with the thief’s riddle comes to our desk. Without state, the desk shows it to the office, the office says no, and the code is used up. With state, the desk says no itself, the office hears nothing, and the thief brings the code from the log and is in as Marta. Source: scenes.state.out.](images/9-17-the-desk-says-no-too-early-and.png)

*Two rows with the same beginning: a code for Marta with the thief’s riddle comes to our desk. Without state, the desk shows it to the office, the office says no, and the code is used up. With state, the desk says no itself, the office hears nothing, and the thief brings the code from the log and is in as Marta. Source: scenes.state.out.*

So a lock more has made the house weaker, because it says no at the wrong moment. Whoever refuses something that is good only once has to **use it up** as well. This rule is good for every slip of paper in this chapter. In our Rust house, the question for a passkey is taken out of its drawer before we look at anything else, and now you know why.

### And the third thief?

He reads everything at once, and against him, only one word helps: `asked`. The office shows Marta a page, *do you want to go to the desk now?*, and she says no, because she has not wanted to go anywhere. The command `scenes.py enough` looks for the smallest sets with which each thief reaches nothing. For the third one, there are only two of them, and in both, somebody asks Marta:

```text
quick (he reads every address, and he is quicker than she is):
    asked + nonce
    asked + riddle
```

This is the only one of the six words that depends on a human being. She may click on *yes* without reading. So the better answer is not to let him read. The code should not stand in an address at all. Many offices can send it in a form instead, and then it does not get into any log.

How far can we trust such a game? It proves something about our stage, and not about the world. What we have forgotten to put on it, the program does not find. We had a mistake of this kind ourselves. In the first version, a no of a house ended the story, as if the thief had learned nothing from it. Then everything looked wonderful. **What a thief has read, he has read, also if somebody said no afterwards.** There are large tools for such questions, and with them, people have [examined OAuth](https://doi.org/10.1145/2976749.2978385) much more thoroughly than we have.

***How do we know that a door is closed?*** Not because we cannot think of a way in. Because something without any imagination has tried them all.

## Summary

- **Three questions, three places.** *Who is it?* is answered at the door, once. *How do we remember it?* is a badge. *What may he do?* is asked at every single step. Whoever mixes them up builds a hole.
- **There are three kinds of proof**: something that she knows, that she has, or that she is. Two proofs only count as two if they are of different kinds.
- **The most important question about a proof is whether the secret leaves her hand.** A password, a code and six digits can be typed in at a false door. A passkey cannot, because the browser itself writes down where she stands.
- **Do not protect passwords. Do not have any.** If you need them, stir them with Argon2id, salt and pepper, and let only a few people stir at the same time. Fifteen signs, no rules about capital letters, and no word that every thief knows.
- **Count the tries over all guests together.** Fifty tries a day are harmless for one guest. For ten thousand of them, one door opens every second day.
- **A sensor makes two kinds of mistakes, and the threshold only moves them around.** A finger is not a secret, and nobody can change it. It is a good second lock on a drawer that a thief first has to steal.
- **For every look at a letter, there is a thief for whom it was made.** We have left out one after the other, and each time, somebody came in.
- **After the best sign-in of the world, a badge is only a word.** Roll it with dice, keep only its hash, give it two ends, and write a new one after every proof. It does not belong in any log.
- **A JWT is readable for everybody, and good until its end.** It is right between houses. For people who come back to the same house, a random word and a table are faster, and one can take them back.
- **OAuth is about what a program may do, OpenID Connect about who somebody is.** The riddle, the exact address and *only once* belong together. And whoever refuses something that is good for one time has to use it up.
- **What no rule allows is forbidden.** Let the answer be a value that nobody else can make, and nobody can forget to ask. Look and do it in one step. And let the database have a net of its own.
- **A house is as safe as its back door.** A second key, paper, somebody who knows her, or three days of patience. Nobody comes back because he knows the right answers.

### Words

| Word | Meaning |
| --- | --- |
| **Authentication** (**AuthN**) | To find out who somebody is |
| **Authorization** (**AuthZ**) | To decide what he may do |
| **Factor**, **2FA**, **MFA** | A kind of proof. Two of them, or more, of different kinds |
| **OTP**, **TOTP** | Digits that are good once. The same, calculated from the clock |
| **Phishing** | A false door that looks like the right one |
| **SIM swap** | Somebody takes over the number of a phone |
| **Push fatigue** | To ask until she is tired and taps *yes* |
| **Credential stuffing** | To try the lost passwords of one house at all others |
| **Salt**, **pepper** | Random bytes next to each password. One more secret that stands in another place |
| **FMR**, **FNMR** | How often a stranger comes in. How often the owner has to try again |
| **Challenge** | A question that nobody has ever asked before |
| **Liveness detection** | Is something alive in front of the sensor? |
| **Passkey**, **WebAuthn** | A pair of keys for one single house, and the standard for it |
| **Relying party**, **origin** | The house that believes a key. The page on which she stands |
| **Session**, **bearer token** | What the house remembers. A word that is good for whoever carries it |
| **CSRF** | A page of somebody else sends a form, and her cookie comes along |
| **JWT**, **claim** | A readable letter with a seal. One sentence in it |
| **OAuth 2.0**, **OpenID Connect** | How a program gets a small right. How one house vouches for a person |
| **PKCE**, **state**, **nonce** | The riddle, the word in her pocket, and the word in the letter |
| **Scope** | What a ticket is good for |
| **SAML**, **Kerberos** | An older way in which one house vouches for another. The tickets inside of an office |
| **API key**, **mTLS** | A password for a program. A certificate on both sides of the line |
| **RBAC**, **ABAC**, **ReBAC** | Rules by role, by facts, by relation |
| **BOLA** | Nobody has asked whether this thing is hers |
| **Step-up** | To ask for a fresh proof before something dangerous |
| **Risk-based authentication** | To ask for more if something looks strange |
| **Row level security** | The table itself looks at every row |

## Exercises

1. **L2.** Know, have or are? And how close does a thief have to come? (a) The number of a bank card at a machine. (b) A signature on paper. (c) The name of your first teacher. (d) A code in an e-mail. (e) The picture in a passport. Are a password and the name of your first teacher two factors?
2. **L2.** Marta uses a password manager. It fills in her password only if the address is the right one, and she never types it by hand. Which rule in `thief.py` do you have to take away for her, and what changes in the table?
3. **L2.** Somebody has looked over Marta’s shoulder, and has written down two numbers from her app. Can he calculate the third one? And what if he has photographed the square picture, a year ago?
4. **L3.** Five tries for each message, ten messages a day, 10,000 guests. How many doors open in a year? What do eight digits change, and what do three messages a day change?
5. **L3.** A colleague keeps the six digits as SHA-256. “It is a hash”, he says, “so nobody can read it.” How long does a thief need who has read our board? And why does the pepper help here?
6. **L3.** A sensor lets in one stranger of 50,000. (a) Ana teaches it five fingers. (b) It hangs at the door of an office, and nobody says his name. How often is a stranger taken for somebody, with 50, with 1,000 and with 10,000 people? (c) For how many people is it good enough, if this may happen once in a hundred times?
7. **L3.** You find a table with 214 rows of SHA-256, without any salt. Two rows are equal. What does a thief learn from this at once? What do you do today, what when somebody signs in, and what after a year?
8. **L3.** Rides has a blog at `blog.rides.example`, and an advertising company looks after it. Somebody proposes to accept a passkey from every page that ends with `rides.example`. What can happen?
9. **L3.** “Cookies are old”, says a colleague. “We keep the badge in `localStorage`.” What gets better, and what gets worse?
10. **L4.** Somebody writes a note also for badges that we do not know, so that we do not have to ask the table again. What happens if a thief tries out random words?
11. **L4.** The number of a letter (`jti`) lies in Redis for six minutes. Why not five, and why not a day? What happens if somebody empties this Redis?
12. **L4.** The hotel would like to have a guard at night. He may see what was lost, but he may not have anything brought home. What has to change, and where?
13. **L4.** Take away the question with `FOR UPDATE` in `dismiss`. Write down the order of steps after which the hotel has no manager. Why does the rule not notice it?
14. **L4.** Your program is the owner of all tables, and it has row level security. What does it protect you from? What do you have to change?
15. **L4.** Build Marta’s door in Rust. Which steps of the dance does our desk have to do itself? What does it have to keep, where, and for how long? Which two libraries would you look at?
16. **L4.** The help desk asks for a button: *let her in*. Write down what has to happen before, during and after somebody presses it.
17. **L5.** Riddle, exact address, only once. Leave out one of the three, and find out for each case what the second thief reaches. Try it with `scenes.py late …`.
18. **L5.** Why are the five settings of OWASP not equally expensive for a thief, although they cost us the same? Our house has 4 GiB left. How many people can sign in at the same moment with the first setting, and how many with the last one?

### Answer sketches

1. (a) Two kinds: she *has* the card and *knows* the number, and a thief has to steal the one and see the other. (b) What she *is*, or at least does. Everybody who has a letter from her can copy it. (c) She knows it, and so do many others. (d) It proves that she can open her mailbox. So it is as good as the door of this mailbox. (e) What she is, but somebody has to look at it. A password and the teacher are both things that she knows. This is one factor, twice.
2. *our house asks for her password + she stands at the false door → she types her password there*. For the third thief, the first door is closed now. For the doors 3 to 6, he needs the first thief as a helper, who knows the password from another house. Nothing else changes. So a password manager is the best thing that you can do on your own.
3. No. Out of two numbers, or two million, nobody can calculate the secret of an HMAC. But the picture *is* the secret. Whoever has it has the same app as she.
4. Half a door each day, so about 180 in a year. With eight digits, it is one door in 200 days, so about two in a year. With three messages a day instead of ten, it is about 55. Best of all: let as many guests as possible come with a key, and switch off the digits for them.
5. Less than a second, in Python. There are only a million numbers, and he tries them all. With the pepper in it, he does not know what to calculate, as long as he has only read the board.
6. (a) One of 10,000. (b) 0.1, 2.0 and 18.1 of 100 times. (c) For no more than 502.
7. These two people have the same password. It is probably a simple one, so he begins with it. Today: stir all rows once more with Argon2id, salt and pepper, and burn the old table, also in the backups. When somebody signs in: stir the password itself. After a year: whoever has not come gets no way in with his old password any more.
8. The browser allows a page of `blog.rides.example` to ask for keys of `rides.example`. So if there is one hole in the blog, a script of a thief stands there, asks our house for a question, lets Ana sign it, and brings the answer to our door. The most carelessly built page of all decides about the house. Accept exactly the addresses at which people sign in.
9. Better: it does not come along by itself, so forms on the pages of others can do nothing. Worse: every script on the page can read it, also the one of a thief, and he can take it home. A cookie with `HttpOnly` can be misused as long as he sits in her page, but not taken along. A look at `Origin` closes the first hole. Nothing closes the second one.
10. Each word gets a note, and our desk is full after 10,000 of them. Then the good notes have to go, and every guest walks to the table again. And all of this only to remember that there is nothing.
11. A letter may be good for five minutes, and we forgive its clock 30 seconds in both directions. After six minutes, it is too old in any case, so the number is no longer needed. If the Redis is empty, every letter of the last minutes can come a second time. This is one of the reasons why it needs a room of its own, in which nothing is thrown away.
12. A new role, and the wish `Counter` has to become two: `See` and `Bring`. Then the shelf can no longer decide at its own door. The counter has to ask the rule before it calls `bring`, and both doors need a new answer, 403. The compiler finds all these places as soon as `bring` asks for an `Allowed<Bring>`.
13. Teresa asks how many managers stay: one. Paulo asks: one. Teresa deletes Paulo. Paulo deletes Teresa. Each of them has seen the world before the other one has changed it. The rule is right both times. It was asked too early.
14. From nothing: the owner does not see the rule at all. Give the tables to a role that only changes them, and let the program work as another one. Or write `ALTER TABLE … FORCE ROW LEVEL SECURITY`.
15. Make the three words, send her to the office, look at `state` when she comes back, change the code for a letter, and check it: seal, `iss`, `aud`, `exp`, `nonce`. The three words lie in Redis for ten minutes, under a name that stands in a cookie, and they are taken out before anything else happens. `openidconnect` and `oauth2` are the usual libraries. But look at their age first.
16. Before: call back on the number that we have known for a long time, and somebody who knows her confirms it. During: a second person has to press the button, too, and it gives her an invitation for one new key, and not a badge. After: all old badges are gone, a message goes out on every way, a line stands in the journal, and somebody reads these lines every week. And for a day, she cannot invite or dismiss anybody.
17. Without the riddle, Marta is in as him. Without the exact address, he is in as Marta. Without *only once*, he is in as Marta as well.
18. We pay for the pages that we stir, and this is about 36 to 46 MiB each time. A thief also pays for the room in which they lie, for as long as it takes. With one pass, he needs all 46 MiB the whole time. In 4 GiB, there is room for 89 people with the first setting, and for 585 with the last one.

## Interview questions

- **L2. What is the difference between authentication and authorization?** The first one finds out who somebody is, once, at the door. The second one decides what he may do, at every single step. A session connects the two. Most holes come from a house that has done the first one very well and has forgotten the second one.
- **L2. Why are a password and a security question not two factors?** Both are things that she knows. One thief at one keyhole hears both. Two factors have to be of different kinds, so that he needs two different ways to steal them.
- **L2. A user gets a code by SMS and types it in. Against what does this help, and against what not?** It helps against somebody who only has her password. It does not help against a false door that passes the code on, or against somebody who has taken over her number. I would use it for the beginning, and offer a passkey as soon as she is inside.
- **L3. How do you store passwords?** If I can, not at all. If I must, with Argon2id, 19 MiB and two passes or more, a salt for each one, and a pepper that is not in the database. I limit how many are stirred at the same time, I stir for unknown names as well, and I stir again with better settings when somebody signs in.
- **L3. Why does a password hash need memory?** A thief guesses with thousands of small cores. If each guess needs 19 MiB, only a thousand of them fit onto a card, no matter how many cores it has. Time alone hits him and me equally. Room hits him harder.
- **L3. How does a passkey work, and why is it safe against phishing?** The device has a pair of keys for one house. The house sends a random question, and the device signs it together with a note of the browser, in which the address of the page stands. On a false page, there is no key for it, or the address is wrong. The user does not have to notice anything.
- **L3. Is a fingerprint a password?** No. It is not secret, and one cannot change it. It opens a key in the device. The server never sees it. It only learns that the device has recognised its owner.
- **L3. What are FMR and FNMR?** How often a stranger is accepted, and how often the owner is refused. Both depend on the same threshold, and if one gets better, the other one gets worse. I would never accept one of the two numbers without the other one. And if we compare with *n* people, the chance of a false match grows nearly *n* times.
- **L3. What makes a good session token?** At least 128 random bits, only its hash in the database, an end in any case and one if nobody uses it, a new one after each sign-in, and I can delete it. In a browser, it is a cookie with `HttpOnly`, `Secure`, `SameSite` and `__Host-`.
- **L4. JWT or sessions?** If people come back to our own house, a random token and a table, with a cache in front of it. It is faster than checking a signature with a public key, and I can take it back at once. A JWT is right between houses, for a short time, and for one reader.
- **L4. What can go wrong when you verify a JWT?** That I believe the letter about how to check it: `alg: none`, or a public key that is used as a shared secret. That I do not look at the audience, the issuer, the end or the type. And if it should only be good once, I have to remember its number.
- **L4. How should one service prove to another one who it is?** Not with a password that both of them know. In a cloud, with the identity that the platform gives it. Between two companies, with a signed letter that is good for minutes, or with a certificate on both sides. An API key only if there is nothing else: random, hashed, with an end, and with few rights.
- **L4. Explain the authorization code flow with PKCE.** The app makes a random answer, and sends its hash along with the user to the authorization server. The server sends her back with a code. The app changes this code for tokens, on a line of its own, and shows the answer. So a stolen code is worth nothing. The redirect address has to fit exactly, and the code is good once.
- **L4. What is the difference between an ID token and an access token?** The ID token tells my app who has just signed in, and it is addressed to my app. The access token is for the API, and it says what the bearer may do. If I use an access token as a proof of identity, any other app that has one can come in as her.
- **L4. How do you prevent IDOR, or BOLA?** Every query carries the owner in its condition, and somebody else’s thing looks exactly like one that does not exist. I put the decision into a type that only the policy can make, so that nobody forgets it. And in PostgreSQL, row level security is a second net. Then I test it with two users.
- **L4. RBAC or ABAC?** I begin with roles, because everybody understands them. I add facts, such as a fresh proof or a limit, where a role is too coarse. And for *who may see this one document*, I need relations. The rules stand in one place, without a database, so that I can test all of them.
- **L4. A user has lost her phone and all her codes. What do you do?** Nothing that depends on what she knows. If somebody who knows her can confirm it, this is the best way. If not, she has to wait for some days, and we tell it on all channels, also inside of the app where she is still signed in. If the real owner answers, it is over.
- **L4. After five wrong passwords, you lock the account. What is wrong with this?** I have given everybody a way to lock her out. And I do not see a thief who tries one password with ten thousand accounts. I would rather slow down, count over all accounts together, and never lock the passkey.
- **L5. A client checks `state` before it exchanges the code, and rejects a bad one. Where is the problem?** The code has not been used. It is still good, and it stands in an address that may be in a log. If the attacker has started the flow with his own PKCE challenge, he can use it. Whoever rejects a one-time value should also burn it, and the server should ask the user before it sends her anywhere.

## Further reading

- **For everybody.** [Arrest Memorable](https://people.wku.edu/nathan.love/Multi-handouts/coras_arrest_memorable.pdf) by Jean de Coras, 1561, translated by Jeannette K. Ringold and Janet Lewis. The judge himself tells the story of Martin Guerre. And *The Return of Martin Guerre* by Natalie Zemon Davis, 1983: what a historian found in the archives, and what Bertrande may have known all along.
- **For everybody.** [The mechanics of a sophisticated phishing scam and how we stopped it](https://blog.cloudflare.com/2022-07-sms-phishing-attacks), from Cloudflare, 2022. Minute by minute, with pictures of the false door.
- **L3.** [NIST SP 800-63B](https://pages.nist.gov/800-63-4/sp800-63b.html), fourth edition, 2025. How a whole country signs in. It is long, but it can be read, and it gives a reason for nearly every number.
- **L3.** The cheat sheets of OWASP on [passwords](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html), [sessions](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) and [authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html). Short, and somebody looks after them. Come back to them once a year.
- **L3.** [Password Security: A Case History](https://doi.org/10.1145/359168.359172) by Robert Morris and Ken Thompson, 1979. Six pages in which salt and slow stirring are invented.
- **L3.** [The Science of Guessing](https://doi.org/10.1109/SP.2012.49) and [The Quest to Replace Passwords](https://doi.org/10.1109/SP.2012.44) by Joseph Bonneau and others, both from 2012. The second one compares 35 ways to sign in with 25 questions. Our table of thieves is a small child of it.
- **L4.** [Web Authentication, Level 3](https://www.w3.org/TR/webauthn-3/), W3C, 2026. Read the two chapters about what a house has to look at, and lay `passkey.py` next to them.
- **L4.** [Best Current Practice for OAuth 2.0 Security](https://www.rfc-editor.org/rfc/rfc9700), RFC 9700, 2025, and [JSON Web Token Best Current Practices](https://www.rfc-editor.org/rfc/rfc8725), RFC 8725, 2020. Two collections of everything that has already gone wrong.
- **L4.** [The Protection of Information in Computer Systems](https://doi.org/10.1109/PROC.1975.9939) by Jerome Saltzer and Michael Schroeder, 1975. Eight principles, and not one of them is old.
- **L4.** [Zanzibar: Google’s Consistent, Global Authorization System](https://www.usenix.org/conference/atc19/presentation/pang) by Ruoming Pang and others, 2019. How one asks *may he?* a few million times in every second.
- **L5.** [Argon2](https://www.rfc-editor.org/rfc/rfc9106), RFC 9106, 2021. With the numbers for every step, so you can build it yourself.
- **L5.** [A Comprehensive Formal Security Analysis of OAuth 2.0](https://doi.org/10.1145/2976749.2978385) by Daniel Fett, Ralf Küsters and Guido Schmitz, 2016. Our little game with the thief, done properly. They found four new ways in.

In Artigat, they looked at a man’s scars, his shoes and his memory. They listened to 150 people. In the end, a wooden leg came through the door, by pure chance and just in time. What would have helped them? A small thing that Martin had taken with him in 1548, and of which the other half lay at home, such as the two halves of a broken coin. People had known this trick since antiquity. But who thinks of it when somebody walks out of the door in anger?

At eleven o’clock in the evening, Clara gets a message from Oscar. It is a link, and it is good for one day and for one time. She opens it, and her phone asks for her finger.

“I am in”, she writes.

“As whom?”, asks Oscar.

“As myself.”

“You see”, writes Oscar. “This is what is new.”

She asks for the list of the hotel once more. *We know you, but this is not for you*, says the house. On the next morning, Nuno’s program sends its first letter with a seal, and gets a badge for an hour. In thirty days, `hotel-harbour` will be a word again, and nothing else.

***Who is standing at the door, how do we know it, and what may he do?*** We can answer this now, for everybody who comes to the door. But on the second of January, when Oscar opens the log, he sees somebody who has not come to the door at all. Since four in the morning, he has been walking around the house. He tries every window. He types signs into our search that no guest would ever type, and he does it four times in every second. He does not want to be anybody. He only wants to know whether we have forgotten something.

Chapter 6.10 is about him.

---

[Contents](../README.md) · [Part VI](README.md) · [← 6.8 Caching](08-caching.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
