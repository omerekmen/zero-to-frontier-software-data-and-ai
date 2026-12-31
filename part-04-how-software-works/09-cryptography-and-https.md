# 4.9 Cryptography and HTTPS

[Contents](../README.md) · [Part IV](README.md) · [← 4.8 HTTP and the web](08-http-and-the-web.md) · [4.10 What a server is →](10-what-a-server-is.md) · [Code](code/)

Ana sits in a café and asks Rides for the price of a ride. Her question travels through the router of the café, and you know from the last chapter what it looks like: plain text. Whoever owns this router can read where Ana wants to go. He can copy her ticket, and be Ana for the rest of the day. He can even change the price on its way back to her.

In this chapter, you take this power away from him. You write every tool yourself, from the fingerprint of a text up to the language TLS 1.3, and in the end a real Chrome talks to a server whose locks you have made by hand. On the way, you learn how two strangers agree on a secret while everybody listens, why the passport of a server is no secret at all, and what your browser wants to tell you with its warnings. Then you put the home-made tools back into the box, because real data deserves tools that many people have examined. Finally, you run all this for a large site, and you look at computers that do not exist yet, but that already change the first message of your browser.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, see for yourself, formal setup, the worked example, the first code | Say what HTTPS promises and what it does not, understand the warnings of a browser, and explain how two people agree on a secret in public |
| L3 | + The cipher, the curve, the signature, the passport, the handshake, in practice, Rust | Follow a connection of TLS 1.3 message by message, give a site HTTPS and keep it running, and choose the right tool for every secret |
| L4 | + The end of the Rust layer, guarantees and limits, the computers of tomorrow, at scale and in production | Say which mistakes break a good cipher, know what stays visible, and run keys and certificates without a bad surprise |
| L5 | + The questions at the end of the last two layers | Plan who holds which key, how it is changed, and how a company moves to new methods |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.6 Networks](06-networks.md) | Packets, trips there and back, and who stands on the way | L2 |
| [4.7 DNS](07-dns-domains-and-hosting.md), domains and hosting | Who owns a name, and how to prove it | L2 |
| [4.8 HTTP and the web](08-http-and-the-web.md) | The letters that we close now, and the tickets in them | L2 |
| [2.1 Programming from zero](../part-02-programming-and-tools/01-programming-from-zero.md) and [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Code | L2 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |

The programs were run with Python 3.15.2 (with OpenSSL 3.5.10), Rust 1.100.1 and Chrome 153 on Linux 6.18. Almost everything is our own code. Only `vault.py` uses a package, `cryptography` 51.0.1, and two real servers, nginx 1.30.9 and Caddy 2.11.9, test our settings. Distances come from the artificial wire of chapter [4.6](06-networks.md). Times are ranges over four runs.

> **This code is for learning.** It gives the right answers, and its tests compare it with the standards, with OpenSSL and with Chrome. But it needs a different time for different secrets, and nobody else has examined it. Never protect real data with it.

## [L2] The big idea

### A closed letter makes three promises

- **It is secret.** Nobody on the way can read it.
- **It is unchanged.** Nobody can change a word on the way without being noticed.
- **It comes from the right one.** It really comes from the person whose name stands on it.

Many people think only of the first promise. But a secret letter to the wrong person helps nobody, and for a bank, a changed number is worse than a number that somebody has seen.

**HTTPS** is HTTP in closed letters, and the S stands for *secure*. The questions and answers of chapter [4.8](08-http-and-the-web.md) stay exactly as they were. Only a new layer between HTTP and TCP closes them on one side, and opens them on the other. This layer is called **TLS**, for *Transport Layer Security*. Its forerunner was called SSL, and many tools still say SSL when they mean TLS.

![With HTTPS, the café still carries the letters, but it cannot open them. What a café can read of the same question · above without a lock, below with one](images/09-1-with-https-the-cafe-still-carries.png)

*What a café can read of the same question · above without a lock, below with one*

### How do two strangers get the same key?

If Ana and Rides have the same key, they can close and open their letters. But they have never met before. If Ana simply sent a key, the café would copy it. For thousands of years, this was the end of the story: somebody had to carry the key first, in a pocket or in a diplomatic bag.

In 1976, Whitfield Diffie and Martin Hellman showed a way out that still feels like magic. Both sides roll a secret number, and each of them says aloud what it has calculated from it. Everybody may listen. In the end, Ana and Rides know the same secret, and nobody else does. You will do this with a pencil in a few minutes.

### And who is at the other end?

One hole remains. The café stands in the middle. What if it says to Ana: *I am Rides*? Then Ana shares a perfect secret with the wrong one.

So Rides needs a passport. An office that the browser of Ana already knows makes sure that the name `rides.example` and a certain key belong to the same owner, and it confirms this with a signature. Such a passport is called a **certificate**. It is public, and everybody may copy it. But only the server that owns the secret half of the key can use it, and this half never leaves the server.

## [L2] See for yourself

### The café on your own computer

The program `cafe.py` plays the whole scene with three threads: Ana, the router of the café, and the server of Rides. First without a lock:

```text
HTTP
    Ana sees:       7.05
    the café reads: GET /price?from=Airport&to=Museum HTTP/1.1
                    Cookie: ticket=old9zykzs97rUZLwkmgwqeVe
HTTP, and the café changes the answer
    Ana sees:       1.05
```

The café has written down the question and the ticket. And with one line of code, it has turned 7.05 into 1.05. Ana has no chance to notice this. Now the same with HTTPS:

```text
HTTPS
    Ana sees:       7.05
    the café reads: rides.example
                    1,730 bytes there, 2,883 back
HTTPS, and the café changes a byte
    Ana sees:       record layer failure
HTTPS, and the café shows a passport of its own
    Ana sees:       certificate verify failed: unable to get local issuer certificate
    the café reads: nothing
```

The café still carries every letter. But it reads only one name, and it sees how many bytes go there and back. As soon as it changes one byte, Ana refuses the letter. And when it claims to be Rides, the program of Ana looks at the passport, finds an office that it does not know, and says nothing more. So the café does not even learn what she wanted to ask.

The last scene is the most important one for everybody who writes programs:

```text
The same, but Ana does not look at passports
    Ana sees:       7.05
    the café reads: GET /price?from=Airport&to=Museum HTTP/1.1
                    Cookie: ticket=old9zykzs97rUZLwkmgwqeVe
```

Here, somebody has switched off the check of the passport. Many libraries call this `verify=False`, and `curl` has the option `-k`. People do it because an error goes away, and then everything seems to work. Everything is even encrypted. But the letters are closed for the café, and not for Rides.

### What your browser wants to tell you

Click on the symbol to the left of an address, and then on the line about the connection. There, you can look at the passport of the site: for which names it is good, which office has signed it, and on which day it ends.

If something is wrong, the browser stops, and shows a warning instead of the page. For each of the five codes in this table, the program `wrong.py` builds a server with exactly this mistake, and asks a real Chrome what it thinks:

| Chrome says | What it means | What you can do |
| --- | --- | --- |
| `ERR_CERT_DATE_INVALID` | The passport has run out, or the clock of your computer is wrong | Look at your clock. If it is right, the owner has forgotten something. Come back later |
| `ERR_CERT_COMMON_NAME_INVALID` | This passport belongs to another name | Look for a typing error. Otherwise, leave |
| `ERR_CERT_AUTHORITY_INVALID` | No office that your browser knows has signed it | In a hotel or on a train, the login page of the network may stand in the way. Everywhere else, leave |
| `ERR_SSL_VERSION_OR_CIPHER_MISMATCH` | The server knows only old methods, which are not safe any more | Nothing. The owner has to update it |
| `ERR_SSL_PROTOCOL_ERROR` | The other side does not speak TLS at all | Look at the port in the address |
| Not secure | The page has come with plain HTTP | Read it if you like, but type nothing |

Never go on because you are in a hurry. A page that wants a password or the number of a card needs a good passport.

### What the lock does not say

A good passport says: you really talk to the owner of this name, and nobody else reads along. It does not say that the owner is honest. Thieves get such a passport as quickly as Rides does, because the offices only check who controls the name. So read the name first, letter by letter, and remember the look-alikes of chapter [4.7](07-dns-domains-and-hosting.md).

This misunderstanding is common. In a study of Google, [only 11 percent of the people](https://blog.chromium.org/2023/05/an-update-on-lock-icon.html) knew exactly what the little lock in the address bar meant. So Chrome replaced it with another symbol in 2023.

## [L2] Formal setup

### Who is the enemy?

Before we choose tools, we say against whom. The usual assumption is strict: the network belongs to the enemy. He reads every packet. He can hold it back, change it, send it twice, or write a new one. Only the computers of Ana and of Rides are out of his reach, and he cannot calculate for longer than the age of the universe.

The second rule is old. In 1883, Auguste Kerckhoffs asked that a method for secret letters must stay safe even if the enemy knows everything about it. Only the key has to be secret. This is wise, because a secret method is known to everybody who has ever worked with it, and nobody can replace it overnight. A key is replaced in a second. So every method in this chapter is public, and the best people of the field have tried to break it for years.

### The toolbox

| Tool | What it does | We build | Who needs a key |
| --- | --- | --- | --- |
| **Fingerprint** (hash function) | Turns any text into 32 bytes. Nobody can find a second text with the same ones | SHA-256 | Nobody |
| **Label** (MAC) | A fingerprint that only friends can calculate | HMAC, Poly1305 | Both sides, the same secret one |
| **Encryption** | Turns a text into noise, and the noise back into the text | ChaCha20 | Both sides, the same secret one |
| **Closed letter** (AEAD) | Encryption with a label, so nobody can read it or change it | ChaCha20-Poly1305 | Both sides, the same secret one |
| **Key agreement** | Two strangers find a common secret while everybody listens | X25519 | Everybody has a secret number and a public one |
| **Signature** | One person writes it, and everybody can check it | ECDSA with P-256 | The secret half writes, the public half checks |
| **Certificate** | Says whom a public key belongs to | X.509 | An office signs it |

The tools with one common key are called **symmetric**. They are quick, and they close every letter. The tools with a secret and a public half belong to **public-key cryptography**. They are slow, so HTTPS needs them only in the first moment, to find a key for the quick ones.

Three equations say what we expect. A letter that was closed with the key *k* and the number *n* opens again, and every changed one is refused:

```math
\mathrm{open}(k,\, n,\, \mathrm{close}(k,\, n,\, \mathrm{text})) = \mathrm{text}
```

Both sides find the same secret, each with its own secret number and the public number of the other:

```math
\mathrm{agree}(x,\, \mathrm{public}(y)) = \mathrm{agree}(y,\, \mathrm{public}(x))
```

And whatever the secret half has signed, the public half accepts:

```math
\mathrm{check}(\mathrm{public}(x),\, \mathrm{text},\, \mathrm{sign}(x,\, \mathrm{text})) = \mathrm{yes}
```

### How large is a large number?

Somebody has a closed letter, and simply tries all keys. How long does this take with a million million attempts per second? The program `bits.py` calculates it:

```text
  40 bits:  1.1e+12 keys,      1.1 seconds
  56 bits:  7.2e+16 keys,       20 hours
  80 bits:  1.2e+24 keys,  3.8e+04 years
 128 bits:  3.4e+38 keys,  1.1e+19 years
 256 bits:  1.2e+77 keys,  3.7e+57 years
```

The universe is about 1.4 × 10¹⁰ years old. So 128 bits are enough, if trying is the only way. Every further bit doubles the work.

For some methods, people know better ways than trying, and these methods need longer numbers. We say that a method has a *strength* of 128 bits if the best known way needs about 2¹²⁸ steps:

| Method | Bits for this strength | Why |
| --- | --- | --- |
| AES, ChaCha20 | 128, but ChaCha20 always takes 256 | Nothing much better than trying is known |
| Fingerprints | 256 | Among 2¹²⁸ texts, two have the same one by chance. For the same reason, two people in a small group often share a birthday |
| Curves (X25519, P-256) | 256 | The best known way needs about 2¹²⁸ steps |
| RSA, and powers modulo a prime | about 3,072 | Much better ways than trying are known |

## [L2] Worked example: a secret in front of all ears

For a first attempt, Ana and Rides need only a pencil. Everybody knows two numbers, the prime 47 and the start 5. And we calculate *modulo* 47: only the rest after a division by 47 counts. It is like a clock with 47 hours, on which 50 o’clock is the same as 3 o’clock.

1. Ana rolls a secret number, 12, and calculates 5¹². She does not need eleven multiplications, because squares are quicker: 5² is 25, 5⁴ is 25 × 25 = 625, which leaves 14, and 5⁸ is 14 × 14 = 196, which leaves 8. Then 5¹² is 8 × 14 = 112, and this leaves **18**.
2. Rides rolls 29, which is 16 + 8 + 4 + 1. The missing square 5¹⁶ is 8 × 8 = 64, which leaves 17. Then 17 × 8 × 14 × 5 leaves **26**.
3. Ana sends 18, and Rides sends 26. The café writes both numbers down.
4. Ana takes the 26 and her own secret, and 26¹² leaves **16**. Rides takes the 18 and its own secret, and 18²⁹ leaves **16**, too.

![Two numbers cross the café, and the secret never does. Agreeing on a secret in public · blue: both have the same number](images/09-2-two-numbers-cross-the-cafe-and.png)

*Agreeing on a secret in public · blue: both have the same number*

Both have the same number, because it does not matter in which order one multiplies the two secrets:

```math
(5^{29})^{12} = 5^{29 \cdot 12} = (5^{12})^{29}
```

And the café? It knows 47, 5, 18 and 26. To find the 16, it needs one of the two secrets: 5 to which power leaves 18? For this way back, nobody knows a quick recipe. It is called the **discrete logarithm**. With our small numbers, the café tries 5¹, 5², 5³ and so on, and after 12 steps, it knows everything. So real numbers must be larger. The program `agree.py` measures what this means for both sides:

```text
bits   Ana needs   the café needs
  16      0.5 µs         0.003 s
  20      0.5 µs         0.040 s
  24      0.8 µs         0.726 s
  26      0.8 µs         2.980 s
 256     96.3 µs   about 10^62 years
```

Every new bit doubles the work of the café, and Ana hardly notices it. This is the heart of all public-key cryptography: a way that is easy in one direction, and hopeless in the other.

One honest remark. In this table, the café tries one number after the other. For powers modulo a prime, people know much better ways, so real primes for this purpose have about 3,000 bits. The curves later in this chapter do not have this weakness, and 256 bits are enough for them.

What you have just done is the **Diffie–Hellman** key agreement of 1976. It protects Ana against everybody who only listens. But it does not tell her with whom she shares her secret. If the café answers in place of Rides, it finds one secret with Ana and another one with Rides, and sits in the middle again. For this, we need the passport.

## [L2] Code: a fingerprint of any text

### Stir until nobody finds the way back

In chapter [4.8](08-http-and-the-web.md), every version of a file got its own name from its fingerprint. This is SHA-256, the usual recipe for it. It cuts the text into blocks of 64 bytes, and stirs each of them into a state of eight numbers:

```python
def turn(word: int, by: int) -> int:
    """Moves all bits to the right. What falls out comes in again on the left."""
    return (word >> by | word << 32 - by) % LIMIT


def stir(state: list[int], block: bytes) -> list[int]:
    """Mixes 64 bytes of the text into the state, in 64 rounds."""
    words = [int.from_bytes(block[place : place + 4]) for place in range(0, 64, 4)]
    for i in range(16, 64):
        near, far = words[i - 2], words[i - 15]
        near = turn(near, 17) ^ turn(near, 19) ^ near >> 10
        far = turn(far, 7) ^ turn(far, 18) ^ far >> 3
        words.append((words[i - 16] + far + words[i - 7] + near) % LIMIT)
    a, b, c, d, e, f, g, h = state
    for word, constant in zip(words, ROUNDS, strict=True):
        one = h + (turn(e, 6) ^ turn(e, 11) ^ turn(e, 25)) + (e & f ^ ~e & g)
        one += word + constant
        two = (turn(a, 2) ^ turn(a, 13) ^ turn(a, 22)) + (a & b ^ a & c ^ b & c)
        h, g, f, e = g, f, e, (d + one) % LIMIT
        d, c, b, a = c, b, a, (one + two) % LIMIT
    new = (a, b, c, d, e, f, g, h)
    return [(old + word) % LIMIT for old, word in zip(state, new, strict=True)]


def sha256(text: bytes) -> bytes:
    zeros = bytes(-(len(text) + 9) % 64)
    padded = text + b"\x80" + zeros + (8 * len(text)).to_bytes(8)
    state = START
    for place in range(0, len(padded), 64):
        state = stir(state, padded[place : place + 64])
    return b"".join(word.to_bytes(4) for word in state)
```

You need not follow every line. Look at the ingredients: additions, turned bits, and comparisons of bits. Each step is simple, and none of them is secret. But after 64 rounds, every bit of the text has touched every bit of the state, and nobody knows a way back. This is the result:

```text
'The ride costs 7.05 euros'  a4de26e77524fdd190bb2ec261ab7a8fd269a7016d6d2f29505ccd2574dc9727
'The ride costs 7.06 euros'  8fe74b2da32033460c0e9bb111c9428efdf1bd2358886c79571062cc02089eba
''                           e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
One character has changed, and 122 of 256 bits with it.
```

The same text always gives the same 32 bytes, on every computer in the world. A small change turns about half of all bits. And nobody has ever found two texts with the same fingerprint.

**A detail for suspicious people.** The recipe needs 72 constants. If one person chose them, he could hide a back door in them. So the authors took the digits behind the point in the square roots and cube roots of the first prime numbers. Our program calculates them again, and everybody can see that nothing is hidden.

### Where you meet fingerprints

- **Is it the same package as yesterday?** The lock files of uv and Cargo contain the fingerprint of every package (chapter [0.9](../part-00-orientation/09-your-workstation.md)).
- **Is it the same image?** The name `nginx@sha256:…` can never mean another one.
- **Has the file arrived complete?** Many download pages show a fingerprint, and the tool `sha256sum` calculates yours.

Be careful with the last one. If the fingerprint stands on the same page as the file, it protects you only against mistakes on the way. Whoever can replace the file can also replace the number next to it.

Two older recipes are still around, MD5 and SHA-1. For both of them, people have made different files with the same fingerprint. Never use them where somebody could cheat.

### A fingerprint that only friends can make

Rides sends Ana a price and its fingerprint. Does this help against the café? No. The café changes the price, and calculates a new fingerprint. A secret key has to be a part of the recipe, and the result is called an **HMAC**:

```python
def hmac(key: bytes, text: bytes) -> bytes:
    """A fingerprint that only somebody with the key can calculate."""
    if len(key) > 64:
        key = sha256(key)
    key = key.ljust(64, b"\0")
    inner = sha256(bytes(byte ^ 0x36 for byte in key) + text)
    return sha256(bytes(byte ^ 0x5C for byte in key) + inner)
```

Why so complicated? Why not simply stir the key first, and then the text? Because the fingerprint of SHA-256 *is* its state at the end. Whoever sees it can go on stirring, and gets the right fingerprint of a longer text without knowing the key. HMAC stirs everything a second time, and this closes the door.

With such a label, a server recognises its own words. It writes a ticket, gives it to a visitor, and forgets it. When the ticket comes back, the label says whether somebody has changed it. You will build this in exercise 9.

## [L2–L3] Code: letters that nobody can read or change

### Noise that only two people can make

There is a perfect lock, and it is simple. Take a key that is as long as the text, flip a coin for each of its bits, and compare text and key bit by bit: equal bits give 0, and different bits give 1. This comparison is called **XOR**, and Python writes it as `^`. The result is pure noise. Whoever has the key compares a second time, and the text comes back. But the key is as long as the text, it may be used only once, and somebody has to carry it to the other side first.

The cipher **ChaCha20** makes this idea practical. It stretches a key of 32 bytes into as much noise as we need:

```python
def stir(s: list[int], a: int, b: int, c: int, d: int) -> None:
    """Adds, compares and turns four words. This is all that the cipher does."""
    for x, y, z, by in ((a, b, d, 16), (c, d, b, 12), (a, b, d, 8), (c, d, b, 7)):
        s[x] = (s[x] + s[y]) % LIMIT
        word = s[z] ^ s[x]
        s[z] = (word << by | word >> 32 - by) % LIMIT


def block(key: bytes, nonce: bytes, number: int) -> bytes:
    """64 bytes that look like noise. Whoever has the key can make the same ones."""
    start = [*WORDS, *struct.unpack("<8I", key), number, *struct.unpack("<3I", nonce)]
    s = start.copy()
    for _ in range(10):
        for i in range(4):  # the columns of the square of 4 x 4 words
            stir(s, i, 4 + i, 8 + i, 12 + i)
        for i in range(4):  # and its diagonals
            stir(s, i, 4 + (i + 1) % 4, 8 + (i + 2) % 4, 12 + (i + 3) % 4)
    return struct.pack(
        "<16I", *((a + b) % LIMIT for a, b in zip(s, start, strict=True))
    )


def cover(key: bytes, nonce: bytes, text: bytes) -> bytes:
    """Lays the noise over the text. The second time, it takes the noise away again."""
    result = bytearray()
    for place in range(0, len(text), 64):
        noise = block(key, nonce, 1 + place // 64)
        result += bytes(a ^ b for a, b in zip(text[place : place + 64], noise))
    return bytes(result)
```

Sixteen numbers stand in a square: four constants, the key, the number of the block, and the number of the letter. Twenty rounds of adding, comparing and turning make noise out of them. Without the key, nobody can tell this noise from flipped coins.

### The same number twice

Every letter needs a number that this key has never seen before. It is called a **nonce**, a *number used once*. It is not secret, and TLS simply counts: 0, 1, 2 and so on. What happens if a program uses the same one twice? The program `careless.py` closes two pictures with the same key and the same nonce. You see them on the left and in the middle:

![The same number twice: two closed pictures look like noise, and both laid over each other show a car in front of a house](images/09-3-the-same-number-twice.png)

On the right, the program has laid one over the other. Nobody needed the key for this. The noise was the same in both pictures, so it has disappeared:

```math
(A \oplus \mathrm{noise}) \oplus (B \oplus \mathrm{noise}) = A \oplus B
```

This mistake has opened closed letters again and again, in the wars of the last century as well as in modern products. So take care with everything that can turn a counter back: a restart, a copied virtual machine, two servers with the same key.

### Secret does not mean unchanged

The café cannot read a covered letter. But it knows what the answers of Rides look like, and where the price stands. If it turns some bits of the noise, exactly these bits turn in the text:

```text
without a seal: The ride costs 97.05 euros
with a seal:    the seal is broken
```

Out of 07.05 has become 97.05, and nobody needed the key for it. So every letter gets a seal, which is a label like HMAC, but quicker:

```python
def tag(key: bytes, text: bytes) -> bytes:
    """Poly1305: the text becomes the coefficients of a polynomial, and the key a place."""
    place = int.from_bytes(key[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    total = 0
    for start in range(0, len(text), 16):
        piece = int.from_bytes(text[start : start + 16] + b"\x01", "little")
        total = (total + piece) * place % PRIME
    return (total + int.from_bytes(key[16:], "little")).to_bytes(17, "little")[:16]


def label(key: bytes, nonce: bytes, closed: bytes, beside: bytes) -> bytes:
    """The seal covers the closed text, and also what stands openly beside it."""
    text = beside + bytes(-len(beside) % 16) + closed + bytes(-len(closed) % 16)
    text += struct.pack("<2Q", len(beside), len(closed))
    return tag(block(key, nonce, 0)[:32], text)


def seal(key: bytes, nonce: bytes, text: bytes, beside: bytes = b"") -> bytes:
    closed = cover(key, nonce, text)
    return closed + label(key, nonce, closed, beside)


def unseal(key: bytes, nonce: bytes, letter: bytes, beside: bytes = b"") -> bytes:
    closed, seen = letter[:-16], letter[-16:]
    if not hmac.compare_digest(seen, label(key, nonce, closed, beside)):
        raise Forged("the seal is broken")  # and nobody looks into the letter
    return cover(key, nonce, closed)
```

The seal of **Poly1305** does not stir anything. It is mathematics from school. The pieces of the text are the coefficients of a polynomial, and the key says at which place *x* we calculate its value, modulo the prime 2¹³⁰ − 5:

```math
\mathrm{seal} = c_1 x^n + c_2 x^{n-1} + \dots + c_n x + s
```

Two different texts have the same value only at very few places, and nobody but us knows the place. Because the place comes from the noise of block 0, every letter has another one.

Two rules are important for everybody who opens letters:

- **First the seal, and only then the text.** `unseal` never gives away a text that it has not checked, not even a part of it.
- **The seal also covers what stands beside the letter.** The name on an envelope has to be open. But if somebody puts a letter for Maya into an envelope for Ana, it does not open.

The program shows both. The last two lines are a changed letter, and a wrong envelope:

```text
Ben comes in 4 minutes.
refused: the seal is broken
refused: the seal is broken
```

Encryption with a seal in one step is called **AEAD**, for *authenticated encryption with associated data*. The other name that you will often meet is **AES-GCM**. AES has been the standard of the United States since 2001, and the processors of most laptops and servers have special instructions for it. ChaCha20-Poly1305 needs only simple arithmetic, and is quick on every device.

## [L3] A curve instead of small numbers

### How to add two points

Powers modulo a prime need about 3,000 bits, because people know good ways to attack them. So we look for another world in which the way forward is easy, and the way back is hopeless. The points on certain curves are such a world. Take all points (x, y) that fit this equation:

```math
y^2 = x^3 + 2x + 3
```

On such an **elliptic curve**, we can add two points. Draw a line through P and Q. It meets the curve in one more point. Mirror this point, and you have P + Q. If P and Q are the same point, take the line that only touches the curve there. And if the line goes straight up, there is no third point. Then the sum is the zero of this world.

![One rule for adding points: a line on the left, and seeming chaos on the right. Adding points on an elliptic curve · right: the start point 1, and the points after adding it again and again](images/09-4-one-rule-for-adding-points-a.png)

*Adding points on an elliptic curve · right: the start point 1, and the points after adding it again and again*

A computer does not like drawings and rounded numbers. So we do the same modulo a prime, and only whole numbers remain. The rule stays the same, and only the picture is gone.

Let us check one step with a pencil. We add (0, 10) and (65, 32) modulo 97:

1. The slope of the line is (32 − 10) / (65 − 0) = 22 / 65. To divide by 65, we multiply by the number that turns 65 into 1. This is 3, because 65 × 3 = 195, which leaves 1. So the slope is 22 × 3 = 66.
2. The new x is 66² − 0 − 65 = 4,291, and this leaves **23**.
3. The new y is 66 × (0 − 23) − 10 = −1,528, and this leaves **24**.

The same rule in Python, from the class `Curve` in `curve.py`:

```python
    def add(self, p: Point | None, q: Point | None) -> Point | None:
        """The line through both points meets a third one. Its mirror image is the sum."""
        if p is None or q is None:  # None is the zero of this world
            return p or q
        (x1, y1), (x2, y2) = p, q
        if x1 == x2 and (y1 + y2) % self.prime == 0:
            return None
        if p == q:
            slope = (3 * x1 * x1 + self.a) * pow(2 * y1, -1, self.prime)
        else:
            slope = (y2 - y1) * pow(x2 - x1, -1, self.prime)
        x = (slope * slope - x1 - x2) % self.prime
        return x, (slope * (x1 - x) - y1) % self.prime

    def times(self, number: int, point: Point | None = None) -> Point | None:
        """Adds a point to itself so many times. Doubling makes this quick."""
        total, step = None, point or self.start
        while number:
            if number & 1:
                total = self.add(total, step)
            step = self.add(step, step) or step
            number >>= 1
        return total
```

`times` is the trick with the squares from the worked example. A few hundred additions are enough to go forward by a number with 77 digits. For the way back, nobody knows anything better than about 2¹²⁸ steps. So Ana and Rides can agree on a secret as before. They only replace *multiply by 5* with *add the start point*:

```text
the first steps: (0, 10) (65, 32) (23, 24) (52, 68) (88, 56) (95, 66)
Ana sends (74, 20), and Rides sends (47, 18)
Ana calculates (65, 65), and Rides calculates (65, 65)
The same with the curve of your browser: True
```

### The curve of your browser

Most connections use a curve with the name **X25519**, after its prime 2²⁵⁵ − 19. Daniel Bernstein published it in 2006. Its recipe needs only the x of every point, and it takes the same number of steps for every secret:

```python
def x25519(secret: bytes, public: bytes = NINE) -> bytes:
    """The same idea on another curve, with a recipe that needs only x (RFC 7748)."""
    number = int.from_bytes(secret, "little") % 2**254 // 8 * 8 + 2**254
    start = int.from_bytes(public, "little") % 2**255
    x2, z2, x3, z3 = 1, 0, start, 1
    for bit in f"{number:b}":
        if bit == "1":
            x2, z2, x3, z3 = x3, z3, x2, z2
        plus, minus = (x2 + z2) ** 2 % PRIME, (x2 - z2) ** 2 % PRIME
        one, two = (x3 - z3) * (x2 + z2), (x3 + z3) * (x2 - z2)
        x3, z3 = (one + two) ** 2 % PRIME, start * (one - two) ** 2 % PRIME
        gap = plus - minus
        x2, z2 = plus * minus % PRIME, gap * (plus + 121665 * gap) % PRIME
        if bit == "1":
            x2, z2, x3, z3 = x3, z3, x2, z2
    return (x2 * pow(z2, -1, PRIME) % PRIME).to_bytes(32, "little")
```

These few lines are enough to find a common secret with a real Chrome, and later in this chapter they will. But they have a weakness that nobody can see in the result. The `if` depends on the secret, and Python needs more time for some numbers than for others. Whoever measures the time very often can learn something about the secret. Careful programs avoid this, and it is one of the reasons to take a tested library for real data.

## [L3] A signature that everybody can check

### The recipe

Rides has a secret number *x*. Everybody knows the point *P* that one reaches from the start after *x* steps. With this pair, Rides can sign a text. The method is called **ECDSA**. Rides takes a new secret number *k*, goes *k* steps from the start, and keeps the first coordinate of the point where it arrives. This is *r*. Then it mixes everything:

```math
s = \frac{\mathrm{fingerprint} + r \cdot x}{k} \bmod \mathrm{order}
```

The signature is the pair (r, s). Whoever knows the text and the point *P* can calculate this point, and see whether its first coordinate is *r*:

```math
\frac{\mathrm{fingerprint}}{s} \cdot \mathrm{Start} + \frac{r}{s} \cdot P
```

This works, because *P* is *x* steps away from the start. So the point is (fingerprint + r · x) / s steps away, and this is exactly *k*. In Python:

```python
def sign(secret: int, text: bytes) -> tuple[int, int]:
    number = number_for(secret, text)
    point = P256.times(number)
    assert point
    r = point[0] % ORDER
    s = pow(number, -1, ORDER) * (int.from_bytes(sha256(text)) + r * secret) % ORDER
    return r, s


def is_right(public: Point, text: bytes, signature: tuple[int, int]) -> bool:
    r, s = signature
    if not (P256.contains(public) and 0 < r < ORDER and 0 < s < ORDER):
        return False
    back = pow(s, -1, ORDER)
    one = P256.times(int.from_bytes(sha256(text)) * back % ORDER)
    two = P256.times(r * back % ORDER, public)
    point = P256.add(one, two)
    return point is not None and point[0] % ORDER == r
```

Rides signs the sentence *Ben may drive for Rides until June*:

```text
the right text:    True
one word changed:  False
another person:    False
```

A signature is not a closed letter. The text stays open, and everybody can read it. Many books say that to sign means *to encrypt with the private key*. For ECDSA, this is simply wrong. Nothing is encrypted here, and it could not be.

### One number that must never come twice

Look at the first formula again. If Rides signs two texts with the same *k*, everybody sees two equations with the same two unknowns, *k* and *x*. This is an exercise from school, and its solution is the secret key.

It has really happened. In December 2010, a group of hackers showed at a congress in Berlin that Sony had signed the programs of the PlayStation 3 [with the same number every time](https://en.wikipedia.org/wiki/PlayStation_3_homebrew). The secret key could simply be calculated.

So our function `number_for` does not roll any dice. It calculates *k* from the secret key and the text, as RFC 6979 describes it. Another text gives another number, and a bad source of random numbers can do no harm. The newer method **Ed25519** has this idea already inside. If you are free to choose, take it.

### Where you have already met signatures

- **SSH** lets you in, because your computer signs a text that belongs to this one connection (chapter [4.4](04-linux-and-the-shell.md)). The secret key itself never travels.
- **Mail** and **DNS** carry signatures, so that nobody can write in your name (chapter [4.7](07-dns-domains-and-hosting.md)).
- **Updates** of your phone and of your computer are signed by their maker.
- **Packages**, images and commits can be signed, too. GitHub writes *Verified* next to such a commit.

## [L3] A passport for a server

### What stands in it

A certificate is a text with a signature. The program `offices.py` makes one by hand, and this is what `openssl` reads in it:

```text
$ openssl x509 -in chain.pem -noout -subject -issuer -dates -ext subjectAltName
subject=CN = rides.example
issuer=CN = Rides Office
notBefore=Dec 23 11:27:19 2026 GMT
notAfter=Mar 23 11:27:19 2027 GMT
X509v3 Subject Alternative Name: 
    DNS:rides.example, DNS:localhost
```

It says that a certain public key belongs to the names in the last line, from one day until another. The key itself is also inside, and under everything stands the signature of the office. Browsers look only at the last line for the name. The field `subject` is a habit from old times.

### A chain up to somebody you know

An office that signs certificates is called a **certificate authority**, or CA. Your browser brings a list of those that it trusts, the **root certificates**. But a root does not sign passports for shops every day. Its secret key is too valuable for this, and lies in a safe. So the root signs a second office, and this one signs for the shops. If the key of the second office is stolen, the root makes a new one, and nobody needs a new browser.

![The browser goes up the chain until it meets an office that it knows. A chain of certificates · blue: this one stands in the list of the browser](images/09-5-the-browser-goes-up-the-chain.png)

*A chain of certificates · blue: this one stands in the list of the browser*

Here is our version of this walk, from `certificate.py`:

```python
def complaint(
    chain: list[Certificate], name: str, trusted: list[Certificate], now: datetime
) -> str | None:
    """Checks what a browser checks. Returns None if everything is right."""
    if not any(fits(pattern, name) for pattern in chain[0].names):
        return f"this belongs to {', '.join(chain[0].names)}, and not to {name}"
    one = chain[0]
    for _ in range(5):  # no honest chain is longer
        if not one.begins <= now <= one.ends:
            return f"the certificate of {one.owner} was good until {one.ends:%B %d, %Y}"
        offices = [office for office in trusted + chain if office.owner == one.issuer]
        if not offices:
            return f"nobody here knows {one.issuer}"
        office = offices[0]
        if not office.is_office:
            return f"{office.owner} may not sign for others"
        if not is_right(office.key, one.signed, one.signature):
            return f"the signature of {office.owner} is wrong"
        if office in trusted:
            return None
        one = office
    return "this chain does not end"
```

The program `check.py` shows it seven passports:

```text
the right one                        welcome
the same, 100 days later             the certificate of rides.example was good until March 23, 2027
of somebody else                     this belongs to museum.test, and not to rides.example
the office in the middle is missing  nobody here knows Rides Office
signed by an unknown office          nobody here knows Strange Root
signed by a shop                     shop.test may not sign for others
one letter changed                   the signature of Rides Office is wrong
```

Look at the shop. It has a good passport, and with its secret key it can sign whatever it likes, even a passport for `rides.example`. But its own passport does not say that it may sign for others. A checker that forgets this line turns every shop into an office. Real checkers look at even more: for which purpose a key may be used, for which names an office may sign, and which passports have been called back.

### How Rides gets its passport

1. The server of Rides makes a pair of keys. The secret half never leaves it.
2. It asks an office for a passport for `rides.example`.
3. The office sets a task that only the owner of the name can do: put this text at a certain address of your site, or into your DNS.
4. The office looks for the text from several places in the world. If it is there, the office signs.
5. It also writes the new certificate into a public list.

Two programs do all this in a few seconds, in a language with the name **ACME**. Offices such as Let’s Encrypt take no money for it. Notice what they have checked: who controls the name. Nobody has asked who you are.

### Short lives

What if the secret key of Rides is stolen? The office can call the passport back, but the message has to reach every browser. For years, browsers could ask the office about each certificate. This told the office which sites you visit, and if no answer came, most browsers simply went on. Let’s Encrypt [switched this service off](https://letsencrypt.org/2025/08/06/ocsp-service-has-reached-end-of-life.html) in August 2025. Today, browsers load compact lists of everything that was called back.

The better answer is a short life. A stolen key becomes worthless by itself when its passport ends. So the browsers and the offices have agreed on [these limits](https://www.digicert.com/campaigns/tls-ssl-certificate-validity):

| A certificate that was signed | may live for at most |
| --- | --- |
| before March 15, 2026 | 398 days |
| from March 15, 2026 | 200 days |
| from March 15, 2027 | 100 days |
| from March 15, 2029 | 47 days |

Let’s Encrypt [goes ahead](https://letsencrypt.org/2025/12/02/from-90-to-45.html): its certificates live for 90 days today, for 64 days from February 10, 2027, and for 45 days from February 16, 2028. Nobody can renew them by hand all the time, and this is the intention. A machine has to do it.

### When an office makes a mistake

There are dozens of such offices, and each of them may sign for every name in the world. This is the weakest point of the whole building. In 2011, somebody broke into the Dutch office DigiNotar and made 531 false certificates, one of them for all names of Google. It was used against [about 300,000 addresses](https://www.csoonline.com/article/2129489/nearly-300-000-iranian-ip-addresses-likely-compromised.html), most of them in Iran, and seven weeks went by until it was called back.

Since then, two things have changed:

- **Everything is public.** The big browsers accept only certificates that stand in public lists. The idea is called *Certificate Transparency*, and everybody can search these lists for a name. But somebody has to do it. From February 2024 to August 2025, an office signed [twelve certificates for the address 1.1.1.1](https://blog.cloudflare.com/unauthorized-issuance-of-certificates-for-1-1-1-1), without asking its owner Cloudflare. All of them stood in the lists, and Cloudflare writes that it should have noticed them much earlier.
- **You can say who may sign for you.** One line in your DNS is enough, a CAA record (chapter [4.7](07-dns-domains-and-hosting.md)). Every office has to look at it before it signs.

## [L3] The handshake

### Who says what

Now all tools come together. The first moment of a connection is called the **handshake**, and in TLS 1.3 it takes one trip there and back:

![After two open messages, everything is closed. The handshake of TLS 1.3 with our own program · blue: only Ana and Rides can read this](images/09-6-after-two-open-messages-everything-is.png)

*The handshake of TLS 1.3 with our own program · blue: only Ana and Rides can read this*

1. **ClientHello.** The browser says which methods it knows, and for which server it is looking. It also guesses which curve the server will choose, and sends its public number for it at once. This saves a trip.
2. **ServerHello.** The server chooses the methods, and sends its own public number. From here on, both sides know the same secret, and everything else is closed, even the passport.
3. **EncryptedExtensions.** Small things, above all the language: HTTP/1.1 or HTTP/2 (chapter [4.8](08-http-and-the-web.md)). This choice is called ALPN.
4. **Certificate.** The passport of the server, and the one of the office in the middle.
5. **CertificateVerify.** A passport is public, so it proves nothing if somebody shows it. Now the server signs the fingerprint of everything that both sides have said so far. Only the owner of the secret key can do this. And because the browser has sent new random bytes, nobody can use an old signature a second time.
6. **Finished.** Each side sends a label over every word so far, also over the open ones. If the café had changed a word in the first message, the two labels would not fit.

Then Ana asks her question. The program `handshake.py` asks a server that uses OpenSSL, with our own TLS on the side of Ana. It shows every message, `>` from Ana and `<` from Rides:

```text
> ClientHello             149 bytes   open
< ServerHello              90 bytes   open
< EncryptedExtensions      28 bytes   closed
< Certificate             865 bytes   closed
< CertificateVerify        80 bytes   closed
< Finished                 36 bytes   closed
> Finished                 36 bytes   closed
> GET /price HTTP/1.1      44 bytes   closed
< HTTP/1.1 200 OK          42 bytes   closed
```

### One secret becomes many keys

The two public numbers give both sides the same 32 secret bytes. But a key should never have two tasks. So TLS makes many keys out of this one secret, and a label says for each of them what it is for:

```python
class Schedule:
    """Which key is made from what. Every step also stirs in what has been said so far."""

    def __init__(self, shared: bytes, hellos: bytes) -> None:
        nothing, silence = bytes(32), sha256(b"")
        early = hmac(nothing, nothing)
        secret = hmac(derive(early, "derived", silence), shared)
        self.client = derive(secret, "c hs traffic", sha256(hellos))
        self.server = derive(secret, "s hs traffic", sha256(hellos))
        self.main = hmac(derive(secret, "derived", silence), nothing)

    def for_text(self, said: bytes) -> tuple[bytes, bytes]:
        labels = ("c ap traffic", "s ap traffic")
        client, server = (derive(self.main, label, sha256(said)) for label in labels)
        return client, server


class Line:
    """One direction: a key, and a number for every letter that never comes twice."""

    def __init__(self, secret: bytes) -> None:
        self.key = derive(secret, "key", b"")
        self.mask = derive(secret, "iv", b"", 12)
        self.number = 0

    def nonce(self) -> bytes:
        number = self.number.to_bytes(12)
        self.number += 1
        return bytes(a ^ b for a, b in zip(self.mask, number, strict=True))
```

Every direction has its own key and its own counter. The fingerprint of both hellos goes into the keys, so two connections never have the same ones. And because both sides count, a letter that is missing, repeated or in the wrong place does not open.

### Old letters stay closed

The key in the passport signs, and it does nothing else. It never closes a letter. The secret numbers for the key agreement are new for every connection, and both sides forget them soon.

Suppose that somebody records all connections of Rides today, and steals the key of the passport next year. From then on, he can pretend to be Rides, until the passport ends or is called back. But he cannot open a single old letter. This property is called **forward secrecy**. In older versions of TLS, it was only one of several possibilities. In TLS 1.3, every new visitor has it.

### A real Chrome accepts it

The program `visit.py` starts the web server of chapter [4.8](08-http-and-the-web.md) with our own TLS below it: our curve, our cipher, our fingerprint, our signature and our passport. Then a real Chrome comes to visit:

```text
17 questions over http/1.1, https:
    protocol          TLS 1.3
    keyExchangeGroup  X25519
    cipher            CHACHA20_POLY1305
    subjectName       rides.example
    issuer            Rides Office
17 questions over h2, https:
    protocol          TLS 1.3
    keyExchangeGroup  X25519
    cipher            CHACHA20_POLY1305
    subjectName       rides.example
    issuer            Rides Office
```

All 17 questions of the page arrive, first with HTTP/1.1, and then with HTTP/2. Chrome has to trust our office for this, so the program tells it the fingerprint of our key. The tool `openssl` gets our root certificate, and it is content as well:

```text
CONNECTION ESTABLISHED
Protocol version: TLSv1.3
Ciphersuite: TLS_CHACHA20_POLY1305_SHA256
Peer certificate: CN = rides.example
Hash used: SHA256
Signature type: ECDSA
Verification: OK
Server Temp Key: X25519, 253 bits
```

Our `tls.py` has fewer than 400 lines, because it knows exactly one choice for everything. The tests also check what must *not* work: a changed byte in many places, a passport without its secret key, a visitor who knows only the old version. Each of them ends the conversation.

TLS 1.3 comes from 2018. Its text was revised in July 2026, and is now called [RFC 9846](https://www.rfc-editor.org/info/rfc9846/). Version 1.2 from 2008 is still in use, and it is safe with the right settings. The browsers have switched off everything older.

## [L3] What the lock costs

### Trips

To close and to open a letter takes almost no time. The time goes into the trips. The program `trips.py` uses the artificial wire again, with 60 ms there and back, and waits for the first byte of an answer:

```text
60 ms there and back                    trips   first byte   packets
HTTP                                      2.0       122 ms        10
HTTPS with TLS 1.2                        4.1       248 ms        14
HTTPS with TLS 1.2, a known visitor       3.1       185 ms        14
HTTPS with TLS 1.3                        3.1       187 ms        20
HTTPS with TLS 1.3, a known visitor       3.1       186 ms        17
```

The connection of TCP takes one trip, and the question takes another one (chapter [4.6](06-networks.md)). TLS 1.2 adds two more. TLS 1.3 adds only one, because the browser sends its public number at once.

A *known visitor* has been there before. At the end of the first visit, the server has given him a ticket with a secret, and the next time, both sides go on from there. With TLS 1.2, this saves a trip. With TLS 1.3, it only saves the passport and the signatures: 17 packets instead of 20.

### A question in the very first message

TLS 1.3 can do one thing more. A known visitor already shares a secret with the server. So he can close his question with it, and send it together with his first message. This saves another trip, and it is called **0-RTT**, for *zero round trips*.

But it has a price. The server has not said anything new yet. So the café can record this first message, and send it a second time, and it opens again. For the question `GET /price`, this does no harm. For an order, it means a second car. So browsers use it only for safe methods such as `GET`, and a server can refuse everything else with the status 425, *Too Early*.

HTTP/3 saves a trip in another way. Its transport QUIC carries the messages of TLS in its own first packets, so the connection and the lock need only one trip together (chapter [4.8](08-http-and-the-web.md)).

### Bytes and work

In `cost.py`, OpenSSL shakes hands with itself, and we count the bytes and the time that it works:

```text
                          bytes there   bytes back   server    visitor
X25519                            597        1,732    256 µs     516 µs
X25519MLKEM768                  1,542        2,819    312 µs     630 µs
the same, known visitor         1,813        1,584    263 µs     272 µs

and then, for every second of work of one processor core:
    TLS_AES_128_GCM_SHA256          5.5 GB
    TLS_CHACHA20_POLY1305_SHA256    1.3 GB
```

The first line is the method of this chapter. The server needs about a quarter of a millisecond, so one core can greet about 4,000 new visitors per second. The visitor needs twice as long, because he has to check three signatures. The second line belongs to the computers of tomorrow, and we will come back to it.

After the handshake, the lock is almost free. One core closes 3.5 to 6.7 GB per second with AES, and 1.3 to 1.7 GB with ChaCha20. Few lines are as quick as that. *HTTPS is too slow for us* was a good reason twenty years ago. Today, it is not.

## [L3] In practice: HTTPS for Rides

### Four lines, or twenty

You will almost never write TLS into your own application. A web server stands in front of it. It opens the letters, and hands the open questions to your program on the same computer. With Caddy, this is the whole file:

```text
rides.example {
	header Strict-Transport-Security "max-age=31536000"
	reverse_proxy 127.0.0.1:8000
}
```

Caddy sees the name, gets a passport for it from an office, renews it in time, and sends everybody who comes with HTTP to HTTPS. nginx wants to hear all this in detail:

```nginx
server {
    listen 80;
    server_name rides.example;
    return 301 https://rides.example$request_uri;
}

server {
    listen 443 ssl;
    http2 on;
    server_name rides.example;

    ssl_certificate     /etc/letsencrypt/live/rides.example/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/rides.example/privkey.pem;
    add_header Strict-Transport-Security "max-age=31536000" always;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto https;
    }
}
```

The two files with the passport and the key come from another program, for example from `certbot`. It looks at them regularly, renews them before they end, and tells nginx to load the new ones. New versions of nginx can also do this themselves, with [an extra module](https://nginx.org/en/docs/http/ngx_http_acme_module.html).

The program `servers.py` starts both real servers with these two files, and asks them a few questions. This is nginx:

```text
    http:          301 to https://rides.example/price?from=Airport
    https:         200, 7.05 (you came with https)
    for next time: max-age=31536000
    the lock:      TLSv1.3 X25519MLKEM768 TLS_AES_256_GCM_SHA384
    language:      h2
    older visitor: TLSv1.2
    even older:    TLSV1_ALERT_PROTOCOL_VERSION
```

Caddy gives the same answers, only with 308 instead of 301, and with AES-128. Notice what we have *not* written: no list of ciphers, and no versions. Both servers choose the good methods by themselves, and refuse a visitor who knows only TLS 1.1. A list that somebody has copied from an old page would be worse in a few years. So leave this to the server, and keep the server up to date.

### The first question is the weak point

Ana types `rides.example`, without `https://`. If the browser tries HTTP first, the café can answer in place of Rides, and it will certainly not send her to HTTPS. Two things help:

- **HSTS.** The header `Strict-Transport-Security` says: for the next year, come only with HTTPS, and never let anybody click a warning away. The browser remembers this from the first visit on.
- **Browsers try HTTPS first.** In Chrome, 95 to 99 percent of all page loads use HTTPS today. Google has announced that Chrome 154 [asks its user](https://blog.google/security/https-by-defau/) before it opens a public page without it.

HSTS has no quick way back. The browsers remember it, even if your certificate is broken one day. So begin with five minutes, and go on with a week and a month. The browsers also carry a list of names that must never be opened with HTTP, not even the first time. It is easy to get on this list. To get off again [takes 6 to 12 weeks](https://hstspreload.org/removal/) until it reaches most users of Chrome.

### When it does not work

| You see | Probable reason | Repair |
| --- | --- | --- |
| `unable to get local issuer certificate`, but the browser is content | The server sends only its own passport. Some browsers find the missing office by themselves, and other programs do not | Give the server the file with the whole chain, `fullchain.pem` |
| The same error, but only in a small container | The image has no list of offices | Install the package `ca-certificates` |
| `certificate has expired`, although a new one exists | The server still uses the old file | Tell it to load the files again, and let a machine do this every time |
| `no alternative certificate subject name matches` | The name is missing in the passport, often the one with `www` | Order one passport for all names |
| `ERR_TOO_MANY_REDIRECTS` | A CDN asks your server with HTTP, and your server sends it to HTTPS again and again | Let the CDN use HTTPS up to your server |
| The page is safe, but pictures or scripts are missing | The page loads them with `http://`, and the browser refuses this | Change these links to HTTPS |
| `alert protocol version` | One side is very old | Update this side |

There is one repair that is never right: to switch off the check. If a program does not know your own office, give it the right root certificate, for example with `--cacert` for `curl`, or with `ssl.create_default_context(cafile=…)` in Python.

### On your own computer

For development, you usually need no certificate at all. Browsers treat `http://localhost` as safe, because nobody stands in between. If you need HTTPS anyway, Caddy can be its own office on your computer.

But never put the root certificate of a stranger into the list of your computer, whatever a guide on the web says. Whoever owns its secret key can make a passport for every name in the world, and your browser will believe it.

## [L3] In practice: the right tool for every secret

### What do you need?

| You want to | Take | And not |
| --- | --- | --- |
| Send something over a network | TLS 1.3, through your web server or a library | A language of your own |
| Make a ticket, a key or a link that nobody can guess | `secrets.token_urlsafe(32)` | The module `random`, the time, a counter |
| Compare two secrets | `hmac.compare_digest` | `==` |
| Recognise your own ticket | HMAC-SHA-256 with a secret key | A fingerprint without a key |
| Check a file from somebody else | A signature, or a fingerprint from another place | MD5, SHA-1, a fingerprint from the same page |
| Close a file or a value in a database | AES-256-GCM or ChaCha20-Poly1305 from a tested library | A cipher without a seal |
| Sign something | Ed25519 | A method of your own |
| Remember a password | A slow recipe that is made for passwords, such as Argon2id (chapter [6.9](../part-06-backend-engineering-with-rust/09-authentication-and-authorization.md)) | SHA-256. It is much too quick, so a thief can try billions of passwords per second |

### How a comparison gives a secret away

A server compares the ticket of a visitor with the right one, byte by byte, and stops at the first difference. This is what everybody would write, and what `==` may do as well. The program `equal.py` measures how long it takes, if the first 0, 8, 16, 24 or 32 bytes are right:

```text
right bytes at the beginning   careless   compare_digest
                           0      267 ns            62 ns
                           8      422 ns            64 ns
                          16      580 ns            65 ns
                          24      722 ns            64 ns
                          32      821 ns            64 ns
```

The time says how much of the guess was right. So nobody has to guess the whole ticket. One can find the first byte, then the second one, and so on, with a few hundred attempts for each. Over a network, the differences are tiny, and a thousand other things disturb the clock. But whoever asks often enough can calculate the noise away. `compare_digest` always looks at all bytes, and its time says nothing.

### Random is not random

The module `random` is made for games and simulations. It calculates its numbers, and whoever has seen enough of them can calculate all the following ones. The module `secrets` asks the operating system, which collects real noise from the machine.

How bad can it get? In September 2006, somebody at Debian took two lines out of OpenSSL, because a tool had complained about them. From then on, there were only [32,767 possible keys](https://research.swtch.com/openssl) of each kind. Everything looked right, and every connection was encrypted. It took until May 2008 before somebody noticed it, and then countless keys had to be replaced in a hurry.

### Why you should not use the code of this chapter

Our code gives the right results, and still nobody should protect real data with it:

- Its time depends on the secrets, as in the table above.
- The secrets stay in the memory after their work, and Python offers no good way to wipe them.
- One person has written it, and nobody has tried to break it.

The golden rule of this field is short: *do not write your own cryptography*. You have done it anyway, to understand it, and this is the only good reason.

## [L3–L4] Rust: mistakes that do not compile

### A key that nobody can misuse

The worst mistakes of this chapter are small ones: a key in a log, a number that comes twice, a letter that nobody has checked. A comment such as *please be careful* does not prevent them, but in Rust, types can. The crate `seal` closes letters with ChaCha20-Poly1305. It needs no other crate and no `unsafe`:

```rust
/// A secret of 32 bytes. It has no `Debug` and no `Clone`, and it wipes itself in the end.
pub struct Key([u8; 32]);

impl Key {
    pub fn new(bytes: [u8; 32]) -> Self {
        Self(bytes)
    }
}

impl Drop for Key {
    fn drop(&mut self) {
        self.0.fill(0);
        black_box(&self.0); // otherwise the compiler may think: nobody reads this any more
    }
}

/// The side that writes. It takes the key away, and gives every letter the next number.
pub struct Sender {
    key: Key,
    number: u64,
}

impl Sender {
    pub fn new(key: Key) -> Self {
        Self { key, number: 0 }
    }

    /// `beside` stands openly next to the letter, but the seal covers it, too.
    pub fn close(&mut self, text: &[u8], beside: &[u8]) -> Vec<u8> {
        let number = next(&mut self.number);
        let cipher = Cipher::new(&self.key.0, number);
        let mut letter = Vec::with_capacity(text.len() + 16);
        letter.extend(text);
        cipher.cover(&mut letter);
        letter.extend(cipher.seal(&letter, beside));
        letter
    }
}
```

Nobody can choose the number of a letter, because no function asks for it. The side that reads counts in the same way, and gives the text away only if the seal is good:

```rust
fn open(key: &Key, number: u64, letter: &[u8], beside: &[u8]) -> Option<Vec<u8>> {
    let (closed, seal) = letter.split_last_chunk::<16>()?;
    let cipher = Cipher::new(&key.0, number);
    if !same(seal, &cipher.seal(closed, beside)) {
        return None; // and nobody looks into the letter
    }
    let mut text = closed.to_vec();
    cipher.cover(&mut text);
    Some(text)
}
```

Now three tired colleagues make the three mistakes. The first one writes the key into a log:

```rust
    let key = Key::new([7; 32]);
    println!("we use the key {key:?}");
```

```text
error[E0277]: `Key` doesn't implement `Debug`
```

The second one uses one key for two senders. Both of them would begin with the number 0:

```rust
    let key = Key::new([7; 32]);
    let mut to_maya = Sender::new(key);
    let mut to_ana = Sender::new(key);
```

```text
error[E0382]: use of moved value: `key`
```

And the third one reads a letter, and forgets to ask whether its seal was good:

```rust
    let text: Vec<u8> = receiver.open(b"some letter from the wire", b"");
```

```text
error[E0308]: mismatched types
```

These types do not stop an enemy. Somebody can still copy the 32 bytes before they become a `Key`. They stop a tired colleague, and this case is much more common.

### [L4] A comparison without a hint

The function `same` looks at all bytes, and collects every difference:

```rust
/// Compares two secrets. It always looks at all bytes, so the time tells nothing.
pub fn same(one: &[u8], two: &[u8]) -> bool {
    let difference = one.iter().zip(two).fold(0, |sum, (a, b)| sum | (a ^ b));
    one.len() == two.len() && black_box(difference) == 0
}
```

It needs 3 to 5 ns, no matter whether 0, 16 or 32 bytes are right. The strange `black_box` hides the difference from the compiler. Otherwise, a clever compiler could notice that it may stop earlier, and bring the hint back.

This is a trick, and not a promise. Rust does not know the idea that a program must always take the same time, and the documentation of `black_box` says itself that nobody should rely on it for security. So real libraries write such places in the language of the processor, or check what the compiler has made of them. The wiping has a limit as well: when a key moves into a `Sender`, an old copy can stay behind on the stack, and nobody wipes it.

### [L4] How quick is it?

```text
                 100 bytes   16,384 bytes   one second is enough for
Python by hand    309.6 µs      28,133 µs                 0.6 MB
Rust by hand        1.5 µs          39 µs               421.1 MB
OpenSSL             1.2 µs          10 µs             1,562.0 MB
a handshake: 146 ms by hand, 1.0 ms with OpenSSL
```

For long letters, our crate is about 700 times quicker than Python. It calculates eight blocks of noise at the same time, side by side in the wide registers of the processor. OpenSSL is quicker again, by a factor of three to four, because its authors have written the inner part by hand for every family of processors.

### [L4] A mistake that Rust makes impossible

In April 2014, everybody learned the name **Heartbleed**. A visitor could send a tiny message to a server, and claim that it was 64 KB long. OpenSSL believed the number, and sent back 64 KB of its own memory, with everything that was lying there: tickets, passwords, and sometimes the secret key of the passport. [About 17.5 percent](https://netcraft.com/blog/half-a-million-widely-trusted-websites-vulnerable-to-heartbleed-bug) of all secure sites were open to this, with half a million certificates.

In our crate, `split_last_chunk` gives `None` if a letter is too short. And if we made a mistake with an index, the program would stop. It would not tell its memory to a stranger. In safe Rust, this whole family of mistakes does not exist.

Rust does not prevent everything. A wrong recipe, a bad random number, or a secret that somebody prints byte by byte also compile. For real programs, the usual choice is the crate `rustls`. It speaks TLS in Rust, and it takes the cryptography itself from a tested library.

## [L4] Guarantees and limits

### What you can rely on

| Promised | Not promised |
| --- | --- |
| Nobody on the way can read a letter | That nobody sees with whom you talk, when, and how much |
| Nobody can change, repeat or swap letters without being noticed | That the letters arrive. Whoever owns the line can cut it |
| You talk to somebody who controls this name | That he is honest, or that his server is safe |
| Old letters stay closed, even if the key of the passport is stolen later | That they stay closed if one of the two computers keeps an open copy |
| Today, nobody can calculate the secret | That this will still be true in twenty years |

### What stays visible

The café can read the name of the server in the first message. This has a good reason: many sites live at the same address, and the server has to know which passport it should show. A new standard, [Encrypted Client Hello](https://www.rfc-editor.org/info/rfc9849) from March 2026, closes this gap. The browser finds a public key in the DNS of the site, and closes the name with it. This only helps if the question to the DNS was closed as well (chapter [4.7](07-dns-domains-and-hosting.md)), and if many sites share the address. Otherwise, the address already says everything.

Sizes and times also stay visible. Think of a search field that asks the server after every key that you press. One small letter goes out for each of them, and the sizes of the answers can tell which word you are typing. A program can fill its letters with empty bytes against this, but only few programs do it.

### Somebody with an office of his own

Some companies put a root certificate of their own on all their computers. Then a box at the exit of the network can do what the café could not do. It opens every letter, looks at it, and closes it again, with a passport that these computers believe. Some virus scanners do the same on a single computer. So the promise of HTTPS is only as good as the list of offices on *your* computer.

An app can be stricter, and accept only one certain key. This is called **pinning**. But if somebody forgets it when the key changes, nobody can use the app any more, until a new version has reached all phones. So use it rarely, and always with a second key in reserve.

### How many letters for one key?

TLS counts its letters, so no number comes twice. A program that closes files often has no common counter, and rolls a die for each number. How long does this go well? With *n* letters and numbers of 96 bits, two of them are equal with this chance:

```math
p \approx \frac{n^2}{2 \cdot 2^{96}}
```

After 2³² letters, about four billion, the chance is 1 in 8.6 billion. This is the usual limit for AES-GCM. Exercise 12 shows how soon a busy service reaches it. Whoever needs more takes a new key in time, or a cipher with longer numbers, such as XChaCha20 with 192 bits.

### Nobody breaks the cipher

Real thieves do not calculate. They find the key on a laptop, in a backup, in a log, or in a public repository. They ask a tired colleague for it. Or they come through a hole in the application behind the lock.

Cryptography does not make secrets disappear. It makes a very large secret, all your letters, as small as a key of 32 bytes. And then somebody has to guard these 32 bytes well.

## [L4–L5] The computers of tomorrow

### Why hurry, if the machine does not exist?

In 1994, Peter Shor showed that a quantum computer could find the way back that this chapter calls hopeless: for powers, for curves, and for RSA. No such machine exists today. The present ones are too small, and make too many mistakes. But the estimates fall. In April 2026, [Cloudflare wrote](https://blog.cloudflare.com/post-quantum-roadmap) that a certain kind of machine may need only about 10,000 quantum bits for the curve P-256.

Ciphers and fingerprints are hardly in danger. With keys of 256 bits, they stay strong enough. In danger are the key agreement and the signatures.

The key agreement is urgent already now, because of a simple plan: *record today, open later*. Somebody stores the closed letters of today, and waits. The price of a ride is worthless in ten years. The file of a patient is not.

### Your browser is prepared

The program `hello.py` opens a door, lets a real Chrome speak first, and reads its first message:

```text
Chrome begins with 1,732 bytes
the name of the server: rides.example
versions of TLS:        1.3, 1.2
ciphers of TLS 1.3:     AES-128-GCM, AES-256-GCM, ChaCha20-Poly1305
a public number for     X25519MLKEM768, 1,216 bytes
a public number for     X25519, 32 bytes
languages after that:   h2, http/1.1
```

Chrome sends two public numbers. The small one belongs to the curve of this chapter. The large one consists of another number for the same curve, and of 1,184 bytes for a new method, **ML-KEM**, a standard since August 2024. Both secrets are stirred into the keys, so somebody would have to break *both* methods. This is called a **hybrid** key agreement. In our test, nginx and Caddy have chosen it without any setting. In April 2026, more than [65 percent of the people](https://blog.cloudflare.com/post-quantum-roadmap) who came to Cloudflare already used it.

### A secret behind noise

The idea of ML-KEM fits into small numbers, and `noise.py` shows it. Rides has a secret of four numbers. It publishes some linear equations that this secret solves, modulo 97. But to every result it adds a little noise: −1, 0 or 1.

```text
the secret:                [59, 78, 47, 34]
solved without noise:      [59, 78, 47, 34]
solved with a little noise: [7, 96, 13, 59]
the bit 0 travels as [67, 0, 67, 10] and 67. Rides finds 94, so it is 0
the bit 1 travels as [14, 93, 74, 70] and 17. Rides finds 47, so it is 1
10,000 bits, all right: True
```

Without noise, the method from school finds the secret at once. With noise, it finds nonsense, because every small mistake grows while it calculates. Nobody knows a quick way around this, not even for a quantum computer.

And still, everybody can send Rides a secret bit. Ana adds up some of the public equations, and she does not say which. The noise in the sum stays small. For a 1, she also adds 48 to the result, which is half of the circle. Rides knows the secret, and subtracts the exact result. If the rest is near 0, the bit was a 0, and if it is near 48, the bit was a 1. The 94 in the table is near 0, because after 96 the circle begins again.

The real ML-KEM-768 uses 768 secret numbers instead of four, and it packs them into polynomials, so that the public part stays small.

### What it costs

The second line of the table from `cost.py` gives the answer. The hybrid way sends 945 bytes more there and about 1,090 bytes more back, and the server works about 60 µs longer. Nobody notices this.

Signatures are more difficult. One signature of ECDSA has about 70 bytes, one of the new method ML-DSA-65 has 3,309, and every handshake contains several. Luckily, there is a little more time: a signature that somebody can fake in 2040 does not open a conversation of today. New forms of certificates are planned for 2027, and Cloudflare and Google want to have everything ready in 2029.

### [L5] Be able to change

Nobody knows which method will fall next. MD5, SHA-1 and the old versions of TLS have all been replaced, and each time it took years, mostly because nobody knew where they were in use. So a company needs three things:

1. **A list.** Where do we use which method, with which key, and for which data?
2. **A version in everything that is stored.** The first byte of a closed text should say how it was closed. Then the old and the new way can live next to each other.
3. **One place for cryptography.** One library or one service, and not a copy in every application.

Then ask every team one question: for how many years does this have to stay secret? Begin with the longest answer.

## [L4–L5] At scale and in production

### Where does the lock end?

In a large system, a letter passes a CDN, a load balancer, a web server and the application. Every place that opens it can read everything, write it into a log, or lose it. So draw a map: where is which letter open? There are three usual answers:

- **The lock ends at the border.** Behind it, everything is open. This is simple, but whoever gets into the network reads everything.
- **Every step closes the letter again.** This is more work for the machines, and hardly any for the people, if a machine also gives out the passports.
- **Both sides show a passport.** This is called **mutual TLS**. The payment service then knows that the service for orders is asking, and nobody else. Among your own services, this replaces many passwords.

### Keys for data that stays

Rides keeps the receipts of its visitors. One key for all of them would be simple. But to change this key, somebody would have to open and close every receipt. And whoever has it can read them all.

The usual answer is a safe. This is a service that keeps a main key, and never gives it away. Every receipt gets a key of its own. The safe closes this small key, and the closed key lies next to the receipt. To read one, a program sends the closed key to the safe, and gets it back open. This is called **envelope encryption**.

![A new main key changes only the small closed keys. Every receipt has a key of its own, and the safe closes these keys · blue: what a new main key changes](images/09-7-a-new-main-key-changes-only.png)

*Every receipt has a key of its own, and the safe closes these keys · blue: what a new main key changes*

The program `vault.py` closes ten thousand receipts in this way, with the tested library `cryptography`:

```text
10,000 receipts: 20,120,000 bytes
a new key for the safe: 610,000 bytes
receipt 17: Airport to Museum, 7.05 euros.
the same receipt in the drawer of visitor 18: it does not open
the log of the safe:
    visitor 17: a question to support
    visitor 18: somebody has mixed them up
```

The new main key has changed 0.6 MB, and not 20 MB. The safe also writes down who wanted to open what, and why. And a receipt in the wrong drawer does not open, because the name of its owner stands beside the letter, under the seal. All large clouds offer such a safe as a service, usually with the name *Key Management Service*.

### The passport that nobody renewed

In 2017, thieves copied the data of about 148 million people from the American company Equifax. They stayed unnoticed for 76 days. A device was there to look into the letters at the border of the network. But its certificate had run out, and so it had been blind [for 19 months](https://oversight.house.gov/wp-content/uploads/2018/12/Equifax-Report.pdf). When somebody finally renewed it, the strange traffic was found at once.

Running out is the most common accident with certificates, and the easiest one to prevent:

1. **Let a machine renew them**, when a third of their life is left. Then there is time to repair a mistake.
2. **Load the new file.** Many servers have the new passport on their disk, and still show the old one.
3. **Look from outside**, as a visitor does. This is the task of `watch.py`:

```text
rides.example       69 of 90 days left
api.example         8 of 90 days left. Why has nobody renewed it?
old.example         ALARM: certificate has expired
```

The second line is the important one. This passport is still good, but the machine should have renewed it three weeks ago. Whoever only waits for the end learns about the broken machine too late.

### What to watch

| Watch | Because |
| --- | --- |
| The days that are left, seen from outside | The file on the disk says nothing about what the server shows |
| New entries for your names in the public lists | Perhaps somebody else has ordered a passport for you |
| Handshakes that fail, by reason | An old app, a wrong clock, a missing office |
| The share of the visitors with TLS 1.2 | It tells you when you can switch it off |
| Every use of the safe | Nobody should open ten thousand receipts at night |

### [L5] Questions for the whole company

- **Who can read our secret keys?** Count the people, the backups, the images and the build machines, and not only the servers.
- **A key is stolen on a Sunday.** Who may decide? What is the first step? Have we ever practised it?
- **One passport for `*.rides.example` on forty machines, or forty small ones?** The first way is less work. But then a single stolen machine is enough to pretend to be all of them.
- **What if the browsers throw our office out of their list?** This has happened to large ones. Can we change to another office within a day?
- **Who may order passports in our name?** The answer should stand in the DNS, and somebody should read the public lists.

## Summary

- A closed letter is secret, it is unchanged, and it comes from the right one. HTTPS gives all three promises against everybody who stands on the way.
- A fingerprint shows whether a text has changed. With a secret key inside, it also shows who has written it.
- A cipher lays noise over a text. The same number must never come twice, and a letter without a seal can be changed by anybody.
- Two strangers can agree on a secret in public, because some ways are easy in one direction and hopeless in the other. On curves, 256 bits are enough for this.
- The secret half of a key signs, and the public half checks.
- A certificate ties a key to a name. The browser goes up the chain until it meets an office that it knows. Never switch off this check.
- The handshake of TLS 1.3 takes one trip. Every connection has new keys, so old letters stay closed even if a key is stolen later.
- For real data, take tools that many people have examined, and let them choose the methods.
- Cryptography makes a large secret as small as a key. This key has to be guarded well: one for every purpose, and a safe for all of them.
- One machine renews the certificates, and another one checks from outside whether it has done so.
- The next change is already on its way. Browsers use a key agreement that is ready for quantum computers, and your systems should be able to follow.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| HTTPS, TLS, SSL | HTTP in closed letters; the layer that closes them; its old name |
| Fingerprint (hash), HMAC | 32 bytes that belong to one text; a fingerprint that needs a secret key |
| Symmetric, public-key | One key for both sides; a pair with a secret and a public half |
| Cipher, AEAD | Turns a text into noise and back; does the same with a seal |
| Nonce | A number that is used only once |
| Diffie–Hellman, X25519 | To agree on a secret in public; the curve that is mostly used for it |
| Discrete logarithm | The way back that nobody knows |
| Elliptic curve | A world of points that one can add |
| Signature, ECDSA, Ed25519 | One writes it, everybody can check it; two methods for it |
| Certificate, CA, root | A signed text that ties a key to a name; an office that signs it; an office that stands in the list of the browser |
| ACME, Certificate Transparency, CAA | How machines order certificates; the public lists of all certificates; a line in the DNS that says who may sign |
| Handshake, ALPN | The first messages of a connection; the choice of the language in them |
| Forward secrecy | Old letters stay closed if a key is stolen later |
| 0-RTT | A question in the very first message |
| HSTS | A header that says: never come without HTTPS again |
| Constant time | The time says nothing about the secret |
| Mutual TLS | Both sides show a certificate |
| Envelope encryption | Every thing has a key of its own, and a safe closes these keys |
| ML-KEM, hybrid | A key agreement for the time of quantum computers; an old and a new method together |

## Exercises

1. **L2.** Which of the three promises is broken? (a) The café turns 7.05 into 1.05. (b) The café copies the ticket of Ana. (c) The page `rides-login.example` looks exactly like Rides, and its passport is good. (d) The café cuts the line.
2. **L2.** Everybody knows the prime 23 and the start 5. Ana rolls 4, and Rides rolls 3. What do they send, and what do both of them know in the end? How long does the café need?
3. **L2.** A page offers a program, and its SHA-256 stands next to it. Against what does this number help? What would be better?
4. **L2.** A colleague says: *We cover the price with ChaCha20, so nobody can change it.* What do you answer?
5. **L3.** Add (23, 24) and (0, 10) on the small curve with a pencil. Which step should come out?
6. **L3.** For which of these names is `*.rides.example` good, if you ask our function `fits`: `www.rides.example`, `rides.example`, `a.b.rides.example`, `WWW.Rides.Example`? One answer is wrong. Repair the function.
7. **L3.** The passport of Rides is public. Why can the café not simply show it as its own? Which message of the handshake prevents this?
8. **L3.** Maya is far away, 120 ms there and back. When does the first byte of an answer arrive with HTTP, with HTTPS over TLS 1.2 and TLS 1.3, and with HTTP/3? And what if she is a known visitor who asks in the very first message?
9. **L3.** In chapter [4.8](08-http-and-the-web.md), the server had to remember every ticket. Write a ticket that needs no memory: it contains the visitor and the end of its time, and a label shows that nobody has changed it.
10. **L3.** A partner writes: *Your interface is broken. Our program says* `unable to get local issuer certificate`*, but in the browser everything is fine.* What do you check? And which advice do you not give?
11. **L4.** In QUIC and in many private networks, letters may overtake each other. Write a receiver in Rust that accepts them in any order, but each of them only once. It may not remember all numbers.
12. **L4.** A service closes 10,000 letters per second with one key, and rolls numbers of 96 bits. After how many days does the chance of two equal numbers reach 1 in 2³²?
13. **L4.** Your company has 300 certificates, and they will soon live for 45 days. A person needs 20 minutes to renew one, and does it when a third of its life is left. How many hours per day is this?
14. **L5.** A laptop with the secret key of `*.rides.example` was stolen. What do you do, and in which order? Can the thief read the letters of last year?
15. **L5.** Which data of Rides has to stay secret for more than ten years? What would you do about it this year?

### Answer sketches

1. (a) Unchanged. (b) Secret. (c) None of them. Ana talks in secret to the owner of another name, because she has not read the name. (d) None of them. Nobody promises that a letter arrives.
2. Ana sends 5⁴ = 625, which leaves 4. Rides sends 5³ = 125, which leaves 10. Ana calculates 10⁴, Rides calculates 4³, and both get 18. The café tries 5¹, 5², 5³, and knows the secret of Rides after three steps.
3. Against mistakes on the way. It does not help against somebody who has changed the page, because he has changed the number, too. Better is a signature from somebody whose key you already know, or at least a fingerprint from another place.
4. A cover makes a text secret, but not unchanged. Whoever knows where the price stands can turn its bits, as in `careless.py`. The letter needs a seal, so take ChaCha20-Poly1305 or AES-GCM.
5. The slope is (10 − 24) / (0 − 23) = 14 / 23. Because 23 × 38 leaves 1, this is 14 × 38 = 532, which leaves 47. Then x = 47² − 23 − 0 = 2,186, which leaves 52, and y = 47 × (23 − 52) − 24 = −1,387, which leaves 68. This is step 4, because 3 + 1 = 4.
6. Names have no large and small letters, so the last one is right as well. Turn both sides into small letters first:

```text
6. *.rides.example is good for    before   after
   www.rides.example               True    True
   rides.example                  False   False
   a.b.rides.example              False   False
   WWW.Rides.Example              False    True
```

7. CertificateVerify. There, the server signs what both sides have said in *this* conversation, and for this it needs the secret key that belongs to the passport. An old signature does not fit, because Ana sends new random bytes every time. The test with the stolen passport in `test_lock.py` shows it.
8. Add up the trips for the connection, for the lock and for the question. HTTP/3 needs only one trip for the first two together.

```text
8. 120 ms there and back            trips   first byte
   HTTP                                 2       240 ms
   HTTPS with TLS 1.2                   4       480 ms
   HTTPS with TLS 1.3                   3       360 ms
   a known visitor who asks at once     2       240 ms
   HTTP/3                               2       240 ms
   HTTP/3, a known visitor              1       120 ms
```

9. A label over the visitor and the time is enough:

```python
def write_ticket(secret: bytes, visitor: str, until: int) -> str:
    text = f"{visitor}.{until}"
    return f"{text}.{hmac.digest(secret, text.encode(), 'sha256').hex()}"


def read_ticket(secret: bytes, ticket: str, now: int) -> str | None:
    """First the label, and then everything else."""
    text, _, seen = ticket.rpartition(".")
    expected = hmac.digest(secret, text.encode(), "sha256").hex()
    if not hmac.compare_digest(seen.encode(), expected.encode()):
        return None
    visitor, _, until = text.rpartition(".")
    return visitor if now < int(until) else None
```

Such a ticket has one weakness: you cannot take it back. If a visitor logs out, a copy of his ticket stays good until its time ends. Chapter [6.9](../part-06-backend-engineering-with-rust/09-authentication-and-authorization.md) looks at both kinds.

10. Probably, your server sends only its own passport, and not the one of the office in the middle. Look at it with `openssl s_client`, and give the server the file with the whole chain. Never advise the partner to switch off the check.
11. Every letter carries its number. The receiver remembers the highest one, and 64 bits say which of the last 64 numbers it has already seen. Whatever is older is refused. It is important to check the seal first, and only then to change the list. `seal/src/window.rs` contains a solution, and its test compares it with a complete list.
12. The number of letters is the root of 2⁹⁷ × 2⁻³², which is about 6.1 billion. This takes seven days. So take a new key every day.
13. Each certificate is renewed every 30 days. This makes 3,650 renewals per year, or 10 per day, and 3.3 hours of work every day. Let a machine do it.
14. First, make a new key and a new passport for all servers. Then let the office call back the old one. Look into the logs and the public lists for signs that somebody has used it, and tell the people who are concerned. The letters of last year stay closed, thanks to forward secrecy. Afterwards, ask why a laptop had this key at all, and give every machine a small passport of its own.
15. For example rides to a clinic, home addresses, copies of documents, and the reports of accidents. Let the connections use the hybrid key agreement, close stored data with keys of 256 bits, write a list of all places with cryptography, and delete what nobody needs. What does not exist any more does not need a lock.

## Interview questions

**L2. What does HTTPS protect against, and against what does it not?** Nobody on the way can read a message, change it, or pretend to be the server. It does not protect against a dishonest owner of the site, against holes in the application, or against somebody who already sits in one of the two computers. And others still see with whom I talk, and how much.

**L2. What is the difference between a hash, encryption and a signature?** A hash is a fingerprint. It needs no key, and nobody can turn it back. Encryption hides a text, and whoever has the key gets it back. A signature hides nothing. It proves who has written a text, and that nobody has changed it.

**L2. Why does HTTPS use symmetric and public-key methods together?** Public-key methods solve the problem that both sides have never met before, but they are slow. So they only find a common key in the beginning, and a quick symmetric cipher does the rest.

**L3. Tell me what happens in a handshake of TLS 1.3.** The browser sends its methods and a public number for the key agreement. The server answers with its own number, and from then on everything is encrypted. It sends its certificate, signs the conversation so far with the secret key that belongs to it, and closes with a label over everything. The browser checks all this, sends its own label, and asks its first question. This is one trip.

**L3. What does a browser check in a certificate?** That the name fits, that today lies between the two dates, and that a chain of right signatures leads to an office in its own list, where every office on the way may sign for others. It also looks at the purpose of the key, at the public lists, and at certificates that were called back.

**L3. A certificate is public. Why can nobody else use it?** Because the server also has to sign the current conversation with the secret key. Whoever has only the certificate cannot do this.

**L3. What is forward secrecy, and why do you want it?** The keys of a connection come from numbers that both sides roll for it and then forget. So somebody who records everything, and steals the key of the server later, can still not open the old connections.

**L3. A program reports a certificate error, and your colleague wants to set `verify=False`. What do you say?** Then the program talks to anybody who claims to be the server, and we would not even see it. We look for the reason: a chain that is not complete, a missing root certificate in the image, a wrong name, or an old certificate. All of these can be repaired.

**L3. Why should you not compare two secrets with `==`?** Because it may stop at the first difference, and then the time says how much was right. With enough attempts, one can find a secret step by step. `hmac.compare_digest` always takes the same time.

**L4. What happens if a nonce is used twice with the same key?** The noise is the same in both messages, and it disappears if somebody lays one over the other. With AES-GCM and ChaCha20-Poly1305, the key of the seal is in danger as well. So count the messages, or take a new key before random numbers can meet.

**L4. What is 0-RTT, and when would you switch it off?** A known visitor sends his first question together with his first message, and saves a trip. But somebody can record this message and send it again. I allow it only for questions that change nothing.

**L4. How would you encrypt sensitive values in a database?** With an authenticated cipher from a tested library, a key of its own for each record or each customer, and a key service that closes these keys. The number of the record goes under the seal, so nobody can swap two values. And I write a version in front, so that the method can change later.

**L4. The certificate of the main site ran out at night. What do you do?** First, I order a new one, load it into all servers, and check it from outside. Then I ask why nobody noticed it: the machine for the renewal failed, and nobody watched the days that were left. I add an alarm that rings when a third of the life is left, and I look for other certificates that have the same problem.

**L5. Is our data safe from quantum computers?** The symmetric part is, with keys of 256 bits. The key agreement of old connections is not, and somebody may record them today. So I would switch on the hybrid key agreement, make a list of all places where we use public-key methods, and begin with the data that has to stay secret for the longest time.

**L5. How would you organise keys and certificates for 300 services?** Nobody copies keys by hand. One system gives out short-lived certificates to every service, renews them, and writes down each of them. Every service has its own key, and the main keys stay in a key service or in special hardware. A second system watches the dates from outside and the public lists. And twice a year, we practise what to do when a key is stolen.

## Further reading

- David Wong, [*Real-World Cryptography*](https://www.oreilly.com/library/view/real-world-cryptography/9781617296710) (Manning, 2021): the tools of this chapter and many others, with pictures and little mathematics. **L2–L3**
- Michael Driscoll, [The Illustrated TLS 1.3 Connection](https://tls13.xargs.org/): every single byte of a handshake, explained and calculated again. **L3**
- Let’s Encrypt, [Decreasing Certificate Lifetimes to 45 Days](https://letsencrypt.org/2025/12/02/from-90-to-45.html) (2025): the plan, the dates, and how to prepare. **L3**
- Russ Cox, [Lessons from the Debian/OpenSSL Fiasco](https://research.swtch.com/openssl) (2008): how two missing lines made the keys of two years worthless. **L3**
- Jean-Philippe Aumasson, [*Serious Cryptography*](https://nostarch.com/SeriousCrypto), 2nd edition (No Starch Press, 2024): one step deeper, with a chapter about quantum computers. **L3–L4**
- Eric Rescorla, [RFC 9846](https://www.rfc-editor.org/info/rfc9846/) (2026): the text of TLS 1.3. Read it after you have read our `tls.py`. **L4**
- Martin Thomson, [RFC 8448](https://www.rfc-editor.org/rfc/rfc8448) (2019): complete examples with all numbers, for everybody who tests a program of his own. **L4**
- Cloudflare, [the plan for the time of quantum computers](https://blog.cloudflare.com/post-quantum-roadmap) (2026): what is done, what is missing, and why 2029. **L4–L5**
- Committee on Oversight of the U.S. House of Representatives, [The Equifax Data Breach](https://oversight.house.gov/wp-content/uploads/2018/12/Equifax-Report.pdf) (2018): how many small omissions become a large accident. **L4–L5**

The letters are closed now, and Ana knows who opens them. But what does the machine at the other end do when thousands of such letters arrive at the same moment? The next chapter opens it: what a server is (4.10).

---

[Contents](../README.md) · [Part IV](README.md) · [← 4.8 HTTP and the web](08-http-and-the-web.md) · [4.10 What a server is →](10-what-a-server-is.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
